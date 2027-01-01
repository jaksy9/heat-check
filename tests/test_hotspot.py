import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import find_settings  # noqa: E402

from heat_check import hotspot, layout
from heat_check.hotspot import Sample, Settings
from heat_check.placing import Placing

SIZE = (40.0, 30.0)
CHIPLETS = [(50.0, 10.0, 6.0), (20.0, 8.0, 8.0), (20.0, 8.0, 8.0)]
AT = np.array([[3.3, 15.1, 27.4], [5.2, 17.3, 4.1]])
MIXED = Settings(k=(1 / 3.33, 70.8, 112.0, 1.6, 100.0, 4.0), k_bumps=124.6, frame=0.05, k_frame=124.6)


def power_map(chiplets=CHIPLETS, at=AT, size=SIZE) -> np.ndarray:
    """As the benchmark draws it: a point shows a chiplet if it lies on it."""
    q = np.zeros((64, 64), np.float32)
    x, y = (np.arange(64) * s / 63 for s in size)
    for (p, w, h), a, b in zip(chiplets, *at):
        q[np.ix_((x >= a) & (x <= a + w), (y >= b) & (y <= b + h))] = p
    return q


def sample(chiplets=CHIPLETS) -> Sample:
    c = np.array(chiplets)
    return Sample(SIZE, c[:, 0], c[:, 1:].T, 1.0, 0.1, 300.0)


def test_layout_holds_the_true_places():
    found = layout.layouts(power_map(), SIZE, CHIPLETS, 0.05)
    rows = layout.rows(found, layout.choose(found, {20.0: 2, 50.0: 1}))
    true = {50.0: [(3.3, 5.2)], 20.0: [(15.1, 17.3), (27.4, 4.1)]}
    for row in rows:
        assert any(row[3] <= x <= row[4] and row[5] <= y <= row[6] for x, y in true[row[0]])
    x, y = layout.middle(rows)
    assert np.all((rows[:, 3] <= x) & (x <= rows[:, 4]) & (rows[:, 5] <= y) & (y <= rows[:, 6]))


def test_touching_chiplets_do_not_overlap():
    chiplets = [(20.0, 8.0, 8.0), (20.0, 8.0, 8.0)]
    found = layout.layouts(power_map(chiplets, np.array([[5.0, 13.05], [5.0, 5.0]])), SIZE, chiplets)
    rows = layout.rows(found, {20.0: layout.likeliest(found[20.0], 2)})
    x, _ = layout.middle(rows)
    assert len(rows) == 2 and abs(x[0] - x[1]) >= 8 - 1e-4
    assert not layout.apart((8, 8, 5, 5.5, 5, 5.5), (8, 8, 6, 6.5, 5, 5.5))


def test_touches_edge():
    assert not layout.touches_edge(power_map())
    assert layout.touches_edge(power_map(at=np.array([[0.0, 15.1, 27.4], [5.2, 17.3, 4.1]])))


def test_filler_and_frame_fill_the_rest():
    side = sample().side
    rest = hotspot.filler_units(SIZE, side, AT, 0.05)
    frame = np.array(hotspot.frame_units(SIZE, 0.05))
    area = (rest[:, 2] * rest[:, 3]).sum() + (frame[:, 2] * frame[:, 3]).sum() + (side[0] * side[1]).sum()
    assert area == pytest.approx(SIZE[0] * SIZE[1])


def test_one_unit_locks_a_cell():
    a, b = np.array([[0.97, 0.5], [0.03, 0.5]]), np.array([[0.99, 0.9], [0.99, 0.9]])
    assert hotspot.locked(a, b).tolist() == [[True, False], [False, False]]


def test_no_heat_is_lost_where_the_layers_are_uniform():
    """One material in each layer: what the chiplets give off reaches the air."""
    s = Settings(k=(0.3, 2.0, 100.0, 2.0, 100.0, 4.0))
    one = Sample(SIZE, sample().power, sample().side, 100.0, 0.1, 300.0)
    k, power = hotspot.cells(s, one, AT, 16)
    assert power.sum() == pytest.approx(90.0)
    matrix, air = hotspot.equations(s, one, k)
    right = air.copy()
    right[4 * 256:5 * 256] += power.ravel()
    from scipy.sparse.linalg import spsolve
    t = spsolve(matrix, right)
    to_air = air / 300.0
    assert (to_air * (t - 300.0)).sum() == pytest.approx(90.0, rel=1e-6)
    assert t[:8 * 256].reshape(8, 16, 16)[4].max() > t[7 * 256:8 * 256].max() > 300.0


def test_moving_finds_the_true_places():
    truth = np.round(hotspot.solve(MIXED, sample(), AT)[0][0], 2)
    given = {"size": SIZE, "counts": {20.0: 2, 50.0: 1}, "layouts": layout.layouts(power_map(), SIZE, CHIPLETS, 0.05), "filler": 1.0, "r_conv": 0.1, "ambient": 300.0}
    found = Placing(MIXED, given, truth).run()
    assert found.before > 0.02 and found.mean_error() < 0.0032
    for row, x, y in zip(found.now, *found.at):
        near = [abs(x - a) + abs(y - b) for (p, *_), a, b in zip(CHIPLETS, *AT) if p == row[0]]
        assert min(near) < 0.02


def test_files_for_the_program(tmp_path):
    arguments = hotspot.write_files(tmp_path, MIXED, sample(), AT)
    assert arguments[arguments.index("-s_sink") + 1] == repr(2.0 * 70 / 1e3) and arguments[arguments.index("-r_convec") + 1] == "0.1"
    chips = [line.split() for line in (tmp_path / "chiplets.flp").read_text().splitlines()]
    assert [float(v) for v in chips[0][1:5]] == [0.01, 0.006, 0.0033, 0.0052]
    names, powers = (line.split() for line in (tmp_path / "power.ptrace").read_text().splitlines())
    assert names == [c[0] for c in chips] and sum(map(float, powers)) == 90.0
    assert (tmp_path / "layers.lcf").read_text().split()[3:6] == ["1.0e6", repr(3.33), repr(200e-6)]


def chips(*rows) -> np.ndarray:
    """Layout rows of 5 W chiplets: side, side, gap in x, gap in y."""
    return np.array([(5.0, *r) for r in rows])


def test_steps_keep_chiplets_apart():
    """Two chiplets that the fit pulls over each other end side by side, a third one is free."""
    chiplets = chips((2, 2, 0, 9, 5, 5), (2, 2, 0, 9, 5, 5), (2, 2, 0, 9, 0, 1))
    at = np.array([[1.0, 3.3, 1.0], [5.0, 5.0, 0.5]])
    new = layout.bounded(np.eye(6), np.array([1.0, -1.0, 0.5, 0.0, 0.0, 9.0]), chiplets, at)
    assert new.ravel().tolist() == pytest.approx([1.15, 3.15, 1.5, 5.0, 5.0, 1.0])


def test_chiplets_make_room_or_say_that_they_cannot():
    chiplets = chips((2, 2, 1, 3, 5, 5), (2, 2, 2, 4, 5, 5))
    assert np.diff(layout.middle(chiplets)[0]) == pytest.approx(2.0)
    jammed = chips((2, 2, 1, 2, 5, 5), (2, 2, 2, 2.5, 5, 5))
    assert layout.overlap(jammed, layout.middle(jammed)) > 0.4
    assert layout.overlap(chiplets, layout.middle(chiplets)) < 1e-5


def test_choose_changes_a_layout_that_cannot_be():
    """The likelier layout of the 5 W chiplet does not fit beside the other one."""
    wide, tall = chips((3, 1, 0, 1, 0, 1)), chips((1, 3, 0, 0.5, 0, 0.5))
    other = np.array([(7.0, 2, 2, 1.5, 1.6, 0, 0.1)])
    layouts = {5.0: [{1: [wide, tall]}], 7.0: [{1: [other]}]}
    assert layout.choose(layouts, {5.0: 1, 7.0: 1}) == {5.0: [(1, 1)], 7.0: [(1, 0)]}



def test_choose_changes_two_layouts_that_cannot_be():
    """Each change alone leaves the other pair overlapping wherever it lies. The first version went on with the third area, for ever."""
    wide, tall = chips((3, 1, 0, 1, 0, 1)), chips((1, 3, 0, 0.5, 0, 0.5))
    other = np.array([(7.0, 2, 2, 1.5, 1.6, 0, 0.1)])
    second, third = np.array([0, 0, 0, 20, 20, 0, 0]), np.array([0, 0, 0, 40, 40, 0, 0])
    layouts = {5.0: [{1: [wide, tall]}, {1: [wide + second, tall + second]}, {1: [wide + third, wide + third]}],
               7.0: [{1: [other]}, {1: [other + second]}]}
    assert layout.choose(layouts, {5.0: 3, 7.0: 2}) == {5.0: [(1, 1), (1, 1), (1, 0)], 7.0: [(1, 0), (1, 0)]}


def test_frame_only_where_no_chiplet_reaches_into_it(monkeypatch):
    frames = {}
    for name, x in (("inside", 3.3), ("near", 0.1), ("edge", 0.0)):
        at = AT.copy()
        at[0, 0] = x
        frames[name] = power_map(at=at)
    monkeypatch.setattr(find_settings, "read_case", lambda *_: {"size": list(SIZE), "chiplets": CHIPLETS})

    class File(dict):
        def __init__(self, path, *_):
            x = np.ones((1, 7, 1, 64, 64), np.float32)
            x[0, 0, 0] = File.map
            super().__init__(data=x if path.name == "input.mat" else x[:, :1, 0])

        __enter__, __exit__ = lambda self: self, lambda *_: None

    monkeypatch.setattr(find_settings.h5py, "File", File)
    found = {}
    for name, q in frames.items():
        File.map = q
        options, _ = find_settings.load(SimpleNamespace(data=Path("x"), atplace=Path("x")), find_settings.CHOSEN, 0)
        found[name] = [s.frame for s, _ in options]
    assert found == {"inside": [0.05], "near": [0.05, 0.0], "edge": [0.0]}


def test_build_wants_the_right_commit(tmp_path):
    if not shutil.which("git"):
        pytest.skip("git is missing")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-q", "--allow-empty", "-m", "x"], cwd=tmp_path, check=True)
    with pytest.raises(SystemExit):
        hotspot.build(tmp_path, tmp_path / "new")


def test_a_run_that_does_not_end_is_stopped_and_gives_no_numbers(tmp_path):
    program = tmp_path / "hotspot"
    program.write_text("#!/bin/sh\nexec sleep 20\n")
    program.chmod(0o755)
    sample = hotspot.Sample((40.0, 40.0), np.array([100.0]), np.array([[10.0], [10.0]]), 1.0, 0.05, 318.15)
    t, seconds = hotspot.run(program, hotspot.Settings(), sample, np.array([[15.0], [15.0]]), limit=0.3)
    assert t.shape == (64, 64) and np.isnan(t).all() and seconds == 0.3
