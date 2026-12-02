# Controlled inputs

| Level | CLB Fc_in | RR edges | CHAN to IPIN | Edges per IPIN |
|---|---:|---:|---:|---:|
| I0 | 0.10 | 275164 | 110592 | 9.600 |
| I1 | 0.20 | 377564 | 212992 | 18.489 |
| I2 | 0.30 | 479964 | 315392 | 27.378 |
| I3 | 0.40 | 582364 | 417792 | 36.267 |

Each graph has 33,044 nodes, 11,520 IPINs, 8,074 CHANX and 8,074 CHANY. All four have the same 164,572 other edges, including source, destination and switch IDs. The node inventory digest covers ID, type, capacity, coordinates, pin side, segment and direction. Electrical parameters are audited separately. The eight ordered sources enumerate the same 1,380 distinct target cells summed across sources. Thus Compact evaluates 92,160 source–pin pairs at every level.

Five independent randomized blocks per backend use batch 8 with all three mappings. Batch 4 repeats Compact and Geometric over two disjoint four-source slices. The same dispatcher and its dependent backend serve both batch sizes. Timing includes repeated preparation inside the dispatcher. Each process starts with input files warmed in the OS cache, a fresh output buffer and a fresh native lookahead. Process time ends before independent readback. The native files, hashes and actual commands are in the raw archive.
