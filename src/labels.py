import numpy as np


def add_forward_labels(dataset, prices_by_seed, horizon=5):
    """Attach binary labels aligned to entry close t+1."""
    data = dataset.copy()
    forward_returns = []
    for row in data.itertuples(index=False):
        prices = np.asarray(prices_by_seed[int(row.seed)], dtype=float)
        t = int(row.day)
        asset = int(row.asset)
        entry_index = t + 1
        exit_index = entry_index + horizon
        if exit_index >= len(prices):
            forward_returns.append(np.nan)
            continue
        entry = prices[entry_index, asset]
        forward = prices[exit_index, asset] / entry - 1.0
        forward_returns.append(float(forward))
    data["forward_return"] = forward_returns
    data["label"] = data["forward_return"] > 0
    return data.dropna(subset=["label"])
