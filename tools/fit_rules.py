"""Fit rules 2 and 3 on the ten known packages. Prints every number of "Rules 2 and 3 in full" in docs/rules.md.

    python tools/fit_rules.py --data DATASETS --cases ATPLACE/cases --opentherm OPENTHERM

DATASETS       folder with level4_steady. Its train and val part are read, not test. Of the unseen packages (S5) nothing is opened
ATPLACE/cases  the ten known packages (chiplet sizes and powers), from https://github.com/PKU-IDEA/ATPlace_pub. Only to compare
OPENTHERM      a clone of the benchmark at the commit in heat_check/__init__.py, for its metric file

The fit is least squares over all cells of all train samples. For a given width w of the blur, a and c follow from linear
equations. w is tried from 1 to 40 mm in steps of 1, then around the best one in steps of 0.1.
Total powers and power densities come from the power maps of train alone, as docs/rules.md says.
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import h5py
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from heat_check import rules, score  # noqa: E402
from check_data import read_case  # noqa: E402

CASES, TRAIN, KNOWN = score.CASES, score.TRAIN, score.TEST   # S4: train, then val up to KNOWN, then test
COARSE = np.arange(1.0, 41.0)                                # mm


class Fit:
    """Least squares for y = a * blurred q + c * rest, from sums over the cells of each sample. One list entry per package."""

    def __init__(self, q: list, y: list, sizes: list):
        self.q, self.y, self.sizes = q, y, sizes
        self.y1, self.yy = [v.sum((1, 2), dtype=float) for v in y], [self.dot(v, v) for v in y]
        self.known = {}

    @staticmethod
    def dot(a, b) -> float:
        return float(np.einsum("nij,nij->", a, b, dtype=float))

    def sums(self, w: float) -> list:
        """For each package: the blurred map added up for every sample, and over all samples its square and its product with y."""
        if w not in self.known:
            blurred = (rules.blur(q, *size, w) for q, size in zip(self.q, self.sizes))
            self.known[w] = [(b.sum((1, 2), dtype=float), self.dot(b, b), self.dot(b, y)) for b, y in zip(blurred, self.y)]
        return self.known[w]

    def at(self, w: float, rest, keep) -> tuple:
        """(sum of squares that is left, {a, w, c}) for one width. `rest`: a value per sample for every package, or None."""
        mine = self.sums(w)
        m, v = np.zeros((2, 2)), np.zeros(2)
        for n in keep:
            b1, bb, by = mine[n]
            m[0, 0] += bb
            v[0] += by
            if rest is not None:
                m[0, 1] += rest[n] @ b1
                m[1, 1] += rest[n] @ rest[n] * self.y[n][0].size
                v[1] += rest[n] @ self.y1[n]
        m[1, 0] = m[0, 1]
        size = 1 if rest is None else 2
        z = np.linalg.solve(m[:size, :size], v[:size])
        return sum(self.yy[n] for n in keep) - z @ v[:size], dict(zip(("a", "w", "c"), (z[0], w, *z[1:])))

    def best(self, rest, keep) -> dict:
        """The numbers with the smallest sum of squares over the packages `keep`."""
        def smallest(widths):
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(self.sums, [w for w in widths if w not in self.known]))
            return min((self.at(w, rest, keep) for w in widths), key=lambda one: one[0])[1]

        middle = smallest(COARSE.tolist())["w"]
        return smallest([round(middle + i / 10, 1) for i in range(-9, 10)])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--cases", type=Path, required=True)
    ap.add_argument("--opentherm", type=Path, required=True)
    args = ap.parse_args()
    metric = score.benchmark_metric(args.opentherm)
    with h5py.File(args.data / "level4_steady" / "input.mat") as f:
        watt, cooling = f["data"][:TRAIN, rules.POWER, 0], f["data"][:TRAIN, rules.AMBIENT:, 0, 0, 0].astype(float)
        x = f["data"][TRAIN:KNOWN, :, 0]
    with h5py.File(args.data / "level4_steady" / "output.mat") as f:
        truth = f["data"][:KNOWN, 0]

    known, sizes, q, y, rest = [], [], [], [], []
    print("| Case | Total power (W) | in the case file | Largest difference of a power density from the case file |\n|---|---:|---:|---:|")
    for n in range(CASES):
        size, maps, (ambient, _, r_conv) = rules.sides(x[n:n + 1]), watt[n::CASES], cooling[n::CASES].T
        known.append(rules.package(maps, *size))
        sizes.append(size)
        q.append(rules.densities(maps, known[n].density).astype(np.float32))
        y.append((truth[n:TRAIN:CASES] - (ambient + known[n].power * r_conv)[:, None, None]).astype(np.float32))
        rest.append(known[n].power * rules.growth(r_conv, *size))
        file = read_case(args.cases, n + 1)
        off = max(abs(known[n].density[p] / (p / (a * b)) - 1) for p, a, b in file["chiplets"])
        print(f"| {n + 1} | {known[n].power:g} | {file['power']:g} | {off:.1%} |")

    fit, every = Fit(q, y, sizes), range(CASES)
    number, val = np.arange(TRAIN, KNOWN) % CASES, truth[TRAIN:KNOWN, None]

    def predict(rule, numbers, n):
        return rule(x[number == n], known[n], **numbers)

    def scores(maps, n):
        return score.scores(metric, maps[:, None], val[number == n], np.zeros(len(maps)))["all"]

    line = lambda cells: "| " + " | ".join(cells) + " |"                                       # noqa: E731
    show = lambda numbers: ", ".join(f"{k} = {v:.4g}" for k, v in numbers.items())             # noqa: E731
    row = lambda s: [f"{s[key]:.{3 if name == 'R2' else 2}f}" for name, key in score.METRICS.items()]   # noqa: E731
    for name, rule, extra, frozen in (("Rule 2", rules.rule_2, None, rules.RULE_2), ("Rule 3", rules.rule_3, rest, rules.RULE_3)):
        best = fit.best(extra, every)
        print(f"\n## {name}\n\nFitted on train: {show(best)}\nIn heat_check/rules.py: {show(frozen)}")
        near = [f"{w:g} mm: {100 * (fit.at(w, extra, every)[0] / fit.at(best['w'], extra, every)[0] - 1):.2f} %" for w in (best["w"] - 1, best["w"] + 1)]
        print("More squared error with another width (a and c fitted again): " + ", ".join(near))
        left_out = [fit.best(extra, [m for m in every if m != n]) for n in every]
        print("\nS4 val, with the numbers of heat_check/rules.py. Last column: MAE if the package is left out of the fit\n")
        print(line(["Case", *score.METRICS, "MAE, left out"]) + "\n|---|" + "---:|" * 7)
        mine = [scores(predict(rule, frozen, n), n) for n in every]
        others = [scores(predict(rule, left_out[n], n), n) for n in every]
        mean = lambda many: {key: np.mean([s[key] for s in many]) for key in score.METRICS.values()}   # noqa: E731
        for title, s, o in [*((str(n + 1), mine[n], others[n]) for n in every), ("Mean", mean(mine), mean(others))]:
            print(line([title, *row(s), f"{o[score.METRICS['MAE']]:.2f}"]))
        print("\nLeft out, mean of the ten packages: " + ", ".join(f"{k} {v}" for k, v in zip(score.METRICS, row(mean(others)))))
        print("Fitted without one package: " + ", ".join(f"{k} {min(z[k] for z in left_out):.4g} to {max(z[k] for z in left_out):.4g}" for k in best))


if __name__ == "__main__":
    main()
