# ECON-CERT browser demonstrator

[Open the public application](https://shaikhamalkawi-ux.github.io/evidence-before-valuation-psh/), or download [the standalone HTML](index.html) and open it in a modern browser. The public source is functional offline. GitHub Pages deployment of the self-contained HTML succeeded on 6 December 2026 ([deployment record](https://github.com/shaikhamalkawi-ux/evidence-before-valuation-psh/actions/runs/47641387903)).

Select **Hatta stress · 2025** for the documented conditional stress, or **Synthetic positive control** for an algebraic demonstration. The second panel starts with a total interval of [30,115] and threshold 80; reviewing only the widest block yields [90,95], sufficient to resolve YES. Reviewing additional blocks is unnecessary for this synthetic threshold. Gate declarations do not authenticate evidence and the demo makes no empirical economic-benefit claim.

Checks: `node public_replay/checks/test_app.cjs`. Source code is maintained in `docs/index.html`; see [public replay documentation](../public_replay/README.md).
