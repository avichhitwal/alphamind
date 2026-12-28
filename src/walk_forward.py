import pandas as pd


def expanding_walk_forward(data, initial_train_fraction=0.6, fold_count=3, test_fraction=0.2):
    if "instrument_id" in data.columns:
        keys = list(zip(data["instrument_id"].astype(str),
                        [pd.Timestamp(d).normalize() for d in data["trading_date"]]))
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate instrument/trading dates")
    else:
        raw_dates = [pd.Timestamp(d).normalize() for d in data["trading_date"]]
        if len(raw_dates) != len(set(raw_dates)):
            raise ValueError("duplicate trading dates")
    dates = sorted({pd.Timestamp(d).normalize() for d in data["trading_date"]})
    n_dates = len(dates)
    if n_dates < 3:
        raise ValueError("chronological split needs at least three dates")
    test_size = int(n_dates * test_fraction)
    if test_size < fold_count + 1:
        raise ValueError("test block is too small")
    pretest_dates = dates[:-test_size]
    test_dates = dates[-test_size:]
    initial_train_size = int(n_dates * initial_train_fraction)
    fold_size = (len(pretest_dates) - initial_train_size) // fold_count
    if fold_size < 1 or initial_train_size + fold_count * fold_size > len(pretest_dates):
        raise ValueError("invalid walk-forward fold sizing")

    folds = []
    for fold_index in range(fold_count):
        train_end = initial_train_size + fold_index * fold_size
        eval_start = train_end
        eval_end = eval_start + fold_size
        if eval_end > len(pretest_dates):
            raise ValueError("walk-forward fold extends beyond pre-test dates")
        train_dates = pretest_dates[:train_end]
        eval_dates = pretest_dates[eval_start:eval_end]
        train_boundary = pd.Timestamp(train_dates[-1])
        eval_boundary = pd.Timestamp(eval_dates[-1])

        evaluation_start = pd.Timestamp(eval_dates[0])
        train = data[
            data["trading_date"].isin(train_dates) &
            (data["target_end_date"].notna()) &
            (data["target_end_date"] < evaluation_start)
        ].copy()
        validation = data[
            data["trading_date"].isin(eval_dates) &
            (data["label_entry_date"] > train_boundary) &
            (data["target_end_date"] <= eval_boundary)
        ].copy()
        folds.append({
            "fold": fold_index + 1,
            "train_start": pd.Timestamp(train_dates[0]),
            "train_end": train_boundary,
            "evaluation_start": pd.Timestamp(eval_dates[0]),
            "evaluation_end": eval_boundary,
            "purge_interval": [train_boundary, pd.Timestamp(eval_dates[0])],
            "train": train,
            "validation": validation,
        })
    test_boundary = pd.Timestamp(test_dates[-1])
    test_start = pd.Timestamp(test_dates[0])
    test = data[
        data["trading_date"].isin(test_dates) &
        (data["label_entry_date"] >= test_start) &
        (data["target_end_date"] <= test_boundary)
    ].copy()
    return folds, test


def chronological_split(data, train_fraction=0.6, validation_fraction=0.2):
    fold_count = 3
    test_fraction = 1 - train_fraction - validation_fraction
    return expanding_walk_forward(data, train_fraction, fold_count, test_fraction)
