"""How rules 4 and 5 read the one power map of a sample: every way that was tried. Prints the tables of docs/one-map.md.

    python tools/one_map.py --data DATASETS --opentherm OPENTHERM [--fit]

DATASETS   folder with level4_steady. Its power maps of train and all of val are read, not test. Of the unseen packages (S5)
           nothing is opened
--fit      prints another table in place of these: a, w and c fitted on train again, now with single maps. For that the
           temperatures of train are read too
OPENTHERM  a clone of the benchmark at the commit in heat_check/__init__.py, for its metric file

Rules 2 and 3 are scored on S4 val with total power and power densities from
- many maps: the 1,080 of train, as docs/rules.md says for rules 2 and 3
- one map, by areas: the sample's own map. Every connected area of equal power is one chiplet
- one map, by size: the chiplets of a power are counted as covered cells over the size of one chiplet. That size is
  "smallest area": the smallest connected area of this power in the map
  "smallest lines": the smallest product of the two lines through a cell (rules.runs)
  "mean lines": the mean of these products up to 1.5 times the smallest one
  It is rounded "in total" for all areas of a power together, or "for each area", at least one chiplet there.
The last one, "mean lines, for each area", is rules.one_map.
"""
import argparse
import sys
from fractions import Fraction
from pathlib import Path

import h5py
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from heat_check import rules, score  # noqa: E402
from fit_rules import Fit  # noqa: E402

WAYS = ["areas", *(f"{size}, {rounded}" for size in ("smallest area", "smallest lines", "mean lines") for rounded in ("in total", "for each area"))]


def read(q: np.ndarray, width: float, height: float) -> dict:
    """{way: rules.Package} of one map."""
    product, cell = rules.runs(q) * rules.runs(q.T).T, width * height / 63 ** 2
    power, density = dict.fromkeys(WAYS, 0.0), {way: {} for way in WAYS}
    for p, found in rules.areas(q).items():
        lines = product[q == p]
        kept = lines[lines <= 1.5 * lines.min()]
        size = {"smallest area": min(found), "smallest lines": int(lines.min()), "mean lines": Fraction(int(kept.sum()), len(kept))}
        for way in WAYS:
            name, _, rounded = way.partition(", ")
            n = (len(found) if way == "areas" else round(sum(found) / size[name]) if rounded == "in total"
                 else sum(max(1, round(cells / size[name])) for cells in found))
            n = max(1, n)
            power[way] += p * n
            density[way][p] = p * n / (sum(found) * cell)
    return {way: rules.Package(power[way], density[way]) for way in WAYS}


def fit_again(maps: np.ndarray, ambient: np.ndarray, r_conv: np.ndarray, truth: np.ndarray, sizes: list) -> tuple:
    """The numbers of rules 2 and 3 as tools/fit_rules.py fits them, but every sample has what rules.one_map reads in its own map.

    One entry for each sample, the packages in turn as in S4. `sizes`: the two sides of each package in mm.
    """
    q, y, rest = [], [], []
    for n, size in enumerate(sizes):
        mine, r = maps[n::len(sizes)], r_conv[n::len(sizes)]
        own = [rules.one_map(one, *size) for one in mine]
        power = np.array([one.power for one in own])
        q.append(np.concatenate([rules.densities(one[None], of.density) for one, of in zip(mine, own)]).astype(np.float32))
        y.append((truth[n::len(sizes)] - (ambient[n::len(sizes)] + power * r)[:, None, None]).astype(np.float32))
        rest.append(power * rules.growth(r, *size))
    fit, every = Fit(q, y, sizes), range(len(sizes))
    return tuple({k: float(f"{v:.4g}") for k, v in fit.best(extra, every).items()} for extra in (None, rest))


def print_fit(folder: Path, metric, x: np.ndarray, truth: np.ndarray, cases: np.ndarray) -> None:
    """S4 val, every sample with its own map: with the numbers of heat_check/rules.py and with those fitted on single maps."""
    with h5py.File(folder / "input.mat") as f:
        maps, cooling = f["data"][:score.TRAIN, rules.POWER, 0], f["data"][:score.TRAIN, rules.AMBIENT:, 0, 0, 0].astype(float)
    with h5py.File(folder / "output.mat") as f:
        known = f["data"][:score.TRAIN, 0]
    sizes = [rules.sides(x[n:n + 1]) for n in range(score.CASES)]
    again = fit_again(maps, cooling[:, 0], cooling[:, 2], known, sizes)
    own = [rules.one_map(one[rules.POWER], *rules.sides(one[None])) for one in x]
    packages = list(dict.fromkeys(cases.tolist()))
    print("| Rule | Fitted with | Numbers | " + " | ".join(score.METRICS) + " | MAE of " + " | ".join(packages) + " |\n|---|---|---|" + "---:|" * (len(score.METRICS) + len(packages)))
    for name, rule, frozen, new in (("4", rules.rule_2, rules.RULE_2, again[0]), ("5", rules.rule_3, rules.RULE_3, again[1])):
        for title, numbers in (("many maps (frozen)", frozen), ("single maps", new)):
            s = score.scores(metric, score.predict(lambda one, of: rule(one, of, **numbers), x, own)[0], truth, cases)
            print(f"| {name} | {title} | " + ", ".join(f"{k} = {v:g}" for k, v in numbers.items()) + " | "
                  + " | ".join(f"{s['all'][key]:.{3 if key == 'r2' else 2}f}" for key in score.METRICS.values()) + " | "
                  + " | ".join(f"{s[c][score.METRICS['MAE']]:.2f}" for c in packages) + " |")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--opentherm", type=Path, required=True)
    ap.add_argument("--fit", action="store_true")
    args = ap.parse_args()
    metric, folder = score.benchmark_metric(args.opentherm), args.data / "level4_steady"
    with h5py.File(folder / "input.mat") as f:
        maps, x = f["data"][:score.TRAIN, rules.POWER, 0], f["data"][score.TRAIN:score.TEST, :, 0]
    with h5py.File(folder / "output.mat") as f:
        truth = f["data"][score.TRAIN:score.TEST]
    number = np.arange(score.TRAIN, score.TEST) % score.CASES
    cases = np.array([f"Case{n + 1}" for n in number])
    if args.fit:
        return print_fit(folder, metric, x, truth, cases)
    many = [rules.package(maps[n::score.CASES], *rules.sides(x[number == n])) for n in range(score.CASES)]
    own = [read(one[rules.POWER], *rules.sides(one[None])) for one in x]
    ways = {"many maps": [many[n] for n in number], **{way: [one[way] for one in own] for way in WAYS}}

    off = np.array([b.power / a.power - 1 for a, b in zip(ways["many maps"], ways[WAYS[-1]])])
    print("| The last way | " + " | ".join(dict.fromkeys(cases.tolist())) + " |\n|---|" + "---:|" * score.CASES)
    for title, wrong in (("too little power", off < 0), ("too much", off > 0)):
        print(f"| {title} | " + " | ".join(f"{wrong[number == n].mean():.0%}" for n in range(score.CASES)) + " |")
    print("\n| One map, read by | too little power | too much | mean difference |\n|---|---:|---:|---:|")
    for way in WAYS:
        off = np.array([b.power / a.power - 1 for a, b in zip(ways["many maps"], ways[way])])
        print(f"| {way} | {(off < 0).mean():.0%} | {(off > 0).mean():.0%} | {off.mean():+.1%} |")
    for name, rule, one in (("Rule 2", rules.rule_2, "Rule 4"), ("Rule 3", rules.rule_3, "Rule 5")):
        rows = {way: score.scores(metric, score.predict(rule, x, of)[0], truth, cases) for way, of in ways.items()}
        print(f"\n{name}, all samples\n\n| Read by | " + " | ".join(score.METRICS) + " |\n|---|" + "---:|" * len(score.METRICS))
        for way, s in rows.items():
            print(f"| {way} | " + " | ".join(f"{s['all'][key]:.{3 if key == 'r2' else 2}f}" for key in score.METRICS.values()) + " |")
        print(f"\n{name}, MAE for each package\n\n| Read by | " + " | ".join(dict.fromkeys(cases.tolist())) + " |\n|---|" + "---:|" * score.CASES)
        for way, s in rows.items():
            print(f"| {way} | " + " | ".join(f"{s[c][score.METRICS['MAE']]:.2f}" for c in dict.fromkeys(cases.tolist())) + " |")
        each = [[rows[WAYS[-1]][f"Case{n + 1}"][key] for key in score.METRICS.values()] for n in range(score.CASES)]
        print(f"\n{one}, each package\n\n| Case | " + " | ".join(score.METRICS) + " |\n|---|" + "---:|" * len(score.METRICS))
        for title, values in [*enumerate(each, 1), ("Mean", np.mean(each, axis=0))]:
            print(f"| {title} | " + " | ".join(f"{v:.{3 if m == 'R2' else 2}f}" for m, v in zip(score.METRICS, values)) + " |")


if __name__ == "__main__":
    main()
