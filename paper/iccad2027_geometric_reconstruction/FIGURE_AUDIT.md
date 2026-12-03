# Figures and tables

Both manuscripts use the same numbered figures and data. The source arrays, compiled vector figures and plotting script are included in each anonymous source package. The numbered tables are typeset directly in LaTeX. [Source digests and original paths](evidence_manifest.csv)

| Item | Data and transformation | Reading and scope |
|---|---|---|
| Fig. 1, builder data flow | workflow.tex, mapping_v2.hpp and fixed-rule outer loop. Diagram of data dependencies. | Both exact count and search closure consume the same mapping. Arrows carry no measured duration. |
| Table 1, three representations | Storage count derived from Dense, Compact, Wire and Pin layouts. | Shared graph, private state, outputs and scratch are excluded. The evaluated byte formula uses 4-byte index fields. |
| Table 2, actual source-relative cells | P6 input-C rr_graph.xml, native sample list and qualified capture. Raw TOP pin 8795, three specified INC wires. Reconstruct cells 48, 72 and invalid. | This worked example is from one planar configuration. CHANZ/side/boundary exceptions are defined in the method and qualified separately in P4. |
| Table 3 and Fig. 2, ablation | P1 per-block files paired.csv and compact_minus_geometry.csv. Arm means, paired mean ratios and sample SD. Fig. 2 shows arithmetic means of paired stage differences in ms. | All five blocks per input. D3/D12 share a circuit. Negative counting and tiny search differences retained. Bars drawn for four phases; the table uses the full construction clock. |
| Fig. 3, architecture sensitivity | P6 paired_blocks.csv copied verbatim as data/factorial.csv. Each point is one stored construction ratio. Deterministic x offsets distinguish replicates. | Five points in each of 12 cells. A/B/C/D are COFFE diffeq variants, not independent circuits. P2 with different native counts is reported alongside in prose. |
| Fig. 4, resource frontier | P3 batch_means.csv. All 24 configuration means. Requested batch order 4/8/16/40, 40 total sources. Sampled MiB divided by 1024 gives GiB. Rings use archived Pareto membership. | BNN/GEMM are separate panels with independent axes and workers. The BNN Compact-8 membership is sensitive to using median sampled peak. Successful H2D bytes, allocation requests and measured board memory have separate definitions. |
| Table 4, complete process | P1 paired.csv, full_sta.csv and P1_RESULTS.md. Five cold process means and mean paired ratio ± sample SD. | LSTM has a mean ratio below one. Each CPD comes from an independent route readback. Wire lengths and Stock comparisons appear below the table. |
| Cold/warm and trace results | P5 call and second-construction medians, P7 paired session ratios and P8 map counts, reported as text. | Distinct time origins preclude a stacked cold/warm bar or a pooled speedup. All four P7 schedules remain visible. |

Plot reconstruction uses figures.py from the package directory; prebuilt figures permit an independent TeX-only build. The final page inspection is recorded in BUILD_REPRODUCIBILITY.md.
