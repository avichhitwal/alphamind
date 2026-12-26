import argparse, json, platform, sys, time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import accuracy_score, roc_auc_score

from alphamind import market, simulate
from src.datasets import build_dataset
from src.features import FEATURE_COLUMNS
from src.models import make_models


def metrics(y, pred, prob):
    out = {"accuracy": float(accuracy_score(y, pred))}
    try:
        out["roc_auc"] = float(roc_auc_score(y, prob))
    except ValueError:
        out["roc_auc"] = None
    return out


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
    predictions = test[["seed", "day", "asset"]].copy()
    predictions["prediction"] = test_pred
    predictions["probability"] = test_prob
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
    ml_scores = {}
    for seed, seed_predictions in predictions.groupby("seed"):
        ml_scores[int(seed)] = {}
        for day, group in seed_predictions.groupby("day"):
            ml_scores[int(seed)][int(day)] = {
                int(row.asset): float(row.probability) for row in group.itertuples(index=False)
            }
    test_seeds = sorted(test.seed.unique().tolist())
    portfolio_rows = []
    for seed in test_seeds:
        prices = prices_by_seed[seed]
        strategies = ("cash", "equal_weight", "equal_weight_rebalanced", "momentum")
        for strategy in strategies:
            result = simulate(prices, strategy=strategy, hold=5 if strategy == "momentum" else 20)
            portfolio_rows.append({"seed": seed, "strategy": strategy, **{k: result[k] for k in (
                "total_return", "annualized_mark_return", "annualized_volatility", "sharpe_zero_rate",
                "max_drawdown", "turnover", "estimated_exit_cost", "trade_count")}})
        ml_result = simulate(prices, strategy="ml", ml_scores=ml_scores.get(seed, {}), ml_threshold=0.55,
                             top=5, hold=5, lookback=60)
        portfolio_rows.append({"seed": seed, "strategy": "ml", **{k: ml_result[k] for k in (
            "total_return", "annualized_mark_return", "annualized_volatility", "sharpe_zero_rate",
            "max_drawdown", "turnover", "estimated_exit_cost", "trade_count")}})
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
