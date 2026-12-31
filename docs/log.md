# What we tried and learned

One or two lines each. Newest first. Numbers and details are behind the links.

## Did not help, do not repeat without a new reason
- **31 Dec 2026: the energy balance alone (rule 1).** Mean error 19.78 K on the unseen packages (best network 8.00 K) and 29.09 K on the known ones (0.59 K). The largest error of a sample is at its hottest cell, 33.8 K on average on the unseen packages. Best on Case 13 (RMSE 5.44 K, better than every network), worst on Case 12 (51.93 K, worse than every network). See [rule1.md](../results/rule1.md).
- **31 Dec 2026: a rest in rule 3 that is one constant or depends on the package size alone.** Known packages left out of the fit are missed by 6.6 to 7.7 K, almost as without any rest. What helps is a rest that grows with `R_conv`: 4.3 K with a published formula for heat spreading in a heatsink, 3.6 K with that formula minus its value at `R_conv = 0`, our own step. See [rule-3.md](rule-3.md).
- **31 Dec 2026: reading only the shape of a remote file with the usual cache.** It reads ahead and fetched the first 514 values of each S5 file as well, unseen and unused. `unseen_shapes` in `tools/check_data.py` fetches the header alone.

## Learned
- **31 Dec 2026: seeing many maps of a package is worth more to rules 2 and 3 than their lead over the best network.** With the sample's own map alone, rule 3 misses the known packages by 10.64 K, not 3.45 K, and rule 2 by 13.09 K, not 7.48 K. See [one-map.md](one-map.md).
- **31 Dec 2026: two or three fitted numbers are enough to beat the networks on the unseen packages.** Mean error 4.83 K (rule 2) and 2.24 K (rule 3), best network 8.00 K. Rule 3 does better there than on the known packages (3.45 K), where seven of eight networks beat it. Its largest miss is Case 12 (RMSE 5.12 K, two networks are better). The largest error of a sample is still 7.9 K on average. See [rule2.md](../results/rule2.md) and [rule3.md](../results/rule3.md).
- **31 Dec 2026: one power map often does not show the total power of its package.** Chiplets of equal power that touch look like one: in 9,213 of 10,800 samples of S4 `train` the count is too low. Counted over all maps of a package it is right for all ten. A network sees one map at a time. See [rules.md](rules.md).
- **31 Dec 2026: every tool that task 1 names works in a cloud session.** What was tried is in [workplace.md](workplace.md). One gap: the shell cannot reach zenodo.org, web fetch can.
- **31 Dec 2026: the benchmark's metric file is not copied here.** Its own text says it was taken from another project (Therm-FM), whose terms we have not read. We load it from the benchmark's repository at a fixed commit.
- **31 Dec 2026: total power times convection resistance explains only 24 to 47 % of the mean temperature rise** on the known packages. The units are right; the rest grows with the resistance and differs between packages. No file states the total power: `chiplet_power` repeats the power of the whole chiplet in each of its cells. See [data.md](data.md).
- **31 Dec 2026: the benchmark's paper lists the six layers of the simulated stack** (table IX, page 9, version 5), but neither spreader nor heatsink. The unseen packages have no public case files in ATPlace2.5D.
- **31 Dec 2026: the settings that made the benchmark data are not in its repository.** The package they came from (ATPlace2.5D) now uses another simulator (ATSim) in place of HotSpot. Stage 2 needs them.
- **31 Dec 2026: most HotSpot settings are public after all, in the history of ATPlace2.5D** up to commit `8185e15`, with a HotSpot 6.0 program. A reply for the benchmark says that its data "largely follows" them, not what was changed. What is still missing: [stage-2.md](stage-2.md).
