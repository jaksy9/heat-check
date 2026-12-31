"""The scoring program, on small made-up files. No benchmark data and no metric of our own is needed."""
import json
import subprocess

import h5py
import numpy as np
import pytest

from heat_check import rules, score


def fake_metric(prediction, truth, prefix, topk):
    """Stands in for the benchmark's function: only its form is used here."""
    assert prediction.dtype == truth.dtype == np.float64 and prediction.shape == truth.shape and topk == 50
    return {f"{prefix}/{name}": float(np.abs(prediction - truth).mean()) for name in score.METRICS.values()}


def write(folder, x, t, cases=None):
    folder.mkdir()
    for name, values in (("input", x[:, :, None]), ("output", t[:, None])):
        with h5py.File(folder / f"{name}.mat", "w") as f:
            f["data"] = values.astype(np.float32)
    if cases:
        (folder / "manifest.json").write_text(json.dumps([{"case": c, "file": "x"} for c in cases]), encoding="utf-8")


@pytest.fixture
def opened(monkeypatch):
    """The names of the .mat files in the order in which they are opened."""
    names, real = [], h5py.File
    monkeypatch.setattr(score.h5py, "File", lambda path, *rest: (names.append(path.name), real(path, *rest))[1])
    return names


def samples(n):
    x = np.zeros((n, 7, 64, 64), np.float32)
    x[:, rules.POWER, :5, :5] = 40
    x[:, rules.POWER, 10:15, :5] = 60
    x[:, rules.AMBIENT] = 300
    x[:, rules.R_CONV] = 0.1
    return x


def test_unseen_temperatures_stay_closed_when_a_check_fails(tmp_path, opened):
    write(tmp_path / "s5", samples(2), np.full((2, 64, 64), 310.0), ["Case11", "Case15"])
    opened.clear()
    with pytest.raises(ValueError, match="1000 for each"):
        score.unseen(rules.rule_1, fake_metric, tmp_path / "s5")
    assert opened == ["input.mat"]


def test_unseen_packages_are_scored_one_by_one_after_the_checks(tmp_path, opened, monkeypatch):
    write(tmp_path / "s5", samples(3), np.full((3, 64, 64), 311.0), ["Case11", "Case11", "Case15"])
    opened.clear()
    monkeypatch.setattr(rules, "unseen_power", lambda x, cases: opened.append("checks") or {"Case11": 100, "Case15": 80})
    out = score.unseen(rules.rule_1, fake_metric, tmp_path / "s5")
    assert opened == ["input.mat", "checks", "output.mat"]
    assert [out["scores"][c]["rmse"] for c in ("all", "Case11", "Case15")] == pytest.approx([5 / 3, 1, 3], abs=1e-4)


def test_known_packages_get_their_power_from_train_and_are_scored_on_test(tmp_path, monkeypatch):
    for name, value in (("CASES", 2), ("TRAIN", 4), ("TEST", 6)):
        monkeypatch.setattr(score, name, value)
    x = samples(8)
    x[1:4:2, rules.POWER, 10:15, :5] = 0      # Case 2 has one chiplet of 40 W in train
    t = np.full((8, 64, 64), -1e6)            # a wrong part would show
    t[6], t[7] = 310, 304
    write(tmp_path / "s4", x, t)
    out = score.known(rules.rule_1, fake_metric, tmp_path / "s4")
    assert out["total_power_W"] == {"Case1": 100, "Case2": 40} and out["samples"] == 2
    assert out["scores"]["all"]["rmse"] == pytest.approx(0, abs=1e-4) and list(out["scores"]) == ["all", "Case1", "Case2"]


def test_only_a_frozen_rule_is_scored():
    text = f"| 1. Energy balance | `T` | none | 1 January 2027, `{'a' * 40}` |\n| 2. Spreading | `T` | `a` | not yet |\n"
    assert score.frozen_commit(1, text) == "a" * 40
    with pytest.raises(SystemExit, match="not frozen"):
        score.frozen_commit(2, text)


def test_another_metric_file_is_refused(tmp_path):
    (tmp_path / "utils").mkdir()
    (tmp_path / "utils" / "metrics.py").write_text("raise RuntimeError('must not run')\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"], cwd=tmp_path, check=True)
    with pytest.raises(SystemExit, match="not the benchmark's metric file"):
        score.benchmark_metric(tmp_path)


def test_table_shows_every_metric_and_package_and_every_network():
    one = {key: 1.0 for key in score.METRICS.values()}
    part = {"samples": 5000, "ms_per_sample": 0.1, "s_per_package_to_count_power": 1.0, "total_power_W": {f"Case{c}": 9.0 for c in range(11, 16)},
            "scores": {"all": one, **{f"Case{c}": one for c in range(11, 16)}}}
    text = score.table(1, {"unseen": part})
    for words in (*score.METRICS, *score.UNSEEN, *part["total_power_W"], "8.003", "94.58"):
        assert words in text
