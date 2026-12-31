"""The check must pass on this repository and catch planted mistakes."""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_repo  # noqa: E402

GOOD = {
    "rule": 1,
    "command": "python -m heat_check score --rule 1",
    "code_commit": "a" * 40,
    "data_revision": "b" * 40,
    "unseen_packages": False,
}


def copy(tmp_path: Path) -> Path:
    """A copy without git, so that planted files count as part of the repository."""
    target = tmp_path / "repo"
    shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", ".venv", "datasets", "checkpoints", "opentherm"))
    return target


def result(root: Path, **changes) -> dict:
    commit, sha = check_repo.pinned(root)
    return {**GOOD, "opentherm_commit": commit, "metrics_sha256": sha, **changes}


def write_rule_1(root: Path, frozen: str) -> None:
    """Put rule 1 into the copy as frozen or not, whatever its state is in this repository."""
    rules = root / "docs" / "rules.md"
    text, rows = re.subn(r"^\| 1\. .*$", f"| 1. Energy balance | `T` | none | {frozen} |", rules.read_text(encoding="utf-8"), flags=re.M)
    assert rows == 1      # the other rules keep their rows, because their results are in the copy too
    rules.write_text(text, encoding="utf-8")


def test_this_repository_passes():
    assert check_repo.problems() == []


def test_a_clean_copy_passes(tmp_path):
    assert check_repo.problems(copy(tmp_path)) == []


def test_data_file_is_caught(tmp_path):
    root = copy(tmp_path)
    (root / "sample.mat").write_bytes(b"\x00" * 10)
    assert any("sample.mat" in p and "do not belong" in p for p in check_repo.problems(root))


def test_large_file_is_caught(tmp_path):
    root = copy(tmp_path)
    (root / "docs" / "big.md").write_text("x" * 1_000_001, encoding="utf-8")
    assert any("big.md" in p and "larger" in p for p in check_repo.problems(root))


def test_second_metric_is_caught(tmp_path):
    root = copy(tmp_path)
    (root / "heat_check" / "my_metrics.py").write_text("def _compute_additional_test_metrics(preds, labels):\n    return {}\n", encoding="utf-8")
    assert any("second version" in p for p in check_repo.problems(root))


def test_long_claude_md_is_caught(tmp_path):
    root = copy(tmp_path)
    (root / "CLAUDE.md").write_text("line\n" * 61, encoding="utf-8")
    assert any("CLAUDE.md" in p and "lines" in p for p in check_repo.problems(root))


def test_task_without_done_when_is_caught(tmp_path):
    root = copy(tmp_path)
    text = (root / "ROADMAP.md").read_text(encoding="utf-8")
    (root / "ROADMAP.md").write_text(text.replace("\n## Ideas", "\n### 99. A task without an end\nJust do it.\n\n## Ideas"), encoding="utf-8")
    assert any("99." in p and "Done when" in p for p in check_repo.problems(root))


def test_good_result_passes(tmp_path):
    root = copy(tmp_path)
    (root / "results" / "rule1_known.json").write_text(json.dumps(result(root)), encoding="utf-8")
    assert check_repo.problems(root) == []


def test_result_without_versions_is_caught(tmp_path):
    root = copy(tmp_path)
    bad = result(root)
    del bad["data_revision"]
    (root / "results" / "rule1_known.json").write_text(json.dumps(bad), encoding="utf-8")
    assert any("lacks data_revision" in p for p in check_repo.problems(root))


def test_result_with_other_metric_is_caught(tmp_path):
    root = copy(tmp_path)
    (root / "results" / "rule1_known.json").write_text(json.dumps(result(root, metrics_sha256="0" * 64)), encoding="utf-8")
    assert any("another metric file" in p for p in check_repo.problems(root))


def test_unlisted_run_on_unseen_packages_is_caught(tmp_path):
    root = copy(tmp_path)
    write_rule_1(root, "not yet")
    (root / "results" / "rule1_unseen.json").write_text(json.dumps(result(root, unseen_packages=True)), encoding="utf-8")
    found = check_repo.problems(root)
    assert any("does not list" in p for p in found)
    assert any("not frozen" in p for p in found)


def test_listed_and_frozen_run_passes(tmp_path):
    root = copy(tmp_path)
    (root / "results" / "rule1_unseen.json").write_text(json.dumps(result(root, unseen_packages=True)), encoding="utf-8")
    runs = root / "docs" / "unseen-runs.md"
    runs.write_text(runs.read_text(encoding="utf-8") + "| 2027-01-02 | 1 | " + "a" * 40 + " | " + "b" * 40 + " | first score | rule1_unseen.json |\n", encoding="utf-8")
    write_rule_1(root, "2027-01-01, " + "c" * 40)
    assert check_repo.problems(root) == []
