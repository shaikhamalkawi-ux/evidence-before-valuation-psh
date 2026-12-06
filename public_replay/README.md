# ECON-CERT public methods and reproducibility companion

**Development release, 6 December 2026.** This is an additive public release of author-developed numerical methods and selected derived outputs from the reconstructed ECON-CERT workflow (R48-REC Stage 4, plus the independently checked R47/R47R1 frozen transfer). It is not an adopted manuscript, peer-reviewed publication, complete historical archive, or release of restricted data. Original R46 LaTeX and 24 of the historical 39 portfolio definitions remain unrecovered. The earlier public repository files are preserved.

## Try the method

**Application v0.2.0 (6 December 2026):** redesigned HTML interface with three planning examples, strict/minimax and present-value outputs, capped energy-budget upper bounds, four interactive evidence-review examples, evidence requests and local JSON/CSV/print reports. The original rational decision engine and scientific inputs are retained. See [the application guide](../docs/ECON_CERT_APPLICATION.md). The scientific Python scripts and data are unchanged.

- [Interactive browser demonstrator (standalone HTML)](../docs/index.html). Download the raw HTML and open it locally in a modern browser. It uses exact rational arithmetic for the decision signs of finite decimal inputs. The Hatta stress uses the displayed rounded source inputs, not independently metered energy or an observed qualified-event rate. The synthetic case and review example are illustrative, not additional empirical observations.
- Hosted GitHub Pages application: <https://shaikhamalkawi-ux.github.io/evidence-before-valuation-psh/>. The HTML is self-contained; no external services, keys, registration, or telemetry are needed. GitHub confirmed successful deployment on 6 December 2026 ([deployment record](https://github.com/shaikhamalkawi-ux/evidence-before-valuation-psh/actions/runs/47641387903)).
- Quick checks (from repository root):

```sh
node public_replay/checks/test_app.cjs
python public_replay/checks/replay_S1_10.py
python public_replay/checks/verify_reconstructed_math.py
```

The two Python scripts were reconstructed from the historical paper and use published rounded numeric inputs or finite conformance fixtures. The finite checks do not establish field validation.

## Source-backed computations

Python 3.11+ with NumPy and SciPy, and a C++17 compiler (`g++`) for S13, are required for the historical replay. Install dependencies with `python -m pip install -r public_replay/requirements.txt`. Do not substitute another source vintage. Save downloaded original AEMO archives in a directory outside the repository. SHA-256 and byte counts identify the copies previously verified; the hashes are not asserted to have been supplied by AEMO.

**July 2022 S10–S14:** Obtain the four MMSDM July archives listed in [historical/source_lock.csv](historical/source_lock.csv) from the official AEMO archive directory. Keep the exact local names listed in the lock (the upstream listing can use different archive names). Match SHA-256 and lengths before using them. The public source lock also identifies the native NEMDE day archive needed by the optional native/price replays. Use a fresh working copy and run:

```sh
bash public_replay/historical/run_july.sh /absolute/path/to/raw_archives
```

This orchestration is provided for the recovered cohort, masked and source-summary workloads, three fixed widths, exact moments and bootstrap branches. Its component scripts were executed during Stage 3/4; the new public wrapper is not represented as an additional complete end-to-end replay. S9/native/focal/September scripts are supplied separately for transparency. Some of their historical selected ledgers and extracts are not included in this release; consult their command-line arguments and the archived scope. Full S9 historical portfolio reproduction is not claimed. The complete historical verifier identity and every internal test counter are not established.

**January 2026 R47/R47R1:** the source URLs, byte counts and hashes in [ext1/source_evidence/FINAL_REPORT.json](ext1/source_evidence/FINAL_REPORT.json) were taken from the verified source manifest. To replay using official inputs in `ext1/inputs/`, use:

```sh
python public_replay/ext1/run_ext1.py
# Or explicitly request official archive downloads:
python public_replay/ext1/run_ext1.py --download
# Optional exact-byte comparison with the retained original outputs:
python public_replay/ext1/run_ext1.py --verify-bytes
```

The frozen engine and collision-witness scripts are unchanged. The public entry point checks input identity and locked aggregate anchors; exact-byte verification is separately selectable. A source mismatch stops the calculation. The new entry point has not been claimed as an additional full 930-day replay.

## Results and limitations

The [results directory](results/) contains selected retained QA reports and derived summaries, including Figure 2 recovery and R47R1 identifiability. These describe previously completed calculations, not new experiments. For the January 2026 cohort, 482,562 defined temporal queries per method were evaluated at matched payload: 17,922 cumulative abstentions; 15,788 of those have verified same-payload opposite-answer witnesses, while 2,134 are unclassified. The economic diagnostic has three hindsight-comparator losing days. Historical S9 reconstruction covers 15 explicitly named portfolios, not all 39. The 2,904 exact LP endpoint certificates and their independent dual-inequality audit are summarized; original private ledgers are not all redistributed.

**No actual project-level profit, settlement, causal avoided loss, independently measured physical delivery, cross-market validation, or completed positive empirical E0–E4 certificate follows.** These are conditional arithmetic and evidence-review methods.

## Data rights and citation

AEMO is the author of the public Australian market source records. Source attribution: [AEMO NEMWeb](https://www.nemweb.com.au/), [AEMO copyright permissions](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions). AEMO grants permission to use its publicly released AEMO Material with accurate and appropriate attribution, subject to the exclusions stated in its policy. The original code follows the existing repository MIT license. This code license does not relicense AEMO, OECD, regulatory filings, third-party reports, or source data. Only selected aggregate/derived results and source identity records are added. Raw ZIPs, private inputs, full private historical evidence ledgers, draft manuscripts, and restricted source documents remain outside GitHub. Source hashes and provider links allow independent acquisition; access is not a guarantee that identical bytes will remain downloadable.

Use the exact Git commit identifier to cite this public companion, including the executable source and result checks. The full paper remains under recovery/author review and has no assigned manuscript DOI. See `SHA256SUMS.txt` in this directory for the newly added public files. The root manifest continues to cover the previously published material.
