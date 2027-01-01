# How one power map is read

Rules 2 and 3 get the total power and the chiplet areas of a package from many of its power maps. A network sees only the map of the sample. [Rules 4 and 5](rules.md#rules-4-and-5-in-full) are the same rules with one map. This page says how they read it, and how that was chosen on the known packages.

**In short.** Seven ways were compared on S4 `val`. The one that was taken, "mean lines, for each area", gives rule 3 the smallest mean error of the seven, 5.78 K in place of 3.44 K with many maps. For rule 2 it gives 9.12 K, and the best way 9.08 K, in place of 7.46 K. Both rules use the same way. It is wrong about the total power in the fewest samples.

**The ways.** Chiplets of equal power that touch look like one.
- **Areas:** every connected area of equal power is one chiplet. Rules 1 to 3 read many maps like this and take the largest count.
- **By size:** the number of chiplets of a power is the number of its cells divided by the size of one chiplet. That size is the **smallest area** of this power in the map, or the **smallest lines**: through each cell run two lines of equal power, and their lengths multiplied are the size of its chiplet, unless a line runs on into a chiplet that touches. Or the **mean lines**: the mean of these products, without those above 1.5 times the smallest. The number is rounded **in total** for all areas of a power together, or **for each area**, at least one.

**How often the total power is wrong,** 1,200 samples:

| One map, read by | too little power | too much | mean difference |
|---|---:|---:|---:|
| areas | 88% | 0% | -24.2% |
| smallest area, in total | 29% | 37% | -4.6% |
| smallest area, for each area | 31% | 28% | -7.0% |
| smallest lines, in total | 21% | 41% | -1.1% |
| smallest lines, for each area | 23% | 30% | -3.7% |
| mean lines, in total | 25% | 13% | -5.6% |
| mean lines, for each area | 24% | 12% | -5.7% |

**Rule 2,** all samples, in K (R2 has no unit; it is one number for all cells together, so it differs from a mean over packages). "Many maps" is rule 2 itself, the last row is rule 4:

| Read by | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| many maps | 8.45 | 7.46 | 0.878 | 15.85 | 9.81 | 10.14 |
| areas | 15.31 | 14.06 | 0.467 | 25.37 | 21.91 | 22.38 |
| smallest area, in total | 11.27 | 10.09 | 0.708 | 19.95 | 13.80 | 14.22 |
| smallest area, for each area | 11.20 | 10.04 | 0.707 | 19.82 | 14.23 | 14.70 |
| smallest lines, in total | 10.29 | 9.17 | 0.773 | 18.44 | 11.95 | 12.30 |
| smallest lines, for each area | 10.18 | 9.08 | 0.773 | 18.27 | 12.38 | 12.78 |
| mean lines, in total | 10.23 | 9.10 | 0.767 | 18.40 | 12.84 | 13.29 |
| mean lines, for each area | 10.24 | 9.12 | 0.767 | 18.41 | 12.87 | 13.31 |

Mean error (MAE) for each package:

| Read by | Case1 | Case2 | Case3 | Case4 | Case5 | Case6 | Case7 | Case8 | Case9 | Case10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| many maps | 5.97 | 3.29 | 7.93 | 13.06 | 10.57 | 6.99 | 3.32 | 2.74 | 12.65 | 8.04 |
| areas | 14.32 | 3.73 | 12.41 | 28.67 | 20.61 | 11.60 | 5.74 | 9.23 | 18.95 | 15.34 |
| smallest area, in total | 13.76 | 3.42 | 9.15 | 22.40 | 13.15 | 7.54 | 3.88 | 3.72 | 13.37 | 10.52 |
| smallest area, for each area | 13.76 | 3.42 | 9.15 | 22.47 | 12.92 | 7.81 | 3.74 | 2.89 | 14.23 | 9.96 |
| smallest lines, in total | 12.47 | 3.31 | 7.89 | 19.24 | 12.22 | 7.21 | 3.73 | 3.91 | 12.41 | 9.37 |
| smallest lines, for each area | 12.47 | 3.30 | 7.89 | 19.33 | 11.87 | 7.47 | 3.53 | 2.99 | 13.22 | 8.73 |
| mean lines, in total | 12.50 | 3.30 | 7.89 | 19.32 | 11.97 | 7.50 | 3.59 | 2.72 | 13.73 | 8.53 |
| mean lines, for each area | 12.50 | 3.30 | 7.89 | 19.34 | 11.97 | 7.52 | 3.58 | 2.70 | 13.76 | 8.62 |

**Rule 3,** the last row is rule 5:

| Read by | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| many maps | 4.17 | 3.44 | 0.973 | 10.90 | 4.17 | 4.76 |
| areas | 12.81 | 11.72 | 0.580 | 22.54 | 18.01 | 19.28 |
| smallest area, in total | 8.56 | 7.57 | 0.793 | 17.03 | 9.34 | 10.30 |
| smallest area, for each area | 8.11 | 7.13 | 0.800 | 16.50 | 9.40 | 10.63 |
| smallest lines, in total | 7.44 | 6.53 | 0.857 | 15.29 | 7.72 | 8.24 |
| smallest lines, for each area | 6.93 | 6.03 | 0.865 | 14.66 | 7.70 | 8.50 |
| mean lines, in total | 6.70 | 5.79 | 0.864 | 14.44 | 7.82 | 8.86 |
| mean lines, for each area | 6.68 | 5.78 | 0.864 | 14.41 | 7.82 | 8.88 |

Mean error (MAE) for each package:

| Read by | Case1 | Case2 | Case3 | Case4 | Case5 | Case6 | Case7 | Case8 | Case9 | Case10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| many maps | 2.94 | 1.87 | 3.42 | 5.63 | 5.00 | 3.19 | 2.29 | 1.96 | 4.81 | 3.33 |
| areas | 13.40 | 2.23 | 9.56 | 24.60 | 18.77 | 9.63 | 4.85 | 8.45 | 13.03 | 12.70 |
| smallest area, in total | 12.77 | 1.99 | 4.99 | 16.44 | 8.73 | 4.73 | 3.07 | 4.25 | 9.17 | 9.60 |
| smallest area, for each area | 12.77 | 1.98 | 4.99 | 16.50 | 8.44 | 4.69 | 2.79 | 2.72 | 7.94 | 8.52 |
| smallest lines, in total | 10.99 | 1.89 | 3.50 | 12.64 | 7.69 | 4.24 | 2.98 | 4.55 | 8.21 | 8.64 |
| smallest lines, for each area | 10.99 | 1.88 | 3.50 | 12.70 | 7.18 | 4.14 | 2.59 | 2.91 | 6.94 | 7.43 |
| mean lines, in total | 11.01 | 1.88 | 3.50 | 12.69 | 7.28 | 4.17 | 2.51 | 2.00 | 7.35 | 5.53 |
| mean lines, for each area | 11.01 | 1.88 | 3.50 | 12.71 | 7.28 | 4.19 | 2.51 | 1.98 | 7.31 | 5.39 |

Every metric for each package, for the way that was taken: [rules.md](rules.md#rules-4-and-5-in-full).

Made with the code at `faaa0d7dbc0e95416b29f88912d86641e7970e82`, the data set at `104ea6090fc757f047f441cc0ca7bd20e7870075` and the benchmark's metric file at `ed7d3121c981c83316333741b32654c16d277dae` (20 seconds, S4 `test` is not read, nothing of the unseen packages is opened):

    python tools/one_map.py --data DATASETS --opentherm OPENTHERM

## Fitted again with single maps
Rules 4 and 5 use the numbers of rules 2 and 3, which were fitted with the total power from many maps. Here they are fitted on S4 `train` a second time, and every sample has only what its own map shows. Scored on all samples of S4 `val`, each with its own map, in K (R2 has no unit). "Many maps" are rules 4 and 5 as they are frozen:

| Rule | Fitted with | Numbers | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 4 | many maps | `a` = 146, `w` = 16.6 | 10.24 | 9.12 | 0.767 | 18.41 | 12.87 | 13.31 |
| 4 | single maps | `a` = 156.5, `w` = 16.4 | 10.26 | 9.19 | 0.773 | 18.42 | 11.53 | 11.82 |
| 5 | many maps | `a` = 38.36, `w` = 5.5, `c` = 0.542 | 6.68 | 5.78 | 0.864 | 14.41 | 7.82 | 8.88 |
| 5 | single maps | `a` = 42.91, `w` = 6, `c` = 0.5772 | 7.12 | 6.21 | 0.869 | 14.91 | 7.52 | 8.06 |

Mean error (MAE) for each package:

| Rule | Fitted with | Case1 | Case2 | Case3 | Case4 | Case5 | Case6 | Case7 | Case8 | Case9 | Case10 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | many maps | 12.50 | 3.30 | 7.89 | 19.34 | 11.97 | 7.52 | 3.58 | 2.70 | 13.76 | 8.62 |
| 4 | single maps | 12.02 | 3.24 | 8.65 | 18.43 | 13.32 | 7.43 | 3.70 | 2.85 | 13.37 | 8.92 |
| 5 | many maps | 11.01 | 1.88 | 3.50 | 12.71 | 7.28 | 4.19 | 2.51 | 1.98 | 7.31 | 5.39 |
| 5 | single maps | 10.67 | 1.77 | 4.56 | 12.15 | 9.44 | 4.30 | 2.78 | 2.55 | 7.34 | 6.51 |

So the many maps in the fit help in RMSE, mean error and at the worst cell: 0.43 K of the mean error for rule 5, 0.08 K for rule 4. Single maps are better in R2 and at the hottest cells: 0.30 K of the peak error for rule 5, 1.33 K for rule 4. These differences are from the unrounded values. These numbers are no new rule: nothing was scored with them on the unseen packages.

Made with the code at `9578cdf470a91d3e3b8b47c4cc83136398bc5a10`, the data set and the metric file as above (30 seconds, S4 `test` is not read, nothing of the unseen packages is opened):

    python tools/one_map.py --data DATASETS --opentherm OPENTHERM --fit

## On the unseen packages
Scored once, after this way was frozen ([rule 4](../results/rule4.md), [rule 5](../results/rule5.md)): one map costs next to nothing there. The mean error is 4.81 K for rule 4 (rule 2: 4.83 K) and 2.22 K for rule 5 (rule 3: 2.24 K). One map shows the same total power as all maps together in every sample of Cases 11, 12, 13 and 15 and in 94 % of Case 14.

## What this does not show
- **The way that was taken is not the best everywhere.** For rule 3 "smallest lines, for each area" is a little better in R2, peak error and Top-50 MAE, for rule 2 in every metric. "Mean lines, in total" is as good within 0.02 K in the mean error over all samples.
- **There can be better ways.** Two chiplets that touch in line, edge to edge, are not told apart. That costs most in Cases 1 and 4. Small chiplets on coarse cells are counted too often, in Case 10 in most maps.
- **Tried outside the command, and no better:** in place of 1.5 times the smallest product, the product with one cell more on each side. Too much power is then rare (3 % of the samples), too little more frequent (27 %), and the mean error is the same: 9.18 K for rule 2 and 5.76 K for rule 3. No command here prints these numbers, and nothing was decided by them.
- **The winner of seven tries looks a little too good,** because it was chosen on the same samples that the tables show.
- **An earlier version of this page** had two of these ways on S4 `test`, made with the code at `a6d3e99d30b2e0461454e292b7be1f18e6643e6b`: with "areas" 32.27, 13.09 and 10.64 K for rules 1, 2 and 3, with "smallest area, in total" 29.64, 9.92 and 7.53 K.
