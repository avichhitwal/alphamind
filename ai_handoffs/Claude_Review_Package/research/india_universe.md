# Proposed initial NSE universe

## Pilot objective

Start with a small, configurable liquid NSE universe. Target 30-50 initially if provider coverage and data quality permit. Do not use today's constituents as a historical universe without point-in-time membership.

## Proposed hard filters

- Primary listing or liquid NSE trading line mapped to a stable instrument ID.
- Minimum daily median rupee turnover threshold, calibrated after real data inspection rather than invented.
- Minimum continuous observed-price history for the requested horizon.
- Exclude warrants, ETFs and derivatives; keep ordinary cash equities only for v1.
- Explicitly flag suspended, illiquid, thinly traded and recently listed securities.
- Add delisted and suspended instruments in a historical research universe where available.

## Selection provenance

For each rebalance/date, store:

- eligibility date;
- exchange and symbol-at-time;
- stable instrument ID;
- listing/start date;
- index/membership source and effective dates;
- sector/industry source and vintage;
- market-cap/floating-liquidity source and vintage;
- inclusion/exclusion reason;
- data-quality status.

## Initial universe approach

1. Build from historical index constituents or an independently defined liquid-stock screen if reliable membership snapshots exist.
2. Validate symbol/ISIN mappings and corporate actions.
3. Add prior constituents and delistings for survivorship-bias tests.
4. Freeze a research universe per historical date rather than selecting survivors retrospectively.
5. Compare large, mid and small-cap coverage only if sufficient liquidity and history exist.

No stock names or constituents are proposed here because no verified provider universe snapshot was run.
