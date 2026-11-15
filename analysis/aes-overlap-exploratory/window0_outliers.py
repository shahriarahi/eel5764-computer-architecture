"""List probe walks 20 or more cycles above their set's median (read-only).

Shows the cold-start outliers of window 0 (sets 0, 144 and 145 in the
partitioned and defended runs) discussed in the paper's Part 3 robustness
paragraph. Run from experiments/aes-leakage:
    python3 -B ../../analysis/aes-overlap-exploratory/window0_outliers.py
"""
import sys
import numpy as np
sys.path.insert(0, "analysis")
import leak_followup as lf
for nm in ("e3-od8-s1-n2000", "e3-od8-s2-n2000", "e3-od1-s1-n2000", "e3-od1-s2-n2000",
           "e2-oc1-s1-n2000", "e2-ow1-s1-n2000", "e1-c8-s1-n500", "e1-w8-s1-n500"):
    r = lf.load_run("runs/" + nm, need_line_map=False)
    X = r["X"].astype(np.int64)
    d = X - np.median(X, axis=0).astype(np.int64)
    big = np.argwhere(d >= 20)
    print(nm, "outliers>=20:", len(big), "windows:", sorted(set(big[:, 0].tolist())), "sets:", sorted(set(big[:, 1].tolist())), "max", int(d.max()))
