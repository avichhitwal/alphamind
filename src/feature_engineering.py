import pandas as pd


def add_features(dataset, momentum=5, mean_window=10, volatility_window=10):
    if momentum <= 0 or mean_window <= 0 or volatility_window <= 0:
        raise ValueError("feature windows must be positive")
    data = dataset.sort_values(["instrument_id", "trading_date"]).copy()
    grouped = data.groupby("instrument_id", sort=False)
    data["return_1"] = grouped["close"].pct_change()
    data["lag_return_1"] = grouped["return_1"].shift(1)
    data["lag_return_5"] = grouped["close"].pct_change(periods=momentum).shift(1)
    data["rolling_mean_return"] = grouped["return_1"].transform(
        lambda x: x.shift(1).rolling(mean_window, min_periods=mean_window).mean())
    data["rolling_volatility"] = grouped["return_1"].transform(
        lambda x: x.shift(1).rolling(volatility_window, min_periods=volatility_window).std())
    data["volume_mean"] = grouped["volume"].transform(
        lambda x: x.shift(1).rolling(mean_window, min_periods=mean_window).mean())
    data["volume_ratio"] = data["volume"] / data["volume_mean"]
    data["momentum"] = grouped["close"].transform(
        lambda x: x.shift(1).pct_change(periods=momentum))
    for _, instrument in data.groupby("instrument_id", sort=False):
        dates = pd.to_datetime(instrument["trading_date"])
        gap_mask = dates.diff() > pd.Timedelta(days=1)
        gap_indices = instrument.index[gap_mask]
        data.loc[gap_indices, ["lag_return_1", "lag_return_5", "rolling_mean_return",
                               "rolling_volatility", "volume_ratio", "momentum"]] = float("nan")
    return data


def add_forward_target(data, horizon=5):
    if horizon <= 0:
        raise ValueError("horizon must be positive")
    data = data.sort_values(["instrument_id", "trading_date"]).reset_index(drop=True).copy()
    data["target"] = float("nan")
    data["forecast_origin"] = pd.NaT
    data["execution_date"] = pd.NaT
    data["label_entry_date"] = pd.NaT
    data["target_end_date"] = pd.NaT
    data["target_horizon"] = horizon
    for _, instrument in data.groupby("instrument_id", sort=False):
        indices = instrument.index.to_list()
        for position, index in enumerate(indices):
            if position + 1 + horizon >= len(indices):
                continue
            entry_index = indices[position + 1]
            exit_index = indices[position + 1 + horizon]
            entry = data.loc[entry_index, "close"]
            exit_value = data.loc[exit_index, "close"]
            data.loc[index, "target"] = exit_value / entry - 1
            data.loc[index, "forecast_origin"] = data.loc[index, "trading_date"]
            data.loc[index, "execution_date"] = data.loc[entry_index, "trading_date"]
            data.loc[index, "label_entry_date"] = data.loc[entry_index, "trading_date"]
            data.loc[index, "target_end_date"] = data.loc[exit_index, "trading_date"]
    return data.dropna(subset=["target"]).copy()
