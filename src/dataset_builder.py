import pandas as pd


def build_ml_dataset(observations):
    rows = list(observations)
    if not rows:
        raise ValueError("dataset observations are empty")
    providers = {row.provider for row in rows}
    instruments = {row.instrument_id for row in rows}
    if len(providers) != 1:
        raise ValueError("mixed-provider datasets are not permitted")
    if "nse_mcp" in providers:
        raise PermissionError("NSE MCP observations cannot enter ML datasets")
    for row in rows:
        if not row.provider:
            raise ValueError("observation missing provider identity")
        if not row.permitted_use or row.permitted_use == "unknown":
            raise ValueError("observation permission metadata is unknown")
        if not row.ml_eligible:
            raise PermissionError(f"observation from {row.provider} is not ML eligible")
        if row.adjustment_status == "UNKNOWN":
            raise PermissionError("unknown real-market adjustment status")
    records = []
    for row in rows:
        records.append({
            "provider": row.provider,
            "instrument_id": row.instrument_id,
            "trading_date": pd.Timestamp(row.trading_date),
            "close": row.close,
            "volume": row.volume,
            "adjustment_status": row.adjustment_status,
            "permitted_use": row.permitted_use,
            "source_version": row.source_version,
            "response_hash": row.response_hash,
            "ml_eligible": row.ml_eligible,
        })
    frame = pd.DataFrame(records)
    if frame.duplicated(["instrument_id", "trading_date"]).any():
        raise ValueError("duplicate instrument/date observations")
    frame = frame.sort_values(["instrument_id", "trading_date"]).reset_index(drop=True)
    frame.attrs["instruments"] = sorted(instruments)
    return frame
