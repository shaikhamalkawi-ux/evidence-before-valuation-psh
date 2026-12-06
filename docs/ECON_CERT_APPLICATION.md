# ECON-CERT Decision Explorer — v0.2.0

[Open the public application](https://shaikhamalkawi-ux.github.io/evidence-before-valuation-psh/), or download the [standalone HTML](index.html). No installation, login, Python server or external JavaScript libraries are required. All calculations and report exports are local to the browser. The public deployment URL is unchanged.

## Start in one click

- **Hatta · full investment:** the displayed 2025 accounting stress gives an annual strict margin about −3.4202 million USD/year and an event-rate boundary about 54.636/year. The reported throughput is not an observed event count.
- **Hatta · operating only:** removes the historical capital term, without establishing actual incremental benefit. **Synthetic positive example:** a declared algebraic control, not field validation.
- **Energy budget:** try Q = 60 FDE/year, change the yield ceiling or impose a finite event cap. The all-state and any-state upper margins characterize possible completions only; a zero-service completion remains admissible.
- **Evidence review:** try T = 80, then review the widest block. The interval contracts from [30,115] to [90,95]; YES is certified for this synthetic threshold after one review. Examples also illustrate NO, exact equality and initially resolved answers.

The expanded decision summary shows gross benefit endpoints, annual costs, present-value differences, break-even capital boundary, a service-floor chart, and missing E0–E4 evidence requests. The JSON and CSV reports include approximate decimals and exact rational values, declared evidence status, and synthetic review outcomes. Print / save PDF provides a human-readable local report. Strict positivity is required; equal margins do not certify strict advantage. Gate declarations never authenticate empirical evidence. The energy-budget formula is the separate relaxation in §4.2; it is not a change to the rate-based comparison. The archive benchmark is a read-only summary of the retained R47/R47R1 results, not a new empirical run.

## Verification and scope

Run `node public_replay/checks/test_app.cjs` from the repository root. The original exact-rational fixtures are retained and the expanded suite adds 643 assertions (including 288 budget classifications checked against the retained S1.10 rows). Local Chromium UI QA exercised 32 checks, including four viewport widths, invalid inputs and reports. This is software conformance, not field or analyst validation. Scientific Python replay is separate in [public_replay](../public_replay/README.md). No empirical economic certificate, actual profit, settlement or avoided loss is claimed.
