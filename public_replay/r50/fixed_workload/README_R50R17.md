# R50R17 post-hoc fixed-workload control
The baseline sends a one-byte domain tag and 747 exact sign bits (94 bytes) for each positive day. It is not a numerical release or a replacement for the frozen R50R1 codec. Source reader and codec excerpts are copied unchanged from the R50R1 code-only kit. The two added scripts use exact integer arithmetic, assert source ZIP hashes/CRC and 1,770 admitted vector hashes, and compare direct sums against prefix calculations.

Dependencies: Python 3, NumPy. Retrieve the four exact raw files from SOURCE_LOCK.json subject to provider terms. Regenerate the private local day and coverage ledgers with the sibling temporal_holdout kit; use the public run_local.py helper to assemble the required local ZIP without distributing it. Use the original filenames or their local_name aliases. Raw data and private day/witness ledgers are NOT included.

```
python known_query_baseline.py RAW_DIRECTORY R50_Holdout_Return_PRIVATE.zip audit/direct_answer_results.json
python known_query_counterexample.py
```
Compare to the two expected JSON files. The source reader is inherited, not a new independently written raw parser. The added three-sample separating example is synthetic. The historical replay is not independent human validation.
