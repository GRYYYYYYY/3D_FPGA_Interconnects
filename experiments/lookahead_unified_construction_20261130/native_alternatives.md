# Closest native alternative on BNN

On the pinned VTR source, SeparableLookahead::compute profiles X and Y, computes SOURCE/OPIN delays, calls MapLookahead::compute, then derives axis minima. SeparableLookahead::write raises a fatal error. The matched diagnostic therefore disabled lookahead serialization for both Stock map and separable. Both ran the same stock archive with timers at both complete entry points, the original BNN RRG/placement/seed, eight CPU workers and the same route/check/analysis arguments. The CPU host was Xeon Gold 6530. This is one diagnostic pair on the CPU host outside the H100 main matrix.

| Native lookahead | Complete entry (s) | Nested map (s) | Process (s) | CPD (ns) | Wirelength |
|---|---:|---:|---:|---:|---:|
| map | 65.156 | — | 137.538 | 11.0943 | 1,536,814 |
| separable | 256.659 | 66.802 | 337.827 | 12.2169 | 1,723,943 |

Both routes passed an independent FULL/STA reread. Separable exceeded the Stock-relative 5% limits on this input. The result includes native axis profiling and the map dependency. Cross-version process ratios and estimates for architectures outside this pair are unsupported. The compressed-map single-layer assertion in the pinned source excludes these native two-layer inputs. See the separate timer build, receipts and original native logs under runs/separable in the raw archive.
