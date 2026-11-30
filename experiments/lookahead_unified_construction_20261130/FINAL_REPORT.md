# Research checkpoint

On BNN the geometric mapping reduced mean Lookahead Construction Time from 3.147 s with the general frontier and 3.170 s with the older dense GPU to 2.199 s. All arms used all 40 sampled wires. On the same H100 worker this difference reduced mean End-to-End Process Time from 65.460 s with the general frontier to 64.241 s. Three independent fresh processes supplied each mean. The fastest fixed-rule CPU representation was also geometric, at 8.877 s construction and 70.822 s process. These results freeze the BNN-selected deployable choices. On GEMM all 27 formal processes and independent route checks have now completed. The geometric GPU averaged 4.460 s construction and 171.754 s process, compared with 6.853 and 174.064 s for the generic frontier. The older dense GPU averaged 7.524 and 175.671 s. The per-repeat ratios against the faster general GPU averaged 1.536 and 1.014 respectively. A final interpretation across the full matrix awaits the remaining input blocks.

| BNN arm | Lookahead Construction Time (s, mean ± sample SD) | End-to-End Process Time (s, mean ± sample SD) |
|---|---:|---:|
| Stock | 59.940 ± 0.388 | 121.875 ± 0.374 |
| Native-preserving Pipeline CPU | 10.460 ± 0.131 | 72.429 ± 0.153 |
| Fixed-rule CPU, dense map | 9.843 ± 0.214 | 71.994 ± 0.236 |
| Fixed-rule CPU, explicit IPIN map | 9.227 ± 0.187 | 71.367 ± 0.322 |
| Fixed-rule CPU, geometric map | 8.877 ± 0.049 | 70.822 ± 0.115 |
| Dense GPU | 3.170 ± 0.014 | 65.380 ± 0.268 |
| General frontier GPU | 3.147 ± 0.091 | 65.460 ± 0.194 |
| Frontier GPU, explicit IPIN map | 2.476 ± 0.014 | 65.012 ± 0.541 |
| Frontier GPU, geometric map | 2.199 ± 0.017 | 64.241 ± 0.039 |

The 27 BNN routes passed independent native FULL checking, STA, zero overuse and the paired Stock QoR thresholds. Each new GPU representation also matched the complete fixed-rule CPU sample and wire-map bytes on GEMM in qualification. Both CPU representations matched on all five inputs. The new architecture inputs share the convolution circuit and two layers, while changing the actual vertical connectivity. Each of their independent CPU references produces 72,764 finite source-to-opposite-layer output cells across 40 jobs. A three-layer graph failed the native CHANZ layer-index check.

The BNN geometric representation copied 453.5 MB of host input to the device, including graph and job data, compared with 1,070.7 MB for the generic frontier. Their requested device allocations were 6.53 and 7.15 GB. The dense traversal requires only 4.52 GB because it omits the frontier work lists. Sampled device occupancy and bounded-batch results await the reserved diagnostics.

The normalized BNN replay counted 158.75 million pending entries against 8.87 billion live dense slots. Prefix requests totaled 10.65 GB, with a per-round union of 2.86 GB. A CPU grouping probe recovered all 102,918,965 source memberships. The qualified generic search consumed 0.208 s of a 3.194 s cold construction. The additional candidate limits in-flight sources. Cross-source grouping has no measured GPU speed or physical-traffic result.

The independent BNN native separable diagnostic exceeded both +5% QoR thresholds. Its nested call to the map builder and unimplemented serializer are documented in native_alternatives.md. Both diagnostic routes passed independent FULL/STA.

- software_research_status: BNN and GEMM complete with 54 independent route checks. The LSTM block has started after terminal confirmation for the previous worker. Holdout and capacity diagnostics are queued.
- paper_status: independent working manuscript. The complete fallback is a9a2b1c2598a9b779ac539e6e53a18af55794d49.
- fpga_status: original user pause retained.
- whole_task_complete: false

LSTM recovery checkpoint on 30 November. Repeat 0 passed all eight independent route rereads. On repeat 1 the native Stock constructor returned in 61.755 s and wrote the expected map, followed by SIGSEGV in parallel routing. The core's program counter resolves to RouteTree::add_subtree_from_heap. The binary carries no matching source-line information for this instruction. Seven successful arms from the incomplete repeat are retained outside the comparison. The recovery worker replays the entire second block and runs the third at the same parameters. Its resource charge is separate from the failed worker.

The recovery worker completed LSTM repeat 1 with eight independent route reads. In repeat 2, Stock again wrote the expected native map before SIGSEGV. Both new cores resolve to the same instruction in RouteTree::add_subtree_from_heap in the same Stock binary. Six successful arms and the failed Stock invocation of that incomplete repeat are preserved together. A third allocation runs the complete final repeat. The single-H100 ledger charged both failed jobs before this submission.
