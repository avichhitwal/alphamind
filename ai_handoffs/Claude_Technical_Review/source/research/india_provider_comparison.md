# India Market Data Provider Comparison

Status: proposed desk comparison, not current-provider verification. No provider API terms, coverage, pricing or availability were checked with live documentation in this implementation session. Verify official documentation before use.

| Source | Primary data | Likely advantage | Main unknown/risk | Historical backtest suitability | Initial action |
|---|---|---|---|---|---|
| NSE official resources | Listed instruments, official announcements, exchange data subject to availability/licensing | Authoritative exchange/provenance | Download formats, historical depth, redistribution terms, rate limits and coverage must be verified | Potentially high if official licensed/usable coverage exists | Review current official documentation and terms |
| BSE official resources | Listed instruments and exchange data subject to availability/licensing | Secondary exchange coverage and corporate disclosures | Completeness, mapping and historical depth must be verified | Potentially useful, especially supplement/validation | Review current official documentation and terms |
| SEBI official resources | Regulatory filings, disclosures and market notices | Authoritative regulatory provenance | Not a complete OHLCV/fundamental database | Regulatory/news supplement | Link disclosures to instruments and timestamps |
| Company investor relations/annual reports | Filings, results, presentations, governance and management disclosures | Primary source/provenance | Collection, parsing, corrections/revisions and publication timestamps | Suitable as point-in-time fundamentals/news if archived reliably | Prefer official sources; store raw snapshots |
| Yahoo Finance or similar free aggregation | OHLCV and limited fundamental/news fields where available | Fast prototype access | Terms, field semantics, adjusted-price method, corporate-action coverage, rate limits and historical gaps | Prototype-only until independently validated | Explicitly label limitations; no production claim |
| Financial news publishers | News and market commentary | Company/event coverage | Licensing, full-text restrictions, archives, robots terms and rate limits | Historical archives must be licensed/available and timestamped | Headline/link metadata only unless rights permit |
| Paid vendors | Broad OHLCV, fundamentals, actions, indices, news, point-in-time feeds | Integration, coverage and support may reduce data engineering | Cost and contract constraints | Promising only after coverage/terms demonstrate value | Present specific quote and justification for approval |

Free sources should be used first for a small offline pilot, but no source should be presented as reliable for backtesting until coverage, adjustments, corporate actions, timestamp behavior and licensing are tested.

## Minimum provider acceptance checks

- Instrument identity stable across NSE/BSE symbol changes.
- Historical listing, delisting and suspension coverage.
- Daily/session timezone and timestamp semantics.
- Adjusted vs unadjusted price fields and corporate-action method.
- Dividends/splits/bonuses completeness.
- Missing/stale/late observations.
- Fundamental revisions and effective availability timestamps.
- News publication vs event vs collection time.
- Terms, redistribution, caching and commercial-use restrictions.
