import numpy as np


def add_forward_labels(dataset, prices_by_seed, horizon=5):
    """Attach binary labels aligned to entry close t+1."""
    data = dataset.copy()
    labels = []
    for row in data.itertuples(index=False):
        prices = np.asarray(prices_by_seed[int(row.seed)], dtype=float)
        t = int(row.day)
        asset = int(row.asset)
        entry_index = t + 1
        exit_index = entry_index + horizon
        if exit_index >= len(prices):
            labels.append(np.nan)
            continue
        entry = prices[entry_index, asset]
        forward = prices[exit_index, asset] / entry - 1.0
        labels.append(float(forward > 0))
    data["forward_return"] = labels
    data["label"] = data["forward_return"]
    return data.dropna(subset=["label"])
