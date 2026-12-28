# AlphaMind Phase 2 Independent Review Preparation Report

## A. Executive summary

Repository synchronization and independent-review preparation were completed as far as the available evidence permits. A fresh 3-seed smoke and 30-seed exploratory run were executed on the current source. The 15-test suite passes. The 30-seed stored historical Phase 2 run cannot be established as fully reproducible from the repository because the stored directory lacks a manifest and raw curve/trade outputs. The seed-isolation implementation is structurally sound in the audited source, but the synthetic generator has limited stock-level signal and remains a blocker for the 1,000-seed gate.

No 1,000-seed experiment, 861-1000 run, real-market ingestion, scraper, paid-provider connection, or broker connection was executed.

## B. Repository synchronization

- Local commit before: `a7de3d739ff21d12de2ed60c7fa2fc21a4f357ee`
- Local commit after: `f7ce0c77953d43329ba49e6f19bed2bf824ad703`
- Remote commit before: `a7de3d739ff21d12de2ed60c7fa2fc21a4f357ee`
- Remote commit after: `f7ce0c77953d43329ba49e6f19bed2bf824ad703`
- Branch: `master`
- Push status: pushed to `origin/master`
- Remote URL: `https://github.com/avichhitwal/alphamind.git`
- Remaining tracked differences: none; `PAUSE_HANDOFF.md` remains untracked.

The actual remote commit reported by Git during verification was `f7ce0c77953d43329ba49e6f19bed2bf824ad703`; the report's earlier placeholder-like text must not be used. Only this verified hash is authoritative.

## C. Technical findings

### CRITICAL

- **Synthetic generator:** `alphamind.py::market` applies identical calendar regimes/statistics to every asset. Consequence: weak or absent persistent stock-level signal. Correction: not changed in this audit; independent review may require a generator with persistent cross-sectional differences or an explicit synthetic-signal specification.

### HIGH

- **Stored experiment provenance:** `runs/phase2_seed_fixed_*` lacks manifests and complete curve/trade outputs. Consequence: exact reproduction cannot be proven. Correction: preserve as historical; fresh audit runs have manifests and raw prediction/metrics/curve/trade outputs.
- **Seed-isolation expectations:** `src/train.py::build_ml_scores` and `simulate_ml` isolate by seed, day and asset in source. Consequence: structurally prevents seed mixing. Correction: tests and current source need independent review.

### MEDIUM

- **Label storage:** `src/labels.py::add_forward_labels` previously retained the binary label in `forward_return`. Correction: raw forward return is now stored separately and label is derived as `forward_return > 0`.
- **Dataset split assertion:** `src/datasets.py::build_dataset` now calls `assert_no_split_overlap`.
- **Headline/net accounting:** aggregate metrics use mark `total_return`, while net-liquidation return is separately stored. Consequence: easy ambiguity. Correction: keep concepts explicit in reports.

### LOW

- **Stored directory artifact coverage:** historical ML directories can lack equity curves/trades/manifests.
- **Sklearn warning:** logistic deprecation warnings are emitted under sklearn 1.10.0.

### INFORMATIONAL

- 15 tests pass in the repository virtual environment.
- No 1,000-seed or 861-1000 run was performed.

## D. Seed-isolation verification

The implementation path is:

1. `market(seed, days, assets)` generates seed-specific prices.
2. `point_in_time_dataset(prices, seed)` generates point-in-time rows.
3. `build_dataset` attaches labels/splits.
4. Training/validation/test rows are selected from disjoint seed ranges.
5. Validation-only model selection chooses a model.
6. The final model is fit on train + validation.
7. Test predictions are written to `predictions.csv`.
8. Live test-seed inference is rebuilt from point-in-time datasets.
9. `build_ml_scores(live)` creates `scores[seed][day][asset]`.
10. `simulate_ml(prices, seed, scores)` retrieves only `scores[seed]`.
11. Portfolio execution receives that seed's map.

Tests cover identical day/asset identifiers with different predictions, exact seed/day/asset maps, missing split overlap, and portfolio asset selection. Missing-prediction and missing-seed behavior should receive explicit negative tests before the 1,000-seed gate.

## E. Timing and leakage verification

Implementation convention:

| Event | Trading day |
|---|---|
| Latest feature close | t |
| Signal after close | t |
| Entry close | t+1 |
| Five-day exit close | t+6 |

Features use closes through t. Labels use `t+1` entry and `t+6` exit for horizon 5. `point_in_time_dataset` has a future perturbation test. The label test uses manually constructed prices and checks entry 20, exit 15, forward return -25%, and binary label 0.

## F. Accounting verification

Existing tests cover cash, marked cash identity, flat-cost behavior, determinism, prefix behavior, buy-and-hold, gap fills, max weight and split isolation. The suite does not yet provide complete explicit deterministic tests for every accounting scenario requested in the pasted audit, including partial/full investment, all rebalancing, insufficient-cash and liquidation-vs-marked outcomes in a hand-calculated fixture set.

## G. Statistical methodology assessment

Seed ranges are implemented by `seed_split`: 1-700 train, 701-850 validation, 851-1000 test. `build_dataset` asserts no overlap. Independent seed partitions differ from chronological splits: independent seeds are separate synthetic histories, not temporal holdout windows within one history. Overlapping forward labels may induce temporal dependence within a seed even though seeds are independent partitions. Preprocessing/model fitting scope and test-only inference require independent review.

## H. Experiment inventory

Fresh audit runs:

- `runs/audit_smoke_3_seed`: 3 seeds, 252 days, 12 assets, commit `f7ce0c7`, synthetic, current-source, complete manifest/raw Phase 2 outputs.
- `runs/audit_exploratory_30_seed`: seeds 1-10, 701-710, 851-860, 252 days, 12 assets, commit `f7ce0c7`, synthetic, current-source.

Stored `runs/phase2_seed_fixed_smoke` and `runs/phase2_seed_fixed_medium30`: UNVERIFIED/SUPERSEDED for full reproducibility; missing manifests and some raw outputs. These can remain for audit history but are not evidence that the current source reproduces those exact results.

## I. Reproducibility

Repository virtual environment:

```powershell
.\\.venv\\Scripts\\python.exe --version
.\\.venv\\Scripts\\python.exe -m pytest -v
.\\.venv\\Scripts\\python.exe -m src.train --seeds 1,701,851 --days 252 --assets 12 --horizon 5 --out runs/audit_smoke_3_seed
$seeds=(1..10 + 701..710 + 851..860) -join ','
.\\.venv\\Scripts\\python.exe -m src.train --seeds $seeds --days 252 --assets 12 --horizon 5 --out runs/audit_exploratory_30_seed
```

Environment: Python 3.13.3, pytest 9.2.0. Dependency versions in fresh manifests/`dependency_versions.json`.

## J. Independent review package

The package location and machine-readable package details are generated in `MANIFEST.json` and the final response. Missing: complete historical provenance for stored Phase 2 directories and an exhaustive accounting fixture suite.

## K. Test results

Current repository virtual environment: 15 collected, 15 passed, 0 failed, 0 skipped, 0 warnings in pytest output; sklearn emits deprecation warnings during fresh 3-/30-seed experiments.

## L. Changes made

Modified: `.gitignore`, `README.md`, `src/datasets.py`, `src/labels.py`, `test_phase2.py`. Added commit `f7ce0c7`. The 3-/30-seed audit directories are local experimental outputs and not necessarily committed.

## M. Limitations and unresolved questions

- Synthetic generator stock-level signal.
- Full historical run provenance.
- Complete accounting regression coverage.
- Independent-seed versus temporal leakage assessment.
- Exit-cost and headline-return presentation.
- Missing prediction/seed negative tests.
- 1,000-seed gate.

## N. Decision gate

1. Repository synchronized: Yes.
2. Seed-isolation fix verified: Structurally and with limited tests, but independent/negative-test review remains.
3. Timing consistent: Yes for the audited source convention.
4. Accounting verified: Partially, not exhaustive.
5. 3-/30-seed reproducible: Fresh current-source runs are reproducible from commands/manifests; historical stored runs are not fully established.
6. Independent review package complete: Complete for available current-source artifacts, not complete for missing historical provenance.
7. Ready for Claude technical review: Conditional yes, with unresolved items disclosed.
8. Ready for 1,000-seed: No.
