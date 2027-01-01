# heat-check

**Can fast temperature predictors for stacked chips be trusted on chip packages they have never seen?**

Engineers who design stacked chips need the temperature inside the package, and a full simulation is slow. Neural networks give an answer in milliseconds. The open benchmark [OpenTherm](https://github.com/Day333/OpenTherm) (2026) compares eight of them. On packages like the ones they trained on, the best one misses by 0.585 K. On five packages they have never seen, the best one misses by 8.00 K.

No simple physics rule is part of that comparison. This repository adds it: a few rules with at most three fitted numbers, scored with the benchmark's own metric on the same unseen packages.

## Where it stands
**On one page: [what was found, and what it does not show](docs/write-up.md).**

All rules are scored. Rule 1 is an energy balance with nothing fitted: ambient temperature plus total power times cooling resistance, the same in every cell. Rule 2 adds the power map, blurred (two fitted numbers). Rule 3 also adds how much the heatsink's spreading resistance grows with the cooling resistance (three fitted numbers). Rules 4 and 5 are rules 2 and 3 with a single power map, as a network gets it.

| Mean error (MAE, kelvin) | Unseen packages | Known packages |
|---|---:|---:|
| Rule 5 (rule 3 with one map) | 2.22 | 5.55 |
| Rule 3 | 2.24 | 3.45 |
| Rule 4 (rule 2 with one map) | 4.81 | 8.96 |
| Rule 2 | 4.83 | 7.48 |
| Best network | 8.00 | 0.59 |
| Rule 1 | 19.78 | 29.09 |
| Worst network | 39.36 | 3.90 |

**On the unseen packages** rules 2 to 5 beat all eight networks in each of the six metrics that the benchmark reports. Not on every single package: on Case 12 two networks have a smaller RMSE than rules 3 and 5 (5.12 and 5.10 K; U-Net 3.25, SAU-FNO 4.71) and three a smaller one than rules 2 and 4 (9.71 and 9.72 K). On Case 11 two are better than rules 2 and 4, on Case 14 the best network is level with them (7.50 K; 7.49 and 7.47 K). The paper gives only the RMSE for each package. All this is without any example from the new packages. With ten simulated examples of each, the best network misses by 1.71 K. Then four of the eight are better than rule 5 in the mean error and seven in the peak error, on half of the samples ([more](docs/write-up.md#what-they-do-not-show)).

There rule 1 loses to four of the eight networks in the mean error, to five for the worst cell and to seven for the hottest cell. On Case 13 it beats every network, on Case 12 it is worse than all of them (51.93 K).

**On the known packages** the networks win. All eight beat rules 1, 2, 4 and 5 in every metric, and seven of the eight beat rule 3. The known packages have more power (829 W on average, the unseen ones 524 W), so the two columns of the table cannot be compared in kelvin.

**One map or many.** Rules 1 to 3 get the total power and the chiplet areas of a package from many of its power maps; a network sees only one map at a time. Rules 4 and 5 see one map too. On the unseen packages that costs them next to nothing: read [as they do](docs/one-map.md), one map shows the same total power as all maps together in every sample of four packages and in 94 % of Case 14. On the known packages it does not in 35 % of the samples (S4 `test`), because chiplets of equal power touch there or cover only a few cells, and the rules lose 1.5 and 2.1 K. So the lead does not come from the many maps, but it holds for packages whose maps can be read.

**What stays uneven.** The truth is a simulator built on the same physics ([more](#what-a-result-will-not-show)). And rules 4 and 5 were frozen when the scores of rules 1 to 3 on the unseen packages were known; only the way to read one map is new in them, chosen on known packages. Their fitted numbers are those of rules 2 and 3, fitted with the total power from many maps of the known packages.

Every metric, package and network: [rule 1](results/rule1.md), [rule 2](results/rule2.md), [rule 3](results/rule3.md), [rule 4](results/rule4.md), [rule 5](results/rule5.md). Three more that the benchmark's metric file returns are in the `.json` files beside them.

The plan and its tasks are in [ROADMAP.md](ROADMAP.md).

## How the test stays honest
- The fitted numbers come from the known packages only.
- A rule is [written down](docs/rules.md) before it is scored on the unseen packages, and it is scored there once. [Every run is listed](docs/unseen-runs.md).
- Scores are made with the benchmark's own metric file, unchanged.
- Every result names the version of the code and of the data.

## What a result will not show
The truth in the benchmark is itself a simplified simulator. A rule built on the same physics has home advantage. A good score can mean that the networks have not learned the physics of the benchmark, or that the maps they learned from often do not show the total power. It does not mean that the rule is right for real chips.

## Use
```
pip install -r requirements.txt
python -m pytest -q
python tools/check_repo.py
```
The data are not in this repository. Where they are and what they hold: [docs/data.md](docs/data.md).

## Licence and credit
The code is under the [MIT licence](LICENSE). The data belong to the OpenTherm authors (CC BY 4.0), the published scores of the networks are theirs too. If you use this work, cite OpenTherm as [docs/data.md](docs/data.md) says.

Rules for people and AI agents who work here: [CLAUDE.md](CLAUDE.md), [REVIEW.md](REVIEW.md).
