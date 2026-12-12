# ECON-CERT — December 2026 methods and reproducibility extension

This additive code and evidence companion covers the retained late-stage temporal, mathematical and documentary results. Both EP1 editorial branches retain the same nine scientific/visual replay archives; the separately supplied two-figure presentation addendum is included as a visual-only extension. Original kit fingerprints are listed in [LINEAGE.json](LINEAGE.json). No manuscript or full private evidence bundle is published here.

## Most recent contributions

- [Frozen temporal transfer](temporal_holdout/README_FIRST.md): exact-first / offset-invariant encoder and independent verifier. February/August 2026 AEMO, 1,770 admitted unit-days, 1,228 positive days and 917,316 defined queries; 914,878 numerical certificates (99.7342%), 2,436 exact-byte ambiguity witnesses and two unclassified cases. Undefined zero-denominator queries are excluded. No external-market generalization.
- [Known-query baseline](fixed_workload/README_R50R17.md): 747 predeclared predicates; the direct answer stream uses 117,202 bytes versus 232,634 numerical-release bytes in the same trusted fixed workload (49.62% less specified payload). The exact separating example has identical answer bits but opposite results for an additional three-point query. This is a post-hoc comparator; neither universal coding superiority nor monetary savings follow.
- [Finite-domain proof tests](proof_checks/math_checks.json): 67,445 checks, including sharp event-count and capped-allocation bounds, signed extrema, window bounds, exact toy-encoder preimages and offset identities. Finite checks complement, not replace, mathematical proofs.
- [Goldendale](goldendale/README.md), [Broken Hill](broken_hill/README.md), [Ofgem](ofgem/README.md), [New Zealand](nz_battery/README.md): source-located documentary replays, exact arithmetic, and published-scope comparison. Not observed project profits, actual economic delivery, or institutional validation.
- [Plot reproduction](visual_replay/README.md), [legend placement](legend_replay/README.md), [File 5 figure addendum](figure_addendum/README.txt): existing author-generated plots and retained inputs, with no scientific recalculation.

## Run the source-independent checks

From this directory, use Python 3 with NumPy/SciPy. Each kit retains the historical tested environment or dependency information when available.

```sh
(cd proof_checks && python check_math.py)
(cd temporal_holdout && python selftest.py)
(cd fixed_workload && python known_query_counterexample.py)
(cd broken_hill && python replay.py)
(cd goldendale && python replay.py results)
```

Run in a fresh working copy, as some scripts regenerate retained outputs. The first three tests use finite or synthetic fixtures. Broken Hill and Goldendale use already published factual inputs. The full source-based replay requires the exact four official raw AEMO files, named and hashed in `temporal_holdout/SOURCE_LOCK.json`. Place them in a local `raw` folder and retain all generated witness ledgers locally. From `temporal_holdout/`:

```sh
python -m pip install -r requirements-tested.txt
python holdout.py 2026-02 /path/to/raw SOURCE_LOCK.json /path/to/results/2026-02
python independent.py 2026-02 /path/to/raw SOURCE_LOCK.json /path/to/results/2026-02
python holdout.py 2026-08 /path/to/raw SOURCE_LOCK.json /path/to/results/2026-08
python independent.py 2026-08 /path/to/raw SOURCE_LOCK.json /path/to/results/2026-08
```

Then from `fixed_workload/`, run `python run_local.py /path/to/raw /path/to/results audit/direct_answer_results.json` and compare to `expected/direct_answer_results.json`. The new wrapper packages locally regenerated day and coverage ledgers into the input shape expected by the untouched original script. Full byte parity is conditional on source identity and the documented runtime; no privately held ledger is needed if the source replay succeeds. External source recovery is not guaranteed. Ofgem and NZ require their exact source PDFs and PyMuPDF/Poppler; see their individual READMEs. Visualization dependencies are NumPy, Matplotlib, PyMuPDF. The File 5 addendum requires the `main/` and `supp/figures/` directories as specified in its README.

## Integrity and attribution

Verify the public tree from this directory using `sha256sum -c SHA256SUMS.txt`. Use the exact Git commit identifier in citations. The manifest covers the public files rather than the unmodified private archives. Source rights, exclusions and attribution are in [DATA_RIGHTS.md](DATA_RIGHTS.md). The full empirical replay was previously executed on source-locked evidence; publication does not constitute a fresh full-archive run or a peer-review acceptance.

## Additional source-bounded reproducibility material — 12 December 2026

- [January development replay](../r49/README.md) preserves the original R49 code and pilot. [January expected outputs](january_expected/) provide the archived classification, numerical summary and Hatta/Purulia decision calculations without duplicating the original code. These are development/conditional results, not new empirical validation.
- [February/August expected outputs](temporal_holdout/expected/) include the retained independent verifier summaries and final result. The two unclassified queries remain unclassified.
- [Strict reference builder](fixed_workload/prepare_reference.py) checks the four regenerated ledger byte counts and SHA-256 hashes against the archived expectations before constructing a local reference ZIP. It intentionally fails closed on any mismatch; keep detailed ledgers local. Usage: `python prepare_reference.py /path/to/results /path/to/reference.zip`. The original frozen direct-answer comparator is unchanged.
- [EP1 portable figure replay](ep1_figure_replay/README.md) provides original and revised author-generated vector figures, fixtures, a path-only adapter, and the archived fidelity result. Run `python figure_edit.py` from that directory after installing the documented scientific/graphics dependencies. The changes are presentation-only.
- [Additional local package QA](ADDITIONAL_LOCAL_RELEASE_QA.json) records nine passing test groups and eleven byte-identical archived output comparisons for the separately assembled public staging copy. Some packaging paths differ from this repository; this record is not a fresh end-to-end run on the GitHub tree. [Additional provenance](ADDITIONAL_PUBLICATION_LINEAGE.json) identifies added files and archive lineage.

The existing public replay directories, historical evidence and scientific results are retained. Raw upstream archives, source PDFs, private manuscripts and detailed witness ledgers are not redistributed.
