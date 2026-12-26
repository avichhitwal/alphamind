# Claude Technical Review Package Manifest

Package: ai_handoffs/Claude_Technical_Review.zip

Included:
- Current source: alphamind.py and src/
- Tests: test_alphamind.py, test_phase2.py
- Test output: 13 passed
- Fresh seed-fixed 3-seed run
- Fresh seed-fixed 30-seed run
- Per-seed portfolio CSVs, model selection, predictions and split metadata where produced
- India research and Claude report evaluation

Missing/known not included:
- Strategy equity_curves.csv: not produced by src/train.py in the inspected implementation.
- Trades CSV: not produced in the ML runner, although portfolio trades exist in memory.
- Full 1000-seed run: not executed.
- A Claude response: none supplied/found. This package requests review; it does not claim review occurred.
