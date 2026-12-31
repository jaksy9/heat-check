# What we tried and learned

One or two lines each. Newest first. Numbers and details are behind the links.

## Did not help, do not repeat without a new reason
- **31 Dec 2026: a rest in rule 3 that is one constant or depends on the package size alone.** Known packages left out of the fit are missed by 6.6 to 7.7 K, almost as without any rest. What helps is a rest that grows with `R_conv`: 4.3 K with a published formula for heat spreading in a heatsink, 3.6 K with that formula minus its value at `R_conv = 0`, our own step. See [rule-3.md](rule-3.md).
- **31 Dec 2026: reading only the shape of a remote file with the usual cache.** It reads ahead and fetched the first 514 values of each S5 file as well, unseen and unused. `unseen_shapes` in `tools/check_data.py` fetches the header alone.

## Learned
- **31 Dec 2026: one power map often does not show the total power of its package.** Chiplets of equal power that touch look like one: in 9,213 of 10,800 samples of S4 `train` the count is too low. Counted over all maps of a package it is right for all ten. A network sees one map at a time. See [rules.md](rules.md).
- **31 Dec 2026: every tool that task 1 names works in a cloud session.** What was tried is in [workplace.md](workplace.md). One gap: the shell cannot reach zenodo.org, web fetch can.
- **31 Dec 2026: the benchmark's metric file is not copied here.** Its own text says it was taken from another project (Therm-FM), whose terms we have not read. We load it from the benchmark's repository at a fixed commit.
- **31 Dec 2026: total power times convection resistance explains only 24 to 47 % of the mean temperature rise** on the known packages. The units are right; the rest grows with the resistance and differs between packages. No file states the total power: `chiplet_power` repeats the power of the whole chiplet in each of its cells. See [data.md](data.md).
- **31 Dec 2026: the benchmark's paper lists the six layers of the simulated stack** (table IX, page 9, version 5), but neither spreader nor heatsink. The unseen packages have no public case files in ATPlace2.5D.
- **31 Dec 2026: the settings that made the benchmark data are not in its repository.** The package they came from (ATPlace2.5D) now uses another simulator (ATSim) in place of HotSpot. Stage 2 needs them.
- **31 Dec 2026: most HotSpot settings are public after all, in the history of ATPlace2.5D** up to commit `8185e15`, with a HotSpot 6.0 program. A reply for the benchmark says that its data "largely follows" them, not what was changed. What is still missing: [stage-2.md](stage-2.md).
