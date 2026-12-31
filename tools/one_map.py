"""What the rules reach if they see one power map of a package, not many. Prints the tables of docs/one-map.md.

    python tools/one_map.py --data DATASETS --opentherm OPENTHERM

DATASETS   folder with level4_steady. Its power maps of train and all of test are read. Of the unseen packages (S5) nothing is opened
OPENTHERM  a clone of the benchmark at the commit in heat_check/__init__.py, for its metric file

The rules are the frozen ones and are scored on S4 test with total power and power densities from
- many maps: the 1,080 of train, as docs/rules.md says
- own map, by areas: the sample's own map alone, read in the same way. Chiplets of equal power that touch count as one
- own map, by size: the same map, but the number of chiplets of a power is its covered cells over its smallest area
  there, rounded. This can also be too high, because a chiplet covers now more and now fewer cells
"""
import argparse
import sys
from pathlib import Path

import h5py
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from heat_check import rules, score  # noqa: E402


def by_size(q: np.ndarray, width: float, height: float) -> rules.Package:
    """Total power and densities from one map: as many chiplets of a power as its smallest area fits into its covered cells."""
    cell, count = width * height / 63 ** 2, {p: (round(sum(s) / min(s)), sum(s)) for p, s in rules.areas(q).items()}
    return rules.Package(sum(p * n for p, (n, _) in count.items()), {p: p * n / (cells * cell) for p, (n, cells) in count.items()})


def three_ways(maps: np.ndarray, x: np.ndarray, number: np.ndarray, packages: int) -> dict:
    """The rules.Package of every sample of `x`: from the `maps` of its package, stored in turn, and twice from its own map."""
    many = [rules.package(maps[n::packages], *rules.sides(x[number == n])) for n in range(packages)]
    return {"many maps": [many[n] for n in number],
            "own map, by areas": [rules.package(one[None, rules.POWER], *rules.sides(one[None])) for one in x],
            "own map, by size": [by_size(one[rules.POWER], *rules.sides(one[None])) for one in x]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--opentherm", type=Path, required=True)
    args = ap.parse_args()
    metric, folder = score.benchmark_metric(args.opentherm), args.data / "level4_steady"
    with h5py.File(folder / "input.mat") as f:
        maps, x = f["data"][:score.TRAIN, rules.POWER, 0], f["data"][score.TEST:, :, 0]
    number = np.arange(score.TEST, score.TEST + len(x)) % score.CASES
    truth, cases = score.temperatures(folder, score.TEST, x), np.array([f"Case{n + 1}" for n in number])
    ways = three_ways(maps, x, number, score.CASES)
    for name, of in list(ways.items())[1:]:
        off = np.array([b.power / a.power - 1 for a, b in zip(ways["many maps"], of)])
        print(f"{name}: total power too low in {(off < 0).sum():,} and too high in {(off > 0).sum():,} of {len(x):,} samples, on average {off.mean():+.1%}")
    print()
    rows = {f"{r}, {name}": score.scores(metric, score.predict(rule, x, of)[0], truth, cases)
            for r, rule in score.RULES.items() for name, of in ways.items()}
    print("| Rule | " + " | ".join(score.METRICS) + " |\n|---|" + "---:|" * len(score.METRICS))
    for name, s in rows.items():
        print(f"| {name} | " + " | ".join(f"{s['all'][key]:.3f}" for key in score.METRICS.values()) + " |")
    print("\nMAE for each package\n\n| Rule | " + " | ".join(dict.fromkeys(cases.tolist())) + " |\n|---|" + "---:|" * score.CASES)
    for name, s in rows.items():
        print(f"| {name} | " + " | ".join(f"{s[c][score.METRICS['MAE']]:.2f}" for c in dict.fromkeys(cases.tolist())) + " |")


if __name__ == "__main__":
    main()
