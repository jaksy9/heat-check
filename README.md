# heat-check

**Can fast temperature predictors for stacked chips be trusted on chip packages they have never seen?**

Engineers who design stacked chips need the temperature inside the package, and a full simulation is slow. Neural networks give an answer in milliseconds. The open benchmark [OpenTherm](https://github.com/Day333/OpenTherm) (2026) compares eight of them. On packages like the ones they trained on, the best one misses by 0.585 K. On five packages they have never seen, the best one misses by 8.00 K.

No simple physics rule is part of that comparison. This repository adds it: a few rules with at most three fitted numbers, scored with the benchmark's own metric on the same unseen packages.

## Where it stands
Nothing is scored yet. The plan and its tasks are in [ROADMAP.md](ROADMAP.md).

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
