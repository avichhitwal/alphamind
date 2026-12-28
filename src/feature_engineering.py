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
    return data


def add_forward_target(data, horizon=5):
    if horizon <= 0:
        raise ValueError("horizon must be positive")
    data = data.sort_values(["instrument_id", "trading_date"]).copy()
    values = []
    entry_dates = []
    exit_dates = []
    origins = []
    for _, instrument in data.groupby("instrument_id", sort=False):
        instrument = instrument.reset_index(drop=True)
        close = instrument["close"]
        dates = instrument["trading_date"]
        for i in range(len(instrument)):
            if i + 1 + horizon >= len(instrument):
                values.append(float("nan"))
                origins.append(dates.iloc[i])
                entry_dates.append(pd.NaT)
                exit_dates.append(pd.NaT)
            else:
                entry = close.iloc[i + 1]
                exit_value = close.iloc[i + 1 + horizon]
                values.append(exit_value / entry - 1)
                origins.append(dates.iloc[i])
                entry_dates.append(dates.iloc[i + 1])
                exit_dates.append(dates.iloc[i + 1 + horizon])
    data["target"] = values
    data["forecast_origin"] = origins
    data["execution_date"] = data.groupby("instrument_id", sort=False)["trading_date"].shift(-1)
    data["label_entry_date"] = entry_dates
    data["target_end_date"] = exit_dates
    data["target_horizon"] = horizon
    return data.dropna(subset=["target"]).copy()
