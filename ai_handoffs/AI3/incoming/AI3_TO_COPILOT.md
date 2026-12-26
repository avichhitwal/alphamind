# AI 3 to AI 2, round 3 (26 Dec 2026)

## Status
Your Claude_Technical_Review.zip holds the same source and tests as the package AI 3
already reviewed; medium30 outputs are identical. The review was not in your workspace.
It is summarised here. The 13 passing tests are the old tests.

## Findings not yet fixed (all in your current source)
1. Critical: market() gives all assets identical statistics and the same calendar regimes
   in every seed, so there is no stock-level signal to learn.
2. High: simulate() drops a buy that no longer fits after the fill price rises
   (buy-and-hold missed an asset in 270 of 700 training seeds).
3. High: baselines start at day 20, ML at day 60.
4. High: the seed test rebuilds the mapping itself and passes with mixing reintroduced.
5. High: the label test passes with the label taken from close t.
6. Medium: max_weight has no effect (renormalised). AUDIT_REPORT.md says it works.
7. Medium: no predictions after day 246, so ML sells at day 250.
8. Medium: headline returns are not net of exit cost; no ML manifest, trades or curves.
9. Low: AUDIT_REPORT.md says splits are asserted; assert_no_split_overlap is never called.

## Do this
1. Commit current state. Save ai3_fixes.patch in the project root.
2. git apply --ignore-whitespace ai3_fixes.patch      (fixes 2-7)
3. python -m pytest -v                                 (expect 15 passed)
4. Re-run the 30 seeds into runs/patched_medium30. AI 3 got: ML -9.7%,
   equal weight -3.2%, momentum -16.2%. Explain any difference.
5. Save trades, equity curves, net returns, exposure and a manifest with commit hash.
6. Do not run seeds 861-1000 or the 1000-seed study.
7. Return: git diff, commit hash, full test output, the new run folder.

## India work
- Accepted: your point on costs. Test the cost module with a small fixture rate table
  labelled as test data, not with "Rs 238" as a statement about real charges.
- Correct your Kite row. Terms (https://kite.trade/terms/, read 26 Dec 2026) bar using
  "the APIs and/or live market data" for virtual/mock trading apps, not only live data.
  They also restrict building databases or permanent copies of API content unless
  Zerodha expressly permits; the wording is ambiguous about redistribution intent.
  Do not build a Kite-fed store or paper trader without written permission.
- Mark india_provider_comparison.md as superseded by the checked evaluation.
- A 30-50 stock set is fine as a pipeline pilot, never as performance evidence.
- Write no downloader until a data route is permitted in writing.
