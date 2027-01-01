"""Score a frozen rule on the known packages (S4 test) and once on the unseen ones (S5), beside the networks' published scores.

    python -m heat_check.score --rule 1 --data DATASETS --opentherm OPENTHERM --repo NAME --data-revision SHA [--known-only]

DATASETS    folder with level4_steady and level5_steady
NAME, SHA   the private data set and its version. The files in DATASETS are compared with the fingerprints it names.
OPENTHERM   a clone of the benchmark at the commit in heat_check/__init__.py; its utils/metrics.py makes every score
--known-only  opens nothing of S5 and writes nothing. For trying things out.

A full run needs a clean repository, because the result names its commit. It writes results/rule<N>.json and results/rule<N>.md,
and refuses if they are there already: a rule is scored on S5 once. A repeat that only checks the numbers runs at the commit
that the result names. Of S5 it opens input.mat and manifest.json first. output.mat stays closed until `rules.unseen_power`
lets it pass.
"""
import argparse
import hashlib
import importlib.util
import json
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

import h5py
import numpy as np

from heat_check import OPENTHERM_COMMIT, OPENTHERM_METRICS_SHA256, rules
from heat_check.networks import KNOWN, PACKAGES, UNSEEN

ROOT = Path(__file__).resolve().parent.parent
CASES = 10                     # known packages; sample i of S4 belongs to Case (i mod 10) + 1
TRAIN, TEST = 10800, 12000     # S4: samples below TRAIN are train, from TEST on they are test
METRICS = {"RMSE": "rmse", "MAE": "mean_absolute_error", "R2": "r2", "MaxAE": "max_absolute_error",
           "Peak error": "max_temperature_error", "Top-50 MAE": "topk50_temperature_difference"}   # as in the benchmark's tables
RULES = {1: lambda x, of: rules.rule_1(x, of.power), 2: rules.rule_2, 3: rules.rule_3,     # (samples, their rules.Package)
         4: lambda x, of: rules.rule_4(x), 5: lambda x, of: rules.rule_5(x)}
ONE_MAP = {4, 5}               # rules that read the map of the sample alone. They get nothing from the other maps of the package
FILES = [f"level{level}_steady/{name}.mat" for level in (4, 5) for name in ("input", "output")]


def git(folder: Path, *words: str) -> str:
    return subprocess.run(["git", *words], cwd=folder, capture_output=True, text=True, check=True).stdout.strip()


def sha256(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fingerprints(repo: str, revision: str) -> dict:
    """The SHA-256 that this version of the data set names for the four files, without opening them."""
    from huggingface_hub import HfApi
    return {f.path.removeprefix("datasets/"): f.lfs.sha256 for f in HfApi().get_paths_info(repo, [f"datasets/{name}" for name in FILES], revision=revision, repo_type="dataset")}


def must_match(data: Path, names: list, expected: dict) -> None:
    for name in names:
        if sha256(data / name) != expected[name]:
            raise SystemExit(f"{name} is not the file of this version of the data set")


def machine() -> str:
    try:
        return re.search(r"^model name\s*: (.*)$", Path("/proc/cpuinfo").read_text(encoding="utf-8"), re.M).group(1)
    except (OSError, AttributeError):
        return platform.processor() or "unknown"


def benchmark_metric(opentherm: Path):
    """The benchmark's own metric function, only from the file with the right fingerprint."""
    path = opentherm / "utils" / "metrics.py"
    if git(opentherm, "rev-parse", "HEAD") != OPENTHERM_COMMIT or sha256(path) != OPENTHERM_METRICS_SHA256:
        raise SystemExit(f"{path} is not the benchmark's metric file at commit {OPENTHERM_COMMIT}")
    spec = importlib.util.spec_from_file_location("opentherm_metrics", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module._compute_additional_test_metrics


def frozen_commit(rule: int, text: str) -> str:
    """The commit that docs/rules.md names for a rule."""
    row = re.search(rf"^\| {rule}\. .*`([0-9a-f]{{40}})` \|$", text, re.M)
    if not row:
        raise SystemExit(f"rule {rule} is not frozen in docs/rules.md on main")
    return row.group(1)


def scores(metric, prediction: np.ndarray, truth: np.ndarray, cases: np.ndarray) -> dict:
    """Every metric of the benchmark, over all samples and for each package. In float64, as the benchmark does it."""
    def one(mine):
        out = metric(prediction[mine].astype(np.float64), truth[mine].astype(np.float64), prefix="", topk=50)
        return {name.removeprefix("/"): value for name, value in out.items()}

    return {"all": one(slice(None)), **{str(c): one(cases == c) for c in dict.fromkeys(cases.tolist())}}


def temperatures(folder: Path, first: int, x: np.ndarray) -> np.ndarray:
    """The true temperatures from sample `first` on, if they fit the inputs `x`: finite, and nowhere below ambient."""
    with h5py.File(folder / "output.mat") as f:
        truth = f["data"][first:]
    if truth.shape != (len(x), 1, 64, 64) or not np.isfinite(truth).all() or (truth[:, 0] < x[:, rules.AMBIENT] - 0.01).any():
        raise SystemExit(f"{folder.name}/output.mat: another shape, a missing number or a cell colder than ambient. Nothing is scored.")
    return truth


def predict(rule, x: np.ndarray, of: list) -> tuple:
    """`of` holds the package of every sample. The temperature maps with the axis the benchmark has for layers, and the mean time per sample in ms, one by one."""
    start = time.perf_counter()
    maps = [rule(x[i:i + 1], of[i]) for i in range(len(x))]
    return np.concatenate(maps)[:, None], (time.perf_counter() - start) / len(x) * 1000


def from_one_map(x: np.ndarray, cases: np.ndarray, power: dict) -> dict:
    """For each package: the total power in W that single maps show, on average, and the share of maps that show too little or too much."""
    read = np.array([rules.one_map(one[rules.POWER], *rules.sides(one[None])).power for one in x])
    return {c: {"mean_W": float(read[cases == c].mean()), "too_low": float((read[cases == c] < p).mean()), "too_high": float((read[cases == c] > p).mean())}
            for c, p in power.items()}


def known(rule, metric, folder: Path, one_map: bool = False) -> dict:
    with h5py.File(folder / "input.mat") as f:
        maps, x = f["data"][:TRAIN, rules.POWER, 0], f["data"][TEST:, :, 0]
    start = time.perf_counter()
    of = [rules.package(maps[k::CASES], *rules.sides(x[k:k + 1])) for k in range(CASES)]
    counting = (time.perf_counter() - start) / CASES
    number = np.arange(TEST, TEST + len(x)) % CASES
    prediction, ms = predict(rule, x, [of[k] for k in number])
    truth = temperatures(folder, TEST, x)
    cases = np.array([f"Case{n + 1}" for n in number])
    power = {f"Case{k + 1}": one.power for k, one in enumerate(of)}
    return {"samples": len(x), "total_power_W": power, **({"power_from_one_map": from_one_map(x, cases, power)} if one_map else {"s_per_package_to_count_power": counting}),
            "machine": machine(), "ms_per_sample": ms, "scores": scores(metric, prediction, truth, cases)}


def unseen(rule, metric, folder: Path, expected: dict, one_map: bool = False) -> dict:
    if not (folder / "output.mat").is_file():
        raise SystemExit("level5_steady/output.mat is missing")       # said before anything of S5 is opened
    cases = [entry["case"] for entry in json.loads((folder / "manifest.json").read_text(encoding="utf-8"))]
    with h5py.File(folder / "input.mat") as f:
        x = f["data"][:, :, 0]
    power = rules.unseen_power(x, cases)                              # raises if a check fails: output.mat stays closed
    start = time.perf_counter()
    of = {c: rules.package(x[np.array(cases) == c, rules.POWER], *rules.sides(x[np.array(cases) == c])) for c in power}
    counting = (time.perf_counter() - start) / len(power)
    if {c: one.power for c, one in of.items()} != power:
        raise SystemExit("the total powers are not the ones that passed the checks. Nothing is scored.")
    prediction, ms = predict(rule, x, [of[c] for c in cases])
    must_match(folder.parent, [FILES[3]], expected)
    truth = temperatures(folder, 0, x)
    return {"samples": len(x), "total_power_W": power, **({"power_from_one_map": from_one_map(x, np.array(cases), power)} if one_map else {"s_per_package_to_count_power": counting}),
            "machine": machine(), "ms_per_sample": ms,
            "scores": scores(metric, prediction, truth, np.array(cases))}


def table(rule: int, result: dict) -> str:
    """The scores as Markdown, the networks beside them."""
    name = f"**Rule {rule}**"
    line = lambda cells: "| " + " | ".join(cells) + " |"   # noqa: E731
    mine = lambda s: [f"{s[key]:.3f}" for key in METRICS.values()]   # noqa: E731
    head = [line(["Method", *METRICS]), "|---|" + "---:|" * len(METRICS)]
    out = []
    for part, title, networks in (("known", "Known packages (S4 test, Cases 1 to 10)", KNOWN), ("unseen", "Unseen packages (S5, Cases 11 to 15)", UNSEEN)):
        if part not in result:
            continue
        r = result[part]
        out += [f"## {title}, {r['samples']:,} samples", "", *head, line([name, *mine(r["scores"]["all"])])]
        out += [line([n, *(f"{v:.3f}" for v in values)]) for n, values in networks.items()]
        out += ["", f"Rule {rule} for each package:", "", line(["Package", "Total power (W)", *METRICS]), "|---|" + "---:|" * (len(METRICS) + 1)]
        out += [line([c, f"{r['total_power_W'][c]:.1f}", *mine(s)]) for c, s in r["scores"].items() if c != "all"]
        once = ("with reading its map" if rule in ONE_MAP else
                f"{r['s_per_package_to_count_power']:.1f} s once per package to get its total power and power densities from its maps")
        out += ["", f"Time: {r['ms_per_sample']:.3f} ms per sample, one by one; {once}. On {r['machine']}.", ""]
        if rule in ONE_MAP:
            out += ["Total power as single maps show it. The rule works with this, not with the total power above:", "",
                    "| Package | Mean (W) | Maps that show too little | too much |", "|---|---:|---:|---:|"]
            out += [f"| {c} | {s['mean_W']:.1f} | {s['too_low']:.1%} | {s['too_high']:.1%} |" for c, s in r["power_from_one_map"].items()] + [""]
    if "unseen" in result:
        packages = [f"Case{c}" for c in range(11, 16)]       # the order of the paper's table
        out += ["## RMSE for each unseen package", "", line(["Method", *packages]), "|---|" + "---:|" * len(packages)]
        out += [line([name, *(f"{result['unseen']['scores'][c]['rmse']:.2f}" for c in packages)])]
        out += [line([n, *(f"{v:.2f}" for v in values)]) for n, values in PACKAGES.items()] + [""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rule", type=int, choices=RULES, required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--opentherm", type=Path, required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--data-revision", required=True)
    ap.add_argument("--known-only", action="store_true")
    args = ap.parse_args()
    if not re.fullmatch("[0-9a-f]{40}", args.data_revision):
        raise SystemExit("--data-revision is not a full version")
    frozen = frozen_commit(args.rule, git(ROOT, "show", "origin/main:docs/rules.md"))
    if git(ROOT, "diff", frozen, "--", "heat_check/rules.py"):
        raise SystemExit(f"heat_check/rules.py is not the frozen one of commit {frozen}")
    commit, target = git(ROOT, "rev-parse", "HEAD"), ROOT / "results" / f"rule{args.rule}.json"
    if not args.known_only:
        if target.exists():
            raise SystemExit(f"{target.name} is there already: a rule is scored on the unseen packages once")
        if git(ROOT, "status", "--porcelain"):
            raise SystemExit("commit first: the result names the commit it was made with")
    metric, rule, expected = benchmark_metric(args.opentherm), RULES[args.rule], fingerprints(args.repo, args.data_revision)

    must_match(args.data, FILES[:2], expected)
    one_map = args.rule in ONE_MAP
    result = {"known": known(rule, metric, args.data / "level4_steady", one_map)}
    if args.known_only:
        print(table(args.rule, result))
        return
    must_match(args.data, FILES[2:3], expected)
    result["unseen"] = unseen(rule, metric, args.data / "level5_steady", expected, one_map)
    record = {
        "rule": args.rule, "rule_frozen_at": frozen, "unseen_packages": True,
        "command": f"python -m heat_check.score --rule {args.rule} --data DATASETS --opentherm OPENTHERM --repo NAME --data-revision {args.data_revision}",
        "code_commit": commit, "data_revision": args.data_revision,
        "opentherm_commit": OPENTHERM_COMMIT, "metrics_sha256": OPENTHERM_METRICS_SHA256, "data_sha256": expected, **result}
    text = (f"# Rule {args.rule}\n\nMade by `{record['command']}` at commit `{record['code_commit']}`, with the data set at `{args.data_revision}` and the "
            f"benchmark's metric file at `{OPENTHERM_COMMIT}`. The rule: [docs/rules.md](../docs/rules.md). All values in kelvin but R2 (higher is better).\n\n"
            "The networks' scores are the published ones: tables XVII, XVIII and VI of the benchmark's paper (arXiv 2608.23977v5, pages 12, 13 and 6).\n\n"
            + ("The rule sees only the power map of the sample, like a network. Its fitted numbers are those of rule 2 or 3, fitted with the total power from many maps of the known packages. "
               "It gets nothing from the other maps of the package. They are used for the checks before the temperatures are opened, and for the total power in the tables, to compare with. The truth is a simplified simulator, so a physics rule has home advantage.\n\n" if one_map else
               "Read the scores with two things in mind. The rule gets the total power of a package, and rules 2 and 3 the area of its chiplets, from many of its power maps (1,080 for a known "
               "package, all 1,000 for an unseen one), a network sees only the map of the sample. And the truth is a simplified simulator, so a physics rule has home advantage.\n\n")
            + table(args.rule, result))
    target.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    target.with_suffix(".md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    sys.exit(main())
