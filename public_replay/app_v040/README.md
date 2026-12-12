# Standalone Decision Explorer v0.4.0 — application checks

The current app is `docs/index.html`; its Excel example is `docs/ECON_CERT_Input_Example.xlsx`. All live user computations are local. The research archives are unchanged.

- From repository root, run `python -m pip install -r public_replay/r50/temporal_holdout/requirements.txt` and `python public_replay/app_v040/test_port.py`. Requires Node.js. Tests extract the actual temporal-core script from the HTML and compare its serialized payloads and query bounds with the original retained Python sources.
- Run `node public_replay/checks/test_app.cjs` for retained planning and review fixtures.
- Optional browser conformance: `python -m pip install playwright`, `python -m playwright install chromium`, and `python public_replay/app_v040/test_browser.py` (or set CHROMIUM_PATH to an installed Chromium executable). This fixture tests the complete HTML without external requests. Direct file:// navigation in the original test environment was blocked by administrator policy; no universal browser claim is made.
- Local QA is recorded in browser_QA.json and temporal_port_QA.json. The worked spreadsheet formulas were inspected with no error cells reported. No new empirical data replay.
