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
from src.run_forecasting_pilot import artificial_observations, run
from src.walk_forward import chronological_split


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
    featured = add_features(dataset)
    assert "target" not in featured
    targeted = add_forward_target(featured, horizon=1)
    row = targeted[(targeted["instrument_id"] == "A")].iloc[0]
    entry = observations[1].close
    exit_value = observations[2].close
    assert row["target"] == pytest.approx(exit_value / entry - 1)


def test_chronological_splits_no_overlap_and_boundary_purge():
    rows = []
    for instrument in ("A", "B"):
        for i in range(30):
            rows.append(observation(instrument=instrument, day=date(2025, 1, 1) +
                                    pd.Timedelta(days=i).to_pytimedelta(), close=100 + i))
    dataset = build_ml_dataset(rows)
    targeted = add_forward_target(add_features(dataset), horizon=5)
    splits = chronological_split(targeted)
    dates = [set(frame.trading_date) for frame in splits.values()]
    assert dates[0].isdisjoint(dates[1]) and dates[1].isdisjoint(dates[2])
    assert all(frame["target_end_date"].max() <= pd.Timestamp("2025-01-18")
               for frame in [splits["train"]] if len(frame))


def test_metrics_handle_constants_and_exact_values():
    metrics = regression_metrics([1, 2, 3], [1, 2, 3])
    assert metrics["mae"] == 0
    assert metrics["rmse"] == 0
    constant = regression_metrics([1, 2, 3], [2, 2, 2])
    assert constant["correlation"] is None


def test_end_to_end_pilot_artifacts(tmp_path):
    out = tmp_path / "pilot"
    config = {"instruments": ["A", "B"], "count": 70, "ridge_alpha": 1.0,
              "horizon": 5, "data_source_type": "artificial_or_synthetic"}
    run(out, config)
    assert (out / "manifest.json").exists()
    assert (out / "predictions.csv").exists()
    assert "artificial_or_synthetic" in (out / "manifest.json").read_text()


def test_instrument_identity_structure():
    identity = InstrumentIdentity("internal", "upstox", "NSE", "TEST",
                                  "NSE_EQ|TEST", "INE000", date(2025, 1, 1))
    assert identity.provider_instrument_key == "NSE_EQ|TEST"
