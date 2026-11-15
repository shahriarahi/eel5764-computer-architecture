# Part 3 robustness analysis (exploratory)

These scripts produce the numbers in the paper's Part 3 "Robustness
(exploratory)" paragraph, Table X and Fig. 5 (file `paper-latex/figures/fig4.png`).
They were written **after**
the registered overlap analysis, so they are exploratory. They read the stored
runs in `experiments/aes-leakage/runs/` and never change them.

Run every script from `experiments/aes-leakage` (each one imports
`analysis/leak_followup.py` from there). They need `numpy`, and
`robustness.py` also needs `scipy`.

| Script | Output | Used for |
|---|---|---|
| `export_per_window.py OUT_DIR` | one CSV per overlap run: window, distinct-line counts, summed excess latency, delayed walks | `per_window/` (Fig. 5 data) |
| `robustness.py OUT.json oc8 ow8 fw8` | Pearson and Spearman with and without outlier windows, least-squares slope | `robust_8way.json` (Table X) |
| `robustness.py OUT.json oc1 ow1` | the same for the 1-way arms | `robust_1way.json` |
| `window0_outliers.py` | walks 20 or more cycles above their set's median | the window-0 outliers at sets 0, 144 and 145 |

Check your rerun against the stored files, for example:

```bash
cd experiments/aes-leakage
python3 -B ../../analysis/aes-overlap-exploratory/robustness.py ~/r8.json oc8 ow8 fw8
cmp ~/r8.json ../../analysis/aes-overlap-exploratory/robust_8way.json && echo IDENTICAL
```

Definitions: for each walk, `delta` = latency minus the integer median of that
monitor set over all windows; `excess_cycles` (per window) = sum of `delta`
over the 256 sets; `delayed_walks` = number of sets with `delta > 0`; an
outlier window contains a walk with `delta >= 20`. In the 8-way arms only
window 0 is an outlier window.
