# Claude India Research Report: Engineering Evaluation

Reviewed 26 December 2026. Primary provider pages were fetched with user approval. This is a rights/architecture evaluation, not legal advice.

## Recommendations

| Recommendation | Classification | Reason/evidence needed |
|---|---|---|
| Resolve data rights before automated exchange collection | ACCEPT | NSE website terms explicitly prohibit systematic automated collection and use for virtual trading/simulation. Licensed or written permission is required. |
| Build source-neutral historical store | ACCEPT | Appropriate for raw/normalized provenance and later licensed sources. |
| Start medium-term momentum/trend | INVESTIGATE | Plausible, but real-data feasibility/cost/benchmark evidence is required; synthetic results do not establish value. |
| Monthly top-200 traded-value universe | INVESTIGATE | Conceptually useful but point-in-time value, delisted/suspended coverage and listing history are not demonstrated. |
| Historical constituents/delistings | ACCEPT | Necessary for survivorship-bias control; not solved until coverage is demonstrated. |
| Nifty 500 TRI + same-universe benchmarks | ACCEPT | Nifty 500 TRI is a better market reference than price index if licensed/available; same-universe baselines should remain primary. |
| Timestamped forward-only news archive | ACCEPT | Necessary for point-in-time research; historical licensed archives and timestamps remain to be proven. |
| Deterministic Python, minimal LLM agents | ACCEPT | Accounting, metrics and backtests should not depend on LLM interpretation. |
| Effective-dated Indian costs | ACCEPT | Required, but official/exchange/broker schedules and effective dates must be source-controlled. |
| Avoid ML until simple strategies | ACCEPT | Sensible staged gate, but no guarantee ML will become useful. |

## Provider/rights verification

| Source | Primary evidence checked | Finding | Automated access | Store/backtest/simulation/commercial |
|---|---|---|---|---|
| NSE website | [Terms of Use](https://www.nseindia.in/static/nse-terms-of-use) | Systematic/automated collection prohibited. Website data cannot be used for gaming, virtual trading or simulation. Copy/store/distribute generally requires prior written permission unless download is available. | NO for systematic automated collection | UNVERIFIED/NOT GRANTED for this use from website terms; licensed route required |
| NSE Data & Analytics | [Overview](https://www.nseindia.in/nse-data-and-analytics), [Products & Services](https://www.nseindia.in/nse-data-and-analytics/products-services) | Separate licensed company lists historical data/corporate data but public pages checked do not establish contract scope, depth or permitted use. | UNVERIFIED; quote/license required | UNVERIFIED |
| BSE website | [Disclaimer](https://www.bseindia.com/Static/about/disclaimer.aspx), [Software terms](https://www.bseindia.com/Static/about/Terms_condition.aspx) | Proprietary rights asserted; reproduction/redistribution restricted; software terms require prior written permission for fees/distribution and prohibit several uses. Website data terms for target use are not sufficient. | UNVERIFIED by primary area terms | UNVERIFIED |
| Kite Connect | [API terms](https://kite.trade/terms/), [historical docs](https://kite.trade/docs/connect/v3/historical/) | Official interfaces permitted for eligible users. Live market data cannot be public redisplayed; virtual/mock apps using live data prohibited; permanent copies/caches intended for redistribution prohibited; full automation needs approvals. Historical docs mention multi-year archived candles. | CONDITIONAL through official API | Store/backtest/simulation/commercial use require specific contract/terms scope; not established broadly |
| Upstox | [Developer docs](https://upstox.com/developer/api-documentation/) | Historical docs say daily/weekly/monthly candles available from Jan 2000 and minute/hour from Jan 2022. API product/rights terms for storage, backtest, simulation and commercial use were not verified in this check. | PRODUCT AVAILABLE; rights UNVERIFIED | UNVERIFIED |
| Angel One SmartAPI | [SmartAPI](https://smartapi.angelone.in/) | Marketing/developer landing page found; primary product-specific rights, storage, backtest/simulation and commercial terms not verified in this check. | UNVERIFIED | UNVERIFIED |
| FYERS API | Page https://fyers.in/api-trading/ returned 404 in fetch | No rights conclusions. | UNVERIFIED | UNVERIFIED |

No provider should be used for this project until applicable permission/storage/backtesting/simulation/commercial terms are explicit. Broker account/API access and exchange data licensing are separate questions.

## Cost findings

Zerodha's primary [charges page](https://zerodha.com/charges) is a current broker summary, not a complete official historical schedule or a substitute for exchange/regulator circulars. It lists, for delivery equity: STT 0.1% buy/sell, stamp 0.015% or 1500/crore buy side, NSE transaction 0.00307%, SEBI fee ₹10/crore, GST 18% on brokerage + SEBI + transaction charges, and DP charge ₹15.34 per sold scrip. Verify effective dates and components independently before use.

Do not hard-code Claude's ₹238 estimate or apply current rates historically. The implementation should use effective-dated rows for charge category, instrument/segment, side, exchange, basis, rate/fixed amount, GST treatment, effective_from/effective_to, source URL and assumptions. Keep brokerage, regulatory charges, DP charges and execution spread/slippage separate.

Official exchange/regulator historical circulars and exact effective dates were not verified comprehensively in this session. STT/statute/tax, stamp duty, exchange and SEBI historical schedules therefore remain UNVERIFIED until sourced.
