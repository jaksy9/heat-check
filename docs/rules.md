# The rules, as they are frozen

A rule stands here, on `main`, **before** it is scored on the unseen packages. After that it is not changed; a new idea becomes a new rule with a new number.

Words used below: `T_amb` is the ambient temperature, `P` the total power of the package, `R_conv` the convection resistance, `q` the power map, and `G(w) * q` the power map blurred with a Gaussian of width `w`. Which channel holds what, and in which unit, is settled in task 2 ([data.md](data.md)).

| Rule | Temperature of a cell | Fitted numbers | Frozen (date, commit) |
|---|---|---|---|
| 1. Energy balance ([in full](#rule-1-in-full)) | `T_amb + P * R_conv` | none | 31 December 2026, `924425bf6dff5dba31917cc35d7f75c8da6ef09d` |
| 2. Energy balance plus spreading | `T_amb + P * R_conv + a * (G(w) * q)` | `a`, `w` | not yet |
| 3. Rule 2 plus package constant | `T_amb + P * (R_conv + c) + a * (G(w) * q)` | `a`, `w`, `c` | not yet |

Rules 2 and 3 are as planned on 31 December 2026. Task 2 may show that a formula needs another unit or channel. Such a change is made here before the rule is frozen, never after. For rule 1 the formula stayed as planned; the way to `P` was added.

**Why these could work.** In a steady state all the heat that goes in must leave through the cooler, so the level of the temperature follows from the total power. Heat conduction is linear in the power, so the pattern is a blurred copy of the power map. The source for the first statement stands under rule 1. The second one still needs its source before task 3 is done.

## Rule 1 in full
The code is [heat_check/rules.py](../heat_check/rules.py), at the commit in the table. Words and code say the same; if they ever differ, nothing is scored and jaksy9 is asked.

**The rule.** Every one of the 64 x 64 cells of a sample gets `T_amb + P * R_conv`: `T_amb` is channel 4 (K), `R_conv` channel 6 (K/W), `P` the total power of the package (W). Nothing is fitted.

**Where `P` comes from.** No file states it. It is counted from the power maps (channel 0) of the package, once per package and without any temperature:
1. In every map, connect the cells of equal power over their four sides. Each connected area is one chiplet, or several that touch.
2. For every power value, take the largest number of areas that any map shows. That is the number of chiplets with this power. It can be too low, never too high.
3. `P` is the sum of power value times number.

Maps used: for Cases 1 to 10 the 1,080 maps of S4 `train`, for Cases 11 to 15 all 1,000 maps of the package. Which package a sample belongs to follows from its number in S4 ([data.md](data.md)) and stands in `manifest.json` for S5.

**How well that works.** On the ten known packages it gives exactly the total power in the case files of ATPlace2.5D, also from the 120 maps of `val` alone. This command prints it (5 seconds, no temperature is opened):

    python tools/check_power.py --data DATASETS --cases ATPLACE/cases

| Case | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Counted, and in the case file (W) | 780 | 370 | 680 | 1535 | 1020 | 852 | 260 | 240 | 1548 | 1006 |
| Second way, by size / by count | 1.000 | 1.000 | 1.007 | 1.008 | 1.012 | 1.003 | 1.004 | 1.002 | 1.002 | 1.004 |

Made with the code at `924425bf6dff5dba31917cc35d7f75c8da6ef09d`, the data set at `9c7b07781e3f47de77b0feed3b262d30392e6189` and ATPlace2.5D at `fe3dbfdaf78dc0ddeac3a2cfc3a85ff0971f88df`. The benchmark's own code is not used.

**Checks before the temperatures of the unseen packages are opened.** The code runs them on `input.mat`. If one fails, `output.mat` stays closed, nothing is scored and jaksy9 is asked.
- The channels have the order and the units of S4 (`input_problems`).
- A second way to `P`, from the covered cells and the size of one chiplet, differs by at most 3 %. On the known packages it differs by at most 1.2 %. With only 100 maps per package the count was wrong in 10 of 100 tries, by at most 1.7 % where this check did not stop it.
- What the benchmark's paper says about these packages comes out ([arXiv 2608.23977v5](https://arxiv.org/abs/2608.23977v5), page 3 and table XII on page 9): 80 chiplets in Case 11, 0.85 W per mm² of interposer in Case 12, 25 chiplets in Case 13 (one large, 24 small), 90.9 % of the power in one chiplet of Case 14. The same three numbers for the known packages (61, 0.745, 69.2 %) come out of the count, so the words mean the same.
- For Case 15 the paper gives no number that depends on the power. There only the second way checks the count.

**What the rule knows and the networks do not.** A network sees the power map of one sample. The rule sees all power maps of the package, to learn its total power. Whoever designs a package knows that number, but one map does not always show it: on S4 `train` the same count from a single map is too low in 9,213 of 10,800 samples. Over all samples 24.7 % of the power is missing on average, and rule 1 would be 3.76 K colder. The write-up has to say this beside the scores.

**Source.** In a steady state `-div(k grad T) = Q` inside the package and `-n k grad T = h (T - T_amb)` on the cooled surface (the benchmark's paper, equations 6 and 9, page 8). Added up over the whole package: all of `P` leaves through the cooled surface, so the mean temperature of that surface is `T_amb + P / (h A)`, and `1 / (h A)` is `R_conv` (page 4). HotSpot works the same way: one convection resistance between heatsink and air, divided over the cells by area ([HOWTO](https://github.com/uvahotspot/HotSpot/blob/a7a3286e368867c26381e0a23e36b3e273bdeda9/HOWTO), section 4; `temperature_grid.c:831-835`). This holds if no heat takes HotSpot's second path through the board, which has to be switched on (HOWTO, section 5). The paper does not mention it.

**What to expect.** The rule gives every cell the mean temperature of the heatsink surface. The chiplets are warmer, because the heat still has to get there. On S4 `train` the rule is 29.4 K too cold on average ([data.md](data.md)). It shows what the energy balance alone explains.

**How it is scored.** S4 `test` and S5, S5 as a whole and per package, with every metric of the benchmark's own file. The time per sample is the time from the inputs to the finished temperature map; the time for counting `P`, once per package, stands beside it. Opening `input.mat` of S5 for the checks is already a run with its own line in [unseen-runs.md](unseen-runs.md).
