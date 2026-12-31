# The rules, as they are frozen

A rule stands here, on `main`, **before** it is scored on the unseen packages. After that it is not changed; a new idea becomes a new rule with a new number.

Words used below: `T_amb` is the ambient temperature, `P` the total power of the package, `R_conv` the convection resistance, `q` the power map, and `G(w) * q` the power map blurred with a Gaussian of width `w`. Which channel holds what, and in which unit, is settled in task 2 ([data.md](data.md)).

Only in rule 3: `R_s` is the part of the heatsink's spreading resistance that grows with `R_conv`, in K/W. `W` and `H` are the sides of the interposer in m: the largest values of channels 1 and 2, which are in mm, divided by 1000. `A = W * H` is its area, `A_sink = (2 * (W + H))²` that of the heatsink, `k` = 400 W/(m K) and `t` = 0.0069 m its conductivity and thickness:

    L   = π^1.5 / √A_sink + 1 / √A
    x   = L * k * A_sink * R_conv
    u   = tanh(L * t)
    R_s = (√A_sink - √A) / (k * √(π * A_sink * A)) * x * (1 - u²) / (1 + x * u)

The factor `c` has no unit. In rule 3 `w` is the standard deviation of the Gaussian in mm, `q` is in W/mm² and `a` in K mm²/W. The source, our own step in it, the comparison with other forms and what is not sure: [rule-3.md](rule-3.md).

| Rule | Temperature of a cell | Fitted numbers | Frozen (date, commit) |
|---|---|---|---|
| 1. Energy balance ([in full](#rule-1-in-full)) | `T_amb + P * R_conv` | none | 31 December 2026, `716aa1ccc0473acfb537e26ad9b0a154290b040e` |
| 2. Energy balance plus spreading | `T_amb + P * R_conv + a * (G(w) * q)` | `a`, `w` | not yet |
| 3. Rule 2 plus heatsink spreading | `T_amb + P * (R_conv + c * R_s) + a * (G(w) * q)` | `a`, `w`, `c` | not yet |

Rules 2 and 3 are as planned on 31 December 2026. Task 2 may show that a formula needs another unit or channel. Such a change is made here before the rule is frozen, never after. For rule 1 the formula stayed as planned; the way to `P` was added.

**Why these could work.** In a steady state all the heat that goes in must leave through the cooler, so the level of the temperature follows from the total power. Heat conduction is linear in the power, so the pattern is a blurred copy of the power map. The source for the first statement stands under rule 1. For the second one: the equations 6 and 9 in the benchmark's paper (page 8) are linear in temperature and power as long as conductivity and cooling do not depend on the temperature, so the effects of single chiplets add up. That the sum is close to a blurred power map is the method "power blurring" ([Kemper and others](https://arxiv.org/abs/0709.1850), THERMINIC 2006, page 2). It is an approximation: near the edge of a chip the blur is another one (page 3). And the paper shows it for one uniform silicon chip, not for separate chiplets with a poor conductor between them, as here.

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

Made with the code at `716aa1ccc0473acfb537e26ad9b0a154290b040e`, the data set at `9c7b07781e3f47de77b0feed3b262d30392e6189` and ATPlace2.5D at `fe3dbfdaf78dc0ddeac3a2cfc3a85ff0971f88df`. The benchmark's own code is not used.

**Checks before the temperatures of the unseen packages are opened.** They are code: `unseen_power` takes `input.mat` and the packages from `manifest.json`, and gives the five total powers only if every check passes. The scoring program, [heat_check/score.py](../heat_check/score.py), calls it before it opens `output.mat`. If a check fails, `output.mat` stays closed, nothing is scored and jaksy9 is asked.
- There are 1,000 samples of each package, and the channels have the order and the units of S4.
- What the benchmark's paper says about these packages comes out ([arXiv 2608.23977v5](https://arxiv.org/abs/2608.23977v5), page 3 and table XII on page 9): 80 chiplets and 32 % covered in Case 11, 0.85 W per mm² of interposer in Case 12, 25 chiplets in Case 13 (one large, 24 small), 90.9 % of the power in one chiplet of Case 14, 68.1 % covered in Case 15. The allowed difference is half of the last digit, for the covered part 2 % more. The same four numbers for the known packages (61 chiplets, 0.745, 69.2 %, 67.1 %) come out of the maps too, the covered part within about 1 %, so the words mean the same.
- Only for Case 15, where the paper gives no number that depends on the count: a second way to `P` differs by at most 3 % in total. For every power value it divides the covered cells by the size of one chiplet. That size is the mean area in the maps with the largest number, without areas above 1.5 times the median (the lower of the two middle ones), which are two chiplets in one. For Cases 11 to 14 the second way is not asked: it takes chiplets of equal power for equally large, so it could stop a right count.

**What these checks can miss.** The second way is weak: with only 100 maps per package the count was wrong in 10 of 100 tries. The second way stopped 2 of these 10 and also 3 right ones; the largest error it let through was 1.7 % of the total power. It can notice nothing if chiplets of a power touch in every map, all of them or most. So the count rests on the number of maps: on the known packages at least 8 of 1,080 maps show the full count of a power value, and 1,000 maps would all miss that with a chance of 0.06 %. For Cases 11 to 14 the number from the paper guards the count: exactly in Cases 11 and 13, within about 1 % of `P` in Cases 12 and 14. **Case 15 is the least certain.** Page 15 of the paper calls its dies "stacked", page 3 excludes dies that overlap. The covered part would show hidden dies only if the paper counts them in its 68.1 %.

**What the rule knows and the networks do not.** A network sees the power map of one sample. The rule sees all power maps of the package, to learn its total power. Whoever designs a package knows that number, but one map does not always show it: on S4 `train` the same count from a single map is too low in 9,213 of 10,800 samples. Over all samples 24.7 % of the power is missing on average, and rule 1 would be 3.76 K colder. The write-up has to say this beside the scores.

**Source.** In a steady state `-div(k grad T) = Q` inside the package and `-n k grad T = h (T - T_amb)` on the cooled surface (the benchmark's paper, equations 6 and 9, page 8). Assumed: no other surface lets heat through or is held at a fixed temperature (equations 7 and 8 there). Added up over the whole package, all of `P` then leaves through the cooled surface, so the mean temperature of that surface is `T_amb + P / (h A)`, and `1 / (h A)` is `R_conv` (page 4). HotSpot works the same way: one convection resistance between heatsink and air, divided over the cells by area ([HOWTO](https://github.com/uvahotspot/HotSpot/blob/a7a3286e368867c26381e0a23e36b3e273bdeda9/HOWTO), section 4; `temperature_grid.c:831-835`). The assumption holds for HotSpot unless its second path through the board is switched on (HOWTO, section 5). The paper does not mention that path.

**What to expect.** The rule gives every cell the mean temperature of the heatsink surface. The chiplets are warmer, because the heat still has to get there. On S4 `train` the rule is 29.4 K too cold on average ([data.md](data.md)). It shows what the energy balance alone explains.

**How it is scored.** S4 `test` and S5, S5 as a whole and per package, with every metric of the benchmark's own file. The time per sample is the time from the inputs to the finished temperature map; the time for counting `P`, once per package, stands beside it. Opening `input.mat` of S5 for the checks is already a run with its own line in [unseen-runs.md](unseen-runs.md).
