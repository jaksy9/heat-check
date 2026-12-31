"""The helpers of the data check, on small made-up packages. No benchmark data is needed."""
import sys
from pathlib import Path

import h5py
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import check_data  # noqa: E402


def write_case(folder: Path, power: str) -> Path:
    (folder / "Case1").mkdir()
    (folder / "Case1" / "Case1.blocks").write_text(
        "InterposerWidth : 42000\nInterposerHeight : 30000\n\n"
        "A hardrectilinear 4 (0, 0) (0, 12000) (8000, 12000) (8000, 0)\n"
        "B hardrectilinear 4 (0, 0) (0, 5000) (5000, 5000) (5000, 0)\n", encoding="utf-8")
    (folder / "Case1" / "Case1.power").write_text(power, encoding="utf-8")
    return folder


def test_case_is_read_in_millimetres_and_watts(tmp_path):
    case = check_data.read_case(write_case(tmp_path, "A \t25.0\nB \t100.0\n"), 1)
    assert case == {"size": [42.0, 30.0], "chiplets": [(25.0, 8.0, 12.0), (100.0, 5.0, 5.0)], "power": 125.0}


def test_case_with_a_chiplet_too_many_is_caught(tmp_path):
    with pytest.raises(ValueError):
        check_data.read_case(write_case(tmp_path, "A 25\nB 100\nC 5\n"), 1)


def test_touching_chiplets_of_equal_power_count_as_one():
    q = np.zeros((6, 6))
    q[0:2, 0:2] = 20
    q[0:2, 3:5] = 20
    q[4:6, 0:2] = 20
    q[4:6, 2:4] = 20
    q[4:6, 4:6] = 30
    assert sorted(check_data.parts(q)) == [20, 20, 20, 30]
    assert check_data.count_parts(q) == {20: 3, 30: 1}


def test_shape_needs_the_header_only(tmp_path):
    with h5py.File(tmp_path / "a.mat", "w") as f:
        f.create_dataset("data", data=np.ones((5, 7, 1, 64, 64), np.float32))
    raw = (tmp_path / "a.mat").read_bytes()
    start = len(raw) - 5 * 7 * 64 * 64 * 4
    assert start == check_data.HEADER
    assert check_data.shape_from_header(raw[:start], len(raw)) == (5, 7, 1, 64, 64)
    with pytest.raises(ValueError):
        check_data.shape_from_header(raw[:start + 4], len(raw))
