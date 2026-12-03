# Simulated regular-paper review

Draft reviewed at a58eadaaf5e75a400fda02cf1a96faae8c99bdce. This is an internal reviewer-role reading of both compiled editions. No external reviewer or conference decision is represented.

**Recommendation on the first draft: revise before advisor circulation.** The paper identifies a real cost in FPGA CAD, provides unusually direct same-kernel controls and follows the result through routing. The most credible novelty objection is that native VPR already evaluates coordinates and the proposed backend merely changes where that operation runs. The same-kernel Compact baseline demonstrates the cost of continued materialization. It cannot prove that these descriptors are the only way to avoid it.

| Review question | Finding and requested revision |
|---|---|
| Why go beyond Compact? | Compact still writes one integer per source/pin pair and reads it during counting and search. Quantify the trade in bytes on a real input. Explain when the comparison with Compact could favor materialization. |
| Is there a simpler design? | A tiled or streamed host table could save peak memory. Its materialization, transfer and reuse differ from Geometric. Acknowledge that its performance is unmeasured. |
| Are the semantics sufficient? | Both index definitions and bucket closure are specified. Introduce the two uses of the lookup before the execution schedule. Separate the two predecessor witnesses from the 49 decoded entries. |
| Is the baseline fair? | Source set, kernel, concurrency and timing boundaries are held fixed. The independent B3 arm is useful. Keep the observed Dense-to-Compact component visible. |
| Is the effect statistically reliable? | Five cold blocks estimate run variability on each input. The 25 signs share architectures and netlists. Spell out that these are descriptive comparisons and that independent circuits are the unit of generalization. |
| Can results transfer to other architectures or backends? | The P6 scatter and D12 counterexample answer this better than a pooled speedup. Pin access edges, pin count and source count are distinct. Report an actual postprocessing time and the P5 alternating-input result. |
| Is the end-to-end effect significant? | The paired mean crosses unity on LSTM and dispersion is appreciable. The paper supports a construction method. It has no demonstrated deployment-level speedup over a strong CPU service. Include the matched one-shot CPU outcome. |
| Is resource use reproducible? | Distinguish logical allocation bytes, successful copies and sampled board memory. Give an example where H2D falls but sampled memory rises. Bind plot input files and negative results to the raw archives. |
| Bibliography and presentation | Tighten the venue positioning and repair bibliographic data. ACM draft has overfull lines and missing figure descriptions. Check both revised PDFs from their actual archives. |

A regular-paper submission is technically plausible on the representation and its bounded empirical evaluation. Its novelty relative to a direct device implementation of native lookup and its value when construction is a small part of routing remain substantive reviewer judgments. A strong claim about a general router, a production service, a workload threshold, or fully Stock-equivalent costs would exceed this evidence.
