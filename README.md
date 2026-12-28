# AlphaMind Phase 2

Research-only synthetic portfolio and supervised-ML prototype. It has no broker integration or live-trading support.

## Current status

AlphaMind currently implements deterministic synthetic market generation, point-in-time features,
forward labels, seed-partitioned model selection, and synthetic portfolio strategies. It does not
implement real-market ingestion, brokerage integration, live trading, or reliable stock
recommendations. Synthetic experiment results are exploratory and must not be interpreted as
real-market performance evidence.

The 1,000-seed experiment must not be run until the independent-review gates in this repository are
satisfied.

## Strategy definitions

- `cash`: no invested positions.
- `equal_weight` / `equal_weight_buy_hold`: compatibility buy-and-hold equal-weight behavior.
- `equal_weight_rebalanced`: periodically rebalanced target weights.
- `momentum`: periodic momentum ranking.
- `ml`: model probabilities mapped as `ml_scores[seed][day][asset]`, thresholded and executed through
  the same target-weight engine.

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

Baseline runs produce `manifest.json`, `results.json`, `summary.csv`, and `equity_curves.csv`. ML runs
save model selection, prediction metrics, predictions, split metadata, dependency versions, and
test-seed portfolio metrics under the requested run directory. Depending on the implementation
revision, newer runs may also save curves and trades; stored historical directories should not be
assumed to contain every artifact.

## Known limitations

- The synthetic generator uses shared regimes/statistics across assets and should not be considered
  evidence of persistent stock-level alpha.
- Stored Phase 2 3-/30-seed directories have incomplete manifests or raw-output coverage and require
  provenance review before reproducibility claims.
- Headline and net-liquidation returns are distinct concepts and must not be conflated.
- Independent-seed partitions are not a substitute for careful temporal validation.

See `AUDIT_REPORT.md` and independent-review handoffs for audit context. Synthetic results are not
real investment evidence or profitability claims.

## Real-data foundation (offline)

The offline foundation includes permission-aware provider schemas and mocked NSE MCP/Upstox parsing
in `src/data_adapters.py`, plus a minimal forecasting interface in `src/forecasting.py`.

- NSE MCP observations are marked `ml_eligible=False` and cannot enter ML training through
  `assert_ml_eligible`.
- Upstox mock observations are structurally ML-eligible only under a separate policy review.
- No live NSE or Upstox connection is claimed.
- No credentials are required for mocked tests.
- Private data/cache locations are excluded through `.gitignore`.

Copy `.env.example` to a local `.env` only for future live adapter configuration; never commit it.

Optional large pretrained checkpoints (TimesFM 2.5 and Chronos) are not downloaded or integrated
in this foundation phase. License, size and CPU feasibility require source/package verification
before optional dependencies are added.

## Offline forecasting pilot

Run the complete artificial/synthetic-only pilot:

```powershell
.\.venv\Scripts\python.exe -m src.run_forecasting_pilot --config configs/offline_forecasting_pilot.json --out runs/offline_forecasting_pilot
```

This command is not real-market evidence. It uses deterministic artificial observations and writes
chronological split, provenance, prediction and metric artifacts.
