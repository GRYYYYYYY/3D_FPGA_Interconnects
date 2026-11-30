# Claim and evidence index

The software evidence directory is experiments/lookahead_unified_construction_20261130. The artifact manifest records the implementation revision. The original timed controls are bound to their prior archives in SOURCE_BINDING.json.

| Claim in the manuscript | Evidence and scope |
|---|---|
| Geometry preserves the native target index for each sample and pin | mapping_v2.hpp, mapping_test.cpp, per-pin native assertions in qualified runs and CPU reference captures |
| Snapshot waves preserve full FP32 pairs under the fixed rule | SEMANTIC_CONTRACT.md, reference.hpp, reference_test.cpp, check_device_waves.hpp and raw_records.zip under dense_mapped_build |
| All five complete workloads retain their native sample identities | INPUT_MANIFEST.json, samples.json, reached_layers.json and per-configuration sample and serialized-map comparisons under qual |
| The same-rule CPU and GPU are alternative backends | backend_v2.cpp, frontier_gpu.cu, versioned mapping ABI and native host dispatch. Native-preserving CPU is independently compared to Stock |
| Geometry yields 1.40–1.54× complete-construction speedup over the fastest general GPU on the three original circuits, and 1.19× on each density holdout | formal_raw.csv, strong_comparisons.csv and strong_summary.csv. Each paired ratio uses a single worker and repeat |
| Original-circuit construction improves by 4.04–5.10× relative to the fastest same-rule CPU representation | formal_summary.csv and strongest_rule_cpu rows in strong_comparisons.csv. All three CPU representations are timed on every original circuit |
| Sparse work alone gives smaller cold gains | All dense and uncompressed frontier rows in formal_summary.csv. evidence/work_bnn.json supplies the normalized wave and touched counts |
| Conversion falls while resident search is nearly unchanged | phase_breakdown.csv, computed from complete invocations. The paper's matched phase figure uses nine dense GPU runs |
| Source overlap presents a limited scheduling opportunity in the BNN trace | overlap.json and evidence/work_bnn_masks.json. Prefix lengths are logical byte counts and the mask microbenchmark ran on CPU |
| Quality holds in the completed matched blocks | formal_paired.csv and resources_and_quality.csv, plus native FULL and STA readback logs in raw_records.zip. The two failed LSTM Stock processes and their incomplete blocks are retained separately |
| The LSTM failure was in native route-tree update after map construction | evidence/lstm_stock_failure.json, evidence/lstm_stock_failure_r2.json and both symbolicated cores, with original receipts under failed_blocks |
| Native separable exceeded the BNN QoR limits on a separate diagnostic pair | native_alternatives.md and the two independent native route rereads. Both arms had serialization disabled and used the same editor host |
| The density variants exercise different topology and agree on the reference outputs | INPUT_MANIFEST.json, reached_layers.json, evidence/work_density3.json and evidence/work_density12.json. The unsupported three-layer attempt is recorded in evidence/three_layer_failure.txt |
| Full-task memory and batch comparisons | full_size_memory.csv and batch_capacity.csv, with 100 ms device snapshots, complete sample checks and separate capture-free constructor measurements. storage_ledger.csv itemizes requested bytes |
