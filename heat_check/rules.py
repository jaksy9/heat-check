"""The rules as docs/rules.md freezes them. Everything here is made from the inputs, never from a temperature.

`x` is a block of samples as the benchmark stores them, without the empty axis: (samples, channels, 64, 64).
"""
import numpy as np

# The seven channels of S4 and S5
POWER, GRID_X, GRID_Y, CONDUCTIVITY, AMBIENT, H, R_CONV = range(7)
# The two ways to the total power may differ by this part of it. Chosen on the known packages (tools/check_power.py).
TOLERANCE = 0.03
# What the benchmark's paper says about the unseen packages (arXiv 2608.23977v5, page 3 and table XII on page 9), each with
# the difference that is allowed: half of the last digit, for the covered part 2 % more because the maps are coarse.
PUBLISHED = {
    "Case11": {"chiplets": (80, 0), "covered part": (0.32, 0.0114)},
    "Case12": {"W per mm2": (0.85, 0.005)},
    "Case13": {"chiplets": (25, 0)},
    "Case14": {"share of the strongest": (0.909, 0.0005)},
    "Case15": {"covered part": (0.681, 0.0141)},
}
FROM_THE_COUNT = {"chiplets", "W per mm2", "share of the strongest"}   # wrong if the count is wrong
MAPS = 1000   # of every unseen package


def areas(q: np.ndarray) -> dict:
    """The connected areas of one power map: for every power value the size of each area in cells.

    Cells are connected over their four sides. Touching chiplets of equal power are one area.
    """
    n, m = q.shape
    cells = q.ravel().tolist()
    found = {}
    for start, power in enumerate(cells):
        if power <= 0:
            continue
        cells[start], todo, size = 0, [start], 0
        while todo:
            at = todo.pop()
            size += 1
            row, col = divmod(at, m)
            for near, inside in ((at - m, row > 0), (at + m, row < n - 1), (at - 1, col > 0), (at + 1, col < m - 1)):
                if inside and cells[near] == power:
                    cells[near] = 0
                    todo.append(near)
        found.setdefault(power, []).append(size)
    return found


def chiplets(found: list) -> dict:
    """Count the chiplets of one package from the `areas` of many of its power maps: {power: (counted, by size)}.

    counted  the largest number of areas that any map shows. Never too high, and right as soon as in one map no two
             chiplets of this power touch.
    by size  the mean number of covered cells divided by the size of one chiplet, as a second way. That size is the mean
             over the areas of the maps with the largest number, without those above 1.5 times their median (the lower of the
             two middle ones): such an area is two chiplets in one. It cannot help where the chiplets of a power touch in
             every map, all of them or most.
    """
    out = {}
    for power in sorted({p for one in found for p in one}):
        sizes = [one.get(power, []) for one in found]
        most = max(map(len, sizes))
        single = np.sort(np.concatenate([s for s in sizes if len(s) == most]))
        single = single[single <= 1.5 * single[(len(single) - 1) // 2]]
        out[power] = (most, float(np.mean([sum(s) for s in sizes]) / single.mean()))
    return out


def total_power(counts: dict) -> tuple:
    """Total power of a package in W from `chiplets`: by the count, which is the P of the rules, and by size."""
    return sum(p * n for p, (n, _) in counts.items()), sum(p * n for p, (_, n) in counts.items())


def rule_1(x: np.ndarray, power) -> np.ndarray:
    """Energy balance: ambient temperature + total power * convection resistance, in kelvin, the same in every cell."""
    power = np.broadcast_to(np.asarray(power, float), len(x))
    return (x[:, AMBIENT] + power[:, None, None] * x[:, R_CONV]).astype(np.float32)


def input_problems(x: np.ndarray) -> list:
    """What does not fit the channels and units of S4 (docs/data.md) in the samples of one package."""
    out = []

    def must(ok, text):
        if not ok:
            out.append(text)

    if x.ndim != 4 or x.shape[1:] != (7, 64, 64):
        return [f"the shape is {x.shape}"]
    must(np.isfinite(x).all(), "not every number is finite")
    width, height = (float(x[0, c].max()) for c in (GRID_X, GRID_Y))
    step = np.linspace(0, 1, 64)
    must(np.allclose(x[:, GRID_X], width * step[:, None], atol=1e-3) and np.allclose(x[:, GRID_Y], height * step, atol=1e-3),
         "grid_x and grid_y are not 64 equal steps from 0, the same in every sample, with grid_x along the first axis")
    must((x[:, POWER] > 0).any((1, 2)).all(), "a power map is empty")
    must((x[:, POWER] >= 0).all() and (x[:, CONDUCTIVITY][x[:, POWER] > 0] == 100).all(),
         "a power below 0, or a chiplet whose conductivity is not 100")
    must((x[:, AMBIENT:] == x[:, AMBIENT:, :1, :1]).all(), "a cooling channel is not one value per sample")
    ambient, h, r = x[:, AMBIENT:, 0, 0].astype(float).T
    must(ambient.min() >= 298.1 and ambient.max() <= 328.2, "ambient_K is outside 25 to 55 degrees Celsius")
    must(h.min() >= 499 and h.max() <= 20001, "h_w_m2k is outside 500 to 20,000")
    must(np.allclose(r * h * (2 * (width + height) / 1000) ** 2, 1, atol=0.01), "r_convec is not 1 / (h * heatsink area)")
    return out


def facts(x: np.ndarray, counts: dict) -> dict:
    """The numbers of a package that the benchmark's paper also gives for some: W per mm2 and covered part of the interposer."""
    power = total_power(counts)[0]
    return {"chiplets": sum(n for n, _ in counts.values()),
            "W per mm2": power / (float(x[0, GRID_X].max()) * float(x[0, GRID_Y].max())),
            "share of the strongest": max(counts) / power,
            "covered part": float((x[:, POWER] > 0).sum((1, 2)).mean()) / 63 ** 2}   # the cells are size / 63 wide


def power_problems(x: np.ndarray, counts: dict, published: dict) -> list:
    """What speaks against the counted total power of one package. Empty: it may be used.

    The second way is asked only if the paper gives no number that depends on the count. It takes chiplets of equal power
    for equally large, so it could stop a right count.
    """
    by_count, by_size = total_power(counts)
    out = []
    if not FROM_THE_COUNT & set(published) and abs(by_size / by_count - 1) > TOLERANCE:
        out.append(f"total power is {by_count:.1f} W by the count and {by_size:.1f} W by size")
    mine = facts(x, counts)
    for name, (value, allowed) in published.items():
        if abs(mine[name] - value) > allowed + 1e-9:
            out.append(f"{name}: {mine[name]:.4g} here, {value} in the paper")
    return out


def unseen_power(x: np.ndarray, cases: list) -> dict:
    """The gate before the temperatures of the unseen packages: {case: total power in W}, or a ValueError with every problem.

    `x` is all of S5's input.mat, `cases` the case of every sample from manifest.json. A program that scores S5 calls this
    first and opens output.mat only after it.
    """
    cases, out, problems = np.array(cases), {}, []
    if len(cases) != len(x) or {str(c): int((cases == c).sum()) for c in set(cases)} != dict.fromkeys(PUBLISHED, MAPS):
        raise ValueError(f"{len(x)} samples and {len(cases)} entries in the manifest, not {MAPS} for each of {', '.join(PUBLISHED)}")
    for case, published in PUBLISHED.items():
        mine = x[cases == case]
        found = input_problems(mine)
        if not found:
            counts = chiplets([areas(q) for q in mine[:, POWER]])
            found = power_problems(mine, counts, published)
            out[case] = total_power(counts)[0]
        problems += [f"{case}: {text}" for text in found]
    if problems:
        raise ValueError("; ".join(problems))
    return out
