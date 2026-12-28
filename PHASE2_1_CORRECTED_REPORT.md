# AlphaMind Phase 2.1 Corrected Evidence Report

## Repository state

Local and remote synchronization must be verified after the correctness commit. The source correctness commit is
`d3afb8b93371a76e280bebfdffb05f0f8f9421b6`. It remains ahead of the previously reported remote commit until pushed.

## Label correction

The forward-label implementation now:

1. validates the horizon, seed, day and asset;
2. validates finite, positive prices;
3. preserves raw forward return;
4. drops unavailable terminal forward returns;
5. derives labels only after unavailable returns are removed.

NaN terminal forward returns are incomplete observations, not negative labels. The synthetic market is longer than
the nominal `days` argument because the initial close is appended, so terminal label counts must be derived from
the actual price-array length.

## Prediction integrity

`build_ml_scores` rejects duplicate keys, missing required columns, invalid seed/day/asset identifiers, empty
input, NaN/infinite probabilities and probabilities outside [0,1]. Missing whole seeds and decision days are
distinguished from missing assets. Missing asset predictions are rejected by the portfolio simulator. A valid
probability below-threshold remains a legitimate empty ML selection and produces no purchases.

## Fresh corrected experiments

Both corrected runs used commit `d3afb8b93371a76e280bebfdffb05f0f8f9421b6`, Python 3.13.3, 252 days, 12 assets
and horizon 5.

Smoke seeds: 1 train, 701 validation, 851 test.

Exploratory seeds: 1-10 train, 701-710 validation, 851-860 test.

The exploratory run contains 10 test-market paths, not 30 independent test observations.

## Before/after exploratory comparison

The supplied historical fresh audit run was compared from
`runs/audit_exploratory_30_seed/aggregate_portfolio_metrics.csv` and
`runs/audit_exploratory_30_seed/paired_comparisons.csv`.

| Metric | Historical audit | Corrected | Difference |
|---|---:|---:|---:|
| ML mean marked return | -5.0996157528522656% | -9.669660442679298% | -4.570044689827033 pp |
| ML - equal-weight mean | -1.935177194297568% | -6.505221884124601% | -4.570044689827033 pp |
| ML - momentum mean | 11.056470734659252% | 6.48642604483222% | -4.570044689827033 pp |

The corrected aggregate is materially different. This is consistent with corrected label/model data, but exact
causal tracing requires rerunning and comparing raw historical source artifacts; it should not be described as an
improvement.

## Corrected exploratory statistics

ML marked mean -9.669660442679298%; median -11.056359648415506%; standard deviation 25.22185019066252%;
minimum -41.415683803385095%; maximum 28.10114432048483%; positive returns 4.

ML minus equal-weight: mean -6.505221884124601 percentage points; median -6.211953317459949 percentage points;
2 wins, 8 losses, 0 ties. Seed-paired bootstrap 95% interval using seed resampling, fixed seed 42 and 10,000
replicates: [-18.828038822966842%, 6.1644185739885796%].

ML minus momentum: mean 6.48642604483222 percentage points; median 3.706556831545561 percentage points;
7 wins, 3 losses, 0 ties. Seed-paired bootstrap 95% interval: [0.4476074386280513%, 12.707266367435616%].

## Accounting and limitations

Existing tests cover some cash and accounting behavior, but the full requested hand-calculated 20-fixture matrix
is not complete. The 1,000-seed experiment remains not approved.

No real-market ingestion, scrapers, brokers or paid data were used.
