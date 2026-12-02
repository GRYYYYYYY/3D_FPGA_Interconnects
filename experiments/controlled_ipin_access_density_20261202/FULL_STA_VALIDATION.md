# Independent route and timing validation

Native Stock, dense CPU reference, audited Compact and audited Geometric each completed a cold route and independent FULL/STA at each level. The separate reader loaded the original route file. The eight-job complete output arrays and missing cells are checked against the per-level reference. Each native wire map is additionally compared to Stock.

| Level | Stock CPD (ns) | Stock wirelength | Formal maps matching Stock | Formal routes matching Stock | Independent FULL/STA |
|---|---:|---:|---:|---:|---:|
| I0 | 8.26545 | 9088 | 25/25 | 25/25 | 25/25 |
| I1 | 8.36374 | 8845 | 25/25 | 25/25 | 25/25 |
| I2 | 8.45545 | 8767 | 25/25 | 25/25 | 25/25 |
| I3 | 8.5922 | 8741 | 25/25 | 25/25 | 25/25 |

Each formal run reached zero final routing overuse. These comparisons establish Stock output-map and route agreement on these four inputs. Stock intermediate sample arrays were not captured. Original routes, output maps, logs, invocations, receipts and reference capture are archived by content digest.

[Per-route checks](route_audit.csv) · [Raw records](raw/)
