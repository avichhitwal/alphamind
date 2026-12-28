import argparse, json, platform, subprocess, sys
from pathlib import Path
import hashlib
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import accuracy_score, roc_auc_score

from alphamind import market, simulate
from src.datasets import build_dataset
from src.features import FEATURE_COLUMNS, point_in_time_dataset
from src.models import make_models


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    except Exception:
        return None


def average_cash_exposure(result, prices):
    cash = float(result["initial"])
    shares = [0] * len(prices[0])
    trades_by_day = {}
    for day, asset, side, qty, price, cost in result["trades"]:
        trades_by_day.setdefault(int(day), []).append((int(asset), side, int(qty), float(price), float(cost)))
    exposures = []
    for day, equity in result["curve"]:
        for asset, side, qty, price, cost in trades_by_day.get(int(day), []):
            gross = qty * price
            if side == "buy":
                cash -= gross + cost
                shares[asset] += qty
            else:
                cash += gross - cost
                shares[asset] -= qty
        holdings = sum(shares[j] * prices[int(day)][j] for j in range(len(shares)))
        total = cash + holdings
        exposures.append(cash / total if total else 0.0)
    return float(np.mean(exposures)) if exposures else 0.0


def metrics(y, pred, prob):
    out = {"accuracy": float(accuracy_score(y, pred))}
    try:
        out["roc_auc"] = float(roc_auc_score(y, prob))
    except ValueError:
        out["roc_auc"] = None
    return out


def feature_hash(row, feature_columns):
    values = np.asarray([float(row[c]) for c in feature_columns], dtype=np.float64)
    return hashlib.sha256(values.tobytes()).hexdigest()


START = 60  # first day with all features; every strategy starts here


def build_ml_scores(predictions):
    required = {"seed", "day", "asset", "probability"}
    missing_columns = required.difference(predictions.columns)
    if missing_columns:
        raise ValueError(f"predictions missing required columns: {sorted(missing_columns)}")
    if predictions.empty:
        raise ValueError("prediction input is empty")
    scores = {}
    seen = set()
    for row in predictions.itertuples(index=False):
        seed = int(row.seed)
        day = int(row.day)
        asset = int(row.asset)
        probability = float(row.probability)
        if not 1 <= seed <= 1000:
            raise ValueError(f"invalid seed identifier {seed}")
        if day < 0:
            raise ValueError(f"invalid day identifier {day}")
        if asset < 0:
            raise ValueError(f"invalid asset identifier {asset}")
        if not np.isfinite(probability):
            raise ValueError(f"probability must be finite: {probability}")
        if not 0 <= probability <= 1:
            raise ValueError(f"probability must be in [0, 1]: {probability}")
        key = (seed, day, asset)
        if key in seen:
            raise ValueError(f"duplicate prediction key {key}")
        seen.add(key)
        scores.setdefault(seed, {}).setdefault(day, {})[asset] = probability
    return scores


def simulate_ml(prices, seed, scores):
    if seed not in scores:
        raise ValueError(f"no ML scores for seed {seed}")
    return simulate(prices, strategy="ml", ml_scores=scores[seed], ml_threshold=0.55,
                    top=5, hold=5, lookback=START, start=START)


def run(seeds, days=252, assets=12, horizon=5, out=Path("runs/phase2_smoke")):
    out.mkdir(parents=True, exist_ok=True)
    prices_by_seed = {seed: market(seed, days, assets) for seed in seeds}
    data = build_dataset(prices_by_seed, horizon=horizon)
    data = data.dropna(subset=FEATURE_COLUMNS)
    train = data[data.split == "train"]
    validation = data[data.split == "validation"]
    test = data[data.split == "test"]
    if train.empty or validation.empty or test.empty:
        raise ValueError("smoke run needs seeds in train, validation and test partitions")

    X_train, y_train = train[FEATURE_COLUMNS], train.label
    X_validation, y_validation = validation[FEATURE_COLUMNS], validation.label
    X_test, y_test = test[FEATURE_COLUMNS], test.label
    rows = []
    for name, model in make_models().items():
        model.fit(X_train, y_train)
        pred = model.predict(X_validation)
        prob = model.predict_proba(X_validation)[:, 1] if hasattr(model, "predict_proba") else pred
        rows.append({"model": name, "split": "validation", **metrics(y_validation, pred, prob)})
    selection = pd.DataFrame(rows).sort_values(["roc_auc", "accuracy"], ascending=False)
    selected_name = selection.iloc[0].model
    selected = make_models()[selected_name]
    selected.fit(pd.concat([X_train, X_validation]), pd.concat([y_train, y_validation]))
    test_pred = selected.predict(X_test)
    test_prob = selected.predict_proba(X_test)[:, 1] if hasattr(selected, "predict_proba") else test_pred
    predictions = test[["seed", "day", "asset"] + FEATURE_COLUMNS].copy()
    predictions["prediction"] = test_pred
    predictions["probability"] = test_prob
    predictions["model_name"] = selected_name
    evaluation_predictions = predictions[["seed", "day", "asset", "probability", "model_name"]].copy()
    evaluation_predictions["feature_hash"] = predictions.apply(
        lambda row: feature_hash(row, FEATURE_COLUMNS), axis=1)
    evaluation_predictions.to_csv(out / "evaluation_predictions.csv", index=False)
    predictions.to_csv(out / "predictions.csv", index=False)
    joblib.dump(selected, out / "selected_model.joblib")
    selection.to_csv(out / "model_selection.csv", index=False)
    pd.DataFrame([{"model": selected_name, "split": "test", **metrics(y_test, test_pred, test_prob)}]).to_csv(out / "prediction_metrics.csv", index=False)
    (out / "split_metadata.json").write_text(json.dumps({
        "train_seeds": sorted(train.seed.unique().tolist()),
        "validation_seeds": sorted(validation.seed.unique().tolist()),
        "test_seeds": sorted(test.seed.unique().tolist()),
        "train_samples": len(train), "validation_samples": len(validation), "test_samples": len(test),
    }, indent=2))
    # Inference rows must not depend on whether a future label exists.
    live = pd.concat([point_in_time_dataset(prices_by_seed[x], x)
                      for x in sorted(test.seed.unique())], ignore_index=True)
    live["probability"] = selected.predict_proba(live[FEATURE_COLUMNS])[:, 1]
    live["model_name"] = selected_name
    live["feature_hash"] = live.apply(lambda row: feature_hash(row, FEATURE_COLUMNS), axis=1)
    portfolio_inference_predictions = live[["seed", "day", "asset", "probability", "model_name", "feature_hash"]].copy()
    portfolio_inference_predictions.to_csv(out / "portfolio_inference_predictions.csv", index=False)
    eval_keys = evaluation_predictions.set_index(["seed", "day", "asset"])
    portfolio_keys = portfolio_inference_predictions.set_index(["seed", "day", "asset"])
    shared = eval_keys.index.intersection(portfolio_keys.index)
    overlap_rows = []
    tolerance = 1e-9
    mismatches = 0
    for key in shared:
        evaluation_row = eval_keys.loc[key]
        portfolio_row = portfolio_keys.loc[key]
        difference = abs(float(evaluation_row["probability"]) - float(portfolio_row["probability"]))
        mismatches += difference > tolerance
        overlap_rows.append({
            "seed": key[0], "day": key[1], "asset": key[2], "status": "shared",
            "evaluation_probability": float(evaluation_row["probability"]),
            "portfolio_probability": float(portfolio_row["probability"]),
            "absolute_difference": difference,
            "evaluation_model_name": evaluation_row["model_name"],
            "portfolio_model_name": portfolio_row["model_name"],
            "evaluation_feature_hash": evaluation_row["feature_hash"],
            "portfolio_feature_hash": portfolio_row["feature_hash"],
        })
    for key in eval_keys.index.difference(portfolio_keys.index):
        overlap_rows.append({"seed": key[0], "day": key[1], "asset": key[2], "status": "evaluation_only"})
    for key in portfolio_keys.index.difference(eval_keys.index):
        overlap_rows.append({"seed": key[0], "day": key[1], "asset": key[2], "status": "portfolio_inference_only"})
    pd.DataFrame(overlap_rows).to_csv(out / "prediction_overlap_verification.csv", index=False)
    if mismatches:
        raise ValueError(f"{mismatches} evaluation/inference probability mismatches exceed tolerance {tolerance}")
    for key in shared:
        if eval_keys.loc[key]["model_name"] != portfolio_keys.loc[key]["model_name"]:
            raise ValueError(f"model identity mismatch at {key}")
    ml_scores = build_ml_scores(live)
    test_seeds = sorted(test.seed.unique().tolist())
    portfolio_rows = []
    curve_rows = []
    trade_rows = []
    for seed in test_seeds:
        prices = prices_by_seed[seed]
        strategies = ("cash", "equal_weight", "equal_weight_rebalanced", "momentum")
        strategy_results = {}
        for strategy in strategies:
            strategy_results[strategy] = simulate(prices, strategy=strategy, hold=5 if strategy == "momentum" else 20, start=START)
        strategy_results["ml"] = simulate_ml(prices, int(seed), ml_scores)
        for strategy, result in strategy_results.items():
            portfolio_rows.append({"seed": seed, "strategy": strategy,
                                   "net_liquidation_return": (result["final_net_liquidation"] / result["initial"] - 1),
                                   "average_cash_exposure": average_cash_exposure(result, prices),
                                   **{k: result[k] for k in (
                                       "total_return", "annualized_mark_return", "annualized_volatility", "sharpe_zero_rate",
                                       "max_drawdown", "turnover", "estimated_exit_cost", "trade_count")}})
            curve_rows.extend({"seed": seed, "strategy": strategy, "day": day, "equity": equity}
                              for day, equity in result["curve"])
            trade_rows.extend({"seed": seed, "strategy": strategy, "day": day, "asset": asset,
                               "side": side, "qty": qty, "price": price, "cost": cost}
                              for day, asset, side, qty, price, cost in result["trades"])
    pd.DataFrame(curve_rows).to_csv(out / "equity_curves.csv", index=False)
    pd.DataFrame(trade_rows).to_csv(out / "trades.csv", index=False)
    portfolio_df = pd.DataFrame(portfolio_rows)
    portfolio_df.to_csv(out / "per_seed_portfolio_metrics.csv", index=False)
    aggregate = portfolio_df.groupby("strategy").total_return.agg(
        ["mean", "median", "std", "min", "max"]).reset_index()
    for percentile in (0.05, 0.25, 0.75, 0.95):
        aggregate[f"p{int(percentile*100)}"] = aggregate.strategy.map(
            portfolio_df.groupby("strategy").total_return.quantile(percentile).to_dict())
    aggregate["profitable_fraction"] = portfolio_df.groupby("strategy").total_return.apply(lambda x: (x > 0).mean()).values
    aggregate.to_csv(out / "aggregate_portfolio_metrics.csv", index=False)
    paired_rows = []
    pivot = portfolio_df.pivot(index="seed", columns="strategy", values="total_return")
    rng = np.random.default_rng(42)
    for baseline in ("equal_weight", "momentum"):
        if "ml" not in pivot or baseline not in pivot:
            continue
        differences = pivot["ml"] - pivot[baseline]
        bootstrap = rng.choice(differences.to_numpy(), size=(10000, len(differences)), replace=True).mean(axis=1)
        paired_rows.append({"baseline": baseline, "mean_paired_difference": float(differences.mean()),
                            "ci_low_95": float(np.percentile(bootstrap, 2.5)),
                            "ci_high_95": float(np.percentile(bootstrap, 97.5)),
                            "fraction_ml_outperforming": float((differences > 0).mean())})
    pd.DataFrame(paired_rows).to_csv(out / "paired_comparisons.csv", index=False)
    (out / "dependency_versions.json").write_text(json.dumps({
        "python": sys.version.split()[0], "platform": platform.platform(),
        "sklearn": sklearn.__version__, "pandas": pd.__version__,
    }, indent=2))
    (out / "manifest.json").write_text(json.dumps({
        "git_commit": git_commit(), "seeds": seeds, "days": days, "assets": assets,
        "horizon": horizon, "out": str(out), "synthetic_only": True,
    }, indent=2))
    return out, selected_name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="1,701,851")
    parser.add_argument("--days", type=int, default=252)
    parser.add_argument("--assets", type=int, default=12)
    parser.add_argument("--horizon", type=int, default=5)
    parser.add_argument("--out", default="runs/phase2_smoke")
    args = parser.parse_args()
    out, name = run([int(x) for x in args.seeds.split(",")], args.days, args.assets, args.horizon, Path(args.out))
    print(f"completed {out}; selected={name}")

if __name__ == "__main__":
    main()
