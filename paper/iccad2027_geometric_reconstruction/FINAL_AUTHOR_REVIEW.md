# Final author review

**Decision: READY_FOR_ADVISOR_REVIEW** for the DAC and ICCAD editions.

The paper's independent technical result is a source-indexed representation of native target cells. The two worked reductions in the paper are distinct: removing non-pin columns yields Dense to Compact, then deriving the remaining cell indices from geometry yields Compact to Geometric. The latter comparison isolates the contribution on identical search hardware and software. On the five main inputs it wins all paired construction blocks, while its mean effect on the full VPR process includes a small loss. This is a defensible regular-paper argument about constructing a CAD data structure.

## Responses to the simulated first review

- **Novelty.** Both introductions credit native VPR's coordinate calculation. The method states precisely what crosses the host/backend boundary. The GEMM byte example compares only the representation-specific payload. The text explicitly retains an unmeasured tiled-host alternative.
- **Numerical correctness.** The schedule specifies the source-private state, FP32 additions, pending-key transitions and native reduction. The text separates equal fixed-rule output from Stock equivalence. C/D differ at source–pin labels and in final congestion bits despite matching routes. Three-layer performance remains outside the qualified domain.
- **Attribution and generalization.** The arm fixed at Geometric with dense traversal is retained. P6 shows every paired ratio from each CPU and GPU cohort and a postprocessing example. The per-input dispersion, D12 CPU reversal, mixed L1, Fc sweep and confounded COFFE factors all remain visible.
- **Practical significance.** Construction time and whole process time are both reported. The batch tradeoff includes sampled memory increasing as H2D falls. The service section includes cold CPU, alternating-input rebuilds, replay conditions, cache validation and lifecycle through shutdown.
- **Reproducibility.** Both editions include standalone TeX and vector plots. The evidence manifest is internal to the research archive; it locates the raw artifacts without disclosing repository or user identity in the anonymous manuscript package. Both extracted archives reproduce their respective PDFs.

The primary review risk is that an evaluator may regard descriptor evaluation as a straightforward application of the native coordinate function. The same-kernel comparison demonstrates an incremental benefit over Compact; it does not establish superiority over every possible way to generate explicit mappings. A second risk is the limited complete-process effect. The appropriate claim is the host mapping preparation result and its measured, conditional translation into construction savings. There is no evidence for an unrestricted routing speedup, a portable threshold or dedicated GPU economics.

The DAC research-manuscript deadline was November 18, 2026. The ICCAD layout uses the verified IEEE/ACM ICCAD 2026 template guidance as a provisional choice for 2027. Both documents are alternatives for advisor review. No conference submission or outside review was performed. [DAC submission rules](https://dac.com/2027/program/research-manuscript-submissions) · [ICCAD template guidance](https://iccad.com/2026/authors/call-for-papers)
