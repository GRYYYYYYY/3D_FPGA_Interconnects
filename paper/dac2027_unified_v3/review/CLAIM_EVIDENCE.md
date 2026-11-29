# Claim and evidence index

| Claim | Source on the independent software branch |
|---|---|
| The constructor fixes complete FP32 pair snapshots, reopens within a delay-bit bucket, then records at closure | SEMANTIC_CONTRACT.md, reference.hpp, reference_test.cpp and production source under accel/lookahead/gemm_bnn_native_completion/source |
| Mapping equivalence is conditional on native coordinates, source orientation and cell layout | mapping_v2.hpp, mapping_test.cpp and native exhaustive qualification receipts in raw_records.zip |
| All original circuits retain complete native graphs and 40 samples | INPUT_MANIFEST.json and samples.json |
| BNN sparse traversal has 59 logical rounds with source-specific pending work | overlap.json and overlap.cpp, verified against the original CPU capture |
| 10.65 GB of requested edge prefixes has a 2.86 GB per-round union | Logical counts in overlap.json, independent of physical caches |
| The VTR separable diagnostic profiles complete axes and invokes the map builder | native_alternatives.md, separable.py and runs/separable in the raw archive |
| Native map preservation is conditional on the original tie, visitation and finalization order | Native source evidence at 2f43d7147904ec498bd944af127c2c4a463a8b63 and the paired native route records |

New performance claims require the matched raw times, per-repeat QoR comparisons and independent readbacks. A theoretical mapping reduction does not establish lower total GPU occupancy.
