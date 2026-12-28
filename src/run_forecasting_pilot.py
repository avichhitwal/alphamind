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
from src.walk_forward import chronological_split


FEATURES = ["lag_return_1", "lag_return_5", "rolling_mean_return", "rolling_volatility", "momentum", "volume_ratio"]


def artificial_observations(instruments=("ART-A", "ART-B", "ART-C"), count=120):
    rows = []
    start = date(2025, 1, 1)
    for instrument_index, instrument in enumerate(instruments):
        rng = np.random.default_rng(1000 + instrument_index)
        close = 100.0
        for i in range(count):
            trading_date = start + timedelta(days=i)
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
    featured = add_features(dataset, momentum=5, mean_window=10, volatility_window=10)
    targeted = add_forward_target(featured, horizon=5)
    splits = chronological_split(targeted)
    for name in ("train", "validation", "test"):
        splits[name] = splits[name].replace([np.inf, -np.inf], np.nan).dropna(subset=FEATURES)

    train = splits["train"]
    test = splits["test"]
    train_x = train[FEATURES]
    train_y = train["target"]
    ridge = make_pipeline(StandardScaler(), Ridge(alpha=float(config["ridge_alpha"])))
    ridge.fit(train_x, train_y)

    prediction_frames = []
    for name, model in (("naive", lambda frame: np.zeros(len(frame))),
                        ("momentum", lambda frame: frame["momentum"].fillna(0).to_numpy()),
                        ("ridge", lambda frame: ridge.predict(frame[FEATURES]))):
        prediction = model(test)
        prediction_frames.append(pd.DataFrame({
            "model": name,
            "instrument_id": test["instrument_id"].to_numpy(),
            "forecast_origin": test["forecast_origin"].to_numpy(),
            "execution_date": test["execution_date"].to_numpy(),
            "target_end_date": test["target_end_date"].to_numpy(),
            "actual": test["target"].to_numpy(),
            "prediction": prediction,
        }))
    predictions = pd.concat(prediction_frames, ignore_index=True)
    predictions.to_csv(out / "predictions.csv", index=False)

    aggregate_rows = []
    per_rows = []
    for model, frame in predictions.groupby("model"):
        per, aggregate = aggregate_metrics(frame)
        aggregate_rows.append({"model": model, **aggregate})
        per_rows.append(per.assign(model=model))
    pd.DataFrame(aggregate_rows).to_csv(out / "aggregate_metrics.csv", index=False)
    pd.concat(per_rows).to_csv(out / "per_instrument_metrics.csv", index=False)

    split_metadata = {
        name: {
            "start": str(frame["trading_date"].min()),
            "end": str(frame["trading_date"].max()),
            "rows": len(frame),
        } for name, frame in splits.items()
    }
    (out / "split_metadata.json").write_text(json.dumps(split_metadata, indent=2))
    (out / "data_provenance.json").write_text(json.dumps({
        "data_source_type": "artificial_or_synthetic",
        "providers": sorted({row.provider for row in observations}),
        "normalization_version": "offline-pilot-v1",
    }, indent=2))
    (out / "model_metadata.json").write_text(json.dumps({
        "naive": {"version": "zero_return-v1"},
        "momentum": {"version": "trailing_return-v1", "window": 5},
        "ridge": {"version": "ridge-v1", "alpha": float(config["ridge_alpha"])},
    }, indent=2))
    (out / "manifest.json").write_text(json.dumps({
        "git_commit": __import__("subprocess").run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "data_source_type": "artificial_or_synthetic",
        "instruments": list(config["instruments"]),
        "observations": len(observations),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "config": config,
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
