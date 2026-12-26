# AlphaMind v0.1
Research prototype only. Synthetic prices; no real securities, broker access, AI learning, or investment recommendations.
Requires Python 3.10+; no external dependencies.

Windows PowerShell:
  py -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m unittest -v
  python alphamind.py --seeds 42,43,44,45,46,47,48,49,50,51 --out runs/demo

macOS/Linux:
  python3 -m venv .venv
  source .venv/bin/activate
  python -m unittest -v
  python alphamind.py --seeds 42,43,44,45,46,47,48,49,50,51 --out runs/demo

Outputs: manifest.json, results.json, summary.csv, equity_curves.csv.
To run 100 synthetic markets in PowerShell:
  $seeds = (1..100) -join ','
  python alphamind.py --seeds $seeds --out runs/scenarios
For macOS/Linux (bash/zsh):
  python alphamind.py --seeds "$(seq -s, 1 100)" --out runs/scenarios
Do not treat synthetic results as evidence of investment profitability.
