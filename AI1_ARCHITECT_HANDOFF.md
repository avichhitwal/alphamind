# AlphaMind: Architect Handoff for AI 1

## Request

You are AI 1, The Architect. Review the repository, identify correctness and architecture risks, and lead the next implementation pass. This is not a discovery-only task. Inspect source and artifacts, challenge weak assumptions, propose concrete changes, and implement the approved architecture where possible.

Do not ask for prior-AI transcripts or for information available in the workspace. Do not claim 1000-seed or real-market success. Synthetic results are research-only.

## Repository and runtime

- Path: `C:\Users\avi\Downloads\alphamind_starter`
- Python: 3.13.3
- Baseline commit: `ffd35040e04be558929830245c55b79c91f88b11`
- Git: project-level repository is clean at baseline commit; current source changes are uncommitted.
- Environment: `.venv`
- Installed: NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, joblib 1.6.0, pytest 9.2.0, scipy 1.18.1
- Project status: `README.md`, `alphamind.py`, and `test_alphamind.py` are modified; Phase 2 files and runs are untracked.

## Verified commands

```powershell
cd C:\Users\avi\Downloads\alphamind_starter
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe alphamind.py --seeds 42 --out runs/post_phase2_smoke
.\.venv\Scripts\python.exe -m src.train --seeds 1,701,851 --days 252 --assets 12 --out runs/phase2_smoke
```

Medium 30-seed command:

```powershell
$seeds=((1..10)+((701)..710)+((851)..860)) -join ','
.\.venv\Scripts\python.exe -m src.train --seeds $seeds --days 252 --assets 12 --out runs/phase2_medium30
```

Test result: 12 passed in the latest recorded run.

## What is implemented

- Baseline synthetic market generator and CLI are preserved.
- Shared target-weight portfolio engine supports cash, buy-and-hold equal-weight, periodic rebalanced equal-weight, momentum and ML.
- Configurable initial capital, fees, slippage, rebalance cadence, cash reserve and maximum position weight.
- Long-only; nonnegative cash assertion; sells before buys.
- Marked equity and estimated liquidation are separate.
- Point-in-time synthetic per-asset features in `src/features.py`.
- Forward 5-day binary labels in `src/labels.py`.
- Seed partitions 1-700, 701-850, 851-1000 in `src/splits.py`.
- Dummy, logistic, random forest and histogram gradient boosting model factories in `src/models.py`.
- Train/validation/test smoke and medium experiment runner in `src/train.py`.
- Model/joblib persistence and CSV/JSON experiment outputs.
- Audit and README documentation.

## Execution timing and label convention

Features are available at close $t$. A strategy decision is made after close $t$ and executes at close $t+1$. The binary horizon-5 label uses entry close $t+1$ and exit close $t+1+horizon$. Incomplete labels are removed.

Architect review needed: verify this convention consistently through feature rows, rebalance schedules, model inference and portfolio fills. The requested prompt's execution convention may differ from the feature/label horizon if rebalances are every 5 days; document all indices explicitly.

## Critical correctness blocker

`src/train.py` currently creates ML scores with:

```python
for day, group in predictions.groupby("day"):
    ml_scores[int(day)] = {int(row.asset): float(row.probability) ...}
```

This omits `seed`. When predictions from multiple test seeds share a day, seed assets can overwrite each other, and the same score map is applied to every test seed. Therefore the medium-run ML portfolio is not yet a valid seed-specific portfolio comparison.

Required fix:

- Predictions and score lookup must be keyed by `(seed, day, asset)` or seed-specific nested maps.
- In inference/portfolio execution, pass `ml_scores[seed][day][asset]` for the matching seed only.
- Add a test proving identical days across seeds do not overwrite or mix scores.
- Add a test proving each seed's portfolio receives only that seed's predictions.
- Rerun and overwrite or create a new experiment folder after fixing; do not present the prior ML portfolio metrics as seed-valid evidence.

## Medium 30-seed actual results

These are not valid ML-portfolio evidence until the seed-score blocker is fixed. Classification/test and artifact values may still be useful for partial diagnosis.

- Train: seeds 1-10, 22,440 samples
- Validation: seeds 701-710, 22,440 samples
- Test: seeds 851-860, 22,440 samples
- Selected logistic C=10.0
- Validation accuracy: 0.51524064171123
- Validation ROC AUC: 0.5167643287136088
- Test accuracy: 0.49768270944741533
- Test ROC AUC: 0.5002372070692133
- Prior portfolio aggregate output: ML mean 0.252%, equal-weight mean -2.678%, rebalanced equal-weight -2.759%, momentum -12.966%.
- Prior paired ML-vs-EW difference: +2.930 percentage points; 95% seed bootstrap [-15.411, 17.039]; ML outperform fraction 60%.
- Prior paired ML-vs-momentum difference: +13.218 percentage points; 95% seed bootstrap [0.158, 27.567]; ML outperform fraction 70%.

Do not cite these portfolio comparisons as valid until the seed-keying issue is resolved and rerun.

## Architecture risks to audit

1. `src/train.py` creates train/validation/test partitions from CLI seeds but should support and validate the canonical 700/150/150 split directly.
2. Model selection should be based on validation only; preserve the final test freeze and no test tuning.
3. Selection code sorts `roc_auc`; guard null values consistently and make tie-breaking deterministic.
4. Preprocessing should be training-fitted. Refit/freeze behavior should be explicit before test.
5. Verify no feature or label leakage from later synthetic days.
6. Verify purge/embargo policy for overlapping forward labels. Independent seeds plus no overlap may not require cross-seed purge, but chronological boundaries and horizon overlap must be explicit.
7. Verify `train.py` training, model fitting and portfolio logic runtime/memory scaling for 1000 seeds.
8. Check feature ranks and relative universe returns for cross-sectional point-in-time correctness.
9. Check market and feature NaN/incomplete-window behavior.
10. The 30-seed run used 10 seeds per partition rather than canonical validation/test sizes.
11. The portfolio engine's `ml_threshold`, top-K, gross exposure and position limits should be implemented explicitly and tested.
12. The `run` function currently mixes model experiments and portfolios; separate dataset/model/portfolio responsibilities where practical.
13. Confirm `equal_weight` compatibility behavior and `equal_weight_rebalanced` are clearly distinct in manifests and reports.
14. Confirm target quantity sizing cannot spend more cash than permitted after execution gaps and costs.
15. Confirm turnover and transaction-cost fields have a reproducible, defined formula.
16. Confirm number of trades and gross traded do not distort turnover across buy/sell and partial fill conventions.
17. Confirm `cash_reserve` and `max_weight` interact according to a documented formula.
18. Confirm cumulative exit cost is not interpreted or added twice.
19. `scikit-learn 1.10.0` deprecation warnings for logistic `C` may require version-appropriate API adaptation.

## Key files

- `alphamind.py`: portfolio core and baseline CLI.
- `test_alphamind.py`: portfolio tests.
- `test_phase2.py`: feature/label/split tests.
- `src/features.py`: point-in-time feature construction.
- `src/labels.py`: forward labels.
- `src/datasets.py`: dataset assembly.
- `src/splits.py`: partition logic.
- `src/models.py`: model factories and grids.
- `src/train.py`: experiment runner; correctness blocker is here.
- `AUDIT_REPORT.md`: current audit.
- `README.md`: user commands and conventions.
- `requirements.txt`: pinned environment.

## Artifacts inspected

- `runs/phase2_medium30/model_selection.csv`
- `runs/phase2_medium30/prediction_metrics.csv`
- `runs/phase2_medium30/per_seed_portfolio_metrics.csv`
- `runs/phase2_medium30/aggregate_portfolio_metrics.csv`
- `runs/phase2_medium30/paired_comparisons.csv`
- `runs/phase2_medium30/split_metadata.json`
- `runs/phase2_smoke/`

An experiment named `runs/experiment_5000/` exists but should not be assumed complete or relevant unless its manifest and logs verify it.

## Required next phase

### 1. Correctness gate

- Fix seed-keyed ML score lookup.
- Add tests for seed isolation and no prediction mixing.
- Re-run 3-seed and 30-seed experiments into new run directories.
- Mark previous medium ML portfolio outputs as invalid/superseded.

### 2. Architecture gate

- Separate or clearly document dataset, model, inference and portfolio phases.
- Support canonical seed partitioning and explicit config files.
- Add experiment config/manifest/model metadata with timestamps and hashes.
- Make model freeze and test policy machine-checkable.

### 3. Test gate

Add tests for:

- No seed overlap and no market-path reuse across partitions.
- No preprocessing fitted on validation/test.
- Label and execution timing.
- Purge/embargo overlap.
- Seed-specific ML prediction lookup.
- Cash conservation and position limits.
- Cost and turnover formulas.
- Reproducibility across reruns.
- Final test not used for model/tuning selection.

### 4. Evaluation gate

Before 1000 seeds:

- Run canonical or smaller representative partitions.
- Profile feature generation and model grids.
- Cache/reuse synthetic market paths and feature datasets.
- Add paired comparisons and seed-bootstrap intervals to every rerun.
- Report train/validation/test separately.
- Include all baselines on exactly identical test seeds.

### 5. Full-scale gate

Only run 1000 seeds after correctness gates pass. Save intermediate/batched outputs and provide resume commands if runtime is excessive. Do not fabricate completion or results.

## Requested final architect report

Produce:

1. Files reviewed and source findings.
2. Bugs found, severity and proposed fix.
3. Architecture changes made or recommended.
4. Test results before and after changes.
5. Exact commands and runtime.
6. Canonical or staged experiment status.
7. Number of seeds/samples actually completed.
8. Prediction metrics from train/validation/test where valid.
9. Seed-valid portfolio metrics and paired comparisons.
10. Transaction costs, drawdown and turnover impact.
11. Saved model/result locations.
12. Remaining issues and next development step.

For every status item explicitly distinguish: implemented and executed successfully, implemented but not executed, partially implemented, pending, or failed and requiring attention.

## Scientific integrity

- Do not modify the market generator to make ML profitable.
- Do not select favorable seeds or hide losses.
- Do not tune against test.
- Do not hide costs or present synthetic returns as real-world evidence.
- If ML loses, report that honestly.
