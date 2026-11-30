# Source-indexed lookahead construction

**Research classification: SPEED_AND_MEMORY_GAIN.** The reference for this classification is the fastest qualified general GPU, which was the uncompressed frontier on all five inputs. The full-concurrency memory comparison was measured on BNN and GEMM.

Factoring the target map by source and pin geometry improved complete construction on all five full native inputs. The geometric GPU beat the fastest general GPU by 1.54× on GEMM, 1.43× on BNN, 1.40× on LSTM and 1.19× on each of two preregistered vertical-density variants. All three paired repeats favored geometry on every input. Across the original circuits the strongest same-rule CPU also used geometry. Its construction took 4.04–5.10 times as long as the geometric GPU. These speed ratios compare complete constructors on matched workers.

The benefit occurs principally before resident search. On GEMM, mean native conversion fell from 3.416 to 1.560 s between the generic and geometric frontier. Resident search changed from 0.502 to 0.505 s. The corresponding BNN intervals were 1.429 to 0.653 s for conversion and 0.208 to 0.210 s for search. Against the stronger general GPU, the end-to-end speed ratio is 1.013–1.021×. At fixed non-construction time, even eliminating the mapped constructor would produce mean process speedups of only 1.027×, 1.035× and 1.031× on GEMM, BNN and LSTM. The corresponding bounds are 1.133× and 1.128× on the two density variants.

## Full native comparison

Each cell shows Lookahead Construction Time / End-to-End Process Time in seconds, averaged over three independent successful native processes. D3 and D12 change vertical density on the same convolution circuit. A dash denotes an unmeasured formal arm.

| Arm | GEMM | BNN | LSTM | D3 | D12 |
|---|---:|---:|---:|---:|---:|
| Stock | 178.369 / 344.848 | 59.940 / 121.875 | 61.736 / 132.152 | 10.925 / 17.242 | 13.494 / 20.804 |
| Native-preserving CPU | 26.480 / 191.939 | 10.460 / 72.429 | 10.607 / 81.171 | — | — |
| Strongest same-rule CPU | 22.727 / 188.879 | 8.877 / 70.822 | 9.062 / 79.442 | — | — |
| Dense GPU | 7.524 / 175.671 | 3.170 / 65.380 | 3.203 / 73.940 | 1.053 / 7.513 | 1.099 / 8.283 |
| General frontier GPU | 6.853 / 174.064 | 3.147 / 65.460 | 3.106 / 73.573 | 1.012 / 7.422 | 1.082 / 8.165 |
| Geometric frontier GPU | 4.460 / 171.754 | 2.199 / 64.241 | 2.214 / 72.574 | 0.852 / 7.279 | 0.910 / 7.994 |

| Input | Fastest general / geometric construction (mean ± sample SD) | Fastest general / geometric process | Maximum CPD / wirelength change vs. paired Stock | Geometric process peak RSS (GiB) |
|---|---:|---:|---:|---:|
| gemm | 1.536 ± 0.011 | 1.013 | +0.000% / -0.066% | 15.64 |
| bnn | 1.432 ± 0.039 | 1.019 | +0.000% / +0.068% | 7.09 |
| lstm | 1.403 ± 0.013 | 1.014 | +0.000% / -0.085% | 7.14 |
| density3 | 1.188 ± 0.031 | 1.020 | +0.000% / +0.153% | 1.37 |
| density12 | 1.189 ± 0.022 | 1.021 | +0.000% / +0.027% | 1.56 |

The general frontier was faster by mean construction on each input than the older dense GPU. BNN selected this general control and the geometric mapping before the later inputs were timed. Relative to the dense GPU, frontier scheduling alone gave mean paired construction ratios of 1.098, 1.008, 1.031, 1.040 and 1.016 in table order. On BNN the three-run dispersion is substantial relative to the scheduling difference. On GEMM and BNN the explicit compact GPU gave 5.197 s and 2.476 s construction, respectively. Both beat the uncompressed frontier while the geometric variant was faster still. The original CPU, compact CPU and geometry CPU all received the same eight-core schedule. Native Group/Flat/Pipeline selection comes from the original matched constructor times in native_selection_ablation.csv.

## Correctness and reliability

All 102 retained routes passed independent FULL checking and STA with zero overuse. All 102 also met both paired Stock bounds. The largest wirelength increase among the geometric rows was 0.153%. Maximum critical-path delay was unchanged on each input at the reported precision. Native-preserving CPU maps match their Stock references on the three original circuits. Fixed-rule CPU and GPU qualification compares every sample pair and missing position plus the ordered native wire-map bytes against independent CPU outputs. The normalized tests cover same-bucket reopening, stale and migrated pending entries, row-prefix termination, tied proposals, signed zero admission and FP32 extension-order reversal.

LSTM Stock completed three of five fresh formal attempts. The two failures wrote the expected Stock map and then faulted at instruction 0x27bf4a in RouteTree::add_subtree_from_heap in the pinned Stock executable. The two cores, their hashes and input/command receipts are retained. The incomplete blocks contain 13 successful controls in addition to those two crashes. Both blocks were excluded in full. The third host completed repeat 2 without a local Stock retry. The accepted timings describe successful processes. These two new faults are separate from the earlier LSTM failure in the frozen experimental history.

## Mechanisms and applicability

**H1, mapping.** The measured conversion and complete-time reductions hold across the tested graphs. Actual successful H2D payloads on BNN were 1,071 MB with the generic frontier, 613 MB with explicit pin entries and 453 MB with geometric descriptors. Costs for target counting, the shared RR-to-pin table and descriptors remain inside construction. The per-source search state still scales with the number of in-flight samples.

**H2, activity.** BNN expanded 102.92 million vertices across 59 global rounds. There were 8.87 billion candidate dense slots among still-live sources. The unique frontier inspected 158.75 million pending entries and committed 104.21 million touched destinations. Avoiding empty traversal has a smaller and more variable cold effect than reworking source mapping.

**H3, shared adjacency.** BNN requested 10.65 GB of effective edge prefixes with a 2.86 GB sum of per-round unions. A single-core grouping probe constructed source masks in 0.550 s. Unequal source widths would leave 46.97% of equal-rate source slots useful under a barrier at the heaviest source. The qualified generic resident interval was 0.208 s in a 3.194 s cold construction. The research selected bounded batching for implementation. The overlap measurement establishes no physical DRAM saving from cross-source sharing.

The two new architectures have 900,487 and 925,768 nodes and 8,162,932 and 9,720,436 edges. Their planar edge counts match while edges touching spanning resources increase from 519,168 to 2,076,672. All 40 native samples were retained in each. Both reference searches record 72,764 finite opposite-layer cells across their sources and happen to produce identical complete sample bytes. The attempted three-layer graph failed its native CHANZ index check. These experiments vary vertical density on two layers and reuse one circuit.

The separate native BNN map and separable runs used identical serialization-free options on the editor CPU. Separable required 256.66 s including its nested map versus 65.16 s for map alone. Both routes passed independent checks, while separable exceeded the +5% bounds for both CPD and wirelength. native_alternatives.md records the source chain and hardware scope.

## Resource diagnostic and delivery

At full concurrency, measuring the complete native process at 100 ms intervals gave the following additional GPU occupancy above each process’s initial device reading. Occupancy includes runtime allocations. The sample can miss a short peak. Requested allocations and host RSS are reported separately.

| Full native task, 40 samples | BNN (GiB) | GEMM (GiB) |
|---|---:|---:|
| Dense GPU | 4.741 | 10.325 |
| General frontier GPU | 7.194 | 16.052 |
| Explicit compact GPU | 6.767 | 15.081 |
| Geometric GPU | 6.618 | 14.712 |

The dense GPU had lower total occupancy than the geometric frontier at full concurrency on both measured graphs. In the frontier, per-source pending, touched and closing lists occupy substantial device space. The measured representation saving applies with traversal held constant. Both full tasks fit on the H100.

**H4, bounded batches.** Every size completes all 40 native BNN samples, reproducing the complete CPU sample and serialized map bytes. The memory diagnostics profile preparation and capture outputs. The times below come from independent cold processes using the uninstrumented production native VPR and GPU backend, without sample capture or online reference solving. Each configuration supplies one sizing observation.

| In-flight limit | Backend | Additional GPU occupancy (GiB) | Lookahead Construction Time (s) | End-to-End Process Time (s) | Total H2D payload (GB) |
|---:|---|---:|---:|---:|---:|
| 4 | General frontier | 1.540 | 3.827 | 66.427 | 4.799 |
| 4 | Geometric frontier | 1.515 | 3.347 | 65.773 | 4.535 |
| 16 | General frontier | 3.427 | 3.334 | 65.992 | 1.899 |
| 16 | Geometric frontier | 3.218 | 2.456 | 64.831 | 1.360 |
| 40 | General frontier | 7.194 | 3.121 | 65.538 | 1.071 |
| 40 | Geometric frontier | 6.618 | 2.185 | 64.814 | 0.453 |

The smaller batch limit lowers measured occupancy for both frontiers. Repeated graph preparation and transfer increase cold construction time. No sample was duplicated or removed, and these measurements do not identify a task that previously exceeded H100 capacity.

The hardware-counter receipt is retained under hardware_counters in raw_records.zip. Nsight Compute connected to the BNN expansion probe and returned ERR_NVGPUCTRPERM for the hardware counters. Physical DRAM read and write bytes are therefore unavailable. The logical edge-prefix counts and completed host-to-device payloads have distinct, independently recorded scopes.

## Evidence, resource release and publication

10 serial H100 allocations used 3.994 platform-reported hours. The upper charge including setup and retention reserve is 4.346 hours out of 12. Terminal allocation intervals do not overlap. The two failed LSTM workers were charged, and the rejected initial manifest obtained no device. The last job was released. allocation_cost.csv separates successful formal processes, excluded blocks, qualification, diagnostics and remaining overhead.

The protected original paper, main and experimental branches are identified in PROTECTED_REFS.json. The original frozen PDF and anonymous source archive match their Git blobs. Production ABI, source, binary, dynamic library and invocation bindings are recorded in SOURCE_BINDING.json, CANDIDATE_BINDING.json, DIAGNOSTIC_BINDING.json and MATCHED_INPUT_BINDING.json. The initial compute worker recorded the H100 driver, CUDA toolchain, power limit and observed clock. The experiments used the platform clock policy. The 102 successful comparisons use one worker per repeat. Per-process times, paired ratios, standard deviations, all quality records, H2D bytes, sampled occupancy, and raw native logs accompany the implementation. Large input graphs, routes, captures and cores remain at their bound shared-storage paths.

The quantitative software snapshot is `1bcd4babc2d1c3f9a6e7f9cf309728f1a4df7907`. The independent paper release is `bdabc4608e1d8684143f748b4d5238b8eed947d1`. Both snapshots were pushed and their full identifiers were verified against origin. The manuscript freeze manifest points back to this evidence snapshot. [Paper and anonymous sources](https://github.com/GRYYYYYYY/3D_FPGA_Interconnects/tree/bdabc4608e1d8684143f748b4d5238b8eed947d1/paper/dac2027_unified_v3)

The final PDF and a clean build from the anonymous archive both have SHA-256 `8be1564a4abe503511cfdbd7d60b79ab769582aabbb07a76d770c88a8934daf4`. The anonymous source archive has SHA-256 `425d4c6dd3a5908b4f82f06a749c248a4d80d34b258015df153fe648dfb5d18d`. The paper branch contains the seven reviewed renderings, regenerated tables and figures, file checksums and the claim-to-evidence index. The nested source package built from a fresh extraction and passed the 1,024-case wave test and native adapter tests on CPU.

- software_research_status: complete. The fixed-rule CPU and GPU implementations, strongest controls, native qualification, formal times, H1–H4 decisions and software resource release are archived. The software allocation controller and route observer exited.
- paper_status: revised six-page manuscript and one reference page frozen for author review. The author review note identifies the two native route-tree failures, the two-layer scope and the cold-cache condition. The original complete manuscript is preserved at `a9a2b1c2598a9b779ac539e6e53a18af55794d49`. No external submission was made.
- fpga_status: original user pause maintained. This software study left FPGA management under the existing pause.
- whole_task_complete: true
