# Source-indexed lookahead construction

Factoring the target map by source and pin geometry improved complete construction on all five full native inputs. The geometric GPU beat the fastest general GPU by 1.54× on GEMM, 1.43× on BNN, 1.40× on LSTM and 1.19× on each of two preregistered vertical-density variants. All three paired repeats favored geometry on every input. Across the original circuits the strongest same-rule CPU also used geometry. Its construction took 4.04–5.10 times as long as the geometric GPU. These speed ratios compare complete constructors on matched workers.

The benefit occurs principally before resident search. On GEMM, mean native conversion fell from 3.416 to 1.560 s between the generic and geometric frontier. Resident search changed from 0.502 to 0.505 s. The corresponding BNN intervals were 1.429 to 0.653 s for conversion and 0.208 to 0.210 s for search. The faster constructor changes end-to-end time by about 1–2% against the stronger general GPU.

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

The formal matrix and route checks are complete. The independent device-memory and bounded-batch block is running. The strongest CPU and GPU raw records, paired ratios and standard deviations are in formal_raw.csv, formal_summary.csv, strong_summary.csv and resources_and_quality.csv. Storage and H2D accounting are in storage_ledger.csv.

- software_research_status: all 102 matched formal processes verified, resource diagnostic in progress
- paper_status: working revision with completed three-circuit results, held separately from the frozen a9a2b1c2598a9b779ac539e6e53a18af55794d49 manuscript
- fpga_status: original user pause maintained
- whole_task_complete: false
