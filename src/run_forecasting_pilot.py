import argparse
import hashlib
import json
import platform
import random
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.data_adapters import MarketObservation, assert_ml_eligible
from src.dataset_builder import build_ml_dataset
from src.feature_engineering import add_features, add_forward_target
from src.forecast_metrics import aggregate_metrics
from src.walk_forward import expanding_walk_forward
from src.trading_calendar import synthetic_weekday_calendar


FEATURES = ["lag_return_1", "lag_return_5", "rolling_mean_return", "rolling_volatility", "momentum", "volume_ratio"]


def artificial_observations(instruments=("ART-A", "ART-B", "ART-C"), count=120):
    rows = []
    calendar = synthetic_weekday_calendar(count)
    for instrument_index, instrument in enumerate(instruments):
        rng = np.random.default_rng(1000 + instrument_index)
        close = 100.0
        for i, trading_timestamp in enumerate(calendar.sessions):
            trading_date = trading_timestamp.date()
            close *= float(np.exp(rng.normal(0.0003, 0.012)))
            close = round(close, 6)
            volume = 1_000_000 + i * 100 + instrument_index * 10_000
            rows.append(MarketObservation(
                provider="synthetic",
                instrument_id=instrument,
                exchange="ART",
                symbol=instrument,
                trading_date=trading_date,
                open=close * 0.995,
                high=close * 1.01,
                low=close * 0.99,
                close=close,
                volume=float(volume),
                adjustment_status="synthetic",
                permitted_use="artificial_development",
                ml_eligible=True,
                source_version="offline-pilot-v1",
                response_hash=hashlib.sha256(f"{instrument}:{i}:{close}".encode()).hexdigest(),
            ))
    return rows


def run(out: Path, config):
    out.mkdir(parents=True, exist_ok=False)
    observations = artificial_observations(tuple(config["instruments"]), int(config["count"]))
    assert_ml_eligible(observations)
    dataset = build_ml_dataset(observations)
    dataset.attrs["data_source_type"] = "artificial_or_synthetic"
    calendar = synthetic_weekday_calendar(int(config["count"]))
    featured = add_features(dataset, momentum=5, mean_window=10, volatility_window=10, calendar=calendar)
    targeted = add_forward_target(featured, horizon=5, calendar=calendar)
    dataset_hash = hashlib.sha256(dataset.to_csv(index=False).encode()).hexdigest()
    config_hash = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
    calendar_hash = hashlib.sha256("|".join(d.strftime("%Y-%m-%d") for d in calendar.sessions).encode()).hexdigest()
    code_commit = __import__("subprocess").run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty_status = __import__("subprocess").run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    folds, test = expanding_walk_forward(targeted, 0.6, 3, 0.2)
    prediction_frames = []
    fold_metric_rows = []
    per_instrument_fold_rows = []

    def input_hash(frame):
        values = frame[FEATURES].fillna(0).to_numpy(dtype=float).tobytes()
        dates = "|".join(frame["trading_date"].astype(str)).encode()
        return hashlib.sha256(values + dates).hexdigest()

    def records_for(evaluation, fold_id, ridge):
        evaluation = evaluation.replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES).copy()
        if evaluation.empty:
            return pd.DataFrame()
        model_predictions = {
            "naive": (np.zeros(len(evaluation)), "zero_return-v1"),
            "momentum": (evaluation["momentum"].fillna(0).to_numpy(), "trailing_return-v1"),
            "ridge": (ridge.predict(evaluation[FEATURES]), "ridge-v1"),
        }
        rows = []
        for model_name, (values, version) in model_predictions.items():
            for i, (_, row) in enumerate(evaluation.iterrows()):
                rows.append({
                    "experiment_id": f"offline_pilot_{fold_id}",
                    "instrument_identity": row["instrument_id"],
                    "forecast_origin": row["forecast_origin"],
                    "execution_date": row["execution_date"],
                    "label_entry_date": row["label_entry_date"],
                    "target_end_date": row["target_end_date"],
                    "horizon": int(row["target_horizon"]),
                    "model_name": model_name,
                    "model_version": version,
                    "input_data_hash": input_hash(evaluation),
                    "point_forecast": float(values[i]),
                    "lower_quantile": None,
                    "upper_quantile": None,
                    "prediction_status": "ok",
                    "dataset_hash": dataset_hash,
                    "configuration_hash": config_hash,
                    "calendar_hash": calendar_hash,
                    "calendar_version": calendar.calendar_version,
                    "code_commit": code_commit,
                    "worktree_dirty": bool(dirty_status),
                })
        return pd.DataFrame(rows)

    for fold in folds:
        train = fold["train"].replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES)
        evaluation = fold["validation"].replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES)
        ridge = make_pipeline(StandardScaler(), Ridge(alpha=float(config["ridge_alpha"])))
        ridge.fit(train[FEATURES], train["target"])
        records = records_for(evaluation, fold["fold"], ridge)
        prediction_frames.append(records)
        for model_name, frame in records.groupby("model_name"):
            joined = frame.merge(
                evaluation[["instrument_id", "forecast_origin", "target"]].rename(
                    columns={"instrument_id": "instrument_identity", "forecast_origin": "forecast_origin"}),
                on=["instrument_identity", "forecast_origin"], how="left")
            metrics = aggregate_metrics(joined.rename(columns={
                "instrument_identity": "instrument_id",
                "target": "actual",
                "point_forecast": "prediction",
            }))[1]
            fold_metric_rows.append({"fold": fold["fold"], "model": model_name, **metrics})
            per, _ = aggregate_metrics(joined.rename(columns={
                "instrument_identity": "instrument_id",
                "target": "actual",
                "point_forecast": "prediction",
            }))
            per_instrument_fold_rows.extend(per.assign(fold=fold["fold"], model=model_name).to_dict("records"))

    all_dates = sorted(pd.unique(targeted["trading_date"]))
    test_size = int(len(all_dates) * 0.2)
    test_train_dates = all_dates[:-test_size]
    test_train = targeted[
        targeted["trading_date"].isin(test_train_dates) &
        (targeted["target_end_date"] <= pd.Timestamp(test_train_dates[-1]))
    ].replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES)
    ridge = make_pipeline(StandardScaler(), Ridge(alpha=float(config["ridge_alpha"])))
    ridge.fit(test_train[FEATURES], test_train["target"])
    test_records = records_for(test.replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES), "test", ridge)
    prediction_frames.append(test_records)
    test_evaluation = test.replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES)
    for model_name, frame in test_records.groupby("model_name"):
        joined = frame.merge(test_evaluation[["instrument_id", "forecast_origin", "target"]].rename(
            columns={"instrument_id": "instrument_identity"}),
            on=["instrument_identity", "forecast_origin"], how="left")
        metrics = aggregate_metrics(joined.rename(columns={
            "instrument_identity": "instrument_id",
            "target": "actual",
            "point_forecast": "prediction",
        }))[1]
        fold_metric_rows.append({"fold": "test", "model": model_name, **metrics})

    predictions = pd.concat(prediction_frames, ignore_index=True)
    predictions = predictions.drop_duplicates(["experiment_id", "instrument_identity", "forecast_origin", "model_name"])
    predictions.to_csv(out / "predictions.csv", index=False)
    pd.DataFrame(fold_metric_rows).to_csv(out / "fold_metrics.csv", index=False)
    all_fold_metrics = pd.DataFrame(fold_metric_rows)
    aggregate_rows = []
    naive_mae = all_fold_metrics[all_fold_metrics["model"] == "naive"]["mae"].mean()
    for model, frame in all_fold_metrics.groupby("model"):
        aggregate_rows.append({"model": model, "fold_count": len(frame),
                               "mean_mae": frame["mae"].mean(), "mean_rmse": frame["rmse"].mean(),
                               "prediction_count": frame["prediction_count"].sum(),
                               "naive_relative_mae": None if naive_mae == 0 or model == "naive"
                               else frame["mae"].mean() / naive_mae - 1})
    pd.DataFrame(aggregate_rows).to_csv(out / "aggregate_metrics.csv", index=False)
    pd.DataFrame(per_instrument_fold_rows).to_csv(out / "per_instrument_metrics.csv", index=False)
    split_metadata = [{"fold": fold["fold"], "train_start": str(fold["train_start"]),
                       "train_end": str(fold["train_end"]), "evaluation_start": str(fold["evaluation_start"]),
                       "evaluation_end": str(fold["evaluation_end"]),
                       "purge_interval": [str(x) for x in fold["purge_interval"]],
                       "train_rows": len(fold["train"]), "evaluation_rows": len(fold["validation"])}
                      for fold in folds]
    split_metadata.append({"fold": "test", "test_start": str(test["trading_date"].min()),
                           "test_end": str(test["trading_date"].max()), "test_rows": len(test)})
    (out / "split_metadata.json").write_text(json.dumps(split_metadata, indent=2))
    (out / "data_provenance.json").write_text(json.dumps({
        "data_source_type": "artificial_or_synthetic",
        "providers": sorted({row.provider for row in observations}),
        "normalization_version": "offline-pilot-v1",
        "dataset_hash": dataset_hash,
        "configuration_hash": config_hash,
        "calendar_hash": calendar_hash,
        "calendar_version": calendar.calendar_version,
        "code_commit": code_commit,
        "worktree_dirty": bool(dirty_status),
    }, indent=2))
    (out / "model_metadata.json").write_text(json.dumps({
        "naive": {"version": "zero_return-v1"},
        "momentum": {"version": "trailing_return-v1", "window": 5},
        "ridge": {"version": "ridge-v1", "alpha": float(config["ridge_alpha"])},
    }, indent=2))
    (out / "manifest.json").write_text(json.dumps({
        "git_commit": code_commit,
        "data_source_type": "artificial_or_synthetic",
        "instruments": list(config["instruments"]),
        "observations": len(observations),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "config": config,
        "dataset_hash": dataset_hash,
        "configuration_hash": config_hash,
        "calendar_hash": calendar_hash,
        "calendar_version": calendar.calendar_version,
        "worktree_dirty": bool(dirty_status),
    }, indent=2))
    print(f"completed {out}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/offline_forecasting_pilot.json")
    parser.add_argument("--out", default="runs/offline_forecasting_pilot")
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())
    run(Path(args.out), config)


if __name__ == "__main__":
    main()
