# AlphaMind Research Agent Architecture

Use small deterministic or orchestration components; do not introduce an agent framework unless a concrete integration need appears.

| Agent | Inputs | Outputs | Core responsibility |
|---|---|---|---|
| Market Data | provider config, instrument/date range | validated OHLCV/actions/universe | provenance, gaps, adjustments, corporate actions |
| News/Events | URLs/feeds/search results, instrument map | timestamped news/event records | collection, entity mapping, dedupe, rights metadata |
| Fundamental | filings/results/balance sheets | point-in-time fundamentals | revisions, report periods, availability timestamps |
| Technical/Quant | validated OHLCV/fundamental features | features/hypotheses | deterministic indicators, ranking, leakage checks |
| ML | frozen feature/label datasets | predictions/calibration/registry | validation-only selection, test isolation |
| Portfolio/Risk | predictions, prices/cost config | target weights/orders/risk checks | sizing, limits, exposure, cash and execution |
| Backtest | scenarios/config/data | runs, metrics, diagnostics | reproducibility and identical-strategy comparisons |
| Decision | evidence packets/risks/uncertainty | BUY/HOLD/SELL/AVOID/NO_TRADE | combine evidence; explicit invalidation and missing data |
| Reporting/Coordination | agent outputs | reports/handoffs/issues | provenance, dissent, AI bundle generation |

Agents must emit structured evidence, uncertainty and error states. Missing data is an error/unknown state, not silently estimated. LLMs synthesize and explain; Python performs accounting, metrics and verifiable calculations.
