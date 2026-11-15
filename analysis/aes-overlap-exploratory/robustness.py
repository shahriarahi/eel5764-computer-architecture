"""Robustness of the overlap-schedule correlations to outlier windows (read-only).

Run from experiments/aes-leakage:
    python3 -B ../../analysis/aes-overlap-exploratory/robustness.py OUT.json oc8 ow8 fw8
    python3 -B ../../analysis/aes-overlap-exploratory/robustness.py OUT.json oc1 ow1
The first call reproduces robust_8way.json (paper Table X), the second
robust_1way.json. With no arm arguments the 1-way arms are used.
"""
import json
import math
import sys

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, "analysis")
import leak_followup as lf          # noqa: E402

OUT = sys.argv[1]
ARMS = tuple(sys.argv[2:]) or ("oc1", "ow1")
out = {}


def ols(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    xm = x.mean(); sxx = ((x - xm) ** 2).sum()
    b = ((x - xm) * (y - y.mean())).sum() / sxx
    resid = y - (y.mean() + b * (x - xm))
    return float(b), float(math.sqrt((resid ** 2).sum() / (len(x) - 2) / sxx)), float(resid.std())


for arm in ARMS:
    for seed in ("s1", "s2"):
        nm = "e2-%s-%s-n2000" % (arm, seed)
        r = lf.load_run("runs/" + nm, need_line_map=False)
        X = r["X"].astype(np.int64)
        base = np.median(X, axis=0).astype(np.int64)
        d = X - base
        exc = d.sum(1).astype(float)
        c = lf.distinct_line_counts(r)["lines_round1_p_xor_k" if arm != "fw8" else "lines_all_rounds"]
        # windows containing an outlier delay (>= 20 cycles above the set median)
        big = (d >= 20)
        out_w = big.any(1)
        where_sets = sorted(set(np.argwhere(big)[:, 1].tolist()))
        keep = ~out_w
        pear_all = float(np.corrcoef(c, exc)[0, 1])
        sp_all = float(spearmanr(c, exc).statistic)
        pear_keep = float(np.corrcoef(c[keep], exc[keep])[0, 1])
        sp_keep = float(spearmanr(c[keep], exc[keep]).statistic)
        b_all, se_all, sd_all = ols(c, exc)
        b_keep, se_keep, sd_keep = ols(c[keep], exc[keep])
        out[nm] = {
            "outlier_records_ge20": int(big.sum()),
            "outlier_windows": int(out_w.sum()),
            "outlier_windows_idx_first": np.flatnonzero(out_w)[:10].tolist(),
            "outlier_sets": where_sets[:20],
            "max_delay": int(d.max()),
            "pearson_all": pear_all, "spearman_all": sp_all,
            "pearson_without_outlier_windows": pear_keep, "spearman_without_outlier_windows": sp_keep,
            "slope_all": b_all, "slope_se_all": se_all, "resid_sd_all": sd_all,
            "slope_clean": b_keep, "slope_se_clean": se_keep, "resid_sd_clean": sd_keep,
            "windows_kept": int(keep.sum()),
        }
json.dump(out, open(OUT, "w"), indent=1)
print("wrote", OUT)
