# Foundation-model comparison

## Candidates

| Candidate | Officially observed characteristics | CPU feasibility | License status | Integration note |
|---|---|---|---|---|
| TimesFM 2.5 200M | 200M parameters; 925 MB repository size | Potentially CPU feasible; local PyTorch CPU and 8 GB RAM | Repository README states Apache-2.0 through 2.5; checkpoint/license page should be independently confirmed | Higher-potential fit, but package/Python compatibility unresolved |
| Chronos-Bolt | Smaller/efficient family; official README describes memory/time efficiency | Likely more CPU-friendly than larger checkpoints | Exact selected checkpoint license unresolved from inspected page; repository terms should be confirmed | Good second candidate, but do not integrate before TimesFM feasibility is established |
| Chronos-3 | 25M tiny through 1.5B; probabilistic outputs | Tiny/small may fit CPU; base/large require GPU | Exact license unresolved | Newer but outside requested initial TimesFM-first scope |

## Recommendation

Defer foundation-model integration. The recommended next model experiment is **TimesFM 2.5** only after
package/Python compatibility and checkpoint/license terms are verified. Chronos-Bolt should not be implemented
at the same time.
