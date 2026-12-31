"""The helpers of the data check, on small made-up packages. No benchmark data is needed."""
import sys
from pathlib import Path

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
