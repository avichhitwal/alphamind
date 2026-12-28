import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from time import sleep
from typing import Iterable
import time


@dataclass(frozen=True)
class MarketObservation:
    provider: str
    instrument_id: str
    exchange: str
    symbol: str
    trading_date: date
    open: float
    high: float
    low: float
    close: float
    volume: float
    currency: str = "INR"
    isin: str | None = None
    turnover: float | None = None
    timestamp: datetime | None = None
    adjustment_status: str = "unknown"
    retrieved_at: datetime | None = None
    source_version: str | None = None
    response_hash: str | None = None
    permitted_use: str = "research"
    ml_eligible: bool = False


def validate_observation(row: MarketObservation) -> None:
    if row.high < row.low:
        raise ValueError("OHLC invalid: high is below low")
    if row.high < min(row.open, row.close) or row.low > max(row.open, row.close):
        raise ValueError("OHLC invalid: values are inconsistent")
    if row.volume < 0:
        raise ValueError("volume is negative")
    if row.open <= 0 or row.high <= 0 or row.low <= 0 or row.close <= 0:
        raise ValueError("prices must be positive")
    if row.adjustment_status not in {"unknown", "unadjusted", "split_adjusted", "fully_adjusted", "synthetic"}:
        raise ValueError("invalid adjustment_status")


def validate_observations(rows: Iterable[MarketObservation]) -> list[MarketObservation]:
    result = list(rows)
    for row in result:
        validate_observation(row)
    keys = [(row.instrument_id, row.trading_date) for row in result]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate instrument/date observations")
    if keys != sorted(keys):
        raise ValueError("observations are not chronological within instrument/date")
    return result


def response_hash(payload) -> str:
    encoded = payload if isinstance(payload, bytes) else json.dumps(payload, sort_keys=True, default=str).encode()
    return hashlib.sha256(encoded).hexdigest()


def assert_ml_eligible(rows: Iterable[MarketObservation]) -> None:
    for row in rows:
        if row.provider.lower() == "nse_mcp" or not row.ml_eligible:
            raise PermissionError(f"provider {row.provider} is not permitted for ML training")


class NseMcpMockAdapter:
    provider = "nse_mcp"

    def parse(self, payload: dict) -> list[MarketObservation]:
        digest = response_hash(payload)
        rows = []
        for item in payload["data"]:
            row = MarketObservation(
                provider=self.provider,
                instrument_id=item["instrument_id"],
                exchange="NSE",
                symbol=item["symbol"],
                trading_date=date.fromisoformat(item["trading_date"]),
                open=float(item["open"]),
                high=float(item["high"]),
                low=float(item["low"]),
                close=float(item["close"]),
                volume=float(item["volume"]),
                adjustment_status=item.get("adjustment_status", "unknown"),
                source_version=str(payload.get("source_version", "mock")),
                response_hash=digest,
                permitted_use="research_only_no_training_or_distribution",
                ml_eligible=False,
            )
            rows.append(row)
        return validate_observations(rows)


class UpstoxMockAdapter:
    provider = "upstox"

    def parse(self, payload: dict, instrument_key: str, symbol: str = "") -> list[MarketObservation]:
        digest = response_hash(payload)
        candles = payload.get("data", {}).get("candles", payload.get("candles", []))
        rows = []
        for candle in candles:
            timestamp = datetime.fromisoformat(candle[0].replace("Z", "+00:00"))
            trading_date = timestamp.date()
            row = MarketObservation(
                provider=self.provider,
                instrument_id=instrument_key,
                exchange="NSE",
                symbol=symbol,
                trading_date=trading_date,
                timestamp=timestamp,
                open=float(candle[1]),
                high=float(candle[2]),
                low=float(candle[3]),
                close=float(candle[4]),
                volume=float(candle[5]),
                adjustment_status="unknown",
                source_version=str(payload.get("source_version", "mock")),
                response_hash=digest,
                permitted_use="private_research_subject_to_upstox_policy",
                ml_eligible=True,
            )
            rows.append(row)
        return validate_observations(rows)


def records(rows: Iterable[MarketObservation]) -> list[dict]:
    result = []
    for row in rows:
        item = asdict(row)
        for key in ("trading_date", "timestamp", "retrieved_at"):
            if item[key] is not None:
                item[key] = item[key].isoformat()
        result.append(item)
    return result


def chunk_date_ranges(start: date, end: date, max_days: int):
    if max_days <= 0:
        raise ValueError("max_days must be positive")
    if start > end:
        raise ValueError("start date is after end date")
    ranges = []
    cursor = start
    while cursor <= end:
        final = cursor + __import__("datetime").timedelta(days=max_days - 1)
        final = min(final, end)
        ranges.append((cursor, final))
        if final == end:
            break
        cursor = final + __import__("datetime").timedelta(days=1)
    return ranges


def retry_request(operation, max_attempts=3, delay=0.1, max_delay=1.0,
                  retryable_statuses=(429, 500, 502, 503, 504), sleeper=time.sleep):
    if max_attempts <= 0:
        raise ValueError("max_attempts must be positive")
    delay = min(delay, max_delay)
    for attempt in range(max_attempts):
        try:
            return operation()
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if status not in retryable_statuses or attempt == max_attempts - 1:
                raise
            sleeper(delay)
            delay = min(delay * 2, max_delay)


@dataclass(frozen=True)
class InstrumentIdentity:
    internal_id: str
    provider: str
    exchange: str
    symbol: str
    provider_instrument_key: str | None = None
    isin: str | None = None
    valid_from: date | None = None
    valid_to: date | None = None
