# Investment Horizon Research Design

## Horizons

- Short: 5-20 trading days.
- Medium: approximately 1-6 months (approximately 21-126 sessions as an initial configurable mapping).
- Long: 6-24 months (approximately 126-504 sessions).

Session counts are initial proxies, not optimized assumptions.

## Labels and decisions

Use executable entry and exit prices. Signal at close t, execute at the next available valid open or close according to a predeclared convention. Forward label starts at the actual executable entry price and ends after the horizon. Purge/embargo is required for chronological overlap only when label intervals overlap the same split boundary or decision information; independent seed partitions do not require purge merely for seed separation.

## Strategy suitability, not prescriptive claims

- Short: momentum/trend, mean reversion, breakout, relative strength, event/news features if timestamps support them.
- Medium: trend/relative strength, fundamental quality/value overlays, earnings/event features and regime-aware models.
- Long: value/quality, business and balance-sheet features, earnings revisions if point-in-time, lower-turnover trend signals and benchmark-relative analysis.

Do not force every strategy into every horizon. Predeclare strategy-horizon pairs and test them consistently.

## Required metrics

Gross/net return, CAGR where meaningful, volatility, Sharpe, Sortino, maximum drawdown/duration, turnover, gross exposure, cash exposure, win rate, profit factor, benchmark excess return, observations, confidence intervals, and results by market regime.

A model that remains in cash must report cash exposure and a cash benchmark. Positive outcomes from lower exposure are not evidence of stock-selection skill.
