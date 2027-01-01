"""Move the chiplets of one sample inside the gaps of its power map until HotSpot's equations fit its temperatures best.

Nothing else is fitted. This asks whether the settings can be right, so it uses the temperatures: it is no prediction.
"""
import numpy as np

from heat_check import hotspot, layout
from heat_check.layout import HEIGHT, POWER, WIDTH, X0, X1, Y0, Y1

GOOD = 0.0032       # K. Labels have two decimals; rounding alone gives a mean error of 0.0025
GAIN = 0.03         # a step that takes less than this part off the squared error is the last one
JUMP = 0.01         # the same for a jump
WORST = 8           # chiplets that one jump looks at
TERMS = 4           # of the guess what a jump does
EXACT = 8           # jumps that are solved in full, the best guesses first


def placed(chiplets: np.ndarray) -> np.ndarray:
    return np.array(layout.middle(chiplets))


class Placing:
    def __init__(self, settings: hotspot.Settings, sample: dict, truth: np.ndarray, start: tuple | None = None):
        """`sample`: size, counts (chiplets of each power), layouts (from layout.layouts), filler, r_conv, ambient. `truth`: the label.
        `start`: a layout and positions to begin with, else the likeliest layout with every chiplet in the middle of its gap."""
        self.settings, self.given, self.truth = settings, sample, truth
        self.choice = {p: layout.likeliest(areas, sample["counts"][p]) for p, areas in sample["layouts"].items()}
        self.solved = 0
        self.take(*self.solve(*(start or [layout.rows(sample["layouts"], self.choice)])))
        self.before = self.mean_error()

    def sample(self, chiplets: np.ndarray) -> hotspot.Sample:
        g = self.given
        return hotspot.Sample(g["size"], chiplets[:, POWER], chiplets[:, [WIDTH, HEIGHT]].T, g["filler"], g["r_conv"], g["ambient"])

    def solve(self, chiplets: np.ndarray, at: np.ndarray | None = None) -> tuple:
        at = placed(chiplets) if at is None else at
        self.solved += 1
        return (chiplets, at, *hotspot.solve(self.settings, self.sample(chiplets), at))

    def take(self, chiplets, at, t, factors) -> None:
        self.now, self.at, self.t, self.factors = chiplets, at, t, factors
        self.low, self.high = chiplets[:, [X0, Y0]].T.ravel(), chiplets[:, [X1, Y1]].T.ravel()
        self.state = (chiplets, at, t, factors)
        self.error = self.squared(t)
        cell = np.array(self.given["size"]) / layout.N
        self.pattern = hotspot.cut(self.given["size"], chiplets[:, [WIDTH, HEIGHT]].T, at, self.settings.frame, tuple(hotspot.LOCK * cell))
        self.here = self.balance(chiplets, at)
        self.k_here = self.k

    def squared(self, t: np.ndarray) -> float:
        return float(((t[self.settings.layer] - self.truth)**2).mean())

    def mean_error(self) -> float:
        return float(np.abs(self.t[self.settings.layer] - self.truth).mean())

    def missing(self) -> np.ndarray:
        return (self.truth - self.t[self.settings.layer]).ravel()

    def balance(self, chiplets: np.ndarray, at: np.ndarray) -> np.ndarray:
        """Heat that reaches every cell at the present temperatures, if the chiplets lay like this. Zero in a steady state."""
        self.k, power = hotspot.cells(self.settings, self.sample(chiplets), at, pattern=self.pattern if chiplets is self.now else None)
        heat = hotspot.flow(self.settings, self.given["size"], self.k, self.t)
        heat[hotspot.CHIPS] += power
        return heat.ravel()

    def changes(self, others: list, terms: int = 0) -> np.ndarray:
        """Change of the label layer, one column for each (chiplets, positions), without a new factorisation.

        To first order. With `terms` the conductivities may change a lot: y = (1 - D) ^ -1 d, where d is the first-order change and
        D v is the change that follows from the changed conductivities at the temperatures v. y is the best mix of d, D d, ...
        """
        n = layout.N**2
        layer = slice(self.settings.layer * n, (self.settings.layer + 1) * n)
        out = []
        for start in range(0, len(others), 64):
            part = others[start:start + 64]
            right, ks = np.zeros((8 * n + 12, len(part))), []
            for column, other in enumerate(part):
                right[:7 * n, column] = self.balance(*other) - self.here
                ks.append(self.k - self.k_here)
            series = [self.factors.solve(right)]
            if not terms:
                out.append(series[0][layer])
                continue
            for _ in range(terms):
                for column, k in enumerate(ks):
                    v = series[-1][:8 * n, column].reshape(8, layout.N, layout.N)
                    right[:7 * n, column] = hotspot.flow(self.settings, self.given["size"], k, v).ravel()
                series.append(self.factors.solve(right))
            series = np.array(series)                                   # (terms + 1, unknowns, columns)
            mixed = np.empty((n, len(part)))
            for column in range(len(part)):
                v = series[:, :, column]
                weights = np.linalg.lstsq((v[:-1] - v[1:]).T, v[0], rcond=None)[0]
                mixed[:, column] = weights @ v[:-1, layer]
            out.append(mixed)
        return np.concatenate(out, 1)

    def moved(self, k: int, value: float) -> np.ndarray:
        at = self.at.copy()
        at.reshape(-1)[k] = value
        return at

    def slopes(self) -> np.ndarray:
        z = self.at.ravel()
        step = np.where(z + 0.002 <= self.high, 0.002, -0.002)
        return self.changes([(self.now, self.moved(k, z[k] + step[k])) for k in range(len(z))]) / step

    def neighbours(self) -> tuple:
        """Chiplets that may not pass each other: (first, second, distance now). The second lies above or to the right of the first."""
        count = len(self.now)
        side, low, high = self.now[:, [WIDTH, HEIGHT]].T, self.low.reshape(2, -1), self.high.reshape(2, -1)
        apart = self.at[:, None] - (self.at + side)[:, :, None]                 # (axis, first, second)
        possible = high[:, None] - (low + side)[:, :, None] >= 0
        ways = np.where(possible, apart, -np.inf)
        ways = np.concatenate([ways, ways.transpose(0, 2, 1)])                  # four ways for two chiplets to lie side by side
        best, (a, b) = ways.argmax(0), np.triu_indices(count, 1)
        way = best[a, b]
        keep = ways[way, a, b] < 1
        a, b, way = a[keep], b[keep], way[keep]
        first, second = np.where(way < 2, a, b) + way % 2 * count, np.where(way < 2, b, a) + way % 2 * count
        return first, second, ways[way, a, b]

    def step(self, square: np.ndarray, pull: np.ndarray, near: tuple) -> np.ndarray:
        """The least-squares move that keeps every chiplet in its gap and lets none overlap: m with the smallest m S m / 2 - p m and G m >= h.

        Solved as "least distance programming" (Lawson and Hanson, Solving Least Squares Problems, chapter 23).
        """
        from scipy.linalg import solve_triangular
        from scipy.optimize import nnls
        z = self.at.ravel()
        free = np.nonzero(self.high - self.low > 1e-9)[0]
        one = np.eye(len(z))[:, free]
        box, room = np.concatenate([one[free], -one[free]]), np.concatenate([(self.low - z)[free], (z - self.high)[free]])
        first, second, distance = near
        root = np.linalg.cholesky(square[np.ix_(free, free)])
        best = solve_triangular(root, pull[free], lower=True)
        move = np.zeros(len(z))
        for g, h in ((np.concatenate([box, one[second] - one[first]]), np.concatenate([room, -distance])), (box, room)):
            g = solve_triangular(root, g.T, lower=True).T
            least = h - g @ best
            size = np.abs(least).max()
            x, left = nnls(np.concatenate([g.T, least[None] / size]), np.eye(len(free) + 1)[-1], maxiter=50 * len(z))
            if left > 1e-7:                                         # else these conditions contradict each other: without the neighbours
                r = np.concatenate([g.T, least[None] / size]) @ x
                move[free] = solve_triangular(root.T, best - r[:-1] / (r[-1] - 1) * size, lower=False)
                break
        return np.clip(z + move, self.low, self.high).reshape(2, -1)

    def descend(self, rounds: int) -> None:
        """Gauss-Newton inside the gaps."""
        damping = 1e-4
        for _ in range(rounds):
            j, old, near = self.slopes(), self.error, self.neighbours()
            square, pull = j.T @ j, j.T @ self.missing()
            overlap = near[2].min(initial=0) < -1e-4                            # first of all, out of an overlap
            for _ in range(3):
                m = square.copy()
                m[np.diag_indices(len(pull))] = m.diagonal() * (1 + damping) + 1e-12
                new = self.solve(self.now, self.step(m, pull, near))
                if overlap or self.squared(new[2]) < old:
                    self.take(*new)
                    damping = max(damping / 10, 1e-7)
                    break
                damping = max(damping * 30, 0.1)
            if not overlap and self.error > old * (1 - GAIN):
                return

    def pieces(self, k: int) -> list:
        """The parts of a gap between the places where HotSpot treats a cell differently: an edge passes a cell border, or 5 or 95 % of a cell."""
        across = k // len(self.now)
        side, cell = self.now[k % len(self.now), WIDTH + across], self.given["size"][across] / layout.N
        low, high = self.low[k], self.high[k]
        cuts = {low, high}
        for edge in (0, side):
            for m in range(int((low + edge) / cell) - 1, int((high + edge) / cell) + 2):
                cuts |= {v for v in ((m + part) * cell - edge for part in (0, 1 - hotspot.LOCK, hotspot.LOCK)) if low < v < high}
        cuts = sorted(cuts)
        return [(a + min(1e-3, (b - a) / 4), b - min(1e-3, (b - a) / 4)) for a, b in zip(cuts, cuts[1:]) if b - a > 1e-3]

    def swap(self, choice: dict, now: np.ndarray | None = None) -> tuple:
        """Another choice of layouts. A chiplet whose gaps do not change stays where it is."""
        new = layout.rows(self.given["layouts"], choice)
        at = placed(new)
        for row, chiplet in enumerate(new):
            same = np.nonzero(np.abs(self.now - chiplet).max(1) < 1e-9)[0]
            if len(same):
                at[:, row] = (self.at if now is None else now)[:, same[0]]
        return new, at

    def worst(self) -> list:
        """The chiplets with the largest error on and around them."""
        cell = np.array(self.given["size"]) / layout.N
        wrong = (self.missing()**2).reshape(layout.N, layout.N)
        around = []
        for low, side in zip(self.at.T, self.now[:, [WIDTH, HEIGHT]]):
            (a, c), (b, d) = np.maximum(low // cell - 1, 0).astype(int), ((low + side) // cell + 2).astype(int)
            around.append(wrong[a:b, c:d].mean())
        return list(np.argsort(around)[::-1][:WORST])

    def jump(self) -> bool:
        """Try what a slope cannot see: the other pieces of a gap and the other ways to lay the chiplets."""
        count = len(self.now)
        moves = [(k, a, b) for chip in self.worst() for k in (chip, chip + count) for a, b in self.pieces(k)]
        choices = layout.others(self.given["layouts"], self.choice)
        swaps = [self.swap(c) for c in choices]
        if not moves and not swaps:
            return False
        basis = np.linalg.qr(self.slopes()[:, self.high - self.low > 1e-9])[0]       # all others may follow

        def rest(d: np.ndarray) -> np.ndarray:
            return d - basis @ (basis.T @ d)

        points = list(dict.fromkeys((k, v) for k, a, b in moves for v in (a, b)))
        column = {point: n for n, point in enumerate(points)}
        d = rest(self.changes([(self.now, self.moved(k, v)) for k, v in points] + swaps, TERMS))
        whole = rest(self.missing())

        def best_of(k: int, a: float, b: float, left: np.ndarray) -> tuple:
            """The best place between a and b, and what it leaves."""
            first = d[:, column[k, a]]
            r, slope = left - first, d[:, column[k, b]] - first
            part = np.clip(r @ slope / max(slope @ slope, 1e-30), 0, 1)
            r = r - part * slope
            return r @ r, k, a + part * (b - a), r

        chosen, left = {}, whole
        for _ in range(12):
            best = min((best_of(*m, left) for m in moves if m[0] not in chosen), key=lambda t: t[0], default=(np.inf,))
            if best[0] > left @ left * (1 - JUMP):
                break
            chosen[best[1]], left = best[2], best[3]

        guesses = [(error, {k: v}, {}) for error, k, v, _ in (best_of(*m, whole) for m in moves)]
        guesses += [(float(((whole - d[:, len(points) + n])**2).sum()), {}, {(p, k): c for p in choice for k, c in enumerate(choice[p]) if c != self.choice[p][k]})
                    for n, choice in enumerate(choices)]
        tries = [(0., *self.with_changes(chosen, {}))] if chosen else []
        better = []
        for _, places, areas in sorted(guesses, key=lambda g: g[0])[:EXACT]:        # the guess is rough where a conductivity jumps
            choice, state = self.with_changes(places, areas)
            r = rest((self.truth - state[2][self.settings.layer]).ravel())
            if r @ r < whole @ whole * (1 - JUMP):
                better.append((r @ r, choice, state, places, areas))
        better.sort(key=lambda t: t[0])
        if len(better) > 1:                                 # all of them at once
            places, areas = {}, {}
            for *_, more, others in better:
                places, areas = {**more, **places}, {**others, **areas}
            tries.append((0., *self.with_changes(places, areas)))
        old, error, before = self.state, self.error, self.choice
        tries.sort(key=lambda t: self.squared(t[2][2]))
        for _, choice, state, *_ in tries + better[:2]:
            self.take(*state)
            self.choice = choice
            self.descend(3)
            if self.error < error * (1 - JUMP):
                return True
            self.take(*old)
            self.choice = before
        return False

    def with_changes(self, places: dict, areas: dict) -> tuple:
        """Solved with some positions {k: mm} and some areas {(power, area): layout} changed. Chiplets of a changed area go to the middle of their gaps."""
        at = self.at.copy()
        for k, v in places.items():
            at.reshape(-1)[k] = v
        if not areas:
            return self.choice, self.solve(self.now, at)
        choice = {p: [areas.get((p, k), c) for k, c in enumerate(chosen)] for p, chosen in self.choice.items()}
        return choice, self.solve(*self.swap(choice, at))

    def run(self, jumps: int = 12) -> "Placing":
        self.descend(5)
        self.jumps = 0
        while self.jumps < jumps and self.mean_error() > GOOD and self.jump():
            self.jumps += 1
        return self


def place(options: list, truth: np.ndarray) -> Placing:
    """The best places. `options`: (settings, sample) with and without the frame, where the power map leaves both open."""
    tried = [Placing(*o, truth) for o in options]
    if len(tried) > 1:
        for p in tried:
            p.descend(5)
    return min(tried, key=lambda p: p.error).run()
