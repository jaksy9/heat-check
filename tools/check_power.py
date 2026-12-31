"""Check on the ten known packages how rule 1 gets the total power of a package. Prints what docs/rules.md says about it.

    python tools/check_power.py --data DATASETS --cases ATPLACE/cases

DATASETS       folder with level4_steady/input.mat. No temperature and nothing of the unseen packages is opened.
ATPLACE/cases  the ten known packages (chiplet sizes and powers), from https://github.com/PKU-IDEA/ATPlace_pub
"""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h5py
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check_data import CASES, read_case  # noqa: E402
from heat_check import rules  # noqa: E402

TRAIN, VAL = 10800, 12000   # samples 0 to 10,799 are train, 10,800 to 11,999 are val
BLOCK = 100                 # maps per case in one block


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--cases", type=Path, required=True)
    args = ap.parse_args()
    cases = [read_case(args.cases, n) for n in range(1, CASES + 1)]
    truth = [c["power"] for c in cases]
    with h5py.File(args.data / "level4_steady" / "input.mat") as f:
        x = f["data"][:VAL, :, 0]
    with ProcessPoolExecutor() as pool:
        found = list(pool.map(rules.areas, x[:, rules.POWER], chunksize=100))

    print("| Case | Chiplets counted | Total power counted (W) | In the case file (W) | By size / by count, train | The same, val | Fewest maps with the full count (one power value) | W per mm2 | Share of the strongest | Covered part | In the case file |")
    print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    problems, known, rare = [], [], []
    for k in range(CASES):
        train, val = (rules.chiplets(found[a + k:b:CASES]) for a, b in ((0, TRAIN), (TRAIN, VAL)))
        mine = x[k:TRAIN:CASES]
        (p, size), (pv, sizev) = rules.total_power(train), rules.total_power(val)
        fact = rules.facts(mine, train)
        rare.append(min(sum(len(one.get(q, [])) == n for one in found[k:TRAIN:CASES]) for q, (n, _) in train.items()))
        silicon = sum(a * b for _, a, b in cases[k]["chiplets"]) / np.prod(cases[k]["size"])
        known.append(fact)
        problems += [f"Case {k + 1}: {text}" for text in rules.input_problems(mine) + rules.power_problems(mine, train, {})]
        print(f"| {k + 1} | {fact['chiplets']} | {p:.0f} | {truth[k]:.0f} | {size / p:.3f} | {sizev / pv:.3f}{'' if pv == truth[k] else ' (count wrong)'} "
              f"| {rare[-1]} of {len(mine)} | {fact['W per mm2']:.3f} | {fact['share of the strongest']:.3f} | {fact['covered part']:.3f} | {silicon:.3f} |")
    print("\nProblems:", problems or "none")
    print("Largest of the ten packages, to compare with the paper (61 chiplets, 0.745 W/mm2, 69.2 %, 67.1 % covered):", {name: round(max(f[name] for f in known), 4) for name in known[0]})

    seldom = min(rare) * CASES / TRAIN
    print(f"If only {seldom:.2%} of the maps show the full count, 1,000 maps drawn at random all miss it with a chance of {(1 - seldom) ** 1000:.2%}")

    wrong, stopped, silent, alarm = 0, 0, [0.0], 0
    blocks = [(k, found[k + a * CASES:k + (a + BLOCK) * CASES:CASES]) for k in range(CASES) for a in range(0, TRAIN // CASES - BLOCK + 1, BLOCK)]
    for k, block in blocks:
        p, size = rules.total_power(rules.chiplets(block))
        stop = abs(size / p - 1) > rules.TOLERANCE
        wrong += p != truth[k]
        stopped += p != truth[k] and stop
        alarm += p == truth[k] and stop
        if not stop:
            silent.append(1 - p / truth[k])
    print(f"\nTrain in {len(blocks)} blocks of {BLOCK} maps: the count is wrong in {wrong}, the second way stops {stopped} of them and {alarm} right ones; "
          f"the largest error that is not stopped is {max(silent):.1%} of the total power")

    one = np.array([rules.total_power(rules.chiplets([a]))[0] for a in found[:TRAIN]])
    full = np.array(truth)[np.arange(TRAIN) % CASES]
    r = x[:TRAIN, rules.R_CONV, 0, 0]
    print(f"One map alone, train: too little in {(one < full).sum()} of {TRAIN}, too much in {(one > full).sum()}, on average {(1 - one / full).mean():.1%} of the total power is missing; "
          f"rule 1 would be {((full - one) * r).mean():.2f} K lower on average, at most {((full - one) * r).max():.1f} K")


if __name__ == "__main__":
    main()
