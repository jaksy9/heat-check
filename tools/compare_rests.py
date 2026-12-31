"""Compare forms for the rest in rule 3 on the ten known packages. Prints every number of docs/rule-3.md.

    python tools/compare_rests.py --data DATASETS --cases ATPLACE/cases --opentherm OPENTHERM

DATASETS       folder with level4_steady. Only its train and val part are read; of the unseen packages (S5) nothing is opened
ATPLACE/cases  the ten known packages (chiplet sizes and powers), from https://github.com/PKU-IDEA/ATPlace_pub
OPENTHERM      the benchmark's repository at the commit in heat_check/__init__.py, for its metric file

Rule 3 is T_amb + P * (R_conv + rest) + a * (G(w) * q). Every form of the rest has one fitted factor c, unless its name says
otherwise. a, w and c are fitted on train by least squares over all cells, w on a grid. Two scores on val:
- all ten: fitted on ten packages, scored on the same ten
- left out: fitted on nine packages, scored on the tenth, ten times. This is the one that decides, because the unseen
  packages are left out in the same way.
"""
import argparse
import hashlib
import importlib.util
import sys
from pathlib import Path

import h5py
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from heat_check import OPENTHERM_METRICS_SHA256  # noqa: E402
from check_data import CASES, read_case  # noqa: E402

TRAIN, KNOWN = 10800, 12000                                  # S4: train, then val, then test. The test part is not read
SINK_K, SINK_T = 400.0, 0.0069                               # W/(m K) and m, HotSpot's own hotspot.config
PUBLISHED = "c * whole spreading resistance"
NEW = "**c * R_s, its growth (new rule 3)**"
WIDTHS = [*np.arange(1, 15, 0.5), *np.arange(15, 41, 2.5)]   # mm


def spreading(r_conv, source, plate, k, t):
    """Spreading resistance (K/W) of a plate cooled on its other side. Areas in m2. Lee 1998, equations 1 and 2."""
    lam = np.pi ** 1.5 / np.sqrt(plate) + 1 / np.sqrt(source)
    x, th = lam * k * plate * r_conv, np.tanh(lam * t)
    return (np.sqrt(plate) - np.sqrt(source)) / (k * np.sqrt(np.pi * plate * source)) * (x + th) / (1 + x * th)


def growth(r_conv, width, height, k=SINK_K, t=SINK_T):
    """The new R_s of rule 3: how much the spreading resistance grows from R_conv = 0 to the given one. Sides in m."""
    source, plate = width * height, (2 * (width + height)) ** 2
    return spreading(r_conv, source, plate, k, t) - spreading(0.0, source, plate, k, t)


def blur(q, size, w):
    """The maps q (n, 64, 64) blurred with a Gaussian of width w (mm). Outside the interposer there is no power."""
    sides = []
    for length in size:
        x = np.linspace(0, length, 64)
        sides.append((np.exp(-0.5 * ((x[:, None] - x) / w) ** 2) * (length / 63) / (w * np.sqrt(2 * np.pi))).astype(np.float32))
    return sides[0] @ q @ sides[1].T


def load_metrics(folder: Path):
    path = folder / "utils" / "metrics.py"
    if hashlib.sha256(path.read_bytes()).hexdigest() != OPENTHERM_METRICS_SHA256:
        raise SystemExit(f"{path} is not the metric file that heat_check/__init__.py names")
    spec = importlib.util.spec_from_file_location("opentherm_metrics", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module._compute_additional_test_metrics


class Fit:
    """Least squares for a and the factors of the rests, for every width, from sums over the cells of each sample."""

    def __init__(self, q, y, sizes, case):
        self.y1, self.yy, self.cells = y.sum((1, 2), dtype=float), np.einsum("nij,nij->n", y, y, dtype=float), y[0].size
        self.sums = {}
        for w in WIDTHS:
            b = np.empty_like(y)
            for n, size in enumerate(sizes):
                b[case == n] = blur(q[case == n], size, w)
            self.sums[w] = b.sum((1, 2), dtype=float), np.einsum("nij,nij->n", b, b, dtype=float), np.einsum("nij,nij->n", b, y, dtype=float)

    def best(self, rests, keep):
        """(w, a, factors) for y = a * blurred + sum of factor * rest. A rest is one number per sample, already times P."""
        found = None
        u = [r[keep] for r in rests]
        for w, (b1, bb, by) in self.sums.items():
            m, v = np.zeros((len(u) + 1,) * 2), np.zeros(len(u) + 1)
            m[0, 0], v[0] = bb[keep].sum(), by[keep].sum()
            for i, ui in enumerate(u, 1):
                m[0, i] = m[i, 0] = (ui * b1[keep]).sum()
                v[i] = (ui * self.y1[keep]).sum()
                for j, uj in enumerate(u, 1):
                    m[i, j] = (ui * uj).sum() * self.cells
            z = np.linalg.solve(m, v)
            sse = self.yy[keep].sum() - z @ v
            if found is None or sse < found[0]:
                found = sse, w, z[0], z[1:]
        return found[1:]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--cases", type=Path, required=True)
    ap.add_argument("--opentherm", type=Path, required=True)
    args = ap.parse_args()
    metrics = load_metrics(args.opentherm)
    cases = [read_case(args.cases, n) for n in range(1, CASES + 1)]
    sizes = [c["size"] for c in cases]

    with h5py.File(args.data / "level4_steady" / "input.mat") as f, h5py.File(args.data / "level4_steady" / "output.mat") as g:
        watt = f["data"][:KNOWN, 0, 0]
        amb, r = f["data"][:KNOWN, 4, 0, 0, 0].astype(float), f["data"][:KNOWN, 6, 0, 0, 0].astype(float)
        truth = g["data"][:KNOWN, 0]
    case = np.arange(KNOWN) % CASES
    power = np.array([c["power"] for c in cases])[case]
    width, height = (np.array([s[i] / 1000 for s in sizes])[case] for i in (0, 1))
    area = width * height * 1e6                              # mm2
    q = np.zeros_like(watt)                                  # W/mm2: the power of a chiplet over its area
    for n, c in enumerate(cases):
        for p, a, b in c["chiplets"]:
            q[n::CASES][watt[n::CASES] == np.float32(p)] = p / (a * b)
    if ((q > 0) != (watt > 0)).any():
        raise SystemExit("a power map holds a value that the case file does not name")
    y = (truth - (amb + power * r)[:, None, None]).astype(np.float32)
    train, val = np.arange(TRAIN), np.arange(TRAIN, KNOWN)

    one = np.ones(KNOWN)
    source, plate = width * height, (2 * (width + height)) ** 2
    whole, at_zero = (spreading(x, source, plate, SINK_K, SINK_T) for x in (r, 0.0))
    forms = {
        "no rest (rule 2)": [],
        "c (rule 3 until now)": [one],
        "c / area": [1 / area],
        "c / sqrt(area)": [1 / np.sqrt(area)],
        "c * sqrt(R)": [np.sqrt(r)],
        "c * R^(1/3)": [np.cbrt(r)],
        "c * R^(1/4)": [r ** 0.25],
        "c * log(R / 0.00087)": [np.log(r / 0.00087)],     # the smallest R of all ten packages, also in "left out"
        "c * sqrt(R) / area^(1/4)": [np.sqrt(r) / area ** 0.25],
        PUBLISHED: [whole],
        NEW: [growth(r, width, height)],
        "the same, heatsink 5 mm thick": [growth(r, width, height, t=0.005)],
        "the same, heatsink 9 mm thick": [growth(r, width, height, t=0.009)],
        "the same, heatsink with 300 W/(m K)": [growth(r, width, height, k=300)],
        "the same, heatsink with 500 W/(m K)": [growth(r, width, height, k=500)],
        "two factors: R_s, and the formula at R = 0": [growth(r, width, height), at_zero],
    }
    fit = Fit(q[train], y[train], sizes, case[train])

    def predict(rests, w, a, c, i):
        out = np.empty((len(i), 64, 64))
        for n, size in enumerate(sizes):
            s = case[i] == n
            level = amb[i[s]] + power[i[s]] * (r[i[s]] + sum(z * g[i[s]] for z, g in zip(c, rests)))
            out[s] = level[:, None, None] + a * blur(q[i[s]], size, w)
        return out

    def score(pred, i):
        return {k[2:]: v for k, v in metrics(pred, truth[i].astype(float), "v").items()}

    print("MAE in K on S4 val, by the benchmark's metric file\n")
    print("| Rest | w (mm) | a | c | All ten | Left out | Case 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |")
    print("|---|---:|---:|---|" + "---:|" * 12)
    keys = {"rmse": "RMSE", "mean_absolute_error": "MAE", "r2": "R2", "max_absolute_error": "MaxAE", "max_temperature_error": "Peak error", "topk50_temperature_difference": "Top-50 MAE"}
    table = {}
    for name, rests in forms.items():
        scaled = [power[train] * g[train] for g in rests]
        w, a, c = fit.best(scaled, np.ones(TRAIN, bool))
        ten = score(predict(rests, w, a, c, val), val)["mean_absolute_error"]
        table[name] = []
        for n in range(CASES):
            i = val[case[val] == n]
            one_left = score(predict(rests, *fit.best(scaled, case[train] != n), i), i)
            table[name].append([one_left[k] for k in keys])
        left = [v[list(keys).index("mean_absolute_error")] for v in table[name]]
        print(f"| {name} | {w:g} | {a:.1f} | {', '.join(f'{z:.3g}' for z in c) or '-'} | {ten:.2f} | {np.mean(left):.2f} | "
              + " | ".join(f"{v:.1f}" for v in left) + " |")

    def line(name, values):
        return f"| {name} | " + " | ".join(f"{v:.3f}" if k == "r2" else f"{v:.2f}" for k, v in zip(keys, values)) + " |"

    head = " | ".join(keys.values()) + " |\n|---|" + "---:|" * len(keys)
    print("\nEvery metric, left out, mean of the ten packages\n\n| Rest | " + head)
    for name, rows in table.items():
        print(line(name, np.mean(rows, axis=0)))
    for name in (NEW, PUBLISHED):
        print(f"\nEvery metric, left out, each package: {name}\n\n| Case | " + head)
        for n, values in enumerate(table[name], 1):
            print(line(n, values))

    # The best that any rest could do: one free level per sample. a and w are fitted on train without the levels.
    best = min(((fit.yy - fit.y1 ** 2 / 4096).sum() - (by - b1 * fit.y1 / 4096).sum() ** 2 / (bb - b1 ** 2 / 4096).sum(), w,
                (by - b1 * fit.y1 / 4096).sum() / (bb - b1 ** 2 / 4096).sum()) for w, (b1, bb, by) in fit.sums.items())
    miss = truth[val] - predict([], best[1], best[2], [], val)
    miss -= np.median(miss, (1, 2), keepdims=True)
    print(f"\nWith the best possible level for every single sample (no rule can know it): MAE {np.abs(miss).mean():.2f} K, w {best[1]:g} mm, a {best[2]:.1f}")
    print(f"The article's own example (it says 0.66): {spreading(1.0, 0.025 ** 2, 0.1 ** 2, 200, 0.0013):.3f} K/W")


if __name__ == "__main__":
    main()
