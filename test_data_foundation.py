from datetime import date

import numpy as np
import pytest

from src.data_adapters import (
    NseMcpMockAdapter,
    UpstoxMockAdapter,
    assert_ml_eligible,
)
from src.forecasting import NaiveNoChange, validate_quantiles


def nse_payload():
    return {
        "source_version": "mock-nse-1",
        "data": [{
            "instrument_id": "NSE_EQ|TEST",
            "symbol": "TEST",
            "trading_date": "2026-01-02",
            "open": 100,
            "high": 105,
            "low": 98,
            "close": 103,
            "volume": 1000,
        }],
    }


def upstox_payload():
    return {
        "source_version": "mock-upstox-1",
        "candles": [
            ["2026-01-02T09:15:00+05:30", 100, 105, 98, 103, 1000],
            ["2026-01-03T09:15:00+05:30", 103, 108, 102, 107, 1200],
        ],
    }


def test_nse_mock_schema_and_restricted_permission():
    rows = NseMcpMockAdapter().parse(nse_payload())
    assert len(rows) == 1
    assert rows[0].provider == "nse_mcp"
    assert not rows[0].ml_eligible
    with pytest.raises(PermissionError):
        assert_ml_eligible(rows)


def test_upstox_mock_schema_and_deduplicated_order():
    rows = UpstoxMockAdapter().parse(upstox_payload(), "NSE_EQ|TEST", "TEST")
    assert [row.trading_date for row in rows] == [date(2026, 1, 2), date(2026, 1, 3)]
    assert_ml_eligible(rows)


def test_invalid_ohlc_and_duplicates_are_rejected():
    payload = nse_payload()
    payload["data"][0]["low"] = 106
    with pytest.raises(ValueError, match="OHLC"):
        NseMcpMockAdapter().parse(payload)
    payload = nse_payload()
    payload["data"].append(dict(payload["data"][0]))
    with pytest.raises(ValueError, match="duplicate"):
        NseMcpMockAdapter().parse(payload)


def test_naive_forecast_point_in_time_and_horizon():
    model = NaiveNoChange()
    forecast = model.forecast(date(2026, 1, 2), date(2026, 1, 3), 5, np.array([100, 101]))
    assert forecast.point_forecast == 101
    assert forecast.execution_date > forecast.forecast_origin


def test_quantile_ordering():
    model = NaiveNoChange()
    forecast = model.forecast(date(2026, 1, 2), date(2026, 1, 3), 5, np.array([100, 101]))
    forecast = forecast.__class__(
        forecast.instrument_id, forecast.forecast_origin, forecast.execution_date, forecast.horizon,
        forecast.model_name, forecast.model_version, forecast.point_forecast,
        lower_quantile=102, median_quantile=101, upper_quantile=103)
    with pytest.raises(ValueError, match="ordered"):
        validate_quantiles(forecast)
