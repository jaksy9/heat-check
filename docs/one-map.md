# What the rules reach with one map

A rule gets the total power and the chiplet areas of a package from many of its power maps (1,080 for a known package, 1,000 for an unseen one). A network sees only the map of the sample. This page shows, on the known packages, what the rules reach if they too get only the map of the sample. On the unseen packages it was not tried: that would be another rule.

**In short.** The rules get clearly worse, how much depends on how the one map is read. The mean error of rule 3 grows from 3.45 K to 7.53 or 10.64 K, that of rule 2 from 7.48 to 9.92 or 13.09 K, that of rule 1 from 29.09 to 29.64 or 32.27 K. Whether rules 2 and 3 would still beat the best network on the unseen packages with one map is **open**. These numbers do not answer it: they are from other packages with more power, and there can be better ways to read one map.

**Two ways to read one map.** Chiplets of equal power that touch look like one.
- **By areas,** as the rules read many maps: every connected area is one chiplet. The total power is too low in 2,555 of 3,000 samples, on average by 21.0 %.
- **By size:** the number of chiplets of a power is the number of its cells divided by its smallest area in the map, rounded. The total power is too low in 756 and too high in 1,242 samples, on average 2.8 % too low.

**What it means.** Whoever designs a package knows its total power and its chiplets. For that use the many maps are no unfair help. For the question whether a rule is better than a network, they are.

S4 `test`, 3,000 samples, in K (R2 has no unit):

| Rule | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| 1, many maps | 30.626 | 29.095 | -0.341 | 47.538 | 47.538 | 47.108 |
| 1, own map, by areas | 33.677 | 32.265 | -0.697 | 50.708 | 50.708 | 50.279 |
| 1, own map, by size | 31.137 | 29.638 | -0.437 | 48.081 | 48.081 | 47.651 |
| 2, many maps | 8.503 | 7.482 | 0.883 | 16.098 | 9.967 | 10.316 |
| 2, own map, by areas | 14.284 | 13.093 | 0.537 | 23.758 | 20.048 | 20.634 |
| 2, own map, by size | 11.064 | 9.923 | 0.724 | 19.595 | 13.294 | 13.626 |
| 3, many maps | 4.178 | 3.446 | 0.975 | 10.892 | 4.193 | 4.904 |
| 3, own map, by areas | 11.676 | 10.644 | 0.642 | 21.017 | 16.141 | 17.508 |
| 3, own map, by size | 8.432 | 7.530 | 0.801 | 16.464 | 8.937 | 9.536 |

MAE for each package:

| Rule | Case1 | Case2 | Case3 | Case4 | Case5 | Case6 | Case7 | Case8 | Case9 | Case10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1, many maps | 29.06 | 12.10 | 26.26 | 44.50 | 40.61 | 28.06 | 14.94 | 15.28 | 44.38 | 35.75 |
| 1, own map, by areas | 33.46 | 12.34 | 28.65 | 50.18 | 48.67 | 30.06 | 16.30 | 18.57 | 46.70 | 37.73 |
| 1, own map, by size | 33.25 | 12.11 | 26.60 | 47.76 | 43.61 | 28.14 | 14.52 | 13.64 | 43.63 | 33.10 |
| 2, many maps | 6.12 | 3.04 | 7.76 | 12.60 | 10.41 | 6.78 | 3.22 | 2.66 | 13.69 | 8.54 |
| 2, own map, by areas | 13.87 | 3.41 | 10.61 | 26.41 | 23.16 | 10.47 | 4.50 | 7.99 | 18.87 | 11.63 |
| 2, own map, by size | 13.45 | 3.06 | 8.19 | 21.15 | 15.60 | 7.29 | 3.55 | 3.86 | 13.51 | 9.57 |
| 3, many maps | 2.97 | 1.97 | 3.57 | 5.21 | 4.92 | 3.16 | 2.30 | 1.97 | 5.12 | 3.28 |
| 3, own map, by areas | 12.66 | 2.25 | 7.67 | 23.73 | 20.81 | 8.56 | 3.52 | 7.20 | 12.10 | 7.93 |
| 3, own map, by size | 12.16 | 2.00 | 4.16 | 16.58 | 11.67 | 4.03 | 2.87 | 4.48 | 8.04 | 9.32 |

Made with the code at `a6d3e99d30b2e0461454e292b7be1f18e6643e6b`, the data set at `104ea6090fc757f047f441cc0ca7bd20e7870075` and the benchmark's metric file at `ed7d3121c981c83316333741b32654c16d277dae` (about 25 seconds, nothing of the unseen packages is opened):

    python tools/one_map.py --data DATASETS --opentherm OPENTHERM
