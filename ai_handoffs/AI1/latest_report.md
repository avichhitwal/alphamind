# AlphaMind AI 1 latest report

## Current state

- Repository: C:\Users\avi\Downloads\alphamind_starter
- Baseline commit: ffd35040e04be558929830245c55b79c91f88b11
- Python: 3.13.3
- 13 pytest tests pass.
- Seed-specific ML score fix implemented and tested.
- Fresh 3-seed smoke: runs/phase2_seed_fixed_smoke/.
- Fresh 30-seed run: runs/phase2_seed_fixed_medium30/.
- 1000 seeds not run.

## Bug and fix

ML predictions were previously grouped by day and asset only, allowing seed values to overwrite or mix. The corrected flow builds ml_scores[seed][day][asset] and passes ml_scores[seed] to the matching seed portfolio.

## Validity

The fresh seed-fixed runs are candidates for valid seed-isolated portfolio evidence. Prior runs/phase2_smoke/ and runs/phase2_medium30/ contain INVALID/SUPERSEDED markers for ML portfolio comparisons.

## Results

Inspect current fresh run CSVs. The fresh 30-seed ML aggregate was observed in the seed-fixed run: ML mean -4.1628%, paired EW difference -1.4847 points, paired momentum difference +8.8030 points. Prior same-seed 30 run had mixed-score portfolio logic and is invalid. Treat these seed-fixed values as synthetic and awaiting independent review.

## Remaining decisions

- Is label/feature execution timing consistent enough for the intended 5-day horizon?
- Is purge/embargo required for independent seeds? Review actual overlap and horizon convention.
- Fixed-dollar sizing versus target-weight sizing: determine whether architecture should remain target weights or become explicitly fixed-dollar.
- Is 30-seed bootstrap sufficient to report or clearly limited?
- Should full 1000-seed run proceed after independent accounting/statistical review?
