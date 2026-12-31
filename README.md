# heat-check

**Can fast temperature predictors for stacked chips be trusted on chip packages they have never seen?**

Engineers who design stacked chips need the temperature inside the package, and a full simulation is slow. Neural networks give an answer in milliseconds. The open benchmark [OpenTherm](https://github.com/Day333/OpenTherm) (2026) compares eight of them. On packages like the ones they trained on, the best one misses by 0.585 K. On five packages they have never seen, the best one misses by 8.00 K.

No simple physics rule is part of that comparison. This repository adds it: a few rules with at most three fitted numbers, scored with the benchmark's own metric on the same unseen packages.

## Where it stands
The first of three rules is scored. It is an energy balance with nothing fitted: ambient temperature plus total power times cooling resistance, the same in every cell.

| Mean error (MAE, kelvin) | Unseen packages | Known packages |
|---|---:|---:|
| Best network | 8.00 | 0.59 |
| Rule 1 | 19.78 | 29.09 |
| Worst network | 39.36 | 3.90 |

On the unseen packages the rule loses to four of the eight networks in this mean error and beats the other four. For the worst cell five networks are better, for the hottest cell seven. On Case 13 it beats every network, on Case 12 it is worse than all of them (RMSE 51.93 K). On the known packages it loses to all eight in every metric. It gets the total power of a package from many of its power maps; a network sees only one map at a time. The six metrics that the benchmark reports, for every package and every network: [results/rule1.md](results/rule1.md). Three more that its metric file returns are in [results/rule1.json](results/rule1.json).

The plan and its tasks are in [ROADMAP.md](ROADMAP.md).

## How the test stays honest
- The fitted numbers come from the known packages only.
- A rule is [written down](docs/rules.md) before it is scored on the unseen packages, and it is scored there once. [Every run is listed](docs/unseen-runs.md).
- Scores are made with the benchmark's own metric file, unchanged.
- Every result names the version of the code and of the data.

## What a result will not show
The truth in the benchmark is itself a simplified simulator. A rule built on the same physics has home advantage. A good score means that the networks have not learned the physics of the benchmark. It does not mean that the rule is right for real chips.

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
