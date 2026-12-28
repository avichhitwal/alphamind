# Trading-calendar and purge audit

The target implementation requires an injected `TradingCalendar`. Targets are calculated only by
calendar session offsets, never by calendar-day arithmetic. Missing instrument observations are
not filled or shifted: if entry or exit is absent, the target is incomplete and discarded.

Synthetic weekday calendars are fixtures, not an NSE or real-market calendar. NSE holidays are not
invented or represented.

Walk-forward training labels are retained only when their target exit is before the next evaluation
start. Equivalent checks are applied to each fold and test partition.
