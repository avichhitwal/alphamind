# AlphaMind pause handoff

## Workspace
- Local: C:\Users\avi\Downloads\alphamind_starter
- Public repository: https://github.com/avichhitwal/alphamind
- OS: Windows; Python 3.13.3
- Branch: master tracking origin/master
- HEAD: a7de3d739ff21d12de2ed60c7fa2fc21a4f357ee
- Tracked working tree: clean
- Untracked: runs/patched_smoke/, runs/patched_medium30/, runs/patched_medium30_v2/, runs/patched_medium30_v3/

## Recent work
- Public GitHub repository created and pushed.
- Oversized runs/experiment_5000/equity_curves.csv removed from Git history because GitHub's 100 MB limit rejected it.
- AI3 round 3 archive extracted to ai_handoffs/AI3/incoming/ (AI3_TO_COPILOT.md and ai3_fixes.patch).
- Incoming feedback committed as bee691f.
- AI3 patch applied and implementation committed as a7de3d7.
- User/formatter changes may exist in alphamind.py, src/train.py and test_phase2.py; inspect current contents before editing.
- AI3 patch reportedly yielded 15 passing tests after application.

## Patched 30-seed run
- Folder: runs/patched_medium30_v3/
- Manifest commit: a7de3d739ff21d12de2ed60c7fa2fc21a4f357ee
- Seeds: 1-10 train, 701-710 validation, 851-860 test; 30 total.
- Synthetic results: equal_weight -3.164%, rebalanced equal_weight -3.118%, momentum -16.156%, ML -9.670%.
- These match AI3's approximate figures and are synthetic, not real-market evidence.

## AI3 findings still to resolve
- Generator assets share identical market regimes/statistics and may lack stock-level signal.
- Seed-isolation and label tests need independent strengthening.
- Check whether 15-test result is still valid after current user edits.
- Validate no predictions missing, baseline comparability, net/headline return handling, manifest and persistence.
- Do not run 861-1000 or 1000 seeds prematurely.

## India/research status
- Provider rights and India research drafts exist in research/ and ai_handoffs/.
- Provider conclusions must remain rights- and primary-documentation-based.
- No automated NSE/BSE downloading or scrapers should be written until a permitted route is confirmed in writing.
- No real-stock recommendations or paid purchases.

## Next-chat starting instruction
Continue AlphaMind development in C:\Users\avi\Downloads\alphamind_starter. Do not assume previous source state. Read current alphamind.py, src/train.py, test_phase2.py and git status/diff first. Inspect AI3 round 3 report and patch, classify findings accept/reject/investigate, rerun tests, and only then rerun or extend experiments. Preserve public repo and synthetic-only caveats. Decide whether untracked patched runs should be added, ignored or summarized. Do not run 1000 seeds until the gates pass.
