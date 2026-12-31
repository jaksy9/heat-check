"""Rules that must hold for every version of this repository. Runs on GitHub for every pull request.

    python tools/check_repo.py
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KINDS = {".py", ".md", ".txt", ".json", ".toml", ".yml", ".ini", ".csv", ".png", ".cff", ".gitkeep", ""}   # no data, networks, archives or PDFs
LARGEST = 1_000_000
CLAUDE_MD_LINES = 60
MACHINE = re.compile(r"/home/claude|/root/|/mnt/user-data|[A-Z]:\\Users\\")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
RESULT_FIELDS = ("rule", "command", "code_commit", "data_revision", "opentherm_commit", "metrics_sha256", "unseen_packages")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "datasets", "checkpoints", "opentherm"}


def listed(root: Path) -> list[Path]:
    """The files git knows or would add. Without git (a copy in a test): every file but the ignored folders."""
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=root, capture_output=True, text=True, check=True).stdout
        return [Path(f) for f in out.splitlines()]
    except (subprocess.CalledProcessError, FileNotFoundError):
        found = []
        for folder, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            found += [Path(folder, n).relative_to(root) for n in names]
        return found


def pinned(root: Path) -> tuple[str, str]:
    """The benchmark commit and the fingerprint of its metric file, as heat_check/__init__.py names them."""
    text = (root / "heat_check" / "__init__.py").read_text(encoding="utf-8")
    commit = re.search(r'^OPENTHERM_COMMIT = "([^"]*)"', text, re.M)
    sha = re.search(r'^OPENTHERM_METRICS_SHA256 = "([^"]*)"', text, re.M)
    return (commit.group(1) if commit else "", sha.group(1) if sha else "")


def problems(root: Path = ROOT) -> list[str]:
    out = []
    commit, metrics_sha = pinned(root)
    if not HEX40.match(commit):
        out.append("heat_check/__init__.py: OPENTHERM_COMMIT is not a full commit")
    if not HEX64.match(metrics_sha):
        out.append("heat_check/__init__.py: OPENTHERM_METRICS_SHA256 is not a SHA-256")

    files = [f for f in listed(root) if (root / f).is_file()]
    for f in files:
        p = root / f
        kind = p.suffix.lower() if p.name != ".gitkeep" else ".gitkeep"
        if kind not in KINDS:
            out.append(f"{f.as_posix()}: files of the kind {p.suffix} do not belong here")
        if p.stat().st_size > LARGEST:
            out.append(f"{f.as_posix()}: larger than {LARGEST // 1_000_000} MB")
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() == metrics_sha:
            out.append(f"{f.as_posix()}: a copy of the benchmark's metric file")
        if p.suffix in {".py", ".md", ".json", ".toml", ".yml"} and f.name != "check_repo.py" and f.parts[0] != "tests":
            t = raw.decode("utf-8", errors="replace")
            if re.search(r"^(<{7}|>{7}) ", t, re.M):
                out.append(f"{f.as_posix()}: marks of an unfinished merge")
            if MACHINE.search(t):
                out.append(f"{f.as_posix()}: path of one machine")
            if p.suffix == ".py" and re.search(r"^def _compute_additional_test_metrics\b", t, re.M):
                out.append(f"{f.as_posix()}: a second version of the benchmark's metric")

    claude = root / "CLAUDE.md"
    if not claude.exists():
        out.append("CLAUDE.md is missing")
    elif len(claude.read_text(encoding="utf-8").splitlines()) > CLAUDE_MD_LINES:
        out.append(f"CLAUDE.md: more than {CLAUDE_MD_LINES} lines")

    roadmap = (root / "ROADMAP.md").read_text(encoding="utf-8") if (root / "ROADMAP.md").exists() else ""
    if not roadmap:
        out.append("ROADMAP.md is missing")
    tasks = roadmap.split("\n## Ideas")[0]
    for part in re.split(r"^### ", tasks, flags=re.M)[1:]:
        if re.match(r"\d+\.", part) and "**Done when:**" not in part:
            out.append(f"ROADMAP.md: task {part.splitlines()[0]!r} has no 'Done when'")

    rules = (root / "docs" / "rules.md").read_text(encoding="utf-8") if (root / "docs" / "rules.md").exists() else ""
    runs = (root / "docs" / "unseen-runs.md").read_text(encoding="utf-8") if (root / "docs" / "unseen-runs.md").exists() else ""
    for f in files:
        if f.parts[0] != "results" or f.suffix != ".json":
            continue
        name = f.as_posix()
        try:
            r = json.loads((root / f).read_text(encoding="utf-8"))
        except ValueError:
            out.append(f"{name}: not valid JSON")
            continue
        if not isinstance(r, dict):
            out.append(f"{name}: not a JSON object")
            continue
        missing = [k for k in RESULT_FIELDS if k not in r or r[k] in ("", None)]
        if missing:
            out.append(f"{name}: lacks {', '.join(missing)}")
            continue
        if not HEX40.match(str(r["code_commit"])):
            out.append(f"{name}: code_commit is not a full commit")
        if r["opentherm_commit"] != commit:
            out.append(f"{name}: made with another version of the benchmark")
        if r["metrics_sha256"] != metrics_sha:
            out.append(f"{name}: made with another metric file")
        if r["unseen_packages"] is True:
            if f.name not in runs:
                out.append(f"{name}: a run on the unseen packages that docs/unseen-runs.md does not list")
            row = [line for line in rules.splitlines() if re.match(rf"\|\s*{re.escape(str(r['rule']))}\.", line)]
            if not row or "not yet" in row[0]:
                out.append(f"{name}: rule {r['rule']} is not frozen in docs/rules.md")
    return out


if __name__ == "__main__":
    found = problems()
    print("\n".join(found) or "All rules hold.")
    sys.exit(bool(found))
