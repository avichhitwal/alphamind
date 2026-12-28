from dataclasses import dataclass
from datetime import date
from typing import Protocol

import numpy as np


@dataclass(frozen=True)
class Forecast:
    instrument_id: str
    forecast_origin: date
    execution_date: date
    horizon: int
    model_name: str
    model_version: str
    point_forecast: float
    lower_quantile: float | None = None
    median_quantile: float | None = None
    upper_quantile: float | None = None
    status: str = "ok"


class ForecastModel(Protocol):
    def forecast(self, origin: date, execution_date: date, horizon: int,
                series: np.ndarray) -> Forecast:
        ...


class NaiveNoChange:
    name = "naive_no_change"
    version = "1"

    def forecast(self, origin: date, execution_date: date, horizon: int,
                series: np.ndarray) -> Forecast:
        values = np.asarray(series, dtype=float)
        if values.ndim != 1 or values.size == 0 or not np.all(np.isfinite(values)):
            raise ValueError("series must be a non-empty finite 1D array")
        if horizon <= 0:
            raise ValueError("horizon must be positive")
        return Forecast("", origin, execution_date, horizon, self.name, self.version,
                        float(values[-1]))


def validate_forecast_record(forecast: Forecast) -> None:
    if forecast.execution_date <= forecast.forecast_origin:
        raise ValueError("execution date must be after forecast origin")
    if forecast.horizon <= 0:
        raise ValueError("horizon must be positive")
    if not np.isfinite(forecast.point_forecast):
        raise ValueError("point forecast must be finite")
    validate_quantiles(forecast)


def validate_quantiles(forecast: Forecast) -> None:
    quantiles = [forecast.lower_quantile, forecast.median_quantile, forecast.upper_quantile]
    present = [value for value in quantiles if value is not None]
    if present and len(present) != 3:
        raise ValueError("lower, median and upper quantiles must be supplied together")
    if present and not (present[0] <= present[1] <= present[2]):
        raise ValueError("quantiles are not ordered")
