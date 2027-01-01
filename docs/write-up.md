# Write-up: simple physics rules against eight networks

**The question.** Can fast temperature predictors for stacked chips be trusted on chip packages they have never seen?

**What we found.** In the benchmark OpenTherm the networks cannot, unless they get examples of the new packages. On packages like those they were trained on, the best of the eight misses by 0.59 K. On five packages they have never seen, the best is another one and misses by 8.00 K; the first one misses by 14.63 K. A physics rule with three fitted numbers misses these five by 2.2 K, also if it sees one power map at a time, as a network does. But the truth there is a simulator built on the same physics as the rule. About real chips this says nothing.

## The scores
Five unseen packages, 5,000 samples, in kelvin (R2 has no unit, higher is better). The last column is the mean error on the ten known packages (S4 `test`, 3,000 samples).

| | MAE | RMSE | R2 | MaxAE | Peak error | Top-50 MAE | MAE, known packages |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Rule 5: rule 3 with one map** | 2.22 | 2.75 | 0.99 | 7.83 | 4.02 | 3.86 | 5.55 |
| **Rule 3: rule 2 plus heatsink spreading** | 2.24 | 2.76 | 0.99 | 7.90 | 4.00 | 3.87 | 3.45 |
| **Rule 4: rule 2 with one map** | 4.81 | 5.46 | 0.96 | 11.78 | 8.76 | 8.51 | 8.96 |
| **Rule 2: rule 1 plus blurred power map** | 4.83 | 5.47 | 0.96 | 11.80 | 8.75 | 8.51 | 7.48 |
| Therm-FM-T | 8.00 | 8.67 | 0.91 | 15.53 | 10.45 | 9.05 | 0.79 |
| Therm-FM-B | 12.34 | 13.06 | 0.69 | 21.29 | 16.74 | 15.75 | 0.62 |
| Therm-FM-L | 14.63 | 15.34 | 0.68 | 24.09 | 17.12 | 13.77 | 0.59 |
| U-Net | 17.37 | 18.85 | 0.38 | 32.43 | 24.02 | 18.06 | 0.98 |
| **Rule 1: energy balance** | 19.78 | 21.04 | 0.32 | 33.84 | 33.84 | 33.27 | 29.09 |
| DeepOHeat | 23.14 | 23.97 | 0.08 | 33.43 | 25.62 | 24.08 | 3.90 |
| SAU-FNO | 25.06 | 26.12 | -0.12 | 36.36 | 31.79 | 26.90 | 0.74 |
| U-FNO | 27.06 | 28.15 | -0.24 | 39.49 | 31.63 | 26.65 | 0.72 |
| FNO | 39.36 | 42.18 | -1.64 | 65.92 | 59.92 | 39.71 | 0.99 |

MAE is the mean error over all cells, MaxAE the worst cell of a sample, peak error the difference between the two hottest temperatures, Top-50 the mean error at the 50 hottest cells. Rules 1 to 3 know the total power of a package from many of its power maps, rules 4 and 5 read it from the map of the sample ([the rules in full](rules.md)). The networks' scores are the published ones, we did not run them.

| RMSE | Case 11 | Case 12 | Case 13 | Case 14 | Case 15 |
|---|---:|---:|---:|---:|---:|
| Rule 5 | 2.85 | 5.10 | 1.38 | 2.72 | 1.68 |
| Rule 3 | 2.86 | 5.12 | 1.40 | 2.75 | 1.68 |
| Rule 4 | 5.55 | 9.72 | 1.96 | 7.47 | 2.61 |
| Rule 2 | 5.56 | 9.71 | 1.98 | 7.49 | 2.60 |
| Therm-FM-T | 8.42 | 9.94 | 11.17 | 7.50 | 6.33 |
| Therm-FM-B | 4.48 | 15.33 | 9.03 | 18.07 | 18.36 |
| Therm-FM-L | 6.15 | 13.05 | 12.76 | 18.80 | 25.92 |
| U-Net | 16.17 | **3.25** | 40.36 | 17.44 | 17.05 |
| Rule 1 | 15.57 | 51.93 | 5.44 | 17.42 | 14.83 |
| DeepOHeat | 4.79 | 20.76 | 10.01 | 44.63 | 39.69 |
| SAU-FNO | 55.46 | **4.71** | 37.18 | 9.88 | 23.38 |
| U-FNO | 59.79 | 6.21 | 15.68 | 19.17 | 39.91 |
| FNO | 94.58 | 20.02 | 50.96 | 20.19 | 25.12 |

Bold: a network is better than rule 5. The paper gives only the RMSE for single packages.

## What the scores say
- **On the unseen packages** rules 2 to 5 beat all eight networks in all six metrics, but not on every package. On Case 12 two networks are better than rules 3 and 5, and three better than rules 2 and 4. On Case 11 two are better than rules 2 and 4. On Case 14 the best network is level with rules 2 and 4.
- **On the known packages the networks win.** All eight beat rules 1, 2, 4 and 5 in all six metrics, seven beat rule 3.
- **The energy balance alone is not enough.** Rule 1 loses to four networks in the mean error, to five at the worst cell, to seven at the hottest cells, and on Case 12 to all eight. On Case 13 it beats all eight. Its place does not come from the many maps: in 98.7 % of the unseen samples one map shows the same total power.
- **Rules 2 and 3 are not better on unseen packages than on known ones, and worse where it is hottest.** Their error in kelvin is smaller there, but so is the power: 524 W on average against 829 W. So we compare per watt, with known packages that were left out of the fit (S4 `val`, printed by [fit_rules.py](rules.md#rules-2-and-3-in-full)). The mean error is the same: 4.3 mK per watt for rule 3 (2.24 K / 524 W and 3.60 K / 829 W), 9.2 for rule 2. The peak error is larger on the unseen ones: 7.6 in place of 5.2 mK per watt for rule 3 (4.00 K / 524 W and 4.34 K / 829 W), 16.7 in place of 12.0 for rule 2. The worst cell is 12 and 17 % worse. A small package can hide in such an average: rules 3 and 5 have their largest peak error on Case 13, 6.0 and 6.1 K at only 148 W, although their RMSE is smallest there.

## What they do not show
- **That the rules are right for real chips.** The truth here is the simulator HotSpot, which replaces the package by a thermal network (paper, page 3). A rule built on the same physics has home advantage, and rule 3 even takes two numbers of the heatsink from HotSpot's own settings file ([source](rule-3.md#where-the-formula-comes-from)). Nothing was measured on a chip.
- **That a network cannot do it.** The 8.00 K are without any example from the new packages. With ten simulated examples of each new package the best network misses by 1.71 K, and many are better than rule 5: seven of the eight in the peak error and at the 50 hottest cells, five in RMSE, four in the mean error, three in R2, two at the worst cell (paper, tables VII and XIX to XXII, pages 6, 13 and 14). With 50 examples seven have a mean error of 1.0 to 1.2 K. The paper keeps this apart as another test. It uses half of the samples, and for that half alone the rules have no score.
- **Why the networks fail.** Ten examples repair most of their error, so one could think that they miss only the level of the temperature and not its pattern. No score here settles that, and the paper shows signs of both. In its examples the best network is broadly too cold on Case 11 and too hot on Cases 13 and 14 (page 6). But on four of the five packages the paper calls the failure "structural rather than numerical", with hot regions that are missed or merged (page 15).
- **That it holds for every new package.** There are five. They have the same six layers as the known ones (paper, page 8) and a heatsink that grows with the package in the same way (checked before the scoring, `input_problems` in [rules.py](../heat_check/rules.py)). Other materials or another cooler were not tested. The total power of Case 15 is the least certain, because the paper gives no number to check it with ([why](rules.md#rule-1-in-full)).
- **That one power map is always enough.** On the unseen packages it shows the same total power as all maps together, but for 6 % of Case 14. On the known ones it does not in 35 % of the samples, and rule 5 misses them by 5.55 K in place of 3.45 K ([more](one-map.md)).
- **That the rules are faster.** They take 0.02 to 1.5 ms per sample without a graphics card, rules 1 to 3 also about 0.9 s once per package. The paper gives no such time for the networks.
- **That the rule is good enough to design with.** We set no limit for that. Rule 5 is still off by 7.8 K at the worst cell of a sample and by 4.0 K at its hottest temperature, on average. On Case 12 the worst cell is off by 12.4 K.

## How clean the test was
- Every rule was chosen and fitted on known packages alone, written down and merged before it was scored on the unseen ones, and scored there once. [Every run is listed](unseen-runs.md), repeats too.
- **The rules were not all frozen at the same time.** When rules 2 and 3 were frozen, the scores of rule 1 on the unseen packages were known, and when rules 4 and 5 were frozen, those of rules 1 to 3. Rules 4 and 5 only add the way to read one map, chosen on known packages.
- **Rules 4 and 5 owe their fitted numbers to many maps.** They were fitted with the total power that many maps of the known packages show. Fitted again with single maps, the mean error on known packages (S4 `val`) is larger, 6.21 K in place of 5.78 K for rule 5 and 9.19 K in place of 9.12 K for rule 4, and the peak error is smaller, 7.52 in place of 7.82 K and 11.53 in place of 12.87 K ([table](one-map.md#fitted-again-with-single-maps)). What such rules would reach on the unseen packages was not scored.
- **One slip.** Before any rule was frozen, our own programs loaded the first 514 values of both files of the unseen packages by mistake, temperatures among them. They were not printed, looked at or used ([data.md](data.md#what-task-2-found), last paragraph). jaksy9 accepted it in three answers: for the rules as they stood then, for the new form of rule 3, and for rules 4 and 5.

## Made with
| Rule | Frozen at | Scored at | Data set |
|---|---|---|---|
| [1](../results/rule1.md) | `716aa1ccc0473acfb537e26ad9b0a154290b040e` | `93e6068a53af342f1336a9f534e6f175f3417f64` | `f8a1db750acc37811bb377bc9fcef209f1b26b5b` |
| [2](../results/rule2.md) | `7cb3a079a8eb3a8aa65889c10661e73e603251f4` | `28a5f0dccd837dd97fddff13fb4fe8b5f3c52198` | `104ea6090fc757f047f441cc0ca7bd20e7870075` |
| [3](../results/rule3.md) | `7cb3a079a8eb3a8aa65889c10661e73e603251f4` | `423cb36af7d142f494440facaf9661b2e853dfec` | `104ea6090fc757f047f441cc0ca7bd20e7870075` |
| [4](../results/rule4.md) | `faaa0d7dbc0e95416b29f88912d86641e7970e82` | `f9de49a8a6b2857eb22b4bad8d3efdd0615fe912` | `104ea6090fc757f047f441cc0ca7bd20e7870075` |
| [5](../results/rule5.md) | `faaa0d7dbc0e95416b29f88912d86641e7970e82` | `8eb3a867fa5f6a14ff36bc0aecbc742a5610cb03` | `104ea6090fc757f047f441cc0ca7bd20e7870075` |

The four data files are the same in both versions. Metric: the benchmark's own file at `ed7d3121c981c83316333741b32654c16d277dae`. The command for each rule, and every metric for each package, also the known ones: behind the number of the rule. The tables here are made from the `.json` files there and from [networks.py](../heat_check/networks.py).

"Paper" is [OpenTherm, arXiv 2608.23977v5](https://arxiv.org/abs/2608.23977v5), tables V to VII (pages 5 and 6), XVII and XVIII (pages 12 and 13). Data and networks' scores: The OpenTherm Authors, CC BY 4.0 ([how to name it](data.md)).
