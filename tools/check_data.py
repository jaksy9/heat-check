"""Check the benchmark data against its guide and settle the units. Prints everything that docs/data.md says about task 2.

    python tools/check_data.py --data DATASETS --cases ATPLACE/cases --repo NAME --revision SHA

DATASETS       folder with level2_steady, level3_steady, level4_steady and level5_steady/manifest.json
ATPLACE/cases  the ten known packages (chiplet sizes and powers), from https://github.com/PKU-IDEA/ATPlace_pub
NAME, SHA      the private data set and its version. Of the unseen packages (S5) only the first 2,048 bytes of each file are
               fetched from there. They hold the shape. The values start behind them.

Temperatures are compared with power and cooling on the train part of S4 only.
"""
import argparse
import json
import re
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h5py
import numpy as np

CHANNELS = {
    2: ["chiplet_power", "grid_x", "grid_y"],
    3: ["chiplet_power", "grid_x", "grid_y", "local_thermal_k"],
    4: ["chiplet_power", "grid_x", "grid_y", "local_thermal_k", "ambient_K", "h_w_m2k", "r_convec_k_per_w"],
}
CASES = 10
HEADER = 2048  # bytes before the first value, the same in every file of the benchmark


def read_case(folder: Path, number: int) -> dict:
    """Interposer size in mm and the chiplets (power in W, two sides in mm) of one known package."""
    base = folder / f"Case{number}"
    text = (base / f"Case{number}.blocks").read_text(encoding="utf-8")
    size = [float(re.search(rf"^Interposer{side} : (\S+)", text, re.M).group(1)) / 1000 for side in ("Width", "Height")]
    power = dict(line.split() for line in (base / f"Case{number}.power").read_text(encoding="utf-8").splitlines() if line.strip())
    chiplets = []
    for name, corners in re.findall(r"^(\S+) hardrectilinear 4 (.*)$", text, re.M):
        xy = np.array(re.findall(r"[-\d.]+", corners), float).reshape(-1, 2) / 1000
        chiplets.append((float(power.pop(name)), *np.ptp(xy, axis=0)))
    if power or not chiplets:
        raise ValueError(f"{base}: the names in .blocks and .power differ")
    return {"size": size, "chiplets": chiplets, "power": sum(c[0] for c in chiplets)}


def parts(q: np.ndarray) -> list[float]:
    """The power value of every connected area of equal power. Touching chiplets of equal power count as one."""
    seen = q <= 0
    found = []
    for start in zip(*np.nonzero(~seen)):
        if seen[start]:
            continue
        found.append(float(q[start]))
        seen[start] = True
        todo = [start]
        while todo:
            i, j = todo.pop()
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a < q.shape[0] and 0 <= b < q.shape[1] and not seen[a, b] and q[a, b] == q[i, j]:
                    seen[a, b] = True
                    todo.append((a, b))
    return found


def count_parts(q: np.ndarray) -> dict:
    """How many connected areas each power value has in one power map."""
    values, counts = np.unique(parts(q), return_counts=True)
    return dict(zip(values.tolist(), counts.tolist()))


def shape_from_header(head: bytes, size: int) -> tuple:
    """The shape of `data` from the first bytes of a file of `size` bytes. All bytes behind them are left empty."""
    with tempfile.TemporaryFile() as local:
        local.write(head)
        local.truncate(size)
        with h5py.File(local, "r") as f:
            if f["data"].id.get_offset() != len(head):
                raise ValueError("the values do not start right behind the header")
            return f["data"].shape


def unseen_shapes(repo: str, revision: str) -> dict:
    """The shapes of the S5 files. No value of them is fetched: that waits until a rule is frozen."""
    from huggingface_hub import HfFileSystem
    out = {}
    for name in ("input", "output"):
        path = f"datasets/{repo}@{revision}/datasets/level5_steady/{name}.mat"
        with HfFileSystem().open(path, "rb", cache_type="none") as remote:   # any other cache reads ahead, into the values
            out[name] = shape_from_header(remote.read(HEADER), remote.size)
    return out


def say(ok: bool, text: str) -> None:
    print(("ok        " if ok else "DIFFERENT ") + text)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--cases", type=Path, required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--revision", required=True)
    args = ap.parse_args()
    cases = [read_case(args.cases, n) for n in range(1, CASES + 1)]

    x = t = None
    for level, names in CHANNELS.items():
        print(f"\n## S{level}")
        folder = args.data / f"level{level}_steady"
        with h5py.File(folder / "input.mat") as f, h5py.File(folder / "output.mat") as g:
            say(list(f) == list(g) == ["data"], f"keys {list(f)} {list(g)}, attributes {len(f['data'].attrs)} {len(g['data'].attrs)}")
            say(f["data"].id.get_offset() == g["data"].id.get_offset() == HEADER, f"the values start behind {HEADER} bytes")
            x, t = f["data"][()], g["data"][()]
        say(x.shape == (15000, len(names), 1, 64, 64), f"input {x.shape} {x.dtype}")
        say(t.shape == (15000, 1, 64, 64), f"output {t.shape} {t.dtype}")
        say(bool(np.isfinite(x).all() and np.isfinite(t).all()), "every number is finite")
        x, t = x[:, :, 0], t[:, 0].astype(float)
        print(f"          temperature {t.min():.1f} to {t.max():.1f}")

        order = areas = values = True
        ratio = []
        for n, case in enumerate(cases):
            mine = x[n::CASES]
            w, h = case["size"]
            gx = np.linspace(0, w, 64)[:, None] * np.ones(64)
            gy = np.linspace(0, h, 64) * np.ones(64)[:, None]
            order &= bool(np.allclose(mine[:, 1], gx, atol=1e-3) and np.allclose(mine[:, 2], gy, atol=1e-3))
            kinds = {}
            for p, a, b in case["chiplets"]:
                kinds.setdefault(p, []).append(a * b)
            areas &= all(np.ptp(v) < 1e-9 for v in kinds.values())
            values &= set(np.unique(mine[:, 0])) == {0.0, *kinds}
            cell = (w / 63) * (h / 63)
            ratio.append(sum(p * (mine[:, 0] == p).sum((1, 2)) * cell / v[0] for p, v in kinds.items()) / case["power"])
        say(order, "sample i belongs to Case (i mod 10) + 1: grid_x and grid_y are 64 equally spaced points from 0 to the interposer size in mm, grid_x along the first axis, for every sample")
        say(values, "chiplet_power holds 0 and exactly the chiplet powers of the case file, for every case")
        say(areas, "chiplets of equal power have equal area within a case")
        print(f"          total power from covered area / total power of the case file: mean {np.mean(ratio):.3f}, {np.min(ratio):.3f} to {np.max(ratio):.3f}")
        if level >= 3:
            on = x[:, 0] > 0
            filler = np.where(on, np.nan, x[:, 3])
            low, high = np.nanmin(filler, (1, 2)), np.nanmax(filler, (1, 2))
            say(bool((x[:, 3][on] == 100).all() and (low == high).all()), f"local_thermal_k is 100 on every chiplet and one filler value elsewhere, {low.min():.2f} to {high.max():.2f}")

    print("\n## Split of S2 to S4")
    index = np.arange(15000)
    split = {"train": index[:10800], "val": index[10800:12000], "test": index[12000:]}
    for name, i in split.items():
        count = np.bincount(i % CASES)
        say(bool((count == count[0]).all()), f"{name}: {len(i)} samples, {count[0]} of each case")

    print("\n## S5, shapes and manifest.json only")
    shapes = unseen_shapes(args.repo, args.revision)
    say(shapes["input"] == (5000, 7, 1, 64, 64), f"input {shapes['input']}")
    say(shapes["output"] == (5000, 1, 64, 64), f"output {shapes['output']}")
    manifest = json.loads((args.data / "level5_steady" / "manifest.json").read_text(encoding="utf-8"))
    say(all(set(r) == {"case", "file"} for r in manifest), f"manifest.json: {len(manifest)} entries with the fields {sorted({k for r in manifest for k in r})}, the guide says case and source file")
    say([r["case"] for r in manifest] == [f"Case{c}" for c in range(11, 16) for _ in range(1000)], "Case11 to Case15, 1,000 each, stacked one after the other")

    print("\n## Cooling channels of S4, all samples")
    say(bool((x[:, 4:] == x[:, 4:, :1, :1]).all()), "ambient_K, h_w_m2k and r_convec_k_per_w are one value per sample")
    amb, h, r = x[:, 4:, 0, 0].astype(float).T
    print(f"          ambient_K {amb.min():.2f} to {amb.max():.2f}, h_w_m2k {h.min():.0f} to {h.max():.0f}, r_convec_k_per_w {r.min():.5f} to {r.max():.4f}")
    sink = np.array([(2 * sum(c["size"]) / 1000) ** 2 for c in cases])[index % CASES]
    say(bool(np.allclose(r * h * sink, 1, atol=1e-3)), f"r_convec * h * (2 * (width + height))^2 in m2 = {(r * h * sink).min():.4f} to {(r * h * sink).max():.4f}")

    print("\n## Mean temperature rise against total power times convection resistance, S4 train")
    n = split["train"]
    power = np.array([c["power"] for c in cases])[n % CASES]
    rise = t[n].mean((1, 2)) - amb[n]
    base = power * r[n]
    say(bool((t[n].min((1, 2)) > amb[n]).all()), f"no cell is colder than ambient_K, smallest rise {(t[n].min((1, 2)) - amb[n]).min():.2f} K")
    print(f"          samples whose mean rise is above P * R: {(rise > base).sum()} of {len(n)}")
    print(f"          mean rise {rise.mean():.1f} K, mean P * R {base.mean():.1f} K, mean gap {(rise - base).mean():.1f} K, correlation {np.corrcoef(rise, base)[0, 1]:.3f}")
    print("\n| Case | Total power (W) | Mean rise (K) | Mean P * R (K) | P * R / rise | (rise / P - R) in K/W, by fifths of R from smallest to largest | Slope of rise / P against R, smallest and largest fifth |")
    print("|---:|---:|---:|---:|---:|---|---|")
    for k, case in enumerate(cases):
        i = np.nonzero(n % CASES == k)[0]
        i = i[np.argsort(r[n][i], kind="stable")]
        per_watt, ri = rise[i] / case["power"], r[n][i]
        fifths = np.array_split(np.arange(len(i)), 5)
        rest = ", ".join(f"{(per_watt - ri)[j].mean():.3f}" for j in fifths)
        slope = [np.polyfit(ri[j], per_watt[j], 1)[0] for j in fifths]
        print(f"| {k + 1} | {case['power']:.0f} | {rise[i].mean():.1f} | {base[i].mean():.1f} | {base[i].mean() / rise[i].mean():.0%} | {rest} | {slope[0]:.2f}, {slope[-1]:.2f} |")

    print("\n## Can the total power be read from the power maps alone? S4 train")
    cells = x[n, 0].astype(float).sum((1, 2)) / power
    print(f"          adding up all cells gives {cells.min():.0f} to {cells.max():.0f} times the total power")
    with ProcessPoolExecutor() as pool:
        found = list(pool.map(count_parts, x[n, 0], chunksize=100))
    counted = np.array([sum(p * c for p, c in one.items()) for one in found])
    right = np.isclose(counted, power)
    print(f"          one map, counting connected areas: right in {right.sum()} of {len(n)}, too little in {(counted < power - 1e-6).sum()}, too much in {(counted > power + 1e-6).sum()}")
    needed = []
    for k, case in enumerate(cases):
        most, reached = {}, None
        for number, one in enumerate(found[k::CASES], 1):
            for p, c in one.items():
                most[p] = max(c, most.get(p, 0))
            if reached is None and np.isclose(sum(p * c for p, c in most.items()), case["power"]):
                reached = number
        needed.append(reached if np.isclose(sum(p * c for p, c in most.items()), case["power"]) else None)
    print(f"          all 1,080 maps of a case, the largest count of each power value: right for {sum(v is not None for v in needed)} of {CASES} cases, first reached after {needed} maps")


if __name__ == "__main__":
    main()
