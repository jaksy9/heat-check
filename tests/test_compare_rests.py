"""The formula of rule 3 and its fit, on made-up numbers. No benchmark data is needed."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import compare_rests  # noqa: E402
from compare_rests import blur, growth, spreading  # noqa: E402


def test_spreading_gives_the_example_of_the_article():
    # Lee 1998: aluminium plate 100 x 100 x 1.3 mm, source 25 x 25 mm, 1.0 K/W; the article gets 0.0846 * 7.743 = 0.66
    assert spreading(1.0, 0.025 ** 2, 0.1 ** 2, 200, 0.0013) == pytest.approx(0.0846 * 7.743, rel=3e-3)


def test_growth_starts_at_zero_and_levels_off():
    r = np.array([0.0, 0.001, 0.01, 0.1, 1.0, 1e6])
    g = growth(r, 0.042, 0.042)
    assert g[0] == 0 and (np.diff(g) > 0).all()
    assert g[-1] - g[-2] < 0.02 * g[-1]
    assert (growth(r[1:], 0.026, 0.023) > 0).all()


def test_growth_is_the_short_form_in_rules_md():
    w, h, r, k, t = 0.055, 0.052, 0.013, 400, 0.0069
    s, p = w * h, (2 * (w + h)) ** 2
    lam = np.pi ** 1.5 / p ** 0.5 + 1 / s ** 0.5
    x, u = lam * k * p * r, np.tanh(lam * t)
    d = (p ** 0.5 - s ** 0.5) / (k * (np.pi * p * s) ** 0.5)
    assert growth(r, w, h) == pytest.approx(d * x * (1 - u ** 2) / (1 + x * u), rel=1e-9)


def test_blur_keeps_the_power_inside_and_uses_millimetres():
    q = np.zeros((1, 64, 64), np.float32)
    q[0, 32, 32] = 1
    b = blur(q, (63.0, 31.5), 3.0)[0]
    assert b.sum() == pytest.approx(1, abs=1e-3)
    assert b[35, 32] / b[32, 32] == pytest.approx(np.exp(-0.5), rel=1e-3)   # 3 cells of 1 mm along the first side
    assert b[32, 38] / b[32, 32] == pytest.approx(np.exp(-0.5), rel=1e-3)   # 6 cells of 0.5 mm along the second side


def test_fit_finds_the_numbers_it_was_made_with(monkeypatch):
    monkeypatch.setattr(compare_rests, "WIDTHS", [3.0, 4.0, 5.0])
    rng = np.random.default_rng(0)
    sizes, case = [(40.0, 30.0), (25.0, 25.0)], np.arange(20) % 2
    q = (rng.random((20, 64, 64)) > 0.7).astype(np.float32)
    rest = rng.random(20) * 10
    y = np.stack([20 * blur(q[i:i + 1], sizes[case[i]], 4.0)[0] + 0.5 * rest[i] for i in range(20)]).astype(np.float32)
    w, a, c = compare_rests.Fit(q, y, sizes, case).best([rest], np.ones(20, bool))
    assert w == 4.0 and a == pytest.approx(20, rel=1e-3) and c[0] == pytest.approx(0.5, rel=1e-3)


def test_another_metric_file_is_refused(tmp_path):
    (tmp_path / "utils").mkdir()
    (tmp_path / "utils" / "metrics.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        compare_rests.load_metrics(tmp_path)
