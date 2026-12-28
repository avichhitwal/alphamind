import numpy as np


def add_forward_labels(dataset, prices_by_seed, horizon=5):
    """Attach binary labels aligned to entry close t+1."""
    if isinstance(horizon, bool) or not isinstance(horizon, (int, np.integer)) or horizon <= 0:
        raise ValueError("horizon must be a positive integer")
    horizon = int(horizon)
    required = {"seed", "day", "asset"}
    missing = required.difference(dataset.columns)
    if missing:
        raise ValueError(f"dataset missing required columns: {sorted(missing)}")
    data = dataset.copy()
    forward_returns = []
    for row in data.itertuples(index=False):
        seed = int(row.seed)
        if seed not in prices_by_seed:
            raise KeyError(f"missing seed {seed}")
        prices = np.asarray(prices_by_seed[seed], dtype=float)
        if prices.ndim != 2:
            raise ValueError(f"prices for seed {seed} must be a 2D day-by-asset array")
        if not np.all(np.isfinite(prices)):
            raise ValueError(f"prices for seed {seed} contain NaN or infinite values")
        if np.any(prices <= 0):
            raise ValueError(f"prices for seed {seed} must be positive")
        t = int(row.day)
        asset = int(row.asset)
        if t < 0 or t >= len(prices):
            raise IndexError(f"invalid day {t} for seed {seed}")
        if asset < 0 or asset >= prices.shape[1]:
            raise IndexError(f"invalid asset {asset} for seed {seed}")
        entry_index = t + 1
        exit_index = entry_index + horizon
        if exit_index >= len(prices):
            forward_returns.append(np.nan)
            continue
        entry = prices[entry_index, asset]
        forward = prices[exit_index, asset] / entry - 1.0
        forward_returns.append(float(forward))
    data["forward_return"] = forward_returns
    data = data.dropna(subset=["forward_return"]).copy()
    data["label"] = data["forward_return"] > 0
    return data
