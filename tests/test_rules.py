"""Rule 1 and the way to the total power, on small made-up packages. No benchmark data is needed."""
import numpy as np
import pytest

from heat_check import rules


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
