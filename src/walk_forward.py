import pandas as pd


def chronological_split(data, train_fraction=0.6, validation_fraction=0.2):
    dates = sorted(pd.unique(data["trading_date"]))
    n = len(dates)
    if n < 3:
        raise ValueError("chronological split needs at least three dates")
    train_end = int(n * train_fraction)
    validation_end = int(n * (train_fraction + validation_fraction))
    if train_end < 1 or validation_end <= train_end or validation_end >= n:
        raise ValueError("invalid chronological fractions")
    train_dates = dates[:train_end]
    validation_dates = dates[train_end:validation_end]
    test_dates = dates[validation_end:]
    train_boundary = pd.Timestamp(train_dates[-1])
    validation_boundary = pd.Timestamp(validation_dates[-1])

    split = []
    for name, selected_dates in (("train", train_dates), ("validation", validation_dates), ("test", test_dates)):
        selected = data[data["trading_date"].isin(selected_dates)].copy()
        if name == "train":
            selected = selected[selected["target_end_date"] <= train_boundary]
        elif name == "validation":
            selected = selected[
                (selected["label_entry_date"] > train_boundary) &
                (selected["target_end_date"] <= validation_boundary)
            ]
        else:
            selected = selected[selected["label_entry_date"] > validation_boundary]
        split.append((name, selected))
    return {name: frame for name, frame in split}
