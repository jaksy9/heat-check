"""Move the chiplets of one sample inside the gaps of its power map until HotSpot's equations fit its temperatures best.

Nothing else is fitted. This asks whether the settings can be right, so it uses the temperatures: it is no prediction.
"""
import numpy as np

from heat_check import hotspot, layout
from heat_check.layout import HEIGHT, POWER, WIDTH, X0, X1, Y0, Y1

GOOD = 0.0032       # K. Labels have two decimals; rounding alone gives a mean error of 0.0025
GAIN = 0.03         # a step that takes less than this part off the squared error is the last one


def placed(chiplets: np.ndarray) -> np.ndarray:
    return np.array(layout.middle(chiplets))


class Placing:
    def __init__(self, settings: hotspot.Settings, sample: dict, truth: np.ndarray):
        """`sample`: size, ways (from layout.layouts), filler, r_conv, ambient. `truth`: the label."""
        self.settings, self.given, self.truth = settings, sample, truth
        self.ways = {p: 0 for p in sample["ways"]}
        self.solved = 0
        self.take(*self.solve(self.chiplets(self.ways)))
        self.before = self.mean_error()

    def chiplets(self, ways: dict) -> np.ndarray:
        return np.concatenate([self.given["ways"][p][n] for p, n in ways.items()])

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
        self.here = self.balance(chiplets, at)

    def squared(self, t: np.ndarray) -> float:
        return float(((t[self.settings.layer] - self.truth)**2).mean())

    def mean_error(self) -> float:
        return float(np.abs(self.t[self.settings.layer] - self.truth).mean())

    def missing(self) -> np.ndarray:
        return (self.truth - self.t[self.settings.layer]).ravel()

    def balance(self, chiplets: np.ndarray, at: np.ndarray) -> np.ndarray:
        k, power = hotspot.cells(self.settings, self.sample(chiplets), at)
        heat = hotspot.flow(self.settings, self.given["size"], k, self.t)
        heat[hotspot.CHIPS] += power
        return heat.ravel()

    def changes(self, others: list) -> np.ndarray:
        """First-order change of the label layer, one column for each (chiplets, positions), without a new factorisation."""
        n = layout.N**2
        layer = slice(self.settings.layer * n, (self.settings.layer + 1) * n)
        out = []
        for k in range(0, len(others), 64):
            right = np.zeros((8 * n + 12, len(others[k:k + 64])))
            for column, other in enumerate(others[k:k + 64]):
                right[:7 * n, column] = self.balance(*other) - self.here
            out.append(self.factors.solve(right)[layer])
        return np.concatenate(out, 1)

    def moved(self, k: int, value: float) -> np.ndarray:
        at = self.at.copy()
        at.reshape(-1)[k] = value
        return at

    def slopes(self) -> np.ndarray:
        z = self.at.ravel()
        step = np.where(z + 0.002 <= self.high, 0.002, -0.002)
        return self.changes([(self.now, self.moved(k, z[k] + step[k])) for k in range(len(z))]) / step

    def descend(self, rounds: int) -> None:
        """Gauss-Newton inside the gaps."""
        damping = 1e-4
        for _ in range(rounds):
            j, z, old = self.slopes(), self.at.ravel(), self.error
            square, pull = j.T @ j, j.T @ self.missing()
            for _ in range(3):
                m = square.copy()
                m[np.diag_indices(len(z))] = m.diagonal() * (1 + damping) + 1e-12
                free, move = self.high - self.low > 1e-9, np.zeros(len(z))
                for _ in range(15):
                    move[free] = np.linalg.lstsq(m[np.ix_(free, free)], pull[free] - m[np.ix_(free, ~free)] @ move[~free], rcond=None)[0]
                    out = free & ((z + move < self.low - 1e-12) | (z + move > self.high + 1e-12))
                    if not out.any():
                        break
                    move[out] = np.clip(z + move, self.low, self.high)[out] - z[out]
                    free &= ~out
                new = self.solve(self.now, np.clip(z + move, self.low, self.high).reshape(2, -1))
                if self.squared(new[2]) < old:
                    self.take(*new)
                    damping = max(damping / 10, 1e-7)
                    break
                damping = max(damping * 30, 0.1)
            if self.error > old * (1 - GAIN):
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

    def jump(self) -> bool:
        """Try what a slope cannot see: the other pieces of every gap, and the other ways to lay the chiplets of one power."""
        moves, swaps = [], []
        for k in range(self.at.size):
            moves += [(k, a, b) for a, b in self.pieces(k)]
        for p, n in self.ways.items():
            for other in range(len(self.given["ways"][p])):
                if other != n:
                    ways = {**self.ways, p: other}
                    new = self.chiplets(ways)
                    both = placed(new)
                    keep = new[:, POWER] != p
                    both[:, keep] = self.at[:, keep]
                    swaps.append((ways, new, both))
        if not moves and not swaps:
            return False
        z = self.at.ravel()
        d = self.changes([(self.now, self.moved(k, v)) for k, a, b in moves for v in (a, b)] + [(new, at) for _, new, at in swaps])
        basis = np.linalg.qr(self.slopes()[:, self.high - self.low > 1e-9])[0]       # all others may follow
        d -= basis @ (basis.T @ d)
        left = self.missing()
        left -= basis @ (basis.T @ left)
        whole, chosen = left, {}
        for _ in range(12):
            best = (left @ left * (1 - GAIN), None)
            for number, (k, a, b) in enumerate(moves):
                if k in chosen:
                    continue
                r, slope = left - d[:, 2 * number], d[:, 2 * number + 1] - d[:, 2 * number]
                part = np.clip(r @ slope / max(slope @ slope, 1e-30), 0, 1)
                r = r - part * slope
                if r @ r < best[0]:
                    best = (r @ r, k, a + part * (b - a), r)
            if best[1] is None:
                break
            chosen[best[1]], left = best[2], best[3]
        tries = []
        for some in dict.fromkeys((len(chosen), min(3, len(chosen)), min(1, len(chosen)))):
            if some:
                new = z.copy()
                for k, v in list(chosen.items())[:some]:
                    new[k] = v
                tries.append((left @ left, self.ways, self.now, new.reshape(2, -1)))
        for number, (ways, new, at) in enumerate(swaps):
            r = whole - d[:, 2 * len(moves) + number]
            if r @ r < whole @ whole * (1 - GAIN):
                tries.append((r @ r, ways, new, at))
        old, error, ways = self.state, self.error, self.ways
        for _, w, new, at in sorted(tries, key=lambda t: t[0])[:4]:
            self.take(*self.solve(new, at))
            self.ways = w
            self.descend(3)
            if self.error < error * (1 - GAIN):
                return True
            self.take(*old)
            self.ways = ways
        return False

    def run(self, jumps: int = 8) -> "Placing":
        self.descend(5)
        self.jumps = 0
        while self.jumps < jumps and self.mean_error() > GOOD and self.jump():
            self.jumps += 1
        return self
