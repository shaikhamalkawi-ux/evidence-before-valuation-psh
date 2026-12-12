# ECON-CERT Decision Explorer — v0.4.0

**English-only standalone research companion | 12 December 2026**

Open `ECON_CERT_Decision_Explorer.html` by double-clicking it in your Downloads folder (use a current Chrome or Edge browser). No installation, login, Python server, external JavaScript libraries, or internet connection is required for the calculators, Excel import, or local report downloads. The hosted entry point is https://shaikhamalkawi-ux.github.io/evidence-before-valuation-psh/ . Download the HTML for offline use. The previous practice application remains archived in `docs/practice-v031/index.html`.

## Quick start

1. Choose one of the six tasks: Compare costs, Planning & energy budget, Evidence review, Temporal decision lab, Worked examples, or Research evidence.
2. Load the provided example, or download `ECON_CERT_Input_Example.xlsx`, edit the blue input cells, save the workbook, and import the matching sheet from Start here. Input files are read locally. The original research values remain unchanged.
3. Interpret the conditional numerical result and identify the missing evidence separately. An exact sign does not authenticate evidence or establish actual economic returns.
4. Export a local JSON/CSV report, or use the available print options.

## Excel workbook

| Sheet | Purpose |
|---|---|
| Start_Here | English instructions and source context |
| Cost_Inputs | Goldendale worked example and editable two-cost comparison |
| Planning_Inputs | Hatta displayed-input stress scenario and energy budget |
| Temporal_Inputs | A synthetic 288-point integer day; replace the blue values with your own integer point values |
| Worked_Result | Excel formula check for the cost example, using rounded spreadsheet arithmetic |

Keep sheet names, row keys, column headers and indices unchanged. Input cells must contain plain values, not formulas. The optional event cap may be empty. Use the exact supplied `.xlsx` layout; this is not a general-purpose spreadsheet importer. CSV exported from the corresponding input sheet is also supported. Imports are validated before the calculator is changed; macros, external links, invalid input and oversized files are rejected. A current browser with `DecompressionStream` is required for compressed XLSX; otherwise use CSV. The maximum input-file size is 10 MB. Inputs are not uploaded. The workbook example is embedded inside the standalone HTML and can be downloaded without internet access.

## Recent research contributions

The original planning and cost-comparison engines are retained. The new temporal laboratory implements a browser port of the frozen R50 exact-first/offset encoder, cumulative decoder, conservative sign classification, and trusted direct-answer serialization using integer arithmetic. The registered family comprises 747 proportional-share questions over 288 nonnegative integer point values (window lengths 12, 36 and 72). It supports up to 12 digits per input point. The two alternating synthetic traces demonstrate identical direct messages and opposite answers to a later three-point query. The lab does not run the archive-wide exact-byte witness search, admit raw source records, or certify physical energy or price-weighted quantities. An unresolved interval alone is not proof of ambiguity.

The read-only research page retains the February/August results: 917,316 defined queries, 914,878 numerical certificates, 2,436 verified opposite-answer same-payload cases and two unclassified. For the trusted known workload, direct answers use 117,202 bytes versus 232,634 specified numerical-release bytes. These figures are archived results, not recalculated field experiments. Economic and regulatory case summaries and links point to the frozen R49/R50 research replays. The application does not claim actual financial savings or universal coding superiority.

## Verification

The published HTML includes all CSS, JavaScript and the Excel example. Local Chromium testing loaded the complete HTML in an offline browser context using a content fixture, tested all three XLSX imports, identical embedded XLSX download, CSV round trip, invalid input/formula rejection, temporal examples, JSON export, practice navigation and mobile layout. No browser errors or external requests occurred. Direct `file://` navigation was blocked by the test environment's administrator policy; opening a local file on every end-user browser has not been independently verified. The content fixture test is not a claim of hosted deployment. The 50 synthetic traces in the port parity test matched 150 serialized payloads and 74,700 registered query-bound/status comparisons against the retained Python code. These are software tests, not a new empirical replay. See `public_replay/app_v040` for the QA records and executable test.

The author-review paper remains under review; scientific inputs, datasets, results, thresholds and claim boundaries are unchanged. No manuscript DOI, author approval, peer-review acceptance or empirical economic certificate is implied.
