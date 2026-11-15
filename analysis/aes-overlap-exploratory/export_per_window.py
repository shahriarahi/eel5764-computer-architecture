"""Export the per-window features behind every overlap-schedule correlation
(read-only on the experiment runs; writes CSVs to the output directory).

Run from experiments/aes-leakage:
    python3 -B ../../analysis/aes-overlap-exploratory/export_per_window.py OUT_DIR
The stored output is analysis/aes-overlap-exploratory/per_window/ (data for
paper Fig. 5, file fig4.png, read by paper-latex/scripts_make_figs.py).
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, "analysis")
import leak_followup as lf          # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
runs = []
for arm in ("oc8", "ow8", "oc1", "ow1", "fw8", "fw1"):
    for s in ("s1", "s2"):
        runs.append("e2-%s-%s-n2000" % (arm, s))
for arm in ("od8", "od1"):
    for s in ("s1", "s2"):
        runs.append("e3-%s-%s-n2000" % (arm, s))
for nm in runs:
    r = lf.load_run("runs/" + nm, need_line_map=False)
    X = r["X"].astype(np.int64)
    base = np.median(X, axis=0).astype(np.int64)
    d = X - base
    m = lf.distinct_line_counts(r)
    with open(os.path.join(out, nm + ".csv"), "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["window", "distinct_lines_all_rounds", "distinct_lines_r1_p_xor_k", "distinct_lines_r1_p_only",
                     "excess_cycles", "delayed_walks", "max_delay_in_window", "min_delay_in_window"])
        for w in range(r["n"]):
            wr.writerow([w, int(m["lines_all_rounds"][w]), int(m["lines_round1_p_xor_k"][w]),
                         int(m["lines_round1_p_only"][w]), int(d[w].sum()), int((d[w] > 0).sum()),
                         int(d[w].max()), int(d[w].min())])
print("wrote", len(runs), "per-window files to", out)
