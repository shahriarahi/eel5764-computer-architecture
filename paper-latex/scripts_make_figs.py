"""Build Fig. 1 (proposal metric: max-set SNR vs null, and hit-only effect) and
Fig. 4 (overlap-schedule leak vs distinct round-1 table lines) for the paper.
Reads stored results only. Run from the project root with WSL python3."""
import csv, json, statistics as st, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(sys.argv[1])
OUT = ROOT / "paper-latex" / "figures"
SW = ROOT / "results" / "updated run" / "sweep-v3"
PW = ROOT / "analysis" / "aes-overlap-exploratory" / "per_window"
SEEDS = ("5764a5e5", "5764a5e6", "5764a5e7")
GREY, BLUE, ORANGE, BAND = "#9a9a96", "#2a78d6", "#e8693a", "#e6e5e1"

plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e3e3e3", "grid.linewidth": 0.6,
                     "axes.axisbelow": True, "legend.frameon": False})

# ---------------- Fig. 1 ----------------
splits = [f"{a}/{16-a}" for a in range(1, 9)]
c_snr, t_snr, null95 = [], [], []
for a in range(1, 9):
    s = f"{a}-{16-a}"
    C = [json.load(open(SW / f"seed-{sd}" / f"UNPARTITIONED-A{a}" / "analysis.json")) for sd in SEEDS]
    T = [json.load(open(SW / f"seed-{sd}" / s / "analysis.json")) for sd in SEEDS]
    c_snr.append([x["observed_max_snr"] for x in C])
    t_snr.append([x["observed_max_snr"] for x in T])
    null95.append(st.mean([x["null_max_snr_95th"] for x in C + T]))
summ = list(csv.DictReader(open(SW / "summary_v3.csv")))
ce = [float(r["control_effect_per_line"]) for r in summ]
te = [float(r["treatment_effect_per_line"]) for r in summ]
lo = [float(r["treatment_effect_ci90_low"]) for r in summ]
hi = [float(r["treatment_effect_ci90_high"]) for r in summ]

x = list(range(8))
fig, (a1, a2) = plt.subplots(2, 1, figsize=(3.45, 3.9), sharex=True)
a1.fill_between(x, [0] * 8, null95, color=BAND, label="Null 95th percentile")
for vals, col, mk, lab, dx in ((c_snr, GREY, "o", "Unpartitioned control", -0.08),
                               (t_snr, BLUE, "s", "Way-partitioned", 0.08)):
    m = [st.mean(v) for v in vals]
    a1.plot([i + dx for i in x], m, color=col, marker=mk, ms=4, lw=1.4, label=lab)
    for i, v in enumerate(vals):
        a1.vlines(i + dx, min(v), max(v), color=col, lw=0.8)
a1.set_ylabel("Max-set SNR")
a1.set_ylim(0, 2.0)
a1.legend(loc="upper left", fontsize=7)
a1.set_title("(a) Max-set SNR (proposal metric)", fontsize=8, loc="left")

a2.axhspan(-0.02, 0.02, color=BAND)
a2.text(-0.3, 0.03, "±0.02 equivalence margin", ha="left", va="bottom", fontsize=6.5, color="#555")
a2.plot(x, ce, color=GREY, marker="o", ms=4, lw=1.4, label="Unpartitioned control")
a2.errorbar(x, te, yerr=[[t - l for t, l in zip(te, lo)], [h - t for t, h in zip(te, hi)]],
            color=BLUE, marker="s", ms=4, lw=1.4, capsize=2, label="Way-partitioned (90% CI)")
a2.set_ylabel("Hit-only leak\n(cycles per probed line)")
a2.set_ylim(-0.05, 0.45)
a2.set_xticks(x, splits)
a2.set_xlabel("Monitor/AES ways")
a2.set_title("(b) Hit-only leak (bars: 90% CI)", fontsize=8, loc="left")
fig.tight_layout(h_pad=0.6)
fig.savefig(OUT / "fig1.png", dpi=300)
print("fig1 null95:", [round(v, 3) for v in null95])

# ---------------- Fig. 4 ----------------
def load(arm):
    xs, ys = [], []
    for s in ("s1", "s2"):
        rows = list(csv.DictReader(open(PW / f"{arm}-{s}-n2000.csv")))[1:]  # drop start-up window 0
        xs += [int(r["distinct_lines_r1_p_xor_k"]) for r in rows]
        ys += [float(r["excess_cycles"]) for r in rows]
    return xs, ys

fig, ax = plt.subplots(figsize=(3.45, 2.3))
report = {}
for arm, col, mk, lab, dx in (("e2-oc8", GREY, "o", "Unpartitioned", -0.12),
                              ("e2-ow8", BLUE, "s", "8/8 way partition", 0.0),
                              ("e3-od8", ORANGE, "D", "8/8 full defense", 0.12)):
    xs, ys = load(arm)
    ks = sorted(set(xs))
    ms, ses, ns = [], [], []
    for k in ks:
        v = [y for xx, y in zip(xs, ys) if xx == k]
        ns.append(len(v)); ms.append(st.mean(v))
        ses.append(st.stdev(v) / len(v) ** 0.5 if len(v) > 1 else 0)
    keep = [i for i, n in enumerate(ns) if n >= 10]
    ax.errorbar([ks[i] + dx for i in keep], [ms[i] for i in keep], yerr=[ses[i] for i in keep],
                color=col, marker=mk, ms=3.5, lw=1.3, capsize=1.5, label=lab)
    report[arm] = list(zip(ks, ns, [round(m, 2) for m in ms]))
ax.set_xlabel("Distinct round-1 table lines (key-dependent count)")
ax.set_ylabel("Summed excess walk\nlatency (cycles)")
ax.legend(loc="lower right", fontsize=7)
fig.tight_layout()
fig.savefig(OUT / "fig4.png", dpi=300)
for k, v in report.items():
    print(k, v)
