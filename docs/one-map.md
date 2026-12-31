# What the rules owe to seeing many maps

A rule gets the total power and the chiplet areas of a package from many of its power maps (1,080 for a known package, 1,000 for an unseen one). A network sees only the map of the sample. This page says how much that is worth, on the known packages. On the unseen ones it was not tried: that would be another rule.

**In short.** If a rule gets both from the sample's own map alone, the mean error of rule 3 grows from 3.45 to 10.64 K, of rule 2 from 7.48 to 13.09 K and of rule 1 from 29.09 to 32.27 K. The own map shows too little power in 2,555 of 3,000 samples, because chiplets of equal power that touch look like one; on average 21.0 % of the total is missing.

**What it means for the unseen packages.** Rule 3 leads the best network there by 5.77 K and rule 2 by 3.18 K ([rule 3](../results/rule3.md), [rule 2](../results/rule2.md)). On the known packages the many maps are worth more than that: 7.20 and 5.61 K. So it is open whether the rules would still beat the best network if they saw one map too. Whoever designs a package knows its total power, so for that use the many maps are no unfair help. For the question whether a rule is better than a network, they are.

S4 `test`, 3,000 samples, in K (R2 has no unit):

| Rule | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| 1, many maps | 30.626 | 29.095 | -0.341 | 47.538 | 47.538 | 47.108 |
| 1, own map alone | 33.677 | 32.265 | -0.697 | 50.708 | 50.708 | 50.279 |
| 2, many maps | 8.503 | 7.482 | 0.883 | 16.098 | 9.967 | 10.316 |
| 2, own map alone | 14.284 | 13.093 | 0.537 | 23.758 | 20.048 | 20.634 |
| 3, many maps | 4.178 | 3.446 | 0.975 | 10.892 | 4.193 | 4.904 |
| 3, own map alone | 11.676 | 10.644 | 0.642 | 21.017 | 16.141 | 17.508 |

MAE for each package:

| Rule | Case1 | Case2 | Case3 | Case4 | Case5 | Case6 | Case7 | Case8 | Case9 | Case10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1, many maps | 29.06 | 12.10 | 26.26 | 44.50 | 40.61 | 28.06 | 14.94 | 15.28 | 44.38 | 35.75 |
| 1, own map alone | 33.46 | 12.34 | 28.65 | 50.18 | 48.67 | 30.06 | 16.30 | 18.57 | 46.70 | 37.73 |
| 2, many maps | 6.12 | 3.04 | 7.76 | 12.60 | 10.41 | 6.78 | 3.22 | 2.66 | 13.69 | 8.54 |
| 2, own map alone | 13.87 | 3.41 | 10.61 | 26.41 | 23.16 | 10.47 | 4.50 | 7.99 | 18.87 | 11.63 |
| 3, many maps | 2.97 | 1.97 | 3.57 | 5.21 | 4.92 | 3.16 | 2.30 | 1.97 | 5.12 | 3.28 |
| 3, own map alone | 12.66 | 2.25 | 7.67 | 23.73 | 20.81 | 8.56 | 3.52 | 7.20 | 12.10 | 7.93 |

Made with the code at `31f1fb3b1828dd5eb453e2dbb370d1b19f17b4f7`, the data set at `104ea6090fc757f047f441cc0ca7bd20e7870075` and the benchmark's metric file at `ed7d3121c981c83316333741b32654c16d277dae` (17 seconds, nothing of the unseen packages is opened):

    python tools/one_map.py --data DATASETS --opentherm OPENTHERM
