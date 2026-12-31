# What we tried and learned

One or two lines each. Newest first. Numbers and details are behind the links.

## Did not help, do not repeat without a new reason
- Nothing yet.

## Learned
- **31 Dec 2026: the benchmark's metric file is not copied here.** Its own text says it was taken from another project (Therm-FM), whose terms we have not read. We load it from the benchmark's repository at a fixed commit.
- **31 Dec 2026: total power times convection resistance explains only 24 to 47 % of the mean temperature rise** on the known packages. The units are right; the rest grows with the resistance and differs between packages. The files also lack the total power: `chiplet_power` repeats the power of the whole chiplet in each of its cells. See [data.md](data.md).
- **31 Dec 2026: the benchmark's paper lists the six layers of the simulated stack** (table IX, page 9, version 5), but neither spreader nor heatsink. The unseen packages have no public case files in ATPlace2.5D.
- **31 Dec 2026: the settings that made the benchmark data are not in its repository.** The package they came from (ATPlace2.5D) now uses another simulator (ATSim) in place of HotSpot. Stage 2 needs them.
