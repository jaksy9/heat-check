"""How much the rules owe to seeing many power maps of a package. Prints the tables of docs/one-map.md.

    python tools/one_map.py --data DATASETS --opentherm OPENTHERM

DATASETS   folder with level4_steady. Its power maps of train and all of test are read. Of the unseen packages (S5) nothing is opened
OPENTHERM  a clone of the benchmark at the commit in heat_check/__init__.py, for its metric file

The rules are the frozen ones and are scored on S4 test twice: with total power and power densities from the 1,080 maps of
train, as docs/rules.md says, and with both from the sample's own map alone, which is what a network gets to see.
"""
import argparse
import sys
from pathlib import Path

import h5py
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from heat_check import rules, score  # noqa: E402


def both_ways(maps: np.ndarray, x: np.ndarray, number: np.ndarray, packages: int) -> tuple:
    """The rules.Package of every sample of `x`: from the `maps` of its package, stored in turn, and from its own map alone."""
    many = [rules.package(maps[n::packages], *rules.sides(x[number == n])) for n in range(packages)]
    return [many[n] for n in number], [rules.package(one[None, rules.POWER], *rules.sides(one[None])) for one in x]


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
    many, own = both_ways(maps, x, number, score.CASES)
    lost = [1 - b.power / a.power for a, b in zip(many, own)]
    print(f"The own map shows too little power in {sum(v > 0 for v in lost):,} of {len(x):,} samples, on average {np.mean(lost):.1%} of the total is missing.\n")
    rows = {f"{r}, {name}": score.scores(metric, score.predict(rule, x, of)[0], truth, cases)
            for r, rule in score.RULES.items() for name, of in (("many maps", many), ("own map alone", own))}
    print("| Rule | " + " | ".join(score.METRICS) + " |\n|---|" + "---:|" * len(score.METRICS))
    for name, s in rows.items():
        print(f"| {name} | " + " | ".join(f"{s['all'][key]:.3f}" for key in score.METRICS.values()) + " |")
    print("\nMAE for each package\n\n| Rule | " + " | ".join(dict.fromkeys(cases.tolist())) + " |\n|---|" + "---:|" * score.CASES)
    for name, s in rows.items():
        print(f"| {name} | " + " | ".join(f"{s[c][score.METRICS['MAE']]:.2f}" for c in dict.fromkeys(cases.tolist())) + " |")


if __name__ == "__main__":
    main()
