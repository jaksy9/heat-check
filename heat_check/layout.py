"""Where the chiplets lie, read from one power map. No temperature is used.

The map has 64 x 64 points. A point (i, j) shows the power of a chiplet if (i * W / 63, j * H / 63) lies on it, with W and H
the sides of the interposer in mm. So every edge of a chiplet is known to one step between two points: that is its gap.
A layout is an array with one row per chiplet: power (W), two sides, the gap of its left edge (from, to) and the gap of its
lower edge (from, to), all in mm. The first side lies along the first axis of the map.
"""
import numpy as np

N = 64
POWER, WIDTH, HEIGHT, X0, X1, Y0, Y1 = range(7)
SMALL = 1e-6        # mm
BUDGET = 20_000     # steps to cover one connected area with chiplets
WAYS = 40           # ways to cover one area with the same number of chiplets that are kept


def touches_edge(q: np.ndarray) -> bool:
    """Whether a chiplet of this map lies on the edge of the interposer."""
    on = q > 0
    return bool(on[0].any() or on[-1].any() or on[:, 0].any() or on[:, -1].any())


def gap(first: int, last: int, side: float, size: float, margin: float) -> tuple:
    """From where to where the lower edge of a chiplet can lie that covers the points `first` to `last`."""
    step = size / (N - 1)
    low, high = max((first - 1) * step, last * step - side), min(first * step, (last + 1) * step - side)
    if high < low - SMALL:
        return None
    low, high = min(low, high), max(low, high)
    return tuple(float(np.clip(v, margin, max(margin, size - margin - side))) for v in (low, high))


def points(side: float, size: float) -> set:
    """How many points in a row a chiplet of this side can cover."""
    n = int(np.floor(side / (size / (N - 1)) + SMALL))
    return {n, n + 1} - {0}


def connected(mask: np.ndarray) -> list:
    """The points of every connected area, over four sides."""
    left = mask.copy()
    out = []
    for start in zip(*np.nonzero(mask)):
        if not left[start]:
            continue
        left[start] = False
        area, todo = [], [start]
        while todo:
            i, j = todo.pop()
            area.append((i, j))
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a < N and 0 <= b < N and left[a, b]:
                    left[a, b] = False
                    todo.append((a, b))
        out.append(area)
    return out


def apart(one: tuple, other: tuple) -> bool:
    """Whether two chiplets (side, side, gap, gap) can lie in their gaps without overlapping."""
    return any(b[2 + 2 * k + 1] >= a[2 + 2 * k] + a[k] - SMALL for a, b in ((one, other), (other, one)) for k in (0, 1))


def coverings(area: list, kinds: list, size: tuple, margin: float, most: int) -> dict:
    """All ways to cover one connected area with up to `most` chiplets, by their number. `kinds`: (points, points, side, side)."""
    left = np.zeros((N, N), bool)
    left[tuple(np.array(area).T)] = True
    found, steps, smallest = {}, 0, min(k[0] * k[1] for k in kinds)

    def go(open_points: int, chosen: list) -> None:
        nonlocal steps
        steps += 1
        if steps > BUDGET:
            return
        if not open_points:
            found.setdefault(len(chosen), []).append(np.array(chosen))
            return
        if len(chosen) == most or open_points < smallest:
            return
        i, j = divmod(int(np.argmax(left)), N)      # the first open point is the corner of a chiplet
        for a, b, w, h in kinds:
            if i + a > N or j + b > N or not left[i:i + a, j:j + b].all():
                continue
            x, y = gap(i, i + a - 1, w, size[0], margin), gap(j, j + b - 1, h, size[1], margin)
            new = (w, h, *x, *y) if x and y else None
            if new and all(apart(new, old) for old in chosen):
                left[i:i + a, j:j + b] = False
                go(open_points - a * b, [*chosen, new])
                left[i:i + a, j:j + b] = True

    go(len(area), [])
    return found


def room(chiplets: np.ndarray) -> float:
    """Log of the space that a covering leaves to its chiplets. The more, the likelier it is."""
    return float(np.log(np.maximum(chiplets[:, 3] - chiplets[:, 2], 1e-3)).sum() + np.log(np.maximum(chiplets[:, 5] - chiplets[:, 4], 1e-3)).sum())


def grouped(ways: list, step: tuple) -> list:
    """Coverings (likeliest first) that differ only in who owns the points between two touching chiplets become one with wider gaps: [(room, covering)]."""
    groups = []
    for way in ways:
        middle = way[:, [2, 4]] + way[:, [3, 5]]
        for g in groups:
            far = np.abs((g["middle"][:, None] - middle[None]) / 2 / np.array(step)).max(2)
            far[~np.isclose(g["chiplets"][:, None, 0], way[None, :, 0])] = np.inf
            match = far.argmin(1)
            if len(set(match)) == len(match) and far[np.arange(len(match)), match].max() <= 1:
                mine = way[match]
                g["chiplets"][:, [2, 4]] = np.minimum(g["chiplets"][:, [2, 4]], mine[:, [2, 4]])
                g["chiplets"][:, [3, 5]] = np.maximum(g["chiplets"][:, [3, 5]], mine[:, [3, 5]])
                g["room"] = float(np.logaddexp(g["room"], room(way)))
                break
        else:
            groups.append({"room": room(way), "middle": middle, "chiplets": way.copy()})
    return sorted(((g["room"], g["chiplets"]) for g in groups), key=lambda g: -g[0])


def layouts(q: np.ndarray, size: tuple, chiplets: list, margin: float = 0.) -> dict:
    """For every power value the areas of the map and how its chiplets can cover them: {power: [{number of chiplets: [layout, ...]}, ...]}.

    The likeliest layout comes first. `chiplets`: (power, side, side) of each, equal powers have equal sides. `margin`: how far
    from the edge all chiplets stay.
    """
    out = {}
    step = (size[0] / (N - 1), size[1] / (N - 1))
    for power in sorted({c[0] for c in chiplets}):
        same = [c for c in chiplets if c[0] == power]
        a, b = same[0][1:]
        sides = [(a, b)] if abs(a - b) < SMALL else [(a, b), (b, a)]
        kinds = sorted(((i, j, w, h) for w, h in sides for i in points(w, size[0]) for j in points(h, size[1])), key=lambda k: -k[0] * k[1])
        areas = connected(q == np.float32(power))
        out[power] = []
        for area in areas:
            found = coverings(area, kinds, size, margin, len(same) - len(areas) + 1)
            out[power].append({n: [np.column_stack([np.full(n, power), way]) for _, way in grouped(sorted(ways, key=room, reverse=True)[:300], step)[:WAYS]]
                               for n, ways in found.items()})
    return out


def likeliest(areas: list, count: int) -> list:
    """Which layout of each area together have `count` chiplets and leave them the most space: [(number, 0), ...]."""
    best = {0: (0., [])}
    for area in areas:
        new = {}
        for had, (space, chosen) in best.items():
            for n, ways in area.items():
                here = (space + room(ways[0][:, 1:]), [*chosen, (n, 0)])
                if had + n <= count and (had + n not in new or here[0] > new[had + n][0]):
                    new[had + n] = here
        best = new
    if count not in best:
        raise ValueError(f"no way to lay {count} chiplets")
    return best[count][1]


def rows(layouts: dict, choice: dict) -> np.ndarray:
    """The layout of the whole package for {power: [(number, which), ...]}."""
    return np.concatenate([layouts[p][k][n][which] for p, chosen in choice.items() for k, (n, which) in enumerate(chosen)])


def others(layouts: dict, choice: dict) -> list:
    """The choices one change away: another layout of one area, or a chiplet less in one area and one more in another."""
    out = []
    for p, chosen in choice.items():
        def change(new: dict) -> None:
            out.append({**choice, p: [new.get(k, old) for k, old in enumerate(chosen)]})
        for k, (n, which) in enumerate(chosen):
            for other in range(len(layouts[p][k][n])):
                if other != which:
                    change({k: (n, other)})
            for m, (more, _) in enumerate(chosen):
                if m != k and n - 1 in layouts[p][k] and more + 1 in layouts[p][m]:
                    change({k: (n - 1, 0), m: (more + 1, 0)})
    return out


def separations(chiplets: np.ndarray, at: np.ndarray) -> np.ndarray:
    """How far apart each pair a < b is, in mm, negative if it is not: (way, pair). Ways: b to the right of a, b above a, a to the right of b, a above b. Minus infinity if the gaps rule a way out."""
    a, b = np.triu_indices(len(chiplets), 1)
    side, low, high = chiplets[:, [WIDTH, HEIGHT]].T, chiplets[:, [X0, Y0]].T, chiplets[:, [X1, Y1]].T
    found = np.concatenate([at[:, v] - at[:, u] - side[:, u] for u, v in ((a, b), (b, a))])
    possible = np.concatenate([high[:, v] - low[:, u] - side[:, u] for u, v in ((a, b), (b, a))])
    return np.where(possible > -SMALL, found, -np.inf)


def overlap(chiplets: np.ndarray, at: np.ndarray) -> float:
    """How far the two chiplets that overlap most lie in each other, in mm."""
    return max(0.0, -float(separations(chiplets, at).max(0).min(initial=0)))


def least_squares(square: np.ndarray, pull: np.ndarray, conditions: np.ndarray, least: np.ndarray) -> np.ndarray | None:
    """The m with the smallest m S m / 2 - p m and G m >= h. None if there is none.

    Solved as "least distance programming" (Lawson and Hanson, Solving Least Squares Problems, chapter 23).
    """
    from scipy.linalg import solve_triangular
    from scipy.optimize import nnls
    root = np.linalg.cholesky(square)
    best = solve_triangular(root, pull, lower=True)
    g = solve_triangular(root, conditions.T, lower=True).T
    h = least - g @ best
    size = max(np.abs(h).max(), 1e-12)
    rows = np.concatenate([g.T, h[None] / size])
    x, left = nnls(rows, np.eye(len(rows))[-1], maxiter=100 * len(rows))
    if left < 1e-7:
        return None
    r = rows @ x
    return solve_triangular(root.T, best - r[:-1] / (r[-1] - 1) * size, lower=False)


def bounded(square: np.ndarray, pull: np.ndarray, chiplets: np.ndarray, at: np.ndarray) -> np.ndarray:
    """New places after the move m with the smallest m S m / 2 - p m that keeps every chiplet in its gap and lets none overlap. S and p number x of all chiplets, then y.

    Two chiplets get a condition only when they overlap, in the direction where they do so least. If the conditions
    contradict each other, chiplets may overlap.
    """
    count, z = len(chiplets), at.ravel()
    low, high = chiplets[:, [X0, Y0]].T.ravel(), chiplets[:, [X1, Y1]].T.ravel()
    side, free = chiplets[:, [WIDTH, HEIGHT]].T.ravel(), np.nonzero(high - low > 1e-9)[0]
    if not len(free):
        return low.reshape(2, -1)
    one = np.eye(len(z))[:, free]
    conditions, least = np.concatenate([one[free], -one[free]]), np.concatenate([(low - z)[free], (z - high)[free]])
    a, b = np.triu_indices(count, 1)
    has, new = np.zeros(len(a), bool), None
    for _ in range(20):
        move = least_squares(square[np.ix_(free, free)], pull[free], conditions, least)
        if move is None:
            break
        new = low.copy()
        new[free] = np.clip(z[free] + move, low[free], high[free])
        apart = separations(chiplets, new.reshape(2, -1))
        over = np.nonzero((apart.max(0) < -1e-6) & np.isfinite(apart.max(0)) & ~has)[0]
        if not len(over):
            break
        has[over] = True
        way = apart[:, over].argmax(0)
        first, second = np.where(way < 2, a[over], b[over]) + way % 2 * count, np.where(way < 2, b[over], a[over]) + way % 2 * count
        conditions = np.concatenate([conditions, one[second] - one[first]])
        least = np.concatenate([least, z[first] + side[first] - z[second]])
    return new.reshape(2, -1)


def spread(chiplets: np.ndarray, at: np.ndarray, weight: np.ndarray | None = None) -> np.ndarray:
    """The places nearest to `at` where no chiplets overlap and all stay in their gaps. `weight`: how hard each chiplet is to move."""
    hold = np.tile(np.ones(len(chiplets)) if weight is None else weight, 2)
    return bounded(np.diag(hold), np.zeros(len(hold)), chiplets, at)


def choose(layouts: dict, counts: dict) -> dict:
    """The likeliest layout of each power where together no chiplets have to overlap, one change after the other.

    First come pairs of chiplets that overlap wherever they lie in their gaps, then how far the others overlap.
    """
    choice = {p: likeliest(areas, counts[p]) for p, areas in layouts.items()}

    def wrong(c: dict) -> tuple:
        chiplets = rows(layouts, c)
        apart = separations(chiplets, middle(chiplets)).max(0)
        return int(np.isinf(apart).sum()), max(0.0, -float(apart[np.isfinite(apart)].min(initial=0)))

    now = wrong(choice)
    while now[0] or now[1] > 1e-3:
        tried = [(*wrong(c), -room(rows(layouts, c)[:, 1:]), c) for c in others(layouts, choice)]
        pairs, far, _, best = min(((n, round(d, 3), space, c) for n, d, space, c in tried), key=lambda t: t[:3], default=(*now, 0, None))
        if pairs > now[0] or pairs == now[0] and far > now[1] - 1e-3:
            break
        now, choice = (pairs, far), best
    return choice


def middle(chiplets: np.ndarray) -> np.ndarray:
    """Every chiplet in the middle of its gap, or as near to it as the others allow. Left and lower edges in mm, (2, chiplets)."""
    return spread(chiplets, (chiplets[:, [X0, Y0]] + chiplets[:, [X1, Y1]]).T / 2)
