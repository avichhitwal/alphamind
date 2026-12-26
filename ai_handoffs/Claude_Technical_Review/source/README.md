# AlphaMind Phase 2

Research-only synthetic portfolio and supervised-ML prototype. It has no broker integration or live-trading support.

## Windows setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m unittest -v
```

## Baseline commands

```powershell
.\.venv\Scripts\python.exe alphamind.py --seeds 42,43,44,45,46,47,48,49,50,51 --out runs/demo
$seeds = (1..100) -join ','
.\.venv\Scripts\python.exe alphamind.py --seeds $seeds --out runs/scenarios
```

## ML smoke command

```powershell
.\.venv\Scripts\python.exe -m src.train --seeds 1,701,851 --days 252 --assets 12 --out runs/phase2_smoke
```

The smoke partitions use independent seeds 1 (train), 701 (validation), and 851 (test). Larger requested partitions are 1-700, 701-850, and 851-1000.

## Execution and labels

Features are calculated using closes available at day `t`. Strategies signal after close `t` and execute at close `t+1`. The binary 5-day label uses entry close `t+1` and exit close `t+6`. Incomplete labels are dropped.

`equal_weight` is preserved as the buy-and-hold compatibility alias. `equal_weight_rebalanced` is the explicit periodic target-weight behavior. Momentum, ML and periodic equal-weight use the shared target-weight engine.

## Outputs

Baseline runs produce `manifest.json`, `results.json`, `summary.csv`, and `equity_curves.csv`. ML smoke runs save model selection, prediction metrics, predictions, split metadata, dependency versions, and test-seed portfolio metrics under the requested run directory.

See `AUDIT_REPORT.md` for the audit and limitations. Synthetic results are not real investment evidence or profitability claims.
