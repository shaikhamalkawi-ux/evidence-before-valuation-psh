# R50 temporal transfer — code-only replay
The source-independent code was frozen before the February/August outcomes. Download the four exact ZIPs in SOURCE_LOCK.json from their official URLs subject to provider terms; match byte count and SHA-256 and save each as its `local_name` under `raw/`. Use Python 3 with NumPy/SciPy. Local verification was executed from the frozen kit against the actual raw archives and returned result ledgers.

```sh
python selftest.py
python holdout.py 2026-02 raw SOURCE_LOCK.json outputs/2026-02
python independent.py 2026-02 raw SOURCE_LOCK.json outputs/2026-02
python holdout.py 2026-08 raw SOURCE_LOCK.json outputs/2026-08
python independent.py 2026-08 raw SOURCE_LOCK.json outputs/2026-08
```
The separate verifier was rerun in the current runtime on both returned ledgers and produced byte-identical QA reports; the producer was executed in Colab. LP candidate choices may differ across runtimes; only independently checked exact witnesses/dual bounds are admissible. Two original frozen-search cases are unclassified. The source lock is derived from the acquisition report. Both listed producer/verifier pairs have now run from a fresh extraction with the sanitized lock and four exact sources; all seven result files per month matched the original Colab output byte for byte. See REPLAY_EXPECTED.csv and TESTED_ENVIRONMENT.json. The environment is a tested configuration, not a guarantee of identical LP candidates in other environments. No source archives or witness ledgers are redistributed in this code-only candidate. This folder publishes the frozen code and hash expectations; obtain source data separately under the provider terms.
