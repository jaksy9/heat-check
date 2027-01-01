"""HotSpot 6.0 as the benchmark used it: its settings, its equations solved directly, and runs of the real program.

Nothing of HotSpot is in this repository. `build` compiles a clone of https://github.com/uvahotspot/HotSpot at COMMIT. The
equations here are our own writing of what `temperature_grid.c` and `temperature.c` do there in the mode `-detailed_3D on`
(the lines are named below). They are for trying out settings quickly. What counts is the real program.

Lengths are in mm in every function and in m in the files. The first axis of a map is x, the second y, as in the benchmark.
HotSpot writes row by row from the top edge down; `run` turns that round.
"""
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

COMMIT = "a7a3286e368867c26381e0a23e36b3e273bdeda9"
LAYERS = ["substrate", "C4", "interposer", "microbumps", "chiplets", "interface"]
CHIPS, BUMPS = 4, 3
LOCK = 0.95         # one unit that covers this share of a cell gives it its conductivity (temperature_grid.h:57)
SAME = 1e-4         # mm, edges closer than this count as one


@dataclass(frozen=True)
class Settings:
    """What is the same for every sample. Conductivities in W/(m K), thicknesses in m, lengths in mm."""
    k: tuple = (1 / 3.33, 1.6, 100.0, 1.6, 100.0, 4.0)
    thickness: tuple = (200e-6, 70e-6, 110e-6, 10e-6, 150e-6, 20e-6)
    k_bumps: float | None = None        # microbumps under the chiplets; None: the whole layer has k[3]
    bumps_between: float | None = 1.6   # between them; None: the filler of the sample
    frame: float = 0.0                  # width of the frame around the microbumps and the chiplets
    k_frame: float = 0.0
    frame_always: bool = False          # else there is no frame in a sample where a chiplet reaches into it
    t_sink: float = 0.0069
    k_sink: float = 400.0
    sink: float = 2.0                   # side of the heatsink / (width + height of the interposer)
    t_spreader: float = 0.001
    k_spreader: float = 400.0
    spreader: float = 1.0               # the same for the spreader
    second_path: bool = False           # only in the real program
    layer: int = 0                      # the layer that the labels show

    def without_frame(self) -> "Settings":
        return replace(self, frame=0.0)


@dataclass(frozen=True)
class Sample:
    """What the benchmark's input channels say, and where the chiplets are."""
    size: tuple          # sides of the interposer
    power: np.ndarray    # of each chiplet, W
    side: np.ndarray     # (2, chiplets)
    filler: float
    r_conv: float
    ambient: float


@dataclass(frozen=True)
class Pattern:
    """How the filler is cut: `lines` names the edges (mm, chiplet or -1, 0 lower or 1 upper edge) of each axis, `units` holds the lines (from, to, from, to) of each rectangle."""
    lines: tuple
    units: np.ndarray

    def rectangles(self, side: np.ndarray, at: np.ndarray) -> np.ndarray:
        """(x, y, width, height) of every unit. The pattern of nearly the same positions can be used too."""
        x, y = (np.where(chip < 0, place, at[a, chip] + upper * side[a, chip]) for a, (place, chip, upper) in enumerate(self.lines))
        i, j, m, n = self.units.T
        return np.column_stack([x[i], y[m], x[j] - x[i], y[n] - y[m]])


def cut(size: tuple, side: np.ndarray, at: np.ndarray, frame: float, least: tuple = (0.0, 0.0)) -> Pattern:
    """Fill what the chiplets leave open with rectangles, always the largest empty one first.

    HotSpot needs the filler as units, and how the space is cut matters where one unit covers LOCK of a cell. This way of
    cutting was found by trying (docs/hotspot.md), no source names it. Units with a side below `least` are left out.
    """
    lines = []
    for a in (0, 1):
        place = np.concatenate([[frame, size[a] - frame], at[a], at[a] + side[a]])
        count = at.shape[1]
        chip = np.concatenate([[-1, -1], np.arange(count), np.arange(count)])
        upper = np.repeat([0, 0, 1], [2, count, count])
        order = [n for n in np.argsort(place, kind="stable") if frame - SAME <= place[n] <= size[a] - frame + SAME]
        kept = order[:1]
        for n in order[1:]:
            if place[n] - place[kept[-1]] > SAME:
                kept.append(n)
        lines.append((place[kept], chip[kept], upper[kept]))
    x, y = lines[0][0], lines[1][0]
    mid_x, mid_y = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2
    free = ~((mid_x > at[0][:, None]) & (mid_x < (at[0] + side[0])[:, None])).T.astype(int).dot(
        ((mid_y > at[1][:, None]) & (mid_y < (at[1] + side[1])[:, None])).astype(int)).astype(bool)
    i, j = np.triu_indices(len(mid_x))                          # every range of columns
    wide = x[j + 1] - x[i]
    i, j, wide = (v[wide >= max(least[0], SAME)] for v in (i, j, wide))
    area, low, high = np.zeros(len(i)), np.zeros(len(i), int), np.zeros(len(i), int)
    units, again = [], np.arange(len(i))
    while True:
        blocked = np.concatenate([np.zeros((1, len(mid_y)), int), np.cumsum(~free, 0)])
        shut = blocked[j[again] + 1] - blocked[i[again]] > 0    # the highest empty stretch of each range
        start = np.maximum.accumulate(np.where(shut, np.arange(1, len(mid_y) + 1), 0), 1)
        tall = y[1:] - y[start]
        best = tall.argmax(1)
        row = np.arange(len(again))
        tall = tall[row, best]
        area[again] = np.where(tall >= max(least[1], SAME), tall * wide[again], 0)
        low[again], high[again] = start[row, best], best + 1
        if not len(area) or area.max() <= 0:
            return Pattern(tuple(lines), np.array(units, int).reshape(-1, 4))
        n = int(area.argmax())
        units.append((i[n], j[n] + 1, low[n], high[n]))
        free[i[n]:j[n] + 1, low[n]:high[n]] = False
        again = np.nonzero((i <= j[n]) & (j >= i[n]) & (low < high[n]) & (high > low[n]))[0]


def frame_units(size: tuple, f: float) -> list:
    return [(f, 0, size[0] - 2 * f, f), (f, size[1] - f, size[0] - 2 * f, f), (0, 0, f, size[1]), (size[0] - f, 0, f, size[1])] if f else []


def shares(low, side, size: float, n: int) -> np.ndarray:
    """The share of each of `n` cells in a row that lies in low..low + side: (units, cells)."""
    edge = np.arange(n) * size / n
    low, side = np.asarray(low, float)[:, None], np.asarray(side, float)[:, None]
    return np.clip(np.minimum(low + side, edge + size / n) - np.maximum(low, edge), 0, None) * n / size


def locked(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The cells that one single unit covers by LOCK or more. Units do not overlap, so no cell has two of them."""
    return (a * (a >= LOCK)).T @ (b * (b >= LOCK)) >= LOCK


def cells(s: Settings, sample: Sample, at: np.ndarray, n: int = 64, pattern: Pattern | None = None) -> tuple:
    """Conductivity of every cell in the six layers, and the power of every cell of the chiplet layer in W (temperature_grid.c:60-199, 220-335 and 1681-1722)."""
    (w, h), side = sample.size, sample.side
    x, y = shares(at[0], side[0], w, n), shares(at[1], side[1], h, n)
    rest = (pattern or cut(sample.size, side, at, s.frame, (LOCK * w / n, LOCK * h / n))).rectangles(side, at)      # smaller units lock no cell
    u, v = shares(rest[:, 0], rest[:, 2], w, n), shares(rest[:, 1], rest[:, 3], h, n)
    edge = np.array(frame_units(sample.size, s.frame)).reshape(-1, 4)
    edge = shares(edge[:, 0], edge[:, 2], w, n).T @ shares(edge[:, 1], edge[:, 3], h, n)
    on, one_on, one_off = x.T @ y, locked(x, y), locked(u, v)

    def mixed(chip: float, between: float) -> np.ndarray:
        k = on * chip + np.clip(1 - on - edge, 0, None) * between + edge * s.k_frame
        return np.where(one_off, between, np.where(one_on, chip, k))

    k = np.ones((6, n, n)) * np.array(s.k)[:, None, None]
    k[CHIPS] = mixed(s.k[CHIPS], sample.filler)
    between = sample.filler if s.bumps_between is None else s.bumps_between
    k[BUMPS] = between if s.k_bumps is None else mixed(s.k_bumps, between)
    return k, np.einsum("u,ui,uj->ij", sample.power / (side[0] * side[1]), x, y) * w * h / n**2


def flow(s: Settings, size: tuple, k: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Heat that reaches every cell of the six layers and the spreader through these layers, in W, at the temperatures `t`.

    In this mode HotSpot gives the heat path between two neighbours in a layer the conductivity of the *neighbour*, seen from
    each of the two (temperature_grid.c:2218-2244). Where two materials meet, what leaves one cell is not what reaches the other.
    """
    n = k.shape[1]
    cx, cy = size[0] / n / 1e3, size[1] / n / 1e3
    d = np.array(s.thickness)[:, None, None]
    gx, gy, gz = k * cy * d / cx, k * cx * d / cy, k * cx * cy / d
    out, u = np.zeros((7, n, n)), t[:6]
    step = u[:, 1:] - u[:, :-1]
    out[:6, 1:] -= gx[:, :-1] * step
    out[:6, :-1] += gx[:, 1:] * step
    step = u[:, :, 1:] - u[:, :, :-1]
    out[:6, :, 1:] -= gy[:, :, :-1] * step
    out[:6, :, :-1] += gy[:, :, 1:] * step
    step = gz * (t[1:7] - u)
    out[:6] += step
    out[1:7] -= step
    return out


def equations(s: Settings, sample: Sample, k: np.ndarray) -> tuple:
    """The matrix and the part of the right side that comes from the ambient air. Unknowns: 8 layers of cells, then 12 nodes of spreader and heatsink around the chip (temperature_grid.c:1883-2020 and 2248-2447, temperature.c:408-447)."""
    from scipy import sparse
    n = k.shape[1]
    w, h = sample.size[0] / 1e3, sample.size[1] / 1e3
    cx, cy, m = w / n, h / n, 8 * n * n
    d = np.array([*s.thickness, s.t_spreader, s.t_sink])
    k = np.concatenate([k, np.full((1, n, n), s.k_spreader), np.full((1, n, n), s.k_sink)])
    gx, gy, gz = k * cy * d[:, None, None] / cx, k * cx * d[:, None, None] / cy, k * cx * cy / d[:, None, None]
    spreader, sink = s.spreader * (w + h), s.sink * (w + h)
    at = np.arange(m).reshape(8, n, n)
    rows, cols, values = [], [], []
    own, air = np.zeros(m + 12), np.zeros(m + 12)

    def feels(a, b, g) -> None:
        a, b, g = (v.ravel() for v in np.broadcast_arrays(a, b, g))
        rows.append(a), cols.append(b), values.append(-g)
        np.add.at(own, a, g)

    def both(a, b, g) -> None:
        feels(a, b, g), feels(b, a, g)

    def to_air(a, resistance) -> None:
        np.add.at(own, a, 1 / resistance)
        np.add.at(air, a, sample.ambient / resistance)

    feels(at[:, 1:], at[:, :-1], gx[:, :-1]), feels(at[:, :-1], at[:, 1:], gx[:, 1:])
    feels(at[:, :, 1:], at[:, :, :-1], gy[:, :, :-1]), feels(at[:, :, :-1], at[:, :, 1:], gy[:, :, 1:])
    both(at[1:], at[:-1], gz[:-1])
    per_area = sample.r_conv * sink**2
    to_air(at[7].ravel(), (s.t_sink / s.k_sink + per_area) / (cx * cy))
    edges = ((at[:, 0], w, h, gx), (at[:, -1], w, h, gx), (at[:, :, 0], h, w, gy), (at[:, :, -1], h, w, gy))
    for number, (edge, along, across, g) in enumerate(edges):
        rim, inner, outer = m + number, m + 4 + number, m + 8 + number
        for layer, node, conductivity, thick in ((6, rim, s.k_spreader, s.t_spreader), (7, inner, s.k_sink, s.t_sink)):
            sideways = (spreader - along) / (spreader + 3 * across) / (conductivity * thick)
            both(edge[layer], node, 1 / (0.5 / g[layer, 0, 0] + n * sideways))
        area = (spreader + across) * (spreader - along) / 4
        both(rim, inner, s.k_spreader * area / s.t_spreader)
        both(inner, outer, s.k_sink * s.t_sink / ((spreader - along) / (3 * spreader + across) + (sink - spreader) / (sink + 3 * spreader)))
        to_air([inner], (s.t_sink / s.k_sink + per_area) / area)
        to_air([outer], (s.t_sink / s.k_sink + per_area) / ((sink**2 - spreader**2) / 4))
    every = np.arange(m + 12)
    matrix = sparse.csc_matrix((np.concatenate([*values, own]), (np.concatenate([*rows, every]), np.concatenate([*cols, every]))), shape=(m + 12, m + 12))
    return matrix, air


def solve(s: Settings, sample: Sample, at: np.ndarray, n: int = 64) -> tuple:
    """Temperatures of the 8 layers in K, (8, n, n), and the factorised matrix."""
    from scipy.sparse.linalg import splu
    k, power = cells(s, sample, at, n)
    matrix, right = equations(s, sample, k)
    right[CHIPS * n * n:(CHIPS + 1) * n * n] += power.ravel()
    factors = splu(matrix, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01, options={"SymmetricMode": True})
    return factors.solve(right)[:8 * n * n].reshape(8, n, n), factors


# ---- the real program

ALL_LAYERS = """  if (getenv("HEAT_CHECK_ALL_LAYERS")) {   /* added by heat-check: every layer, six decimals */
      for (int l = 0; l < model->n_layers; l++)
        for (i = 0; i < model->rows; i++)
          for (j = 0; j < model->cols; j++)
            fprintf(fp, "%d\\t%.6f\\n", i * model->cols + j, model->last_steady->cuboid[l][i][j]);
      fclose(fp);
      return;
  }
"""


def build(source: Path, folder: Path) -> Path:
    """Compile HotSpot from a clone at COMMIT, in a new folder. Our only change: with HEAT_CHECK_ALL_LAYERS set it writes all layers."""
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=source, capture_output=True, text=True, check=True).stdout.strip()
    changed = subprocess.run(["git", "status", "--porcelain"], cwd=source, capture_output=True, text=True, check=True).stdout
    if head != COMMIT or changed:
        raise SystemExit(f"{source} is not an unchanged clone of HotSpot at {COMMIT}")
    shutil.copytree(source, folder)
    path = folder / "temperature_grid.c"
    text = path.read_text()
    writer = text.find("void dump_top_layer_temp_grid")     # the function that writes the map; our lines go before its first loop
    place = text.find("\n  for(", writer) + 1
    if writer < 0 or place == 0:
        raise SystemExit("the place to add the output of all layers was not found")
    path.write_text(text[:place] + ALL_LAYERS + text[place:])
    subprocess.run(["make"], cwd=folder, capture_output=True, check=True)
    return folder / "hotspot"


def write_files(folder: Path, s: Settings, sample: Sample, at: np.ndarray) -> list:
    """The floorplans, the layers and the powers of one sample. Gives the program's arguments."""
    def unit(name: str, x, y, w, h, k: float | None = None) -> str:
        numbers = [repr(float(v) / 1e3) for v in (w, h, x, y)] + ([] if k is None else ["1.0e6", repr(1 / float(k))])   # the heat capacity is not used in a steady state
        return "\t".join([name, *numbers]) + "\n"

    rest = cut(sample.size, sample.side, at, s.frame).rectangles(sample.side, at)
    names = [*(f"Chiplet_{i}" for i in range(len(sample.power))), *(f"Filler_{i}" for i in range(len(rest)))]
    edges = frame_units(sample.size, s.frame)

    def chips(k_on: float, k_off: float) -> str:
        boxes = [*zip(*at, *sample.side), *map(tuple, rest)]
        ks = [k_on] * len(sample.power) + [k_off] * len(rest)
        return "".join(unit(name, *box, k) for name, box, k in zip(names, boxes, ks)) + "".join(unit(f"Edge_{i}", *box, s.k_frame) for i, box in enumerate(edges))

    between = sample.filler if s.bumps_between is None else s.bumps_between
    layers = ""
    for number, name in enumerate(LAYERS):
        k = s.k[number]
        text = unit(name, 0, 0, *sample.size)
        if number == CHIPS:
            text = chips(k, sample.filler)
        elif number == BUMPS:
            k = between
            text = text if s.k_bumps is None else chips(s.k_bumps, between)
        (folder / f"{name}.flp").write_text(text)
        layers += f"{number}\nY\n{'Y' if number == CHIPS else 'N'}\n1.0e6\n{1 / k!r}\n{s.thickness[number]!r}\n{folder / name}.flp\n"
    (folder / "layers.lcf").write_text(layers)
    names += [f"Edge_{i}" for i in range(len(edges))]
    power = [*map(float, sample.power), *[0.0] * (len(names) - len(sample.power))]
    (folder / "power.ptrace").write_text("\t".join(names) + "\n" + "\t".join(map(repr, power)) + "\n")
    total = sum(sample.size) / 1e3
    values = {"f": folder / "chiplets.flp", "p": folder / "power.ptrace", "grid_layer_file": folder / "layers.lcf", "grid_steady_file": folder / "grid",
              "steady_file": folder / "steady", "model_type": "grid", "detailed_3D": "on", "s_sink": s.sink * total, "s_spreader": s.spreader * total,
              "t_sink": s.t_sink, "k_sink": s.k_sink, "t_spreader": s.t_spreader, "k_spreader": s.k_spreader, "r_convec": float(sample.r_conv),
              "ambient": float(sample.ambient), "init_temp": float(sample.ambient), "grid_rows": 64, "grid_cols": 64, "model_secondary": int(s.second_path)}
    return [part for key, v in values.items() for part in (f"-{key}", repr(v) if isinstance(v, float) else str(v))]


def run(program: Path, s: Settings, sample: Sample, at: np.ndarray, all_layers: bool = False) -> tuple:
    """The map that HotSpot writes, (64, 64), or with `all_layers` (layers, 64, 64), in K, and the seconds it took. Its own hotspot.config gives what `write_files` does not set."""
    env = {**os.environ, **({"HEAT_CHECK_ALL_LAYERS": "1"} if all_layers else {})}
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        command = [str(program), "-c", str(Path(program).parent / "hotspot.config"), *write_files(folder, s, sample, at)]
        start = time.perf_counter()
        done = subprocess.run(command, capture_output=True, text=True, env=env)
        seconds = time.perf_counter() - start
        if done.returncode or not (folder / "grid").exists():
            raise RuntimeError(re.sub(r"\s+", " ", done.stdout[-500:] + done.stderr[-500:]))
        t = np.loadtxt(folder / "grid", usecols=1).reshape(-1, 64, 64)[:, ::-1].transpose(0, 2, 1)
    return (t if all_layers else t[0]), seconds
