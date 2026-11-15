# Old and new commit IDs

On 2026-11-15 the branches `main`, `experiment/aes-leakage`,
`experiment/tdma-prototype` and `paper-v2-defense` were rewritten to remove
co-author lines from commit messages. Nothing else changed: every rewritten
commit has the same files, author, committer and dates as the commit it
replaces. The rewrite did change the commit IDs, so an ID quoted in the
paper, a progress log, a preregistration, `preservation.json` or a handoff
note refers to the old commit. Look it up here to find the commit on GitHub
today. Commits not listed kept their IDs.

## IDs cited in the paper (Part 3)

| Cited (old) | Now |
|---|---|
| `675c047` | `3ba043b` |
| `a3469eb` | `5c540f7` |
| `2ccad2d` | `5aefe05` |

## Every rewritten commit, oldest first (45 commits)

| Old | New | Date | On branch | Subject |
|---|---|---|---|---|
| `ef037f0` | `6ff4227` | 2026-10-18 | main, paper-v2-defense | Add final paper v2 with the channel-closing follow-up |
| `abeb958` | `ce255f8` | 2026-10-18 | main, paper-v2-defense | Add the October 18 video script and slide figure |
| `725d746` | `457e468` | 2026-10-19 | main | Add beyond-the-proposal narration and the October 18 Q&A bank |
| `d8c79f2` | `d4b1c68` | 2026-10-19 | main | Add the project map for the Oct 28 study session |
| `9d319be` | `a7b2ba2` | 2026-10-20 | main | Add the re-simulation handoff to the workspace root |
| `25c0d32` | `8722574` | 2026-10-20 | main | List the re-simulation handoff in the project map |
| `a2e1644` | `ebbacbb` | 2026-11-09 | main | Report every proposal cost metric at all eight allocations |
| `fcf2234` | `4504233` | 2026-11-09 | main | Add the October 15-16 time-slot and cache-isolation documents |
| `bd0e067` | `057fc89` | 2026-11-09 | main | Add REPRODUCE.md for setting the project up on another computer |
| `38a1edd` | `ef7dd82` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Validate causal trace hooks in isolated gem5 |
| `fa8d4ea` | `c6038dd` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Record scheduled ticks in causal trace version 2 |
| `6020dc6` | `cf9937c` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Untrack plugin state file swept into the experiment directory |
| `99daa23` | `0705234` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Preregister causal localization endpoint runs |
| `edaae2d` | `c93cc5a` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Exempt hook-written .claude state from the preservation gate before runs |
| `73db804` | `158bc14` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Scope the TDMA helper import and add the scheduler-counter gate |
| `4232200` | `da5bce7` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Match reference staging probe-path length before creating output |
| `8d2cfb3` | `4282643` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Match CPU deliveries to forwarded requests, not one-to-one |
| `97276ea` | `37cca6a` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Give trace-enabled cases a 900 s bound and move to tdma-ct3 |
| `59aa948` | `c46ce98` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Find send attempts and retries by tick range instead of full scans |
| `ee9181e` | `87cbaa9` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Report causal timing localization results |
| `d99f041` | `04be218` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Design and preregister per-domain LLC response queues |
| `8b5a0dd` | `59901a2` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Report per-domain LLC response queue results |
| `d918de4` | `3e5835c` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Untrack plugin state file swept into the defense experiment |
| `a9db877` | `de98676` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Preregister the defense sweep over the proposal's design |
| `ed2c88f` | `6efba9d` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Add sweep outcome script reusing the frozen v3 decision code |
| `1cdd42c` | `c9cfa95` | 2026-10-18 | experiment/aes-leakage, experiment/tdma-prototype | Report the defense sweep under the proposal's criterion |
| `e3d3fd4` | `9348043` | 2026-11-09 | experiment/aes-leakage, experiment/tdma-prototype | Add the defense result folders cited by the final paper |
| `f7976d0` | `de487a6` | 2026-11-09 | experiment/aes-leakage, experiment/tdma-prototype | Add the quiet-control and causal-trace guard result folders |
| `45d21e2` | `839bfe9` | 2026-11-09 | experiment/aes-leakage, experiment/tdma-prototype | Locate the causal and respq gem5 trees from the user's home directory |
| `d103fd2` | `a18eb5b` | 2026-11-12 | experiment/aes-leakage | Add AES leakage schedule header, round-1 AES extension and tests |
| `67c3f04` | `1eede55` | 2026-11-12 | experiment/aes-leakage | Add victim/monitor workloads, build script, manifest and gem5_ext tracing copy |
| `6b99700` | `acfcb02` | 2026-11-12 | experiment/aes-leakage | Add analysis (run-dir reader, fixed-hypothesis models), run_leakage adapter, preserve |
| `58f1262` | `1ee668b` | 2026-11-12 | experiment/aes-leakage | Add README, preregistration draft, progress ledger, gem5 build/guard instructions and doc tests |
| `48a5d8d` | `d0b11e1` | 2026-11-12 | experiment/aes-leakage | Add preservation manifest (sha256 of every experiment file, base 45d21e2) |
| `44099f9` | `a6676e9` | 2026-11-12 | experiment/aes-leakage | Record Phase B: tracing gem5 built, byte-identical guard passes |
| `675c047` | `3ba043b` | 2026-11-12 | experiment/aes-leakage | Phase C: P0 smoke run fails its deadline gate, root-caused and fixed (D0) |
| `2c287ce` | `d5c6172` | 2026-11-12 | experiment/aes-leakage | Freeze the preregistration at 675c047 before the first P1 run; add the p0c repeat |
| `ab2650e` | `f59c8c6` | 2026-11-12 | experiment/aes-leakage | Phase D: P1 positive control passes gate G1 |
| `434b16b` | `9163131` | 2026-11-12 | experiment/aes-leakage | Add DISCUSSION_BRIEF.md: self-contained status brief for an outside reader |
| `6986be8` | `b60ca75` | 2026-11-12 | experiment/aes-leakage | Phase E preparation: differential test, effect size, deviations D1 to D3 |
| `974730e` | `ba42e1c` | 2026-11-12 | experiment/aes-leakage | Phase E block E1: window-schedule runs and differential tests |
| `a3469eb` | `5c540f7` | 2026-11-12 | experiment/aes-leakage | Preregister the overlap experiment before any overlap run |
| `146dee6` | `e418974` | 2026-11-12 | experiment/aes-leakage | Phase E block E2: overlap schedule without interconnect defense |
| `9a37b49` | `cb82f72` | 2026-11-12 | experiment/aes-leakage | Log deviation D4 before the full-defense runs |
| `2ccad2d` | `5aefe05` | 2026-11-12 | experiment/aes-leakage | Phase E block E3: full defense in the overlap schedule |
