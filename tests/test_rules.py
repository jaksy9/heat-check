"""The rules and the way to the total power, on small made-up packages. No benchmark data is needed."""
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from heat_check import rules

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import compare_rests  # noqa: E402
import fit_rules  # noqa: E402
import one_map  # noqa: E402


def package(places, samples=3, width=60.0, height=30.0):
    """Samples of one made-up package. `places`: for every sample the chiplets as (power, first cell, second cell, side)."""
    x = np.zeros((samples, 7, 64, 64), np.float32)
    x[:, rules.GRID_X] = np.linspace(0, width, 64)[:, None]
    x[:, rules.GRID_Y] = np.linspace(0, height, 64)
    x[:, rules.CONDUCTIVITY] = 0.5
    for i in range(samples):
        for power, a, b, side in places[i % len(places)]:
            x[i, rules.POWER, a:a + side, b:b + side] = power
            x[i, rules.CONDUCTIVITY, a:a + side, b:b + side] = 100
        x[i, rules.AMBIENT] = 300 + i
        x[i, rules.H] = 1000 * (i + 1)
        x[i, rules.R_CONV] = 1 / (1000 * (i + 1) * (2 * (width + height) / 1000) ** 2)
    return x


APART = [(20, 0, 0, 5), (20, 0, 10, 5), (20, 20, 0, 5), (90, 30, 30, 10)]
TOUCHING = [(20, 0, 0, 5), (20, 0, 5, 5), (20, 20, 0, 5), (90, 30, 30, 10)]
ALL_TOUCH = [(20, 0, 0, 5), (20, 0, 5, 5), (20, 0, 10, 5), (90, 30, 30, 10)]


def count(x):
    return rules.chiplets([rules.areas(q) for q in x[:, rules.POWER]])


def test_areas_are_split_by_power_and_by_gaps():
    q = np.zeros((6, 6))
    q[0:2, 0:2] = 20
    q[0:2, 2:4] = 30
    q[2:4, 2:4] = 20     # touches the first only at a corner
    q[5, 5] = 20
    assert {p: sorted(s) for p, s in rules.areas(q).items()} == {20: [1, 4, 4], 30: [4]}


def test_one_map_without_touching_chiplets_is_enough():
    counts = count(package([TOUCHING, ALL_TOUCH, APART]))
    assert {p: n for p, (n, _) in counts.items()} == {20: 3, 90: 1}
    assert rules.total_power(counts) == pytest.approx((150, 150))


def test_chiplets_that_touch_in_every_map_are_noticed():
    x = package([TOUCHING])
    counts = count(x)
    assert rules.total_power(counts)[0] == 130                     # one chiplet of 20 W is missed
    assert "by size" in rules.power_problems(x, counts, {})[0]     # and the second way says so


def test_rule_1_is_ambient_plus_power_times_resistance():
    x = package([APART])
    t = rules.rule_1(x, 150)
    assert t.shape == (3, 64, 64)
    for i in range(3):
        assert t[i] == pytest.approx(300 + i + 150 / (1000 * (i + 1) * 0.18 ** 2), abs=1e-3)
    assert rules.rule_1(x, [0, 150, 0])[0] == pytest.approx(300)   # one power per sample works too


def test_inputs_in_another_order_or_unit_are_noticed():
    x = package([APART])
    assert rules.input_problems(x) == []
    for order in ([0, 2, 1, 3, 4, 5, 6], [0, 1, 2, 3, 4, 6, 5], [3, 1, 2, 0, 4, 5, 6]):
        assert rules.input_problems(x[:, order])
    celsius = x.copy()
    celsius[:, rules.AMBIENT] -= 273.15
    assert rules.input_problems(celsius)


GOOD = {"chiplets": (4, 0), "W per mm2": (0.083, 0.0005), "share of the strongest": (0.6, 0.005), "covered part": (0.044, 0.0005)}


@pytest.mark.parametrize("channel, where, value, text", [
    (rules.POWER, (0, 0, 0), np.nan, "finite"),
    (rules.AMBIENT, (0, 5, 5), 310, "one value per sample"),
    (rules.R_CONV, (0,), 0.5, "heatsink area"),
    (rules.H, (0,), 100, "500 to 20,000"),
    (rules.CONDUCTIVITY, (0, 0, 0), 5, "conductivity is not 100"),
])
def test_each_input_check_notices_its_mistake(channel, where, value, text):
    x = package([APART])
    x[(where[0], channel, *where[1:])] = value
    assert any(text in p for p in rules.input_problems(x))


def test_power_is_compared_with_the_paper():
    x = package([APART])
    counts = count(x)
    assert rules.power_problems(x, counts, GOOD) == []
    wrong = {"chiplets": (5, 0), "share of the strongest": (0.909, 0.0005), "covered part": (0.681, 0.0141)}
    assert len(rules.power_problems(x, counts, wrong)) == 3


def test_gate_lets_good_packages_through_and_names_the_bad_one(monkeypatch):
    monkeypatch.setattr(rules, "PUBLISHED", {"Case11": GOOD, "Case15": {"covered part": (0.044, 0.0005)}})
    monkeypatch.setattr(rules, "MAPS", 3)
    x = np.concatenate([package([TOUCHING, APART]), package([APART])])
    cases = ["Case11"] * 3 + ["Case15"] * 3
    assert rules.unseen_power(x, cases) == {"Case11": 150, "Case15": 150}
    x[:3] = package([TOUCHING])                  # one chiplet of Case 11 can no longer be counted
    with pytest.raises(ValueError, match="Case11: chiplets") as problem:
        rules.unseen_power(x, cases)
    assert "Case15" not in str(problem.value)
    x[0, rules.AMBIENT] = 20                     # degrees Celsius
    with pytest.raises(ValueError, match="Case11: ambient_K"):
        rules.unseen_power(x, cases)
    for fewer in (slice(0, 5), slice(0, 3)):     # a map of Case 15 is missing, or all of them
        with pytest.raises(ValueError, match="not 3 for each"):
            rules.unseen_power(x[fewer], cases[fewer])


def test_second_way_is_asked_only_without_a_number_from_the_paper():
    small_and_large = [(5, 0, 0, 2), (5, 0, 10, 2), (5, 20, 0, 2), (5, 20, 10, 5), (90, 30, 30, 10)]   # equal power, two sizes
    x = package([small_and_large])
    counts = count(x)
    assert rules.total_power(counts)[0] == 110                                  # the count is right, only the second way is off
    assert "by size" in rules.power_problems(x, counts, {"covered part": (0.03, 1)})[0]
    assert rules.power_problems(x, counts, {"chiplets": (5, 0)}) == []


def test_empty_power_map_is_noticed():
    assert "a power map is empty" in rules.input_problems(package([APART, []]))


def test_the_numbers_from_the_paper_are_the_ones_on_page_3_and_9():
    assert {case: {name: value for name, (value, _) in said.items()} for case, said in rules.PUBLISHED.items()} == {
        "Case11": {"chiplets": 80, "covered part": 0.32}, "Case12": {"W per mm2": 0.85}, "Case13": {"chiplets": 1 + 24},
        "Case14": {"share of the strongest": 0.909}, "Case15": {"covered part": 0.681}}


def test_density_is_power_over_the_area_of_one_chiplet():
    x = package([TOUCHING, APART])                                 # interposer 60 x 30 mm, cells 60 / 63 x 30 / 63 mm
    of = rules.package(x[:, rules.POWER], *rules.sides(x))
    cell = 60 / 63 * 30 / 63
    assert of.power == 150 and of.density == pytest.approx({20: 20 / (25 * cell), 90: 90 / (100 * cell)})
    q = rules.densities(x[:, rules.POWER], of.density)
    assert q.sum((1, 2)) * cell == pytest.approx([150] * 3)        # the maps hold the total power, also where chiplets touch


def test_the_covered_area_is_the_mean_over_all_maps():
    x = package([[(20, 0, 0, 5)], [(20, 0, 0, 6)], [(20, 0, 0, 10)]])
    assert rules.package(x[:, rules.POWER], 63.0, 63.0).density == pytest.approx({20: 20 / ((25 + 36 + 100) / 3)})


def test_a_power_that_the_package_did_not_show_is_refused():
    x = package([APART])
    of = rules.package(x[:, rules.POWER], *rules.sides(x))
    x[0, rules.POWER, 60, 60] = 7
    with pytest.raises(ValueError, match="did not show"):
        rules.rule_3(x, of)


def test_blur_and_growth_are_the_ones_that_were_compared():
    q = np.random.default_rng(0).random((2, 64, 64))
    assert rules.blur(q, 42.0, 30.0, 5.5) == pytest.approx(compare_rests.blur(q, (42.0, 30.0), 5.5), rel=1e-5)
    r = np.array([0.001, 0.01, 0.1])
    assert rules.growth(r, 42.0, 30.0) == pytest.approx(compare_rests.growth(r, 0.042, 0.030), rel=1e-9)


def test_rules_2_and_3_written_out_for_one_chiplet():
    """The formulas of docs/rules.md, cell by cell, with a chiplet of 90 W on 10 x 10 cells."""
    x = package([[(90, 30, 40, 10)]], samples=2)
    of = rules.package(x[:, rules.POWER], *rules.sides(x))
    dx, dy = 60 / 63, 30 / 63
    r, area, sink = 1 / (2000 * 0.18 ** 2), 0.060 * 0.030, 0.18 ** 2
    length = np.pi ** 1.5 / 0.18 + 1 / area ** 0.5
    u, v = np.tanh(length * 0.0069), length * 400 * sink * r
    r_s = (0.18 - area ** 0.5) / (400 * (np.pi * sink * area) ** 0.5) * v * (1 - u ** 2) / (1 + v * u)
    for rule, a, w, c in ((rules.rule_2, 146.0, 16.6, 0), (rules.rule_3, 38.36, 5.5, 0.542)):
        t = rule(x, of)
        assert t.shape == (2, 64, 64) and t.dtype == np.float32
        for i, j in ((0, 0), (35, 45), (50, 20)):
            blurred = sum(90 / (100 * dx * dy) * dx * dy / (2 * np.pi * w ** 2) * np.exp(-(((i - k) * dx) ** 2 + ((j - m) * dy) ** 2) / (2 * w ** 2))
                          for k in range(30, 40) for m in range(40, 50))
            assert t[1, i, j] == pytest.approx(301 + 90 * (r + c * r_s) + a * blurred, abs=1e-3)


def test_the_fitted_numbers_in_the_text_are_the_ones_in_the_code():
    rows = {line[2]: line for line in (ROOT / "docs" / "rules.md").read_text(encoding="utf-8").splitlines() if line.startswith(("| 2. ", "| 3. "))}
    for number, fitted in (("2", rules.RULE_2), ("3", rules.RULE_3)):
        for name, value in fitted.items():
            assert f"`{name}` = {value}" in rows[number]


def test_fit_finds_the_numbers_it_was_made_with():
    rng = np.random.default_rng(0)
    sizes, r_conv = [(40.0, 30.0), (25.0, 25.0), (50.0, 45.0)], rng.random((3, 6)) / 10
    q = [(rng.random((6, 64, 64)) > 0.7).astype(np.float32) for _ in sizes]
    rest = [500 * rules.growth(r, *size) for r, size in zip(r_conv, sizes)]
    y = [(30 * rules.blur(m, *size, 4.3) + (0.5 * z)[:, None, None]).astype(np.float32) for m, size, z in zip(q, sizes, rest)]
    y[2] += 100                                                    # a package that does not fit, left out below
    fit = fit_rules.Fit(q, y, sizes)
    assert fit.best(rest, [0, 1]) == pytest.approx({"a": 30, "w": 4.3, "c": 0.5}, rel=1e-3)
    assert fit.best(rest, [0, 1, 2]) != pytest.approx({"a": 30, "w": 4.3, "c": 0.5}, rel=1e-2)
    for w in (4.3, 4.7):                                           # above and below the nearest whole millimetre
        plain = fit_rules.Fit(q[:2], [30 * rules.blur(m, *size, w) for m, size in zip(q[:2], sizes)], sizes[:2])
        assert plain.best(None, [0, 1]) == pytest.approx({"a": 30, "w": w}, rel=1e-3)


def test_runs_count_the_unbroken_line_through_every_cell():
    q = np.array([[5, 5, 0, 5], [7, 5, 5, 5], [0, 0, 7, 7]], float)
    assert rules.runs(q).tolist() == [[2, 2, 1, 1], [1, 3, 3, 3], [2, 2, 2, 2]]
    assert rules.runs(q.T).T.tolist() == [[1, 2, 1, 2], [1, 2, 1, 2], [1, 1, 1, 1]]


@pytest.mark.parametrize("places, power", [
    (APART, 150), (TOUCHING, 150),                      # the third chiplet of 20 W stands alone and shows the size
    ([(20, 0, 0, 5), (20, 2, 5, 5)], 40),               # shifted: lines outside the common part cross one chiplet only
    ([(20, 0, 0, 5), (20, 0, 5, 5)], 20),               # in line: nothing in the map shows that these are two
    ([(20, 0, 0, 5), (20, 10, 0, 6), (20, 20, 0, 5)], 60),   # a cell more or less does not change the count
])
def test_one_map_shows_what_can_be_seen_in_it(places, power):
    x = package([places])
    width, height = rules.sides(x)
    of = rules.one_map(x[0, rules.POWER], width, height)
    assert of.power == power
    q = rules.densities(x[:1, rules.POWER], of.density)
    assert q.sum() * width * height / 63 ** 2 == pytest.approx(power)
    assert one_map.read(x[0, rules.POWER], width, height)[one_map.WAYS[-1]] == of     # the last way of the comparison is the rule's


def test_fit_with_single_maps_finds_the_numbers_it_was_made_with():
    in_line = [(20, 0, 0, 5), (20, 0, 5, 5)]            # two chiplets that look like one: 20 W in this map, 40 W in the other one
    blocks = [package([in_line, [(20, 0, 0, 5), (20, 30, 30, 5)], APART], width=w, height=h) for w, h in ((60.0, 30.0), (40.0, 40.0))]
    x = np.stack(blocks, 1).reshape(-1, 7, 64, 64)      # the packages in turn, as in S4
    of = [rules.one_map(one[rules.POWER], *rules.sides(one[None])) for one in x]
    assert [one.power for one in of] == [20, 20, 40, 40, 150, 150]
    truth = [np.concatenate([rules.rule_3(x[i:i + 1].astype(float), of[i], 30, 4.3, c) for i in range(len(x))]) for c in (0.0, 0.5)]
    for which, made_with in ((0, {"a": 30, "w": 4.3}), (1, {"a": 30, "w": 4.3, "c": 0.5})):
        found = one_map.fit_again(x[:, rules.POWER], x[:, rules.AMBIENT, 0, 0].astype(float), x[:, rules.R_CONV, 0, 0].astype(float),
                                  truth[which], [rules.sides(b) for b in blocks])[which]
        assert found == pytest.approx(made_with, rel=2e-3)


def test_rules_4_and_5_are_rules_2_and_3_with_the_own_map():
    x = package([APART, TOUCHING, [(90, 30, 30, 10)]])
    x[2, rules.GRID_X] /= 2                             # of another package
    for mine, rule in ((rules.rule_4, rules.rule_2), (rules.rule_5, rules.rule_3)):
        t = mine(x)
        for i, power in enumerate((150, 150, 90)):
            of = rules.one_map(x[i, rules.POWER], *rules.sides(x[i:i + 1]))
            assert of.power == power and (t[i] == rule(x[i:i + 1], of)[0]).all()
        assert (mine(x[2:]) == t[2:]).all()             # the other samples do not matter


def by_the_words(q):
    """Total power of one map, written from the words in docs/rules.md, slowly and in exact fractions."""
    cells = {(i, j): float(q[i, j]) for i, j in zip(*np.nonzero(q))}

    def line(i, j, di, dj):
        n = 0
        while cells.get((i + n * di, j + n * dj)) == cells[i, j]:
            n += 1
        return n

    total = 0
    for power in sorted(set(cells.values())):
        mine = {at for at, p in cells.items() if p == power}
        products = [(line(i, j, 1, 0) + line(i, j, -1, 0) - 1) * (line(i, j, 0, 1) + line(i, j, 0, -1) - 1) for i, j in mine]
        kept = [p for p in products if 2 * p <= 3 * min(products)]
        size = Fraction(sum(kept), len(kept))
        while mine:
            area, todo = 0, [mine.pop()]
            while todo:
                i, j = todo.pop()
                area += 1
                for near in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if near in mine:
                        mine.remove(near)
                        todo.append(near)
            total += power * max(1, round(area / size))
    return total


def test_reading_one_map_follows_the_words():
    rng = np.random.default_rng(1)
    for _ in range(60):
        q = np.zeros((64, 64), np.float32)
        for power, small, large, many in ((3, 1, 3, 30), (12, 3, 6, 12), (40, 8, 10, 6)):   # sides in cells, a chiplet covers now more and now fewer
            for _ in range(many):
                a, b = rng.integers(0, 54, 2) // small * small      # on a coarse grid, so that many touch
                h, w = rng.integers(small, large, 2)
                if not q[a:a + h, b:b + w].any():
                    q[a:a + h, b:b + w] = power
        assert rules.one_map(q, 40.0, 30.0).power == by_the_words(q)


@pytest.mark.parametrize("areas, chiplets", [
    ([(1, 2), (1, 3), (1, 3), (1, 3), (2, 2)], 5),      # 3 is exactly 1.5 times 2 and belongs to the mean: 31 / 11 cells, so 2 x 2 is one chiplet
    ([(1, 2), (1, 5)], 3),                              # 5 cells of size 2 are 2.5 chiplets, rounded to the even 2
    ([(1, 2)] * 9 + [(1, 3)] * 8 + [(3, 3)], 21),       # 9 cells of size 18 / 7 are 3.5 chiplets, as a float a little less: the even 4
])
def test_the_edges_of_reading_one_map(areas, chiplets):
    q = np.zeros((64, 64), np.float32)
    for n, (h, w) in enumerate(areas):
        row, col = 4 * (n % 15), 8 * (n // 15)
        q[row:row + h, col:col + w] = 7
    assert rules.one_map(q, 40.0, 30.0).power == by_the_words(q) == 7 * chiplets
