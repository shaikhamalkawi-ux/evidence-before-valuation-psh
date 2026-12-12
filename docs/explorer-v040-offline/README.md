# ECON-CERT Explorer v0.4.0 — offline research companion

## Start

Download `ECON_CERT_Explorer_v040.html` and open the saved file with a current Chrome, Edge or Firefox browser. No installation, login, server or external JavaScript/CSS dependency is needed. A Drive preview is not the application: download and open the saved HTML if the preview blocks scripts. The HTML embeds the example workbook. The separate `ECON_CERT_Example_Inputs_v040.xlsx` is an identical copy.

1. Choose a task or a worked example from Home.
2. Change calculator inputs or download the Excel example.
3. To use Excel, edit blue value cells while retaining sheet names and field keys. Save as unencrypted `.xlsx`, with plain input values (no formulas), then choose **Excel import**, select the matching sheet, and click **Import and calculate**. Costs, Planning, Budget and Trace are the four importable worksheets; Guide is explanatory. The Trace sheet uses 288 nonnegative integer samples; comparison values are optional.
4. Inspect the numerical decision and missing evidence. Export the report locally.

## What's new

The original exact-rational planning and two-cost arithmetic are retained byte-for-byte. The simplified navigation keeps one task visible at a time. The temporal tool implements the frozen run-length/palette/cumulative/offset-invariant serialization and enclosing bounds for integer traces, and the 747-predicate direct fixed-workload answer stream. It reproduces the two-trace separating example and shows chosen-window exact truth, numerical status, and whether the fixed stream transmits the chosen answer. Archived February/August 2026, January development, Goldendale, Broken Hill, Ofgem, New Zealand and mathematical check summaries link to the existing verified code. These are retained results, not new empirical findings.

## Tests and limitations

68 browser interaction checks passed in offline document execution, including four Excel imports, identical embedded workbook download, invalid inputs, mobile layout and local exports. Direct `file://` navigation was blocked by the testing environment's administrator policy; the full self-contained HTML was tested as browser document content with no external requests. On 45 synthetic traces the numerical and direct serialized bytes matched the frozen Python reference, and 33,930 selected and fixed-window bound checks matched, with zero wrong certified signs. These are software-conformance tests, not field or analyst validation. See the accompanying QA JSON. Excel import requires support for native DEFLATE decompression and is limited to the provided template schema. Use manual input if the browser does not support import. User input is not authenticated; actual economic benefit or operational attribution is not established. No manuscript, retained result or source-data change.

Research baseline: `fb359e71f8df29b546edc5067585388097e16039` in https://github.com/shaikhamalkawi-ux/evidence-before-valuation-psh. Original research replays and source locks remain separate.
