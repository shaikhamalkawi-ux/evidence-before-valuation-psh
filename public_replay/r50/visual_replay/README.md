# R50R10 second-pass visual replay

This visual-only audit uses retained figure inputs, two already-admitted institutional ledgers, S11 source text, and vector cells from the original S1 figure. It is not a new raw-data or model replay. Run `python build_figures.py` from the extracted directory with numpy, matplotlib and PyMuPDF. Six revised figures are written under out/main and out/supp. `out/figure_inputs_R50R10.json` records the locked counts and exact displayed residual widths. The original disclosure panels are embedded as unchanged vector content. Version-specific font rendering can differ. All underlying models and numerical tables remain unchanged.

Public packaging note: `inputs/S11_source.tex` is a minimal four-value text fixture, not a manuscript source. The nested Ofgem ZIP omits private Drive locators; its scientific result tables are unchanged. The two vector PDFs are author-generated plotting inputs, not third-party source report pages.
