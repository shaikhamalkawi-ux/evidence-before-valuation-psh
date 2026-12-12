# January 2026: original comparator, exact-payload witnesses and retrospective codec development

This public code companion preserves the original January R49 code and the subsequent retrospective pilot. January is a development cohort, **not** the frozen February/August transfer evaluation. The original cumulative decoder, exact-first intermediate and offset-invariant final pilot are different contracts.

## Retained results

The original cumulative encoder had 482,562 defined queries and 464,640 certified answers. Among its 17,922 abstentions, 17,921 were established by exact opposing-answer payload witnesses; one additional query was certified by a stronger bound. The intermediate exact-first pilot resolved 479,588; the final offset-exact-first pilot resolved 481,392, with all 1,170 remaining abstentions supported by exact opposite-answer witnesses for that encoder. The final pilot gained 16,790 and lost 38 decisions relative to the original. All comparisons use the same specified payload of 122,378 bytes. Counts are descriptive for this finite cohort; no global optimality, field validation or monetary savings are implied. See the retained [original-pilot summary](pilot/QA.json), [offset summary](pilot/offset_QA.json), [fiber audit](pilot/offset_fiber_QA.json) and [separate verifier summary](pilot/independent_offset_QA.json).

## Original R49 reproducibility

Use a fresh local working copy of `original/`, Python and the pinned NumPy/SciPy versions in `original/requirements.txt`. Obtain the three exact January AEMO source archives using [official URLs and hashes](original/source_evidence/FINAL_REPORT.json). From that working copy:

```sh
python -m pip install -r requirements.txt
python run_all.py --inputs /path/to/three/source/zips
```

The original orchestration and its exact-serialization acceptance rules are unchanged. It also reproduces the Hatta conditional value threshold and Purulia historical economic screen; these are modeled scenarios, not actual profit. The historical code-only candidate was tested with a previously verified extracted R47R1 source root; the complete upstream-source wrapper was not freshly executed in this publication step. The `--verified-r47-root` alternative requires locally available matching ledgers. The frozen source-identity fingerprints remain in `original/frozen_ledger_hashes.json`. No source raw bytes or row-level witness ledgers are included.

## Retrospective pilot

The four original `pilot/` scripts are unchanged; they require the frozen R47R1 ledger root and R49 local witness/classification ledgers. The private archives themselves are not included. After a successful R49 run in an empty local working copy, the new packaging helper can prepare compatible local filenames and manifests (it fails closed on the known historical hashes and required results):

```sh
python prepare_pilot_inputs.py /path/to/working-original /path/to/local-pilot
python pilot/analyze.py /path/to/working-original /path/to/local-pilot/Private_QA /path/to/local-pilot/outputs
python pilot/offset_pilot.py /path/to/working-original /path/to/local-pilot/Private_QA /path/to/local-pilot/outputs
python pilot/offset_fiber.py /path/to/working-original /path/to/local-pilot/Private_QA /path/to/local-pilot/outputs
python pilot/verify_offset.py /path/to/working-original /path/to/local-pilot/outputs
```

The helper is a publication-time convenience, not a historical manifest recreation; its complete source-based execution is not verified here. When original ledgers or exact source hashes cannot be recovered, report HOLD rather than substituting an alternate cohort. Solver-generated witness vectors can vary across versions; validity is checked by exact emitted-byte equality and opposite signs. The February/August transfer and the later fixed-workload direct-answer comparator are in [R50](../r50/README.md).

## Attribution and scope

AEMO is the source of the January 2026 NEMWeb market records (DISPATCH_UNIT_SCADA, DUDETAILSUMMARY, DISPATCHPRICE). Use the exact hashes/URLs above and the [AEMO copyright terms](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions). Only author-developed code, source locks and retained aggregate/derived summaries are included. Do not commit generated detailed traces or witness ledgers. Original code is under the repository MIT license; underlying source data remain subject to provider terms. No journal acceptance or new empirical validation is implied. See [R50 data rights](../r50/DATA_RIGHTS.md). Verify this folder using `sha256sum -c SHA256SUMS.txt`.
