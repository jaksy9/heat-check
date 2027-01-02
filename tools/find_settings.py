"""Which settings of HotSpot give the benchmark's temperatures back? The runs behind docs/hotspot.md.

    python tools/find_settings.py STEP --data DATASETS --atplace ATPLACE --opentherm OPENTHERM --program HOTSPOT --out FOLDER

STEP       positions  move the chiplets of the search samples with the chosen settings (equations only)
           variants   score every variant on the search samples, with moved chiplets (equations only)
           program    score the chosen settings on the search samples with the real program, and compare the equations with it
           confirm    the chosen settings on the confirm samples, moved and from the map, with the real program. Once
DATASETS   folder with level4_steady. Only samples of its train part are read
ATPLACE    clone of https://github.com/PKU-IDEA/ATPlace_pub with cases/, for the sizes and powers of the chiplets
OPENTHERM  a clone of the benchmark at the commit in heat_check/__init__.py, for its metric file
HOTSPOT    a clone of https://github.com/uvahotspot/HotSpot at the commit in heat_check/hotspot.py. Compiled in FOLDER
FOLDER     for positions and temperatures. They come from the benchmark's data, so they stay out of this repository.
           What is there already is not computed again. It belongs to one commit of this code

Prints the scores as JSON and writes them to FOLDER/STEP.json.
"""
import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):      # before numpy is loaded: every sample has its own process
    os.environ.setdefault(name, "1")

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from dataclasses import replace  # noqa: E402
from functools import partial  # noqa: E402
from pathlib import Path  # noqa: E402

import h5py  # noqa: E402
import numpy as np  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
from check_data import read_case  # noqa: E402
from heat_check import hotspot, layout, score  # noqa: E402
from heat_check.placing import Placing, place  # noqa: E402

SEARCH, CONFIRM = range(20), range(5000, 5100)
LIMIT = 180         # seconds for a run with the second path
PAPER = hotspot.Settings()
MIXED = replace(PAPER, k=(1 / 3.33, 70.8, 112.0, 1.6, 100.0, 4.0), k_bumps=124.6)      # the copper mixtures of ATPlace2.5D
CHOSEN = replace(MIXED, frame=0.05, k_frame=124.6)
VARIANTS = {
    "chosen": CHOSEN,
    "frame in every sample": replace(CHOSEN, frame_always=True),
    "no frame": MIXED,
    "filler between the microbumps": replace(CHOSEN, bumps_between=None),
    "paper's conductivities": PAPER,
    "paper's conductivities, chiplet layer": replace(PAPER, layer=4),
    "paper's conductivities, with frame": replace(PAPER, frame=0.05, k_frame=124.6),
    "paper's conductivities, mixture in the microbumps only": replace(PAPER, k_bumps=124.6),
    "paper's C4": replace(CHOSEN, k=(1 / 3.33, 1.6, 112.0, 1.6, 100.0, 4.0)),
    "paper's interposer": replace(CHOSEN, k=(1 / 3.33, 70.8, 100.0, 1.6, 100.0, 4.0)),
    **{f"label shows the layer {name}": replace(CHOSEN, layer=n) for n, name in enumerate(hotspot.LAYERS) if n},
    "heatsink 1.5 times the sides": replace(CHOSEN, sink=1.5),
    "spreader 0.75 times the sides": replace(CHOSEN, spreader=0.75),
    "heatsink 10 % thicker": replace(CHOSEN, t_sink=1.1 * CHOSEN.t_sink),
    "heatsink conducts 10 % less": replace(CHOSEN, k_sink=0.9 * CHOSEN.k_sink),
    "spreader 10 % thicker": replace(CHOSEN, t_spreader=1.1 * CHOSEN.t_spreader),
    "spreader conducts 10 % less": replace(CHOSEN, k_spreader=0.9 * CHOSEN.k_spreader),
}


def load(args: argparse.Namespace, settings: hotspot.Settings, number: int) -> tuple:
    """One sample of S4 train: [(settings, what the power map and the other inputs say), ...], and the label.

    There is no frame in a sample where a chiplet reaches into it. If the map shows a chiplet on the edge, that is sure. If it
    leaves a place nearer than the frame is wide, both are possible: first with frame, then without.
    """
    if number >= score.TRAIN:
        raise SystemExit("only samples of train")
    with h5py.File(args.data / "level4_steady" / "input.mat") as f:
        x = f["data"][number, :, 0]
    with h5py.File(args.data / "level4_steady" / "output.mat") as f:
        truth = f["data"][number, 0].astype(float)
    case = read_case(args.atplace / "cases", number % score.CASES + 1)
    size, chiplets = tuple(case["size"]), case["chiplets"]
    rest = {"size": size, "counts": {p: sum(c[0] == p for c in chiplets) for p in sorted({c[0] for c in chiplets})},
            "filler": float(x[3].min()), "r_conv": float(x[6].flat[0]), "ambient": float(x[4].flat[0])}
    free = layout.layouts(x[0], size, chiplets)
    with_frame = settings, {**rest, "layouts": layout.layouts(x[0], size, chiplets, settings.frame)}
    without = settings.without_frame(), {**rest, "layouts": free}
    if not settings.frame or settings.frame_always:
        return [with_frame], truth
    if layout.touches_edge(x[0]):
        return [without], truth
    rows = np.concatenate([way for areas in free.values() for area in areas for ways in area.values() for way in ways])
    nearest = min(rows[:, [layout.X0, layout.Y0]].min(), (np.array(size) - rows[:, [layout.X1, layout.Y1]] - rows[:, [layout.WIDTH, layout.HEIGHT]]).min())
    return ([with_frame, without] if nearest < settings.frame else [with_frame]), truth


def move(args: argparse.Namespace, number: int) -> dict:
    """Positions of one sample with the chosen settings, kept in FOLDER/positions."""
    path = args.out / "positions" / f"{number}.npz"
    if not path.exists():
        start = time.perf_counter()
        p = place(*load(args, CHOSEN, number))
        path.parent.mkdir(exist_ok=True)
        part = path.with_suffix(".part.npz")
        np.savez(part, chiplets=p.now, at=p.at, t=p.t[CHOSEN.layer], frame=p.settings.frame, before=p.before, mean=p.mean_error(),
                 largest=np.abs(p.missing()).max(), jumps=p.jumps, solved=p.solved, seconds=time.perf_counter() - start)
        part.rename(path)
        print(number, {k: round(v, 4) for k, v in (("before", p.before), ("MAE", p.mean_error()), ("largest", float(np.abs(p.missing()).max())))},
              f"{p.jumps} jumps, {time.perf_counter() - start:.0f} s", file=sys.stderr, flush=True)
    with np.load(path) as f:
        return {k: f[k] for k in f}


def with_settings(args: argparse.Namespace, settings: hotspot.Settings, number: int) -> np.ndarray:
    """The best map that one variant can give: moved from the positions of the chosen settings and from the middle of the gaps."""
    kept = move(args, number)
    options, truth = load(args, settings, number)
    tried = [Placing(*o, truth, start=start) for o in options for start in ((kept["chiplets"], kept["at"]), None)]
    for p in tried:
        p.descend(8)
    return min(tried, key=lambda p: p.error).t[settings.layer]


def real(args: argparse.Namespace, program: Path, kind: str, number: int) -> tuple:
    """The map of the real program for one sample and its seconds, kept in FOLDER/program. `kind`: moved, from the map, second path, or all layers."""
    path = args.out / "program" / f"{kind} {number}.npz"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        t, seconds = simulated(args, program, kind, number)
        part = path.with_suffix(".part.npz")
        np.savez(part, t=t, seconds=seconds)
        part.rename(path)
    with np.load(path) as f:
        return f["t"], float(f["seconds"])


def simulated(args: argparse.Namespace, program: Path, kind: str, number: int) -> tuple:
    (settings, given), *_ = load(args, CHOSEN, number)[0]
    if kind == "from the map":
        chiplets = layout.rows(given["layouts"], layout.choose(given["layouts"], given["counts"]))
        at = layout.middle(chiplets)
    else:
        kept = move(args, number)
        chiplets, at = kept["chiplets"], kept["at"]
        settings = replace(settings, frame=float(kept["frame"]))
    sample = hotspot.Sample(given["size"], chiplets[:, layout.POWER], chiplets[:, [layout.WIDTH, layout.HEIGHT]].T, given["filler"], given["r_conv"], given["ambient"])
    if kind == "all layers":                                    # the largest difference to the equations
        t, seconds = hotspot.run(program, settings, sample, at, all_layers=True)
        return np.abs(t - hotspot.solve(settings, sample, at)[0]).max(), seconds
    if kind == "second path":                                   # the program's repetition does not always settle with it
        return hotspot.run(program, replace(settings, second_path=True), sample, at, limit=LIMIT)
    return hotspot.run(program, settings, sample, at)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["positions", "variants", "program", "confirm"])
    for name in ("data", "atplace", "opentherm", "program", "out"):
        ap.add_argument(f"--{name}", type=lambda v: Path(v).resolve(), required=True)
    ap.add_argument("--processes", type=int, default=os.cpu_count())
    ap.add_argument("--samples", type=int, nargs="+", help="some of the search samples, for trying out")
    ap.add_argument("--only", nargs="+", choices=VARIANTS, help="some of the variants")
    args = ap.parse_args()
    metric, commit = score.benchmark_metric(args.opentherm), score.git(score.ROOT, "rev-parse", "HEAD")
    if score.git(score.ROOT, "status", "--porcelain"):
        raise SystemExit("commit first: the result names the commit it was made with")
    args.out.mkdir(parents=True, exist_ok=True)
    made_at = args.out / "commit"
    if not made_at.exists():
        made_at.write_text(commit)
    if made_at.read_text() != commit:
        raise SystemExit(f"{args.out} belongs to commit {made_at.read_text()}")
    program = args.out / "hotspot" / "hotspot"
    if args.step in ("program", "confirm") and not program.exists():
        hotspot.build(args.program, program.parent)

    numbers = list(CONFIRM if args.step == "confirm" else args.samples or SEARCH)
    with h5py.File(args.data / "level4_steady" / "output.mat") as f:
        truth = np.stack([f["data"][n] for n in numbers])
    cases = np.array([f"Case{n % score.CASES + 1}" for n in numbers])
    out = {"step": args.step, "code_commit": commit, "samples": numbers}

    def judged(maps: list) -> dict:
        return score.scores(metric, np.array(maps)[:, None], truth, cases)

    with ProcessPoolExecutor(args.processes) as pool:
        if args.step != "variants":
            kept = list(pool.map(partial(move, args), numbers))
            out["moved, equations"] = judged([k["t"] for k in kept])
            out["each sample"] = [{"sample": n, **{k: round(float(one[k]), 4) for k in ("before", "mean", "largest", "frame", "jumps", "solved", "seconds")}} for n, one in zip(numbers, kept)]
        if args.step == "variants":
            out["variants"] = {}
            for name in args.only or VARIANTS:
                out["variants"][name] = judged(list(pool.map(partial(with_settings, args, VARIANTS[name]), numbers)))
                print(name, {k: round(v, 4) for k, v in out["variants"][name]["all"].items()}, file=sys.stderr, flush=True)
        for kind in {"program": ("moved", "from the map", "second path"), "confirm": ("moved", "from the map")}.get(args.step, ()):
            maps, seconds = zip(*pool.map(partial(real, args, program, kind), numbers))
            off = np.abs(np.array(maps) - truth[:, 0])
            settled = np.isfinite(off).all((1, 2))
            out[f"{kind}, program"] = {"scores": judged(list(maps)) if settled.all() else None,
                                       "cells with the same two decimals": round(float((off < 0.005).mean()), 4),
                                       "seconds": round(float(np.mean(seconds)), 2),
                                       "MAE of each sample": [round(float(one.mean()), 4) if ok else None for one, ok in zip(off, settled)],
                                       "largest error of each sample": [round(float(one.max()), 4) if ok else None for one, ok in zip(off, settled)]}
        if args.step == "program":
            out["largest difference between equations and program in any layer"] = max(float(d) for d, _ in pool.map(partial(real, args, program, "all layers"), numbers))
    text = json.dumps(out, indent=1)
    (args.out / f"{args.step}.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
