# AlphaMind Audit Report

## Baseline

- Baseline commit: `ffd35040e04be558929830245c55b79c91f88b11`.
- Python: 3.13.3.
- Original unit tests: 4 passed.
- Baseline smoke seed 42: `runs/pre_phase2` was generated.

## Portfolio engine findings

The original `equal_weight` path did not perform genuine target-weight rebalancing and momentum did not re-target existing positions. The engine now supports signal close `t`, fill close `t+1`, fixed pre-trade targets, sells before buys, configurable rebalance cadence, cash reserve and maximum position weight. `equal_weight` remains the buy-and-hold compatibility alias; `equal_weight_rebalanced` is the periodic rebalanced behavior. The ML strategy uses the same target-weight and execution code.

## Data timing

Features use observations through synthetic close `t`. Forward labels use the actual entry close `t+1` and horizon close `t+1+horizon`, with binary positive/zero label. Labels are excluded from inference and incomplete windows are dropped.

## Splits

Seeds 1-700 train, 701-850 validation, 851-1000 test. Seed partitions are asserted independently. Because market seeds are independent and each seed is assigned to one partition, seed/day/asset rows do not cross partitions. Chronological label overlap is handled by requiring complete forward windows and removing incomplete label windows.

## Costs and accounting

Fees and slippage are combined as configured notional cost in this prototype. Final marked equity is separate from estimated net liquidation. Exit cost is reported once and is not subtracted from marked equity or trade costs twice.

## Synthetic limitation

All data are synthetic. Results are research-only and are not evidence of real-market performance or profitability.
