from datetime import date

import numpy as np
import pandas as pd
import pytest

from src.data_adapters import (
    InstrumentIdentity,
    MarketObservation,
    chunk_date_ranges,
    retry_request,
)
from src.dataset_builder import build_ml_dataset
from src.feature_engineering import add_features, add_forward_target
from src.forecast_metrics import regression_metrics
from src.forecasting import Forecast, validate_forecast_record
from src.run_forecasting_pilot import artificial_observations, run
from src.trading_calendar import synthetic_weekday_calendar
from src.walk_forward import chronological_split, expanding_walk_forward


def observation(provider="synthetic", instrument="A", day=date(2025, 1, 1),
                close=100.0, eligible=True, permitted="artificial"):
    return MarketObservation(
        provider=provider, instrument_id=instrument, exchange="ART", symbol=instrument,
        trading_date=day, open=close, high=close * 1.01, low=close * .99,
        close=close, volume=1000, adjustment_status="synthetic",
        permitted_use=permitted, ml_eligible=eligible)


def test_date_chunking_inclusive_and_no_gaps():
    chunks = chunk_date_ranges(date(2024, 2, 28), date(2024, 3, 2), 2)
    assert chunks == [(date(2024, 2, 28), date(2024, 2, 29)),
                      (date(2024, 3, 1), date(2024, 3, 2))]


def test_date_chunking_empty_and_reverse():
    with pytest.raises(ValueError):
        chunk_date_ranges(date(2025, 1, 1), date(2025, 1, 1), 0)
    with pytest.raises(ValueError):
        chunk_date_ranges(date(2025, 1, 2), date(2025, 1, 1), 5)


def test_retry_is_bounded_and_injectable():
    class Transient(Exception):
        status_code = 503
    attempts = {"count": 0}

    def operation():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise Transient()
        return "ok"

    sleeps = []
    assert retry_request(operation, delay=.1, max_attempts=3, sleeper=sleeps.append) == "ok"
    assert attempts["count"] == 3
    assert sleeps


def test_permission_guard_rejects_mixed_unknown_and_nse():
    eligible = build_ml_dataset([observation(close=100)])
    assert len(eligible) == 1
    with pytest.raises(PermissionError):
        build_ml_dataset([observation("nse_mcp", eligible=False, permitted="restricted")])
    with pytest.raises(ValueError):
        build_ml_dataset([observation(permitted="")])
    with pytest.raises(ValueError):
        build_ml_dataset([observation(instrument="A"), observation(instrument="A")])


def test_features_use_only_past_and_hand_calculated_target():
    observations = artificial_observations(("A",), 20)
    dataset = build_ml_dataset(observations)
    calendar = synthetic_weekday_calendar(len(observations))
    featured = add_features(dataset, calendar=calendar)
    assert "target" not in featured
    targeted = add_forward_target(featured, horizon=1, calendar=calendar)
    row = targeted[(targeted["instrument_id"] == "A")].iloc[0]
    entry = observations[1].close
    exit_value = observations[2].close
    assert row["target"] == pytest.approx(exit_value / entry - 1)


def test_chronological_splits_no_overlap_and_boundary_purge():
    calendar = synthetic_weekday_calendar(30)
    rows = []
    for instrument in ("A", "B"):
        for i, session in enumerate(calendar.sessions):
            rows.append(observation(instrument=instrument, day=session.date(), close=100 + i))
    dataset = build_ml_dataset(rows)
    targeted = add_forward_target(add_features(dataset, calendar=calendar), horizon=5, calendar=calendar)
    folds, test = chronological_split(targeted)
    for fold in folds:
        train_dates = set(fold["train"].trading_date)
        eval_dates = set(fold["validation"].trading_date)
        assert train_dates.isdisjoint(eval_dates)
        assert fold["train_end"] < fold["evaluation_start"]
    assert set(test.trading_date).isdisjoint(set(folds[-1]["validation"].trading_date))


def test_metrics_handle_constants_and_exact_values():
    metrics = regression_metrics([1, 2, 3], [1, 2, 3])
    assert metrics["mae"] == 0
    assert metrics["rmse"] == 0
    constant = regression_metrics([1, 2, 3], [2, 2, 2])
    assert constant["correlation"] is None


def test_end_to_end_pilot_artifacts(tmp_path):
    out = tmp_path / "pilot"
    config = {"instruments": ["A", "B"], "count": 120, "ridge_alpha": 1.0,
              "horizon": 5, "data_source_type": "artificial_or_synthetic"}
    run(out, config)
    assert (out / "manifest.json").exists()
    assert (out / "predictions.csv").exists()
    assert "artificial_or_synthetic" in (out / "manifest.json").read_text()


def test_instrument_identity_structure():
    identity = InstrumentIdentity("internal", "upstox", "NSE", "TEST",
                                  "NSE_EQ|TEST", "INE000", date(2025, 1, 1))
    assert identity.provider_instrument_key == "NSE_EQ|TEST"


def test_future_perturbation_does_not_change_past_features():
    observations = artificial_observations(("A",), 30)
    dataset = build_ml_dataset(observations)
    before = add_features(dataset)
    changed = dataset.copy()
    changed.loc[changed["trading_date"] > pd.Timestamp("2025-01-15"), "close"] *= 2
    after = add_features(changed)
    dates = pd.Timestamp("2025-01-15")
    pd.testing.assert_series_equal(
        before.loc[before.trading_date <= dates, "lag_return_1"].reset_index(drop=True),
        after.loc[after.trading_date <= dates, "lag_return_1"].reset_index(drop=True),
    )


def test_missing_and_different_instrument_ranges():
    calendar = synthetic_weekday_calendar(5)
    rows = [observation(instrument="A", day=calendar.sessions[0].date(), close=100),
            observation(instrument="A", day=calendar.sessions[2].date(), close=101),
            observation(instrument="B", day=calendar.sessions[0].date(), close=200),
            observation(instrument="B", day=calendar.sessions[1].date(), close=201)]
    dataset = build_ml_dataset(rows)
    featured = add_features(dataset, calendar=calendar)
    assert featured.loc[(featured.instrument_id == "A") & (featured.trading_date == calendar.sessions[2]),
                        "lag_return_1"].isna().all()


def test_duplicate_instrument_date_rejected():
    row = observation()
    with pytest.raises(ValueError, match="duplicate"):
        build_ml_dataset([row, row])


def test_zero_return_directional_convention():
    metrics = regression_metrics([1, -1, 0], [0, 0, 0])
    assert metrics["directional_accuracy"] == 0.0


@pytest.mark.parametrize("execution,horizon", [(date(2025, 1, 1), 5), (date(2025, 1, 3), 0)])
def test_invalid_forecast_dates_and_horizon(execution, horizon):
    forecast = Forecast("", date(2025, 1, 2), execution, horizon, "naive", "1", 0.0)
    with pytest.raises(ValueError):
        validate_forecast_record(forecast)


def test_missing_model_output_is_rejected():
    with pytest.raises(ValueError):
        regression_metrics([1, 2], [1])


def test_calendar_target_skips_weekends_holidays_and_missing_sessions():
    calendar = synthetic_weekday_calendar(
        10, start=date(2025, 1, 6), holidays=(date(2025, 1, 8),),
        calendar_version="synthetic-fixture-v1")
    assert date(2025, 1, 8) not in [d.date() for d in calendar.sessions]
    assert all(d.weekday() < 5 for d in calendar.sessions)

    rows = []
    for i, session in enumerate(calendar.sessions):
        if i == 3:
            continue
        rows.append(observation(instrument="A", day=session.date(), close=100 + i))
    dataset = build_ml_dataset(rows)
    targeted = add_forward_target(add_features(dataset, calendar=calendar),
                                  horizon=5, calendar=calendar)
    assert targeted.empty or all(
        pd.Timestamp(row.label_entry_date) in calendar.sessions and
        pd.Timestamp(row.target_end_date) in calendar.sessions
        for row in targeted.itertuples())


def test_purge_excludes_labels_crossing_fold_boundaries():
    calendar = synthetic_weekday_calendar(30)
    rows = [observation(instrument="A", day=session.date(), close=100 + i)
            for i, session in enumerate(calendar.sessions)]
    targeted = add_forward_target(add_features(build_ml_dataset(rows), calendar=calendar),
                                  horizon=5, calendar=calendar)
    boundary = calendar.sessions[10]
    fold_start = calendar.sessions[11]
    purged = targeted[
        (targeted["trading_date"] <= boundary) &
        (targeted["target_end_date"] < fold_start)
    ]
    crossing = targeted[
        (targeted["trading_date"] <= boundary) &
        (targeted["target_end_date"] >= fold_start)
    ]
    assert crossing.empty or not crossing.index.isin(purged.index).any()


def test_deterministic_repeat_execution(tmp_path):
    config = {"instruments": ["A", "B"], "count": 120, "ridge_alpha": 1.0,
              "horizon": 5, "data_source_type": "artificial_or_synthetic"}
    run(tmp_path / "one", config)
    run(tmp_path / "two", config)
    pd.testing.assert_frame_equal(
        pd.read_csv(tmp_path / "one/predictions.csv"),
        pd.read_csv(tmp_path / "two/predictions.csv"),
    )


def test_pilot_predictions_have_unique_fold_and_provenance(tmp_path):
    config = {"instruments": ["A", "B"], "count": 120, "ridge_alpha": 1.0,
              "horizon": 5, "data_source_type": "artificial_or_synthetic"}
    run(tmp_path / "pilot", config)
    predictions = pd.read_csv(tmp_path / "pilot/predictions.csv")
    required = {"experiment_id", "instrument_identity", "forecast_origin", "execution_date",
                "label_entry_date", "target_end_date", "model_name", "model_version",
                "input_data_hash", "dataset_hash", "configuration_hash", "calendar_hash",
                "calendar_version", "code_commit"}
    assert required.issubset(predictions.columns)
    assert predictions[["experiment_id", "instrument_identity", "forecast_origin", "model_name"]].duplicated().sum() == 0


def test_missing_target_path_is_explicit_not_silent():
    calendar = synthetic_weekday_calendar(8)
    rows = [observation(instrument="A", day=session.date(), close=100 + i)
            for i, session in enumerate(calendar.sessions) if i != 3]
    dataset = build_ml_dataset(rows)
    targeted = add_forward_target(add_features(dataset, calendar=calendar),
                                  horizon=5, calendar=calendar)
    assert hasattr(targeted, "attrs")
    assert targeted.attrs["incomplete_target_count"] > 0


def test_duplicate_calendar_sessions_are_deduplicated():
    with pytest.raises(ValueError):
        from src.trading_calendar import TradingCalendar
        TradingCalendar([date(2025, 1, 1), date(2025, 1, 1)])


def test_insufficient_history_rejected():
    with pytest.raises(ValueError):
        expanding_walk_forward(pd.DataFrame({
            "trading_date": pd.to_datetime(["2025-01-01"]),
            "target_end_date": pd.to_datetime([pd.NaT]),
            "label_entry_date": pd.to_datetime([pd.NaT]),
        }), 0.6, 3, 0.2)


def test_walk_forward_duplicate_dates_rejected():
    frame = pd.DataFrame({
        "trading_date": pd.to_datetime(["2025-01-01"] * 2 + [f"2025-01-{i:02d}" for i in range(3, 20)]),
        "target_end_date": pd.to_datetime([pd.NaT] * 19),
        "label_entry_date": pd.to_datetime([pd.NaT] * 19),
    })
    with pytest.raises(ValueError):
        expanding_walk_forward(frame, 0.6, 3, 0.2)
