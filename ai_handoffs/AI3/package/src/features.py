import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "ret_1", "ret_5", "ret_10", "ret_20", "ret_60",
    "vol_5", "vol_20", "vol_60", "price_ma20", "price_ma60",
    "drawdown", "distance_high", "distance_low",
    "momentum_rank", "volatility_rank", "relative_market_return",
]


def point_in_time_dataset(prices, seed):
    """Build features using closes through day t only."""
    prices = np.asarray(prices, dtype=float)
    if prices.ndim != 2:
        raise ValueError("prices must be a 2D day-by-asset array")
    rows = []
    days, assets = prices.shape
    for t in range(60, days):
        returns = np.divide(prices[1:t+1], prices[:t]) - 1.0
        market_return = np.mean(returns[-1]) if returns.shape[0] else 0.0
        momentums = []
        vols = []
        for j in range(assets):
            series = prices[:t+1, j]
            ret_1 = series[-1] / series[-2] - 1 if t >= 1 else np.nan
            ret_5 = series[-1] / series[-6] - 1 if t >= 5 else np.nan
            ret_10 = series[-1] / series[-11] - 1 if t >= 10 else np.nan
            ret_20 = series[-1] / series[-21] - 1 if t >= 20 else np.nan
            ret_60 = series[-1] / series[-61] - 1 if t >= 60 else np.nan
            simple = np.diff(series) / series[:-1]
            vol_5 = np.std(simple[-5:], ddof=0) if len(simple) >= 5 else np.nan
            vol_20 = np.std(simple[-20:], ddof=0) if len(simple) >= 20 else np.nan
            vol_60 = np.std(simple[-60:], ddof=0) if len(simple) >= 60 else np.nan
            ma20 = np.mean(series[-20:])
            ma60 = np.mean(series[-60:])
            rolling = series[-60:] if len(series) >= 60 else series
            rolling_high = np.max(rolling)
            rolling_low = np.min(rolling)
            running_peak = np.maximum.accumulate(rolling)
            drawdown = series[-1] / np.max(running_peak) - 1
            momentums.append(ret_20)
            vols.append(vol_20)
            rows.append({
                "seed": seed, "day": t, "asset": j,
                "ret_1": ret_1, "ret_5": ret_5, "ret_10": ret_10,
                "ret_20": ret_20, "ret_60": ret_60,
                "vol_5": vol_5, "vol_20": vol_20, "vol_60": vol_60,
                "price_ma20": series[-1] / ma20 - 1,
                "price_ma60": series[-1] / ma60 - 1,
                "drawdown": drawdown,
                "distance_high": series[-1] / rolling_high - 1,
                "distance_low": series[-1] / rolling_low - 1,
                "momentum_rank": np.nan, "volatility_rank": np.nan,
                "relative_market_return": ret_1 - market_return,
                "feature_available_at": t,
            })
        start = len(rows) - assets
        for j in range(assets):
            row = rows[start + j]
            rank_values = momentums
            valid = [x for x in rank_values if np.isfinite(x)]
            row["momentum_rank"] = (pd.Series(rank_values).rank(pct=True).iloc[j] if len(valid) else np.nan)
            row["volatility_rank"] = (pd.Series(vols).rank(pct=True).iloc[j] if all(np.isfinite(x) for x in vols) else np.nan)
    return pd.DataFrame(rows)
