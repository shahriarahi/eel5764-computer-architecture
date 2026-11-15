# Replicating "Evaluating LLC Way Partitioning as a Defense Against Simulated Cross-Core AES Cache Contention"

EEL 5764 Computer Architecture, Fall 2026, Group 18.
Paper: [`paper/LLC_Way_partitioning_Group_18_EEL_5764.pdf`](paper/LLC_Way_partitioning_Group_18_EEL_5764.pdf).
Accepted proposal: [`paper/Group18_EEL5764_Project_Proposal.pdf`](paper/Group18_EEL5764_Project_Proposal.pdf).

Everything in this project runs in the gem5 simulator (v25.1.0.1, RISC-V,
syscall-emulation mode). The AES key and plaintexts are public test inputs, and
no result is a hardware measurement.

This guide walks through the project in the order we did it:

| Step | Question | Paper | Result to reproduce |
|---|---|---|---|
| [0](#step-0-set-up-the-machine-and-the-clone) | Set up the machine and the clone | — | all 335 tests pass |
| [1](#step-1-build-gem5-with-the-partition-extension) | Build gem5 with per-core partition IDs | §III-A | the stored run reproduces byte for byte |
| [2](#step-2-does-way-partitioning-work) | Does way partitioning actually confine each core to its ways? | §III-A, §IV-A | 8/8 splits disjoint, 0 violations |
| [3](#step-3-part-1--does-way-partitioning-defend) | Part 1: does way partitioning hide AES activity? | §IV | No. All 8 allocations still leak; no collapse point |
| [4](#step-4-part-2--why-not-the-shared-crossbar) | Part 2: what carries the surviving signal? | §V | the shared crossbar request layer (outcome "partial") |
| [5](#step-5-part-2--the-full-defense) | Part 2: what closes it? | §VI | way partitions + request time slots + per-domain LLC response queues: byte-identical probes, about 6% AES cost |
| [6](#step-6-part-3--what-aes-data-leaks) | Part 3: what does the signal reveal about AES's data? | §VII | the key-informed signal and which defenses remove it |
| [7](#step-7-rebuild-the-figures-and-the-paper) | Rebuild the figures and the PDF | — | figures rebuild byte-identical |

Every stored raw run is in this repository. So you can **re-analyze** every
number in minutes without gem5, or **re-simulate** any step (hours). Each step
below gives both.

---

## How to read "byte-identical" in this guide

gem5 is deterministic. The same build, inputs and command give the same output
files. We used this as our main check: after every change to gem5 we re-ran a
stored case and required the monitor's probe log, `probes.bin`, to match
**byte for byte**.

There is one catch you must know before you re-simulate. The configs pass
**absolute paths** into the simulated programs: the workload path as `argv[0]`
and the probe file path as an argument. Their **lengths** shift the simulated
stack, and with it the timing. The contents of the paths do not matter.
The original runs used a project root of exactly **67 characters**
(`/mnt/c/Users/shahr/OneDrive/Documents/Fall 26/Computer Architecture`).

* If your clone's absolute path is also **67 characters** and you write results
  into folders whose names have the same length as the stored ones, your
  re-runs reproduce the stored `probes.bin` byte for byte. We tested this on
  2026-11-15 from a different 67-character path: the stored
  `sweep-v3/seed-5764a5e5/UNPARTITIONED-A8` run reproduced exactly.
* If the lengths differ, your runs are still valid experiments. Small timing
  values will differ, so compare the **statistics and verdicts**, not the bytes.

Step 0 shows how to make a 67-character clone path.

---

## Step 0: set up the machine and the clone

**Machine.** Linux, or Windows 11 with WSL2. We used WSL2 Ubuntu 26.04 with 20
threads, 15 GiB RAM, GCC 15.2 and Python 3.14.4. Each gem5 build needs about 6 GB
of disk, and the full project uses up to six builds (Step 1).

**Packages** (Ubuntu):

```bash
sudo apt-get update
sudo apt-get install -y build-essential git scons python3-dev m4 zlib1g-dev \
  libprotobuf-dev protobuf-compiler libgoogle-perftools-dev libboost-all-dev \
  pkg-config libhdf5-serial-dev libpng-dev libelf-dev \
  python3-numpy python3-matplotlib python3-scipy gcc-riscv64-linux-gnu qemu-user
```

You need `gcc-riscv64-linux-gnu` and `qemu-user` only to rebuild the workloads
and for some Part 3 tests, which skip with a message if a tool is missing. **Do
not rebuild the workloads to replicate**: the exact binaries used for every
stored result are committed, and a different cross-compiler gives different
binaries.

**Clone.** Put the clone on the Linux file system (for example under `~`), not
under `/mnt/c/...`, where it would be slow. This makes a clone path of exactly
67 characters:

```bash
BASE=$HOME/g18-
R=$BASE$(printf 'x%.0s' $(seq 1 $((67 - ${#BASE}))))
git clone --branch Final_run https://github.com/shahriarahi/eel5764-computer-architecture.git "$R"
cd "$R" && echo "${#R}"      # must print 67
```

Every command below assumes `$R` is the repository root. Set it again in each
new shell: `R=$(pwd)` from the root.

**Check the clone: run all six test suites** (no gem5 needed, about 1 minute):

```bash
export PYTHONDONTWRITEBYTECODE=1
cd "$R" && python3 -B -m unittest discover -s tests -t .                        # 70 tests
for d in tdma quiet-control-20261016 causal-trace-20261016 respq-defense-20261018; do
  (cd "$R/experiments/$d" && python3 -B -m unittest discover -p 'test_*.py')   # 10, 5, 64, 13
done
(cd "$R/experiments/aes-leakage" && python3 -B -m unittest discover -s tests -t .)  # 173
```

All 335 tests passed on this branch on 2026-11-15.

---

## Step 1: build gem5 with the partition extension

**Why an extension is needed.** gem5's `WayPartitioningPolicy` reads a partition
ID from each memory request, but stock RISC-V requests carry none. Every request
would land in partition 0, and the two cores would share one allocation instead
of being isolated. [`gem5_ext/`](gem5_ext/) adds a `RequestorPartitionManager`
that maps cpu0 to partition 0 and cpu1 to partition 1. It also records the
checks the paper reports: physical-set mapping, unmapped requests,
address-partition conflicts and blocks outside each partition's ways. It is
compiled into gem5 from outside the source tree with `EXTRAS=`, so the gem5
source itself stays unmodified.

**Build the base tree** (about 11 to 13 minutes at `-j14`):

```bash
mkdir -p ~/eel5764 && cd ~/eel5764
git clone --depth 1 --branch v25.1.0.1 https://github.com/gem5/gem5.git gem5
git -C gem5 rev-parse HEAD        # c8222cc67a399bfc01e8658dd14b30d5bfd634f9
ln -sfn "$R/gem5_ext" ~/eel5764/gem5_ext   # the folder name must stay gem5_ext
cd ~/eel5764/gem5 && scons build/RISCV/gem5.opt -j14 EXTRAS=$HOME/eel5764/gem5_ext
```

* With 15 GiB of RAM, do not go above `-j14`. A killed build means out of memory.
* "GCC 15.2.0 is not officially supported" and "capstone.h not found" are
  harmless warnings. gem5 officially supports GCC 11 to 14.2.
* Build `gem5.opt`, not `gem5.fast`. Part 3 uses `--debug-flags`.
* The runners expect gem5 at exactly `~/eel5764/<tree>/build/RISCV/gem5.opt`.

**Check that the extension is compiled in:**

```bash
printf 'from m5.objects import RequestorPartitionManager as R\nprint("extension OK:", R.type)\n' > ~/check_ext.py
~/eel5764/gem5/build/RISCV/gem5.opt -q ~/check_ext.py     # extension OK: RequestorPartitionManager
```

**Guard: reproduce one stored run** (about 1 minute). This is the test from
"How to read byte-identical" above. `guard-01` has the same length as
`sweep-v3`, and the output directory has the stored run's length (139
characters with a 67-character root):

```bash
cd "$R"
OUT="$R/results/updated run/guard-01/seed-5764a5e5/.UNPARTITIONED-A8.tmp.000001"
mkdir -p "$(dirname "$OUT")"
~/eel5764/gem5/build/RISCV/gem5.opt -r -e -d "$OUT" configs/run_contention.py --split off \
  --l1d-size 4KiB --monitor-ways 8 --workload-seed 1466213861 --monitor-sink file --monitor-variant v3
sha256sum "$OUT/probes.bin"
# 0ee71c2389afbabf2bb74393dd3b9c2a081c3c6f10ecbacb322a1c239a89848e
rm -rf "$R/results/updated run/guard-01"
```

Always pass `-r -e`. Without them gem5 does not write `simout.txt`, and every
analysis reads it.

**The other gem5 trees.** The defense steps change gem5 itself, so each one has
its own tree. Build each tree only when you reach its step. All trees start at
the same commit, and each later patch already contains the earlier ones:

| Tree (path is fixed in the runners) | Needed for | Create it (from `~/eel5764`) | `EXTRAS=` |
|---|---|---|---|
| `gem5` | Steps 1 to 4 | the clone above | `~/eel5764/gem5_ext` |
| `gem5-timeslot` | Steps 5a and 5b | `git -C gem5 worktree add --detach ../gem5-timeslot c8222cc`, then in it `git apply $R/experiments/tdma/gem5-timeslot.patch` | `~/eel5764/gem5_ext` |
| `gem5-causal` | Step 5c | the same with `$R/experiments/causal-trace-20261016/gem5-causal.patch` | `~/eel5764/gem5_ext` |
| `gem5-respq` | Step 5d | the same with `$R/experiments/respq-defense-20261018/gem5-respq.patch` | `~/eel5764/gem5_ext` |
| `gem5-leak` | Step 6, phases B to E2 | `git -C gem5 worktree add --detach ../gem5-leak c8222cc` (no patch) | `~/eel5764/leak-ext/gem5_ext` (below) |
| `gem5-leak-def` | Step 6, phase E3 | `git -C gem5 worktree add --detach ../gem5-leak-def c8222cc`, then `git apply $R/experiments/respq-defense-20261018/gem5-respq.patch` (15 files) | `~/eel5764/leak-ext/gem5_ext` |

Part 3 uses its own copy of the extension, which also records which AES table
lines the LLC fills:

```bash
mkdir -p ~/eel5764/leak-ext && ln -sfn "$R/experiments/aes-leakage/gem5_ext" ~/eel5764/leak-ext/gem5_ext
```

Build each tree from inside it:
`cd ~/eel5764/<tree> && scons build/RISCV/gem5.opt -j14 EXTRAS=<path from the table>`.
Our `gem5.opt` SHA-256 prefixes were `c259c12e` (gem5), `5a540aed` (timeslot),
`2428f123` (causal) and `66c30701` (respq). Another host compiler gives another
hash, so compare outputs, not executables.

---

## Step 2: does way partitioning work?

Before asking whether partitioning *defends*, we checked that it *isolates*:
each core must keep its cache blocks only in its own ways. This sweep uses two
harmless kernels: `randacc` (random access, 128 KiB, core 0) and `stream`
(core 1). It runs every split from 1/15 to 8/8 plus an unpartitioned control.

**Re-analyze the stored runs** (seconds). This rewrites `results/summary.csv`
and `results/figures/`; `git restore results/` puts the stored files back.

```bash
cd "$R" && python3 analysis/analyze.py --require-all && git diff --quiet -- results/summary.csv && echo "summary.csv IDENTICAL"
```

**Re-simulate** (9 gem5 processes, about 30 seconds). `run_sweep.sh` **deletes
and rewrites** `results/<split>/`. Git keeps the stored copy, so you can compare
and then restore it:

```bash
cd "$R"
bash scripts/run_sweep.sh                 # prints "OK split=... end_tick=5000000000" nine times
python3 analysis/analyze.py --require-all
for s in UNPARTITIONED 1-15 2-14 3-13 4-12 5-11 6-10 7-9 8-8; do
  n=$(diff <(git show "HEAD:results/$s/stats.txt" | grep -v '^host') <(grep -v '^host' "results/$s/stats.txt") | grep -c '^<')
  echo "$s: $n stored lines changed"      # expect 0
done
git diff --quiet -- results/summary.csv && echo "summary.csv IDENTICAL"
git restore results/                      # put the stored files back
```

Expected output of `analyze.py` (we re-ran this on 2026-11-15 and every value matched):

```
UNPARTITIONED  ipc0=0.239680 ipc1=0.025063 mr0=0.026675 mr1=1.000000  viol=   shared_ways=16 unmapped=0 conflicts=0  PASS sharing observed
         1-15  ipc0=0.066524 ipc1=0.023735 mr0=0.958203 mr1=1.000000  viol= 0 shared_ways= 0 unmapped=0 conflicts=0  PASS disjoint
         ...
          8-8  ipc0=0.259680 ipc1=0.025173 mr0=0.000000 mr1=1.000000  viol= 0 shared_ways= 0 unmapped=0 conflicts=0  PASS disjoint
```

What must hold: `viol= 0`, `unmapped=0` and `conflicts=0` on every partitioned
split, and `shared_ways=16` on `UNPARTITIONED`. The last one shows that the
control really shares the cache, so the comparison means something.

Your new `stats.txt` files have four extra statistics per dump, all zero:
`system.llc.partitioning_manager.probe*`. The extension gained these
set-mapping checks for the contention study after this sweep was recorded. That
is why the loop above counts only *stored* lines that changed (`^<`). Lines
starting with `host` are host timing and always differ.

---

## Step 3: Part 1, does way partitioning defend?

**Design (paper §III).** Core 0 runs a Prime+Probe-style monitor whose depth `A`
(lines per LLC set) equals its allocation. Core 1 runs T-table AES-128 with a
public key. Each run has 64 intervals of 2,000,000 cycles: 32 with AES active
and 32 idle, in a fixed, non-alternating order. For each of three public seeds
(`0x5764A5E5`, `0x5764A5E6`, `0x5764A5E7`) and `A = 1..8`, an unpartitioned
control with an `A`-line monitor is paired with the `A/(16-A)` partition: 48
matched runs, plus 2 unpartitioned `A = 16` diagnostics, for 50 gem5 processes.
The L1D is 4 KiB so that the AES tables reach the LLC.

**Decision rule** (fixed before the data, in
[`docs/PREREGISTRATION_V2_20261011.md`](docs/PREREGISTRATION_V2_20261011.md)):
per run, the maximum over 256 sets of |active mean - idle mean| / pooled SD,
tested against 10,000 shuffled labelings. Then Fisher's method across the
3 seeds and Holm correction over the 8 allocations. A **stable collapse point**
is the first allocation at which the partition is no longer significant and
stays non-significant for every larger allocation. A hit-only statistic and a
self-eviction gate are added as robustness checks.

**Re-analyze from the raw probe logs** (about 5 minutes). Two stages: per run,
`analyze_contention.py` reads `probes.bin` and `stats.txt` and writes
`analysis.json`; then `summarize_sweep_v3.py` applies the decision rule to all
runs. Both write into the folder they read, so work on a copy:

```bash
cd "$R"
cp -r "results/updated run/sweep-v3" ~/sweep-v3-copy
find ~/sweep-v3-copy -name analysis.json -delete        # recompute them from the raw data
for d in ~/sweep-v3-copy/seed-*/* ~/sweep-v3-copy/diagnostics/seed-*/*; do
  python3 -B analysis/analyze_contention.py --results "$d" --statistic max-set > /dev/null
done
python3 -B analysis/summarize_sweep_v3.py --results-root ~/sweep-v3-copy
cmp ~/sweep-v3-copy/summary_v3.csv "results/updated run/sweep-v3/summary_v3.csv" && echo IDENTICAL
```

Output (we re-ran this on 2026-11-15; all 50 `analysis.json` files and all
three summary files came out identical):

```
1-15  distinguishable  gate=3/3 (orig 3/3) trt holm ms=1.2e-05 ho=6.6e-09 eff +0.347->+0.346 [+0.335,+0.358] ret=1.00
2-14  distinguishable  gate=3/3 (orig 3/3) trt holm ms=3.7e-07 ho=6.6e-09 eff +0.292->+0.224 [+0.216,+0.232] ret=0.77
...
8-8   distinguishable  gate=3/3 (orig 3/3) trt holm ms=6.6e-09 ho=6.6e-09 eff +0.401->+0.279 [+0.275,+0.284] ret=0.70
stable_collapse_point=None
stable_equivalence_point=None
```

`gate` is the self-eviction gate (pairs passing), `ms` and `ho` are the
Holm-adjusted p-values of the partitioned runs for the max-set and hit-only
statistics, `eff` is the hit-only leak (control -> partitioned, cycles per
probed line, with the 90% interval), and `ret` is the fraction retained.

**Re-simulate** (50 gem5 processes, about 45 minutes). `sweep-r3` has the same
length as `sweep-v3`:

```bash
cd "$R"
python3 scripts/run_repeated_contention_sweep_v3.py --results-root "results/updated run/sweep-r3"
# the runner analyzes each run and then calls summarize_sweep_v3.py itself
for f in "results/updated run/sweep-v3"/seed-*/*/probes.bin; do
  cmp -s "$f" "${f/sweep-v3/sweep-r3}" || echo "DIFFERS: $f"
done                                       # no output = all 48 matched runs byte-identical
```

**Expected result** (paper Tables III and V; three-seed means):

| Split | Control SNR | Partitioned SNR | Null 95th | Hit-only control | Hit-only partitioned | Retained |
|---|---|---|---|---|---|---|
| 1/15 | 0.696 | 0.713 | 0.644 | 0.347 | 0.346 | 100% |
| 2/14 | 0.857 | 0.870 | 0.741 | 0.292 | 0.224 | 77% |
| 3/13 | 1.058 | 1.005 | 0.784 | 0.338 | 0.287 | 85% |
| 4/12 | 1.149 | 1.120 | 0.839 | 0.362 | 0.254 | 70% |
| 5/11 | 1.415 | 1.226 | 0.864 | 0.383 | 0.302 | 79% |
| 6/10 | 1.531 | 1.393 | 0.873 | 0.391 | 0.294 | 75% |
| 7/9 | 1.563 | 1.536 | 0.884 | 0.392 | 0.284 | 72% |
| 8/8 | 1.816 | 1.570 | 0.893 | 0.401 | 0.279 | 70% |

All 24 controls and all 24 partitioned runs are individually significant, all 8
allocations stay distinguishable after Holm correction, and
`stable_collapse_point` is `None`. All 24 self-eviction gates pass, all 50 runs
pass the set-mapping check (constant rotation 130), and every partitioned run
has zero blocks outside its ways. Partitioning costs the monitor at most 0.029%
IPC. The A = 16 diagnostics show what a real eviction channel looks like: max-set
SNR 41.2. **Verdict: way partitioning is enforced exactly and nearly free, but it
does not hide AES activity at any allocation.**

**Temporal-order sensitivity check** (post hoc, paper §IV-B, about 1 minute):

```bash
cd "$R" && python3 -B analysis/circular_shift_sensitivity_20261114.py "$R" | tail -2
# control max-set: runs at p=1/64: 21 /24; largest p: 0.0625 | hit-only: at 1/64: 24 /24; largest p: 0.015625
# partitioned max-set: runs at p=1/64: 20 /24; largest p: 0.0625 | hit-only: at 1/64: 24 /24; largest p: 0.015625
```

---

## Step 4: Part 2, why not? The shared crossbar

Control probes almost never miss, so the surviving signal is a **delay on LLC
hits**. Way masks partition capacity, not the path into the LLC. Both L1s send
every LLC request through one shared request layer of the L2 crossbar. The
preregistered hypothesis
([`docs/PREREGISTRATION_MECHANISM_20261014.md`](docs/PREREGISTRATION_MECHANISM_20261014.md))
is that the signal is queueing in that layer. The test reruns 1/15 and 8/8 as
matched pairs for three seeds under four crossbar settings: default, 128 B wide,
2 GHz, and near-ideal. That is 48 processes in `mech-std`, `mech-wid`,
`mech-clk` and `mech-ide`.

**Re-analyze** (about 1 minute):

```bash
cd "$R" && python3 -B analysis/summarize_mechanism.py --out ~/mech-summary-copy
diff -rq ~/mech-summary-copy "results/updated run/mech-summary"   # only mechanism.pdf differs (PDF timestamp)
```

The last lines must read `P1 True P2 True {1: 1.0, 8: 1.0} P3 False` and
`outcome: partial`.

**Re-simulate** (48 processes, about 41 minutes). The runner writes the fixed
roots `mech-<setting>` and refuses to overwrite them, so move the stored roots
aside first:

```bash
cd "$R"
python3 scripts/run_mechanism.py --list-plan
for s in std wid clk ide; do mv "results/updated run/mech-$s" "results/updated run/mech-$s.stored"; done
python3 scripts/run_mechanism.py
python3 -B analysis/summarize_mechanism.py --out ~/mech-summary-rerun
```

**Expected result** (paper Table VI, hit-only leak in cycles per probed line):

| Crossbar | Utilization 1/15 | Leak 1/15 | Utilization 8/8 | Leak 8/8 |
|---|---|---|---|---|
| Default (32 B, 1 GHz) | 5.5% | +0.346 | 6.9% | +0.279 |
| Wider (128 B) | 4.4% | +0.211 | 5.6% | +0.245 |
| 2 GHz clock | 2.4% | +0.045 | 3.0% | +0.114 |
| Near-ideal | 0.6% | +0.000 | 0.7% | +0.033 |

The leak falls monotonically with utilization (Spearman rho = 1.0). The
near-ideal crossbar removes it at 1/15 but leaves +0.033 at 8/8, so the
preregistered outcome is **partial**. The residual arrives in steps of one LLC
clock cycle, which points at the LLC's own single request and response path.
Figures: `python3 analysis/plot_mechanism_figures.py` writes
`results/updated run/mech-figures/`.

---

## Step 5: Part 2, the full defense

We kept the way partition and added two mechanisms, each in its own experiment
folder with a design document, a preregistration, a gem5 patch, runners, tests
and a `RESULTS.md`. Monitor, workloads, seeds, labels and decision rule stay
unchanged.

**Rules for every runner in this step:**

* Run each command **from inside its experiment folder**. This matters most in
  `experiments/tdma`: some Python installs ship a package called `validate` that
  would shadow the folder's own `validate.py`.
* `--baseline-root "$R"` is the repository root.
* Each runner writes fixed 8-character result roots under `results/updated run/`
  and refuses to overwrite them. To re-simulate a step, first move its stored
  roots aside with the helper below. The new roots then have the same length,
  so you can `cmp` each new `probes.bin` against the stored one. To undo:
  `rm -rf X && mv X.stored X`.

  ```bash
  aside() { for r in "$@"; do mv "$R/results/updated run/$r" "$R/results/updated run/$r.stored"; done; }
  ```
* Output JSON files are opened for exclusive creation, so give every `--out` a
  new file name.
* Each experiment's `preserve.py`, and the preservation line of
  `experiments/tdma/verify_results.py`, check hashes of files in our original
  workspace. They report failures on this branch **by design** and are not
  needed for replication.

### 5a. Request time slots (tree `gem5-timeslot`; folder `experiments/tdma`)

This time-multiplexes the shared crossbar request layer. Each core owns
alternating 4 ns slots of an 8 ns frame and may launch one LLC request per slot.
Result roots: `tdma-gd0` (guard), `tdma-off`, `tdma-way`, `tdma-onx`.

```bash
cd "$R/experiments/tdma"
# re-analyze the stored runs (seconds):
python3 -B summarize.py --baseline-root "$R" --out summary-rerun && diff -r summary-rerun summary-final && echo IDENTICAL
rm -rf summary-rerun
# re-simulate:
python3 -B run_pilot.py --baseline-root "$R" --phase guard --list-plan     # see the runs first
aside tdma-gd0 tdma-off tdma-way tdma-onx
python3 -B run_pilot.py --baseline-root "$R" --phase guard       # slots disabled must reproduce the original runs
python3 -B run_pilot.py --baseline-root "$R" --phase pilot
python3 -B run_pilot.py --baseline-root "$R" --phase remaining
python3 -B summarize.py --baseline-root "$R" --out summary-rerun --wait-seconds 1200
```

Compare `summary-rerun/summary.json` with the stored `summary-final/summary.json`.
Expected (paper §VI-A): the hit-only leak falls from 0.346 to 0.040 at 1/15 and
from 0.279 to 0.004 at 8/8. The hit-only test **still detects** activity at both
(Holm p = 8.2e-10 and 2.8e-9), and the AES cost is about 6%. **Time slots alone
are not enough.**

### 5b. Quiet-victim control (tree `gem5-timeslot`; folder `experiments/quiet-control-20261016`)

A victim that runs no AES at all. It is the reference for the byte-identity
tests that follow. Result roots: `tdma-np0` (replay) and `tdma-nc0` (quiet).

```bash
cd "$R/experiments/quiet-control-20261016"
# re-simulate (skip these three lines to re-analyze the stored runs only):
aside tdma-np0 tdma-nc0
python3 -B run_control.py --baseline-root "$R" --phase replay
python3 -B run_control.py --baseline-root "$R" --phase quiet
# analyze: the script refuses to run while analysis/ exists, so move the stored one aside
mv analysis analysis.stored
python3 -B analyze_quiet.py --baseline-root "$R" && diff -r analysis analysis.stored && echo IDENTICAL
```

Expected: with the quiet victim the hit-only difference is about zero at 1 and
8 ways (Holm p = 1). This is what "no information" looks like for the monitor.

### 5c. Locating the residual: causal trace (tree `gem5-causal`; folder `experiments/causal-trace-20261016`)

Debug-only trace points follow each monitor request through the crossbar, the
LLC and its response queue. Result roots: `tdma-cd1` (trace off, must reproduce
`tdma-onx` byte for byte) and `tdma-ct3` (trace on).

```bash
cd "$R/experiments/causal-trace-20261016"
aside tdma-cd1
python3 -B run_cases.py --baseline-root "$R"            # trace off, about 3 minutes
python3 -B run_cases.py --baseline-root "$R" --trace    # trace on (tdma-ct3): up to 1.5 h and about 500 MB
python3 -B analyze.py "$R/results/updated run/tdma-ct3/seed-5764a5e5/1-15" --out analysis/A1-rerun.json
python3 -B analyze.py "$R/results/updated run/tdma-ct3/seed-5764a5e5/8-8"  --out analysis/A8-rerun.json
```

The trace logs are not in the repository because one file is 442 MB, over
GitHub's limit. See `results/updated run/LOCAL_ONLY_RESULTS.md`; the stored
analysis is in `analysis/A1.json`, `A8.json` and `summary.json`. Expected
(paper §VI-B): LLC service time is identical in active and idle intervals. A few
responses leave the LLC's **shared** response queue one tick late (40 active
versus 2 idle hits at 1/15, 268 versus 1 at 8/8). gem5's packet queue sends a
second packet that becomes ready on the same tick one tick later, and crossbar
clock alignment turns that 1 ps into a full nanosecond.

### 5d. Per-domain LLC response queues and the defense sweep (tree `gem5-respq`; folder `experiments/respq-defense-20261018`)

One LLC CPU-side response queue per security domain, so responses for different
cores never serialize inside the cache. The patch includes the time slots, so
this tree is the **full defense**: way partition + request slots + per-domain
response queues.

Re-analyze the stored runs (about a minute):

```bash
cd "$R/experiments/respq-defense-20261018"
# same JSON content? (ignores whitespace and the absolute view_root path each file records)
jsame() { python3 -c 'import json,sys; a,b=(json.load(open(p)) for p in sys.argv[1:]); [d.pop("view_root",None) for d in (a,b)]; print("SAME" if a==b else "DIFFERENT")' "$1" "$2"; }
python3 -B compare_arms.py --baseline-root "$R" --out analysis/outcome-rerun.json
#   PASS {"1-15": {"differing": 0, "baseline_differing": 1705}, "8-8": {"differing": 0, "baseline_differing": 1184}}
jsame analysis/outcome-rerun.json analysis/outcome.json
aside tdma-rsv      # summarize_sweep.py rebuilds this view root and refuses an existing one
python3 -B summarize_sweep.py --baseline-root "$R" --out analysis/sweep-rerun.json
#   proposal criterion: collapse point 1-15 -> PASS
#   byte identity: 24/24 -> PASS
jsame analysis/sweep-rerun.json analysis/sweep_outcome.json
```

We re-ran these on 2026-11-15: both printed `SAME`, and the rebuilt `tdma-rsv`
matched the stored one except `repeated_v3.pdf`, whose embedded timestamp
always changes.

Re-simulate:

```bash
cd "$R/experiments/respq-defense-20261018"
# endpoints: guards tdma-rga/rgq, defense tdma-rda/rdq, A = 1 and 8 (about 13 minutes)
aside tdma-rga tdma-rgq tdma-rda tdma-rdq
python3 -B run_respq.py --baseline-root "$R"
python3 -B compare_arms.py --baseline-root "$R" --out analysis/outcome-rerun2.json
# the sweep: 3 seeds x 8 allocations with the AES and the quiet victim (48 runs, about 13 minutes)
aside tdma-rsa tdma-rsq     # and tdma-rsv, if it is not already aside
python3 -B run_sweep.py --baseline-root "$R" --jobs 6
python3 -B summarize_sweep.py --baseline-root "$R" --out analysis/sweep-rerun2.json
```

Expected (paper Table VII), compared with the stored `analysis/outcome.json` and
`analysis/sweep_outcome.json`:

* With the AES victim and the quiet victim, the defended monitor's `probes.bin`
  is **byte-identical** (`differing_records: 0`) at every one of the 24
  seed-allocation cases. With request slots alone, the same comparison differs
  in 1,705 of 16,384 records at 1/15.
* Under the proposal's unchanged decision code (`analysis/summarize_sweep_v3.py`,
  applied to the stored controls plus the defended runs), every allocation is
  `indistinguishable`, and the stable collapse point is `1-15`.
* Cost against the matched controls: AES cycles per encryption +6.30% to +6.35%,
  monitor IPC -0.18%. The request slots cause all of it.

Figure: `python3 scripts/plot_defense_figure.py` writes
`results/updated run/defense-figures/fig_defense_paper.png`. It refuses to
overwrite, so move the stored file aside first.

---

## Step 6: Part 3, what AES data leaks

Parts 1 and 2 show *that* the monitor sees AES activity. Part 3 asks *what* the
signal carries. This is a **known-key leakage assessment**: the analysis is
given the fixed public key `f1e2d3c4b5a69788796a5b4c3d2e1f10`. For each byte it
compares three fixed hypotheses about which AES table line was touched:
`p XOR k` (key-informed), `p` alone (key-free), and a shuffled control. Nothing
guesses, ranks or recovers key bytes. Everything is in
[`experiments/aes-leakage/`](experiments/aes-leakage/): `README.md`,
`gem5_build.md`, the preregistrations (`PREREGISTRATION_DRAFT.md` with
deviations D0 to D4, and `PREREGISTRATION_OVERLAP.md`), the ledger
`progress.md`, the binaries in `build/`, the batch files and every run in
`runs/`.

Two schedules are used:

* **Window schedule (cache state).** The monitor primes, the victim performs one
  encryption, and the monitor probes. There is no concurrent traffic, so this
  measures the cache state an encryption leaves behind.
* **Overlap schedule (contention).** The probe pass starts 4,096 cycles before
  the encryption, so both run at the same time. A contention signal reveals how
  many distinct table lines were touched, not which ones. It is tested with a
  collision-count model.

**Launchers** (run from `experiments/aes-leakage`; they check every argument
and refuse an existing run name):

* `bash run_arm.sh NAME VARIANT BUILD SPLIT WAYS SEED [MODE]` runs one gem5 run.
  `DRY_RUN=1` only prints it. `MODE` is `plain` (tree `gem5-leak`), `guard` or
  `defense` (tree `gem5-leak-def`).
* `bash run_batch.sh FILE JOBS` runs a batch file in parallel.

The stored run names already exist. Re-run under new names **of the same
length**, for example by changing the leading `e` to `r`:

```bash
cd "$R/experiments/aes-leakage"
for b in e1-diff e1-full e2-main e2-explore e3-defense; do
  sed -E 's/^e([0-9])-/r\1-/' batches/$b.txt > batches/${b/e/r}.txt     # r1-diff.txt, ...
done
```

**Analysis commands** for a run `N` (all read-only on the run):

```bash
python3 -B analysis/aes_leak_analysis.py analyze --run-dir runs/N --nperm 20 --out-json runs/N.analysis.json --out-md runs/N.analysis.md
python3 -B analysis/leak_followup.py diff   --a runs/N_seed1 --b runs/N_seed2 --out-json runs/X.diff.json --out-md runs/X.diff.md
python3 -B analysis/leak_followup.py effect --run-dir runs/N --nperm 10000 --out-json runs/N.effect.json --out-md runs/N.effect.md
python3 -B analysis/leak_followup.py count  --run-dir runs/N --nperm 10000 --out-json runs/N.count.json --out-md runs/N.count.md
```

`analyze` must end with `RUN CHECKS: PASS`, and a partitioned run must also show
`way_isolation | PASS`. `diff` ends with `DIFF VERDICT: IDENTICAL` or
`DIFFERENT`. The stored `.analysis.md`, `.diff.md`, `.effect.md` and
`.count.md` next to each run in `runs/` are what you compare against.

**The phases, in order.** Each one starts only after the previous one passes.

| Phase | What | Command (new names) | Expected (stored result) |
|---|---|---|---|
| A | code and tests, no gem5 | `python3 -B -m unittest discover -s tests -t .` | 173 tests OK |
| B | build `gem5-leak` (about 13 min, Step 1 table) and guard it | the Step 1 guard of this guide, with `~/eel5764/gem5-leak/build/RISCV/gem5.opt` in place of the base tree (background: `gem5_build.md`) | `probes.bin` SHA-256 `0ee71c23...` |
| C | P0 smoke test, 20 windows | `bash run_arm.sh p0x-r1-scrub-n20 r1-scrub n20 off 16 1466213861`, then `analyze --run-dir runs/p0x-r1-scrub-n20` | `RUN CHECKS: PASS`. Our attempt 1 failed a deadline and is kept as `runs/p0-r1-scrub-n20`; the fix was deviation D0. Attempt 2 is `runs/p0b-r1-scrub-n20` |
| D | P1 positive control: 2,000 windows, unpartitioned, 16 monitor ways (11 min) | `bash run_arm.sh q1-r1-scrub-n2000 r1-scrub n2000 off 16 1466213861` (same length as the stored `p1-r1-scrub-n2000`), then `analyze --nperm 20` | `p_xor_k` significant on 16/16 bytes; `p_only` and shuffled on 0/16 |
| E1 | window schedule: differential arms (N = 500) and full AES (N = 2,000) | `bash run_batch.sh batches/r1-diff.txt 4` (9 min) and `bash run_batch.sh batches/r1-full.txt 2` (11 min), then `analyze`, `diff` and `effect` | all 8 seed-pair comparisons `IDENTICAL` (unpartitioned 8 and 1 ways, partitions 8/8 and 1/15); full AES with scrub: 16/16 round-1 and 16/16 last-round bytes, 17.35 cycles per probed line, trace recall and precision 1.000 |
| E2 | overlap schedule, round-1 victim, N = 2,000 | `bash run_batch.sh batches/r2-main.txt 4` (26 min); exploratory `batches/r2-explore.txt` (12 min); then `analyze`, `diff` and `count` | every arm `DIFFERENT` across seeds; key-informed collision count supported at **8 ways with and without** way partitioning (Pearson r 0.456/0.442 unpartitioned, 0.083/0.061 partitioned), not supported at 1 way |
| E3 | full defense in the overlap schedule | build `gem5-leak-def` (Step 1 table); guard `bash run_arm.sh p0y-r1-scrub-n20 r1-scrub n20 off 16 1466213861 guard`, then `diff --a runs/p0y-r1-scrub-n20 --b runs/p0b-r1-scrub-n20 --allow-same-seed` must be `IDENTICAL` (our guard: `runs/p0d-r1-scrub-n20`, verdict in `runs/p0d.guard-diff.md`); then `bash run_batch.sh batches/r3-defense.txt 4` (26 min) | both defended arms (8/8 and 1/15) `IDENTICAL` across plaintext streams, where way partitioning alone was `DIFFERENT` |

The overlap binaries are committed in `build/ovl-n2000`. To rebuild them:
`EXTRA_DEFS="-DLEAK_ALLOW_OVERLAP -DLEAK_OFF_PROBE=520192UL" sh build.sh 2000 "$PWD/build/ovl-n2000"`.

**Robustness of the 8-way overlap result (exploratory, paper Table X and
Fig. 5).** The registered Pearson r is much lower with partitioning, but the gap
comes from one cold-start window (window 0: three outlier walks at sets 0, 144
and 145). Without that window both arms are about equal. The scripts are in
[`analysis/aes-overlap-exploratory/`](analysis/aes-overlap-exploratory/) and
run from `experiments/aes-leakage`:

```bash
cd "$R/experiments/aes-leakage"
X=../../analysis/aes-overlap-exploratory
python3 -B $X/robustness.py ~/r8.json oc8 ow8 fw8 && cmp ~/r8.json $X/robust_8way.json && echo IDENTICAL
python3 -B $X/export_per_window.py ~/pw && diff -r ~/pw $X/per_window && echo IDENTICAL
python3 -B $X/window0_outliers.py
```

| Statistic (seed 1 / seed 2) | No partition | 8/8 partition |
|---|---|---|
| Pearson r, all windows (registered) | 0.456 / 0.442 | 0.083 / 0.061 |
| Pearson r, without window 0 | 0.572 / 0.570 | 0.551 / 0.551 |
| Spearman rho, all windows | 0.540 / 0.520 | 0.529 / 0.513 |
| Slope without window 0 (cycles per extra line) | 2.737 / 2.731 | 2.832 / 2.834 |

**Verdict for Part 3.** With a 16-way unpartitioned monitor, the cache-state
signal follows the key-informed prediction. At the matched depths of 8 and
1 ways, neither arm shows cache-state dependence. At 8 ways, way partitioning
does **not** remove the key-informed contention signal. With the full defense,
the probe logs are byte-identical across the tested plaintext streams.

---

## Step 7: rebuild the figures and the paper

The system diagram (Fig. 1 in the PDF) is drawn in TikZ inside `main.tex`.
The four image files are Figs. 2 to 5:

| PDF figure | File in `paper-latex/figures/` | Built by (run from `$R`) |
|---|---|---|
| Fig. 2 (Part 1 SNR and hit-only leak) | `fig1.png` | `python3 paper-latex/scripts_make_figs.py "$R"` (rebuilds byte-identical) |
| Fig. 3 (crossbar mechanism) | `fig2.png` | `python3 analysis/plot_mechanism_figures.py`, then copy `results/updated run/mech-figures/fig_mechanism_paper.png` |
| Fig. 4 (defense) | `fig3.png` | `python3 scripts/plot_defense_figure.py`, then copy `results/updated run/defense-figures/fig_defense_paper.png` |
| Fig. 5 (overlap, 8 ways) | `fig4.png` | the same `scripts_make_figs.py` call as Fig. 2 (rebuilds byte-identical) |

`scripts_make_figs.py` overwrites `fig1.png` and `fig4.png` in place.

To compile (IEEEtran class, needs a TeX Live install with `texlive-publishers`):

```bash
cd "$R/paper-latex" && pdflatex main && bibtex main && pdflatex main && pdflatex main
```

The group's Overleaf project is the master copy of the paper text.
`paper-latex/` is the snapshot that produced
`paper/LLC_Way_partitioning_Group_18_EEL_5764.pdf` (10 pages, 2026-11-14).

---

## Rules we followed (please keep them if you re-run anything)

1. **Simulator only, public inputs.** The key and plaintexts are public
   constants. The monitor only times its own memory.
2. **Preregister, then run.** Hypotheses, sample sizes and decision rules were
   committed before the data (`docs/PREREGISTRATION_*.md` and each
   experiment's `PREREGISTRATION*.md`). Changes made after seeing data are
   logged as numbered deviations and labelled post hoc. Failed attempts are
   kept as evidence, not deleted.
3. **Never overwrite a result.** Every runner refuses an existing output
   folder. A re-run always gets a new name of the same length, or the stored
   folder is moved aside first.
4. **Byte-identical guards.** Before trusting a newly patched gem5, re-run a
   stored case with the new feature off and require an identical `probes.bin`.
5. **Do not commit re-run outputs to `Final_run`.** Use your own branch if you
   want to keep them.

## Troubleshooting

| Symptom | Fix |
|---|---|
| analysis says `simout.txt` is missing | gem5 was run without `-r -e` |
| re-run differs from the stored `probes.bin` | path lengths differ: clone root must be 67 characters and result-folder names the same length as the stored ones (see the top of this guide) |
| a runner says "refusing to reuse existing ..." | expected; use a new same-length name or move the stored folder aside |
| `ImportError` for `validate` in `experiments/tdma` | run from inside the experiment folder |
| gem5 build is killed | out of memory; lower `-j` |
| `ImportError: cannot import name 'RequestorPartitionManager'` | the `EXTRAS=` path is wrong, or the symlink is not named `gem5_ext` |
| `panic` in `rindex` with a glibc binary | gem5 v25.1 bug with RISC-V vector fault-only-first loads on TimingSimpleCPU; our workloads are freestanding (`-nostdlib -march=rv64gc`) on purpose |
| `prime_deadline` error in a Part 3 run | the window budget was exceeded; see deviation D0 in `PREREGISTRATION_DRAFT.md` |
| from Windows Git Bash, `/mnt/...` paths get mangled | prefix `wsl.exe` calls with `MSYS_NO_PATHCONV=1` |
| files in WSL `/tmp` disappear | WSL clears `/tmp` between `wsl.exe` calls; use a folder in `$HOME` |
| `preserve.py` or `verify_results.py` reports `PRESERVATION FAILED` | expected on this branch; those checks hash our original workspace |

## Repository map

| Path | Contents |
|---|---|
| `paper/` | final paper PDF and the accepted proposal |
| `paper-latex/` | LaTeX source, bibliography, figures and the script for Figs. 2 and 5 |
| `gem5_ext/` | the `RequestorPartitionManager` gem5 extension (Step 1) |
| `configs/` | gem5 configs: `run.py` (Step 2), `run_contention.py` (Steps 1, 3, 4) |
| `workloads/` | freestanding RISC-V sources, `build.sh` and the exact binaries used |
| `scripts/` | runners: `run_sweep.sh` (Step 2), `run_repeated_contention_sweep_v3.py` (Step 3), `run_mechanism.py` (Step 4), `plot_defense_figure.py` |
| `analysis/` | `analyze.py` (Step 2), `analyze_contention.py` + `summarize_sweep_v3.py` (Step 3), `summarize_mechanism.py` (Step 4), the circular-shift check and `aes-overlap-exploratory/` (Step 6). The v1/v2 modules are imported by the v3 code |
| `tests/` | 70 unit tests for the main pipeline |
| `docs/` | preregistrations for Step 3 and Step 4; `COMMIT_ID_MAP.md` (old to new commit IDs) |
| `results/<split>/`, `results/summary.csv`, `results/figures/` | Step 2 runs |
| `results/updated run/sweep-v3/` | Step 3, the primary result (50 runs) |
| `results/updated run/mech-*`, `guard-mx/` | Step 4 runs, guard, smoke run, summary and figures |
| `results/updated run/tdma-*`, `defense-figures/` | Step 5 runs and figures |
| `experiments/tdma/`, `quiet-control-20261016/`, `causal-trace-20261016/`, `respq-defense-20261018/` | Step 5: design, preregistration, gem5 patch, runners, tests, `RESULTS.md` |
| `experiments/aes-leakage/` | Step 6: code, binaries, batches, every run, preregistrations and ledger |

## Not in this branch

* gem5 itself and its builds: rebuild them with Step 1.
* The causal-trace logs `tdma-ct1`, `tdma-ct2` and `tdma-ct3` (67 to 489 MB; one
  file is 442 MB). Regenerate them with `run_cases.py --trace`.
* The superseded first contention study (Sept 28 to Oct 1), which the paper
  leaves out. In that study the monitor evicted its own probe lines, so its
  results were withdrawn. Also left out: earlier report and paper drafts.
* The development history. The step-by-step commits are on the branches
  `experiment/tdma-prototype` and `experiment/aes-leakage`. Those branches
  were rewritten on 2026-11-15 to remove co-author lines from commit
  messages, which changed their commit IDs but no files. The commits the
  paper cites for Part 3 as `675c047`, `a3469eb` and `2ccad2d` are now
  `3ba043b`, `5c540f7` and `5aefe05` on `experiment/aes-leakage`.
  [`docs/COMMIT_ID_MAP.md`](docs/COMMIT_ID_MAP.md) maps every old ID quoted
  in the paper, the progress logs and the preregistrations to its new ID.
