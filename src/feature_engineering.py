import pandas as pd


def add_features(dataset, momentum=5, mean_window=10, volatility_window=10, calendar=None):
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
    if calendar is not None:
        for instrument_id, instrument in data.groupby("instrument_id", sort=False):
            observed = {pd.Timestamp(d).normalize() for d in instrument["trading_date"]}
            calendar.validate_sessions(observed)
            for day in instrument["trading_date"]:
                index = calendar.session_index(day)
                previous = calendar.sessions[index - 1] if index > 0 else None
                if previous is not None and previous not in observed:
                    data.loc[(data["instrument_id"] == instrument_id) &
                             (data["trading_date"] == day),
                             ["lag_return_1", "lag_return_5", "rolling_mean_return",
                              "rolling_volatility", "volume_ratio", "momentum"]] = float("nan")
    return data


def add_forward_target(data, horizon=5, calendar=None):
    if horizon <= 0:
        raise ValueError("horizon must be positive")
    if calendar is None:
        raise ValueError("trading calendar is required")
    data = data.sort_values(["instrument_id", "trading_date"]).reset_index(drop=True).copy()
    calendar.validate_sessions(data["trading_date"])
    data["target"] = float("nan")
    data["forecast_origin"] = pd.NaT
    data["execution_date"] = pd.NaT
    data["label_entry_date"] = pd.NaT
    data["target_end_date"] = pd.NaT
    data["target_horizon"] = horizon
    data["target_status"] = "incomplete"
    data["target_rejection_reason"] = pd.NA
    incomplete_count = 0
    invalid_count = 0
    for instrument_id, instrument in data.groupby("instrument_id", sort=False):
        observed = {pd.Timestamp(d).normalize(): row_index for d, row_index in zip(
            instrument["trading_date"], instrument.index)}
        for origin, row_index in zip(instrument["trading_date"], instrument.index):
            origin_day = pd.Timestamp(origin).normalize()
            try:
                entry_day = calendar.nth_after(origin_day, 1)
                exit_day = calendar.nth_after(origin_day, 1 + horizon)
            except (IndexError, ValueError):
                incomplete_count += 1
                data.loc[row_index, "target_rejection_reason"] = "calendar_path_unavailable"
                continue
            if entry_day not in observed or exit_day not in observed:
                incomplete_count += 1
                data.loc[row_index, "target_rejection_reason"] = "missing_entry_or_exit_observation"
                continue
            entry = data.loc[observed[entry_day], "close"]
            exit_value = data.loc[observed[exit_day], "close"]
            if pd.isna(entry) or pd.isna(exit_value) or entry <= 0 or exit_value <= 0:
                invalid_count += 1
                data.loc[row_index, "target_rejection_reason"] = "invalid_entry_or_exit_price"
                continue
            data.loc[row_index, "target"] = exit_value / entry - 1
            data.loc[row_index, "forecast_origin"] = origin_day
            data.loc[row_index, "execution_date"] = entry_day
            data.loc[row_index, "label_entry_date"] = entry_day
            data.loc[row_index, "target_end_date"] = exit_day
            data.loc[row_index, "target_status"] = "complete"
    data.attrs["incomplete_target_count"] = incomplete_count
    data.attrs["invalid_target_count"] = invalid_count
    complete = data[data["target_status"] == "complete"].copy()
    complete.attrs["incomplete_target_count"] = incomplete_count
    complete.attrs["invalid_target_count"] = invalid_count
    return complete
