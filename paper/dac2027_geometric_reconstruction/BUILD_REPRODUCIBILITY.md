# Build and reproduction

The editorial branch starts at frozen paper commit bdabc4608e1d8684143f748b4d5238b8eed947d1. Experimental claims use the separate P8 tree 8ef44b1c475f27a69364bd1fc5fd96ed9f16062f. The original draft PDFs and build records are in a58eadaaf5e75a400fda02cf1a96faae8c99bdce. The post-review revision and its first archive check are in 94ed7e2b70312b0d58624070318f053fe2d666d2. The release revision gives DAC a dedicated reference page and sets ACM column balancing through the class key. Each edition has its own main.tex, bibliography, all figures and data.

## Clean extraction

Use an empty directory, a full TeX Live 2026 installation on PATH, and the anonymous ZIP for the desired edition.

```sh
unzip -t anonymous_source.zip
mkdir clean
unzip -q anonymous_source.zip -d clean
cd clean
export TZ=UTC SOURCE_DATE_EPOCH=1796256000 FORCE_SOURCE_DATE=1
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
sha256sum main.pdf
```

Tested with pdfTeX 1.40.29, IEEEtran V1.8b or acmart v2.20 and the matching BibTeX styles. Matplotlib 3.10.9 generated the included vector plots. The archive includes prebuilt plots so the PDF build needs only TeX. The paper archives carry plotting data and build inputs; the run-level research artifacts are pinned separately in CLAIM_EVIDENCE.md.

| Edition | SHA-256 of clean-built PDF | SHA-256 of source ZIP |
|---|---|---|
| DAC | e50024eed84ec2f69417834d53511c565283e2720026f367055778ef01e8fdc9 | 49e734b225f098f0f2f4c1b8ff5e311caebda393b11e3fb148ed909837423a49 |
| ICCAD | 87e6a61aec794d54b03710dbb53478759c6dd57dc393f63ea4c323a92ad7fdae | a43e545b973d4da4a62249a8ee81cffcd14e3dd41f5750b9a57fd3d776c57844 |

The clean build for each venue ran in a fresh extraction directory. ZIP integrity passed; both outputs matched the published files byte for byte. All fonts were embedded. Neither final TeX log has an unresolved citation or overfull box. The ACM bibliography style uses “n.d.” for the version-identified native source reference and reports an omitted page range for the MultiQueue reference. The paper identifies the latter by authors, conference, year and public paper URL. Logs are summarized in build_records/r1.json, final.json and release.json; clean.json contains the file list and per-page render hashes for the final archive.

## Page inspection

All final pages were rasterized with Poppler at 1120 pixels on the long edge and visually examined. For unchanged pages, the release rendering was also compared byte for byte with the inspected post-review rendering. Page positions differ between editions.

| Page | DAC | ICCAD |
|---|---|---|
| 1 | Title and anonymous author, two-column abstract/intro, representation table fits. | Anonymous title and abstract; representation table and full workflow fit in the right column. |
| 2 | Workflow and worked example, formulas and wave steps clear of gutters. | Source example, coordinate equations and four wave steps. |
| 3 | Core table and signed stage plot; search bars near zero as described in caption. | Core table, signed bars, descriptive statistics and sensitivity discussion. |
| 4 | All COFFE point groups and legend visible; batch and lifecycle discussion follows. | COFFE scatter and process/QoR table. Both ratios below and above unity visible. |
| 5 | Batch panels above complete-process table, limitations and conclusion. | Two-panel batch plot, Stock diagnostic, conclusion and references. |
| 6 | Standalone two-column bibliography, all eight entries, ample lower margin. | Five pages total. |

The original paper worktree and the frozen directory in this worktree were checked against the P8 frozen SHA-256 values for main.tex, main.pdf, anonymous_source.zip and anonymous_backend.zip. All four matched. The revision uses archived data and document builds only.
