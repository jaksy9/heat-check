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
    x[:, rules.GRID_X] = np.arange(64)[:, None]      # an interposer of 63 x 63 mm
    x[:, rules.GRID_Y] = np.arange(64)
    return x


def test_unseen_temperatures_stay_closed_when_a_check_fails(tmp_path, opened):
    write(tmp_path / "level5_steady", samples(2), np.full((2, 64, 64), 310.0), ["Case11", "Case15"])
    opened.clear()
    with pytest.raises(ValueError, match="1000 for each"):
        score.unseen(score.RULES[1], fake_metric, tmp_path / "level5_steady", {})
    assert opened == ["input.mat"]


def test_unseen_packages_are_scored_one_by_one_after_the_checks(tmp_path, opened, monkeypatch):
    x = samples(3)
    x[2, rules.POWER, 10:15, :5] = 40         # Case 15 has 2 x 40 W, Case 11 has 40 and 60 W
    write(tmp_path / "level5_steady", x, np.full((3, 64, 64), 311.0), ["Case11", "Case11", "Case15"])
    opened.clear()
    monkeypatch.setattr(rules, "unseen_power", lambda x, cases: opened.append("checks") or {"Case11": 100, "Case15": 80})
    good = {score.FILES[3]: score.sha256(tmp_path / score.FILES[3])}
    out = score.unseen(score.RULES[1], fake_metric, tmp_path / "level5_steady", good)
    assert opened == ["input.mat", "checks", "output.mat"]
    assert [out["scores"][c]["rmse"] for c in ("all", "Case11", "Case15")] == pytest.approx([5 / 3, 1, 3], abs=1e-4)
    with pytest.raises(SystemExit, match="not the file of this version"):
        score.unseen(score.RULES[1], fake_metric, tmp_path / "level5_steady", {score.FILES[3]: "0" * 64})
    opened.clear()
    monkeypatch.setattr(rules, "unseen_power", lambda x, cases: {"Case11": 100, "Case15": 90})
    with pytest.raises(SystemExit, match="not the ones that passed the checks"):
        score.unseen(score.RULES[1], fake_metric, tmp_path / "level5_steady", good)
    assert opened == ["input.mat"]


def test_rules_2_and_3_get_the_densities_of_their_own_package(tmp_path, monkeypatch):
    x = samples(4)
    x[0, rules.POWER, :5, 5:10] = 40                                 # touches the other 40 W, and covers more than sample 2 does
    x[1::2, rules.POWER, 10:15, :5] = 40
    x[1::2, rules.GRID_X:rules.GRID_Y + 1] /= 2                      # the second package is smaller, so its powers are denser
    cases = ["Case11", "Case15"] * 2
    monkeypatch.setattr(rules, "unseen_power", lambda x, cases: {"Case11": 100, "Case15": 80})
    of = {c: rules.package(x[k::2, rules.POWER], *rules.sides(x[k::2])) for k, c in enumerate(cases[:2])}
    assert of["Case11"].density == pytest.approx({40: 40 / 37.5, 60: 2.4}) and of["Case15"].density == pytest.approx({40: 6.4})
    for number, rule in ((2, rules.rule_2), (3, rules.rule_3)):
        t = np.concatenate([rule(x[i:i + 1], of[cases[i]]) for i in range(4)])
        folder = tmp_path / f"rule{number}" / "level5_steady"
        folder.parent.mkdir()
        write(folder, x, t, cases)
        out = score.unseen(score.RULES[number], fake_metric, folder, {score.FILES[3]: score.sha256(folder / "output.mat")})
        assert out["scores"]["all"]["rmse"] == 0


def test_known_packages_get_their_power_from_train_and_are_scored_on_test(tmp_path, monkeypatch):
    for name, value in (("CASES", 2), ("TRAIN", 4), ("TEST", 6)):
        monkeypatch.setattr(score, name, value)
    x = samples(8)
    x[1:4:2, rules.POWER, 10:15, :5] = 0      # Case 2 has one chiplet of 40 W in train
    t = np.full((8, 64, 64), -1e6)            # a wrong part would show
    t[6], t[7] = 310, 304
    write(tmp_path / "s4", x, t)
    out = score.known(score.RULES[1], fake_metric, tmp_path / "s4")
    assert out["total_power_W"] == {"Case1": 100, "Case2": 40} and out["samples"] == 2
    assert out["scores"]["all"]["rmse"] == pytest.approx(0, abs=1e-4) and list(out["scores"]) == ["all", "Case1", "Case2"]


@pytest.mark.parametrize("number, rule", [(2, rules.rule_2), (3, rules.rule_3)])
def test_known_packages_keep_their_own_size_and_maps(tmp_path, monkeypatch, number, rule):
    for name, value in (("CASES", 2), ("TRAIN", 4), ("TEST", 6)):
        monkeypatch.setattr(score, name, value)
    x = samples(8)
    x[0, rules.POWER, :5, 5:10] = 40                                 # Case 1 shows another covered area in its first map
    x[1::2, rules.GRID_X:rules.GRID_Y + 1] /= 2                      # Case 2 is smaller
    of = [rules.package(x[k:4:2, rules.POWER], *rules.sides(x[k:k + 1])) for k in (0, 1)]
    t = np.full((8, 64, 64), -1e6)
    t[6], t[7] = rule(x[6:7], of[0])[0], rule(x[7:8], of[1])[0]
    write(tmp_path / "s4", x, t)
    assert score.known(score.RULES[number], fake_metric, tmp_path / "s4")["scores"]["all"]["rmse"] == 0


@pytest.mark.parametrize("number, rule", [(4, rules.rule_4), (5, rules.rule_5)])
def test_rules_with_one_map_get_nothing_from_the_other_maps(tmp_path, monkeypatch, number, rule):
    x = samples(4)
    x[3, rules.POWER, 10:15, :5] = 0                                 # this map shows 40 W, the others of its package 100 W
    cases = ["Case11", "Case15"] * 2
    monkeypatch.setattr(rules, "unseen_power", lambda x, cases: {"Case11": 100, "Case15": 100})
    write(tmp_path / "level5_steady", x, rule(x), cases)
    good = {score.FILES[3]: score.sha256(tmp_path / score.FILES[3])}
    out = score.unseen(score.RULES[number], fake_metric, tmp_path / "level5_steady", good, number in score.ONE_MAP)
    assert out["scores"]["all"]["rmse"] == 0 and out["total_power_W"] == {"Case11": 100, "Case15": 100}
    assert out["power_from_one_map"] == {"Case11": {"mean_W": 100, "too_low": 0, "too_high": 0}, "Case15": {"mean_W": 70, "too_low": 0.5, "too_high": 0}}
    assert "s_per_package_to_count_power" not in out


def test_known_packages_say_what_their_single_maps_show(tmp_path, monkeypatch):
    for name, value in (("CASES", 2), ("TRAIN", 4), ("TEST", 6)):
        monkeypatch.setattr(score, name, value)
    x = samples(8)
    x[7, rules.POWER, 10:15, :5] = 0                                 # Case 2: 40 W in place of 100 W
    write(tmp_path / "s4", x, np.full((8, 64, 64), 400.0))
    assert score.known(score.RULES[4], fake_metric, tmp_path / "s4", True)["power_from_one_map"] == {
        "Case1": {"mean_W": 100, "too_low": 0, "too_high": 0}, "Case2": {"mean_W": 40, "too_low": 1, "too_high": 0}}


@pytest.mark.parametrize("number", sorted(score.RULES))
def test_the_result_says_what_the_rule_has_seen(program, monkeypatch, number):
    root, run, start, _ = program
    asked, one_map = [], number in (4, 5)
    one = {key: 1.0 for key in score.METRICS.values()}

    def part(cases, asked_for):
        asked.append(asked_for)
        extra = {"power_from_one_map": {c: {"mean_W": 70, "too_low": 0.5, "too_high": 0.25} for c in cases}} if asked_for else {"s_per_package_to_count_power": 1.0}
        return {"samples": 1, "machine": "m", "ms_per_sample": 0.1, "total_power_W": dict.fromkeys(cases, 9.0), "scores": {"all": one, **dict.fromkeys(cases, one)}, **extra}

    monkeypatch.setattr(score, "known", lambda *rest: part(["Case1"], rest[3]))
    monkeypatch.setattr(score, "unseen", lambda *rest: part([f"Case{c}" for c in range(11, 16)], rest[4]))
    start("--rule", str(number))
    text = (root / "results" / f"rule{number}.md").read_text(encoding="utf-8")
    assert asked == [one_map] * 2
    assert ("only the power map of the sample" in text) == ("| Case15 | 70.0 | 50.0% | 25.0% |" in text) == ("with reading its map" in text) == one_map
    assert ("from many of its power maps" in text) == ("once per package" in text) == (not one_map)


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
    part = {"samples": 5000, "machine": "m", "ms_per_sample": 0.1, "s_per_package_to_count_power": 1.0, "total_power_W": {f"Case{c}": 9.0 for c in range(11, 16)},
            "scores": {"all": one, **{f"Case{c}": one for c in range(11, 16)}}}
    text = score.table(1, {"unseen": part})
    for words in (*score.METRICS, *score.UNSEEN, *part["total_power_W"], "8.003", "94.58"):
        assert words in text


def test_the_metrics_have_the_names_that_the_benchmark_file_gives_them():
    assert score.METRICS == {"RMSE": "rmse", "MAE": "mean_absolute_error", "R2": "r2", "MaxAE": "max_absolute_error",
                             "Peak error": "max_temperature_error", "Top-50 MAE": "topk50_temperature_difference"}


def test_the_split_is_the_one_of_the_benchmark():
    assert (score.CASES, score.TRAIN, score.TEST) == (10, 10800, 12000)


@pytest.mark.parametrize("wrong", [np.nan, 26.85, 299.9])     # missing, in degrees Celsius, colder than ambient
def test_temperatures_without_sense_are_not_scored(tmp_path, wrong):
    t = np.full((2, 64, 64), 310.0)
    t[1, 3, 3] = wrong
    write(tmp_path / "level5_steady", samples(2), t)
    with pytest.raises(SystemExit, match="Nothing is scored"):
        score.temperatures(tmp_path / "level5_steady", 0, samples(2))


@pytest.fixture
def program(tmp_path, monkeypatch):
    """The program in a small repository of its own, with a frozen rule 1 on main. Scores and data are stand-ins."""
    root, called = tmp_path / "repo", []
    for name in ("docs", "heat_check", "results"):
        (root / name).mkdir(parents=True)
    run = lambda *words: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *words], cwd=root, check=True, capture_output=True, text=True).stdout.strip()   # noqa: E731
    (root / "heat_check" / "rules.py").write_text("frozen\n", encoding="utf-8")
    run("init", "-q")
    run("add", "-A")
    run("commit", "-q", "-m", "code")
    (root / "docs" / "rules.md").write_text("".join(f"| {n}. Rule | `T` | none | today, `{run('rev-parse', 'HEAD')}` |\n" for n in score.RULES), encoding="utf-8")
    run("add", "-A")
    run("commit", "-q", "-m", "frozen")
    run("update-ref", "refs/remotes/origin/main", "HEAD")
    one = {key: 1.0 for key in score.METRICS.values()}
    part = lambda cases: {"samples": 1, "machine": "m", "ms_per_sample": 0.1, "s_per_package_to_count_power": 1.0,   # noqa: E731
                          "total_power_W": dict.fromkeys(cases, 9.0), "scores": {"all": one, **dict.fromkeys(cases, one)}}
    monkeypatch.setattr(score, "ROOT", root)
    monkeypatch.setattr(score, "benchmark_metric", lambda path: fake_metric)
    monkeypatch.setattr(score, "fingerprints", lambda repo, revision: dict.fromkeys(score.FILES, "0" * 64))
    monkeypatch.setattr(score, "must_match", lambda data, names, expected: called.extend(names))
    monkeypatch.setattr(score, "known", lambda *rest: called.append("known") or part(["Case1"]))
    monkeypatch.setattr(score, "unseen", lambda *rest: called.append("unseen") or part([f"Case{c}" for c in range(11, 16)]))

    def start(*more):
        called.clear()
        monkeypatch.setattr("sys.argv", ["score", "--rule", "1", "--data", "d", "--opentherm", "o", "--repo", "n", "--data-revision", "b" * 40, *more])
        score.main()
        return called
    return root, run, start, called


def test_full_run_writes_the_result_once(program):
    root, run, start, called = program
    assert start() == [*score.FILES[:2], "known", score.FILES[2], "unseen"]
    record = json.loads((root / "results" / "rule1.json").read_text(encoding="utf-8"))
    assert record["code_commit"] == run("rev-parse", "HEAD") and record["data_revision"] == "b" * 40 and record["unseen_packages"] is True
    assert "Therm-FM-T" in (root / "results" / "rule1.md").read_text(encoding="utf-8")
    run("add", "-A")
    run("commit", "-q", "-m", "result")
    with pytest.raises(SystemExit, match="once"):
        start()
    assert called == []


def test_known_only_leaves_the_unseen_packages_alone(program):
    root, _, start, _ = program
    assert start("--known-only") == [*score.FILES[:2], "known"]
    assert list((root / "results").iterdir()) == []


def test_uncommitted_or_changed_code_is_refused(program):
    root, run, start, called = program
    (root / "new.txt").write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit, match="commit first"):
        start()
    (root / "heat_check" / "rules.py").write_text("changed after the freeze\n", encoding="utf-8")
    run("add", "-A")
    run("commit", "-q", "-m", "change")
    with pytest.raises(SystemExit, match="not the frozen one"):
        start()
    assert called == []
