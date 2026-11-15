"""Sensitivity check for temporal dependence: circular-shift null for the max-set SNR
and the hit-only statistic, using the stored probe matrices of the 48 matched runs.
Rotating the 64-label schedule preserves the order and autocorrelation of the intervals,
so it does not assume exchangeable intervals. 64 rotations -> smallest p = 1/64."""
import json, re, sys
from pathlib import Path
import numpy as np

ROOT = Path(sys.argv[1])
SW = ROOT / "results" / "updated run" / "sweep-v3"
hdr = (ROOT / "workloads" / "contention_common.h").read_text()
body = re.search(r"contention_activity_labels\[[^\]]*\]\s*=\s*\{([^}]*)\}", hdr).group(1)
labels = np.array([int(x) for x in re.findall(r"\d", body)])
assert labels.size == 64 and labels.sum() == 32
rots = [np.roll(labels, k) for k in range(64)]
same = [k for k in range(1, 64) if (rots[k] == labels).all()]
assert not same, same
rec = np.dtype([("ts", "<u8"), ("lat", "<u4"), ("iv", "<u2"), ("set", "<u2")])


def maxset(M, lab):
    a, i = M[lab == 1], M[lab == 0]
    va, vi = a.var(axis=0, ddof=1), i.var(axis=0, ddof=1)
    pooled = (31 * va + 31 * vi) / 62
    d = np.abs(a.mean(0) - i.mean(0))
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(pooled == 0, np.where(d == 0, 0.0, np.inf), d / np.sqrt(pooled))
    return s.max()


def hitonly(M, lab, floor):
    means = np.array([row[row <= floor + 20].mean() for row in M])
    a, i = means[lab == 1], means[lab == 0]
    pooled = (31 * a.var(ddof=1) + 31 * i.var(ddof=1)) / 62
    return abs(a.mean() - i.mean()) / np.sqrt(pooled)


out = []
for seed in ("5764a5e5", "5764a5e6", "5764a5e7"):
    for a in range(1, 9):
        for arm, d in (("control", f"UNPARTITIONED-A{a}"), ("partitioned", f"{a}-{16 - a}")):
            run = SW / f"seed-{seed}" / d
            r = np.fromfile(run / "probes.bin", dtype=rec)
            assert (r["iv"] == np.repeat(np.arange(64), 256)).all()
            M = r["lat"].astype(float).reshape(64, 256)
            M = M[:, M.var(axis=0) > 0]           # constant sets excluded, as in the stored analysis
            aj = json.loads((run / "analysis.json").read_text())
            obs = maxset(M, labels)
            assert abs(obs - aj["observed_max_snr"]) < 1e-9, (run, obs, aj["observed_max_snr"])
            floor = aj["hit_only_walk_floor_cycles"]
            ho = [hitonly(M, rr, floor) for rr in rots]
            ms = [maxset(M, rr) for rr in rots]
            p_ms = sum(v >= ms[0] for v in ms) / 64
            p_ho = sum(v >= ho[0] for v in ho) / 64
            out.append((seed, a, arm, round(obs, 3), p_ms, p_ho))
            print(seed, f"A={a}", arm, f"maxSNR={obs:.3f}", f"p_shift_maxset={p_ms:.4f}", f"p_shift_hit={p_ho:.4f}")

for arm in ("control", "partitioned"):
    ps = [o[4] for o in out if o[2] == arm]
    ph = [o[5] for o in out if o[2] == arm]
    print(arm, "max-set: runs at p=1/64:", sum(p == 1 / 64 for p in ps), "/24; largest p:", max(ps),
          "| hit-only: at 1/64:", sum(p == 1 / 64 for p in ph), "/24; largest p:", max(ph))
