# Critical forecasting audit

## Confirmed defects addressed

- Incomplete target paths were previously skipped without a target-level audit record. Target construction
  now records an incomplete/invalid reason and exports counts through `DataFrame.attrs`.
- Calendar sessions were previously allowed to contain duplicates. The calendar now rejects duplicates.
- Walk-forward duplicate-date checks incorrectly treated the same date across instruments as duplicate.
  The check now uses `(instrument_id, trading_date)` and permits the same date for separate instruments.
- Dirty worktrees could produce artifacts while the manifest named only HEAD. Manifests and prediction records
  now include `worktree_dirty`; dirty runs are identifiable and should not be presented as exact committed code.

## Potential unresolved risks

- The code commit plus dirty flag is provenance metadata, not a cryptographic snapshot of dirty source.
- Dataset hashes are for the normalized pilot dataset, not every source artifact or feature/target frame.
- Synthetic weekday calendars cannot validate NSE holidays, suspensions or corporate actions.
- `target_status` and rejection counts need independent artifact-level reporting.
