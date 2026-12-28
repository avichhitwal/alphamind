from datetime import date
from datetime import timedelta

import pandas as pd


class TradingCalendar:
    def __init__(self, sessions, calendar_version="injected-v1"):
        normalized = [pd.Timestamp(d).normalize() for d in sessions]
        if len(normalized) != len(set(normalized)):
            raise ValueError("trading calendar contains duplicate sessions")
        normalized = sorted(normalized)
        if not normalized:
            raise ValueError("trading calendar is empty")
        self.sessions = normalized
        self.calendar_version = calendar_version

    def contains(self, trading_date):
        return pd.Timestamp(trading_date).normalize() in self.sessions

    def validate_sessions(self, dates):
        observed = {pd.Timestamp(d).normalize() for d in dates}
        unknown = observed.difference(set(self.sessions))
        if unknown:
            raise ValueError(f"observations outside trading calendar: {sorted(unknown)}")

    def session_index(self, trading_date):
        day = pd.Timestamp(trading_date).normalize()
        try:
            return self.sessions.index(day)
        except ValueError as exc:
            raise ValueError(f"{day.date()} is not a configured trading session") from exc

    def nth_after(self, trading_date, offset):
        index = self.session_index(trading_date)
        target = index + offset
        if target >= len(self.sessions):
            raise IndexError("calendar does not contain requested subsequent session")
        return self.sessions[target]

    def sessions_between(self, start, end):
        start_day = pd.Timestamp(start).normalize()
        end_day = pd.Timestamp(end).normalize()
        return [day for day in self.sessions if start_day <= day <= end_day]


def synthetic_weekday_calendar(count=120, start=date(2025, 1, 2),
                               holidays=(), calendar_version="synthetic-weekday-v1"):
    holiday_days = {pd.Timestamp(d).normalize() for d in holidays}
    sessions = []
    cursor = pd.Timestamp(start).normalize()
    while len(sessions) < count:
        if cursor.weekday() < 5 and cursor not in holiday_days:
            sessions.append(cursor)
        cursor += pd.Timedelta(days=1)
    return TradingCalendar(sessions, calendar_version)
