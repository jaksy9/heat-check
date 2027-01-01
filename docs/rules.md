# The rules, as they are frozen

A rule stands here, on `main`, **before** it is scored on the unseen packages. After that it is not changed; a new idea becomes a new rule with a new number.

Words used below: `T_amb` is the ambient temperature, `P` the total power of the package, `R_conv` the convection resistance, `q` the power map, and `G(w) * q` the power map blurred with a Gaussian of width `w`. Which channel holds what, and in which unit, is settled in task 2 ([data.md](data.md)).

In rules 2 and 3 `w` is the standard deviation of the Gaussian in mm, `q` is in W/mm² and `a` in K mm²/W. How `P`, `q` and the blur are made from the input channels: [below](#rules-2-and-3-in-full).

Only in rule 3: `R_s` is the part of the heatsink's spreading resistance that grows with `R_conv`, in K/W. `W` and `H` are the sides of the interposer in m: the largest values of channels 1 and 2, which are in mm, divided by 1000. `A = W * H` is its area, `A_sink = (2 * (W + H))²` that of the heatsink, `k` = 400 W/(m K) and `t` = 0.0069 m its conductivity and thickness:

    L   = π^1.5 / √A_sink + 1 / √A
    x   = L * k * A_sink * R_conv
    u   = tanh(L * t)
    R_s = (√A_sink - √A) / (k * √(π * A_sink * A)) * x * (1 - u²) / (1 + x * u)

The factor `c` has no unit. The source, our own step in it, the comparison with other forms and what is not sure: [rule-3.md](rule-3.md).

| Rule | Temperature of a cell | Fitted numbers | Frozen (date, commit) |
|---|---|---|---|
| 1. Energy balance ([in full](#rule-1-in-full)) | `T_amb + P * R_conv` | none | 31 December 2026, `716aa1ccc0473acfb537e26ad9b0a154290b040e` |
| 2. Energy balance plus spreading ([in full](#rules-2-and-3-in-full)) | `T_amb + P * R_conv + a * (G(w) * q)` | `a` = 146.0, `w` = 16.6 | 31 December 2026, `7cb3a079a8eb3a8aa65889c10661e73e603251f4` |
| 3. Rule 2 plus heatsink spreading ([in full](#rules-2-and-3-in-full)) | `T_amb + P * (R_conv + c * R_s) + a * (G(w) * q)` | `a` = 38.36, `w` = 5.5, `c` = 0.542 | 31 December 2026, `7cb3a079a8eb3a8aa65889c10661e73e603251f4` |
| 4. Rule 2 with one map ([in full](#rules-4-and-5-in-full)) | as rule 2, `P` and `q` from the map of the sample alone | those of rule 2, nothing new | 1 January 2027, `faaa0d7dbc0e95416b29f88912d86641e7970e82` |
| 5. Rule 3 with one map ([in full](#rules-4-and-5-in-full)) | as rule 3, `P` and `q` from the map of the sample alone | those of rule 3, nothing new | 1 January 2027, `faaa0d7dbc0e95416b29f88912d86641e7970e82` |

For rules 1 and 2 the formula stayed as planned; the way from the input channels to `P` and `q` was added. The rest in rule 3 was changed before anything was scored on the unseen packages ([why](rule-3.md)). When rules 2 and 3 were frozen, the score of rule 1 on the unseen packages was already public. Neither formula was changed after it. The way to `q` and the fitted numbers were settled after it, on known packages alone.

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

## Rules 2 and 3 in full
The code is [heat_check/rules.py](../heat_check/rules.py), at the commit in the table: `rule_2` and `rule_3`. Words and code say the same; if they ever differ, nothing is scored and jaksy9 is asked.

**The rules.** For one sample, `T_amb` is channel 4 (K) and `R_conv` channel 6 (K/W). `P` is counted as in rule 1, from the same maps. `W` and `H` are the largest values of channels 1 and 2, here in mm.
1. **Area of one cell:** `W / 63 * H / 63`, in mm², because the coordinates run from 0 to `W` and `H` in 63 equal steps ([data.md](data.md)).
2. **Power density `q`:** channel 0 holds the power of the whole chiplet in each of its cells. For every power value: take the number of its cells in each map of the package, the mean of that over all maps, times the area of one cell. This is the area that all chiplets of this power cover together. Power value times number of chiplets (counted as in rule 1), divided by this area, is `q` in every cell with this power, in W/mm². Everywhere else `q` is 0. So the maps of a package hold `P` on average.
3. **Blur:** at the cell with the coordinates `(x, y)`, `G(w) * q` is the sum over all 64 x 64 cells `(x', y')` of `q(x', y') * exp(-((x - x')² + (y - y')²) / (2 w²)) / (2 π w²)` times the area of one cell. Near the edge a part of the Gaussian lies outside the interposer. There is no power, and nothing is scaled up for it.
4. **Temperature:** the formula in the table, for rule 3 with `R_s` as given above it.

**How the numbers were fitted.** On S4 `train` alone: least squares over all cells of all 10,800 samples, `w` in steps of 0.1 mm, `a` and `c` rounded to four digits. Of S4 `test` and of the unseen packages nothing was used. This command prints every number of this section (20 seconds):

    python tools/fit_rules.py --data DATASETS --cases ATPLACE/cases --opentherm OPENTHERM

Made with the code at `7cb3a079a8eb3a8aa65889c10661e73e603251f4`, the data set at `104ea6090fc757f047f441cc0ca7bd20e7870075`, the benchmark at `ed7d3121c981c83316333741b32654c16d277dae` and ATPlace2.5D at `fe3dbfdaf78dc0ddeac3a2cfc3a85ff0971f88df` (only to compare: the total powers are the same, the densities within 1.4 %).

**What they reach on known packages:** S4 `val`, 120 samples of each package, in K (R² has no unit). In the last column the package was left out of the fit. That comes closest to an unseen package.

Rule 2:

| Case | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE | MAE, left out |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 6.78 | 5.97 | 0.905 | 12.76 | 6.64 | 6.58 | 6.05 |
| 2 | 3.83 | 3.29 | 0.883 | 7.97 | 5.27 | 5.27 | 3.29 |
| 3 | 9.79 | 7.93 | 0.853 | 20.05 | 13.66 | 15.01 | 8.13 |
| 4 | 13.90 | 13.06 | 0.772 | 22.81 | 16.20 | 16.14 | 13.45 |
| 5 | 12.08 | 10.57 | 0.835 | 20.88 | 8.24 | 9.26 | 11.01 |
| 6 | 8.00 | 6.99 | 0.824 | 16.33 | 8.91 | 9.48 | 6.99 |
| 7 | 3.96 | 3.32 | 0.942 | 8.65 | 7.23 | 7.68 | 3.32 |
| 8 | 3.40 | 2.74 | 0.953 | 7.75 | 6.53 | 6.79 | 2.75 |
| 9 | 13.70 | 12.65 | 0.721 | 23.86 | 15.75 | 15.49 | 12.96 |
| 10 | 9.08 | 8.04 | 0.876 | 17.38 | 9.65 | 9.72 | 8.04 |
| Mean | 8.45 | 7.46 | 0.856 | 15.85 | 9.81 | 10.14 | 7.60 |

Rule 3:

| Case | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE | MAE, left out |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3.58 | 2.94 | 0.977 | 9.02 | 3.16 | 2.90 | 3.00 |
| 2 | 2.19 | 1.87 | 0.961 | 5.00 | 1.89 | 1.92 | 1.89 |
| 3 | 4.20 | 3.42 | 0.973 | 11.82 | 3.67 | 3.75 | 3.57 |
| 4 | 6.80 | 5.63 | 0.947 | 16.58 | 8.25 | 9.35 | 5.89 |
| 5 | 5.97 | 5.00 | 0.962 | 14.96 | 5.87 | 4.76 | 5.86 |
| 6 | 3.89 | 3.19 | 0.960 | 11.26 | 3.79 | 5.03 | 3.20 |
| 7 | 2.77 | 2.29 | 0.972 | 7.04 | 1.93 | 2.33 | 2.33 |
| 8 | 2.39 | 1.96 | 0.977 | 6.39 | 1.63 | 1.95 | 1.97 |
| 9 | 5.86 | 4.81 | 0.951 | 15.39 | 7.60 | 10.20 | 4.92 |
| 10 | 4.09 | 3.33 | 0.977 | 11.54 | 3.96 | 5.41 | 3.34 |
| Mean | 4.17 | 3.44 | 0.966 | 10.90 | 4.17 | 4.76 | 3.60 |

- **How firm the numbers are.** With one package left out of the fit, rule 2 gets `a` from 131.2 to 152.2 and `w` from 15.1 to 17.3 mm, rule 3 gets `a` from 35.81 to 42.04, `w` from 5.1 to 6.0 mm and `c` from 0.5306 to 0.5519. In rule 2 another width costs little: 1 mm more or less adds 0.3 to 0.4 % to the squared error. In rule 3 it adds 3 to 4 %.
- **Rule 3 is better than rule 2** in every metric for every package here, and both miss most on Cases 4, 5 and 9 in the mean error. The numbers with a package left out are a little too good for rule 3, because its form was chosen on the same samples ([rule-3.md](rule-3.md)).

**What can go wrong on the unseen packages.** `q` takes chiplets of equal power for equally large. That is true in the case files of all ten known packages. If it is not true, each of them gets the mean density; the total stays right. If the count is too low, `P` and `q` are both too low. What guards the count, and that Case 15 is the least certain, stands under rule 1. The fitted numbers hold for the materials and the heatsink of the known packages.

**What the rules know and the networks do not:** the same as rule 1, the total power, and with it the area of the chiplets, from all power maps of a package.

**Sources.** For `P * R_conv`: under rule 1. For the blurred power map: above ("Why these could work"). For `R_s`: [rule-3.md](rule-3.md). That the three are added up, and that one Gaussian serves all packages, is our own simplification.

**How they are scored.** Like rule 1, with the same program and the same checks before the temperatures of the unseen packages are opened. Each rule is one run with its own line in [unseen-runs.md](unseen-runs.md). The second run happens whatever the first one shows. The time per sample contains the blur; the time for `P` and `q`, once per package, stands beside it.

## Rules 4 and 5 in full
Rules 2 and 3 take the total power `P` and the power density `q` from all power maps of a package. A network sees only the map of the sample. Rules 4 and 5 are rules 2 and 3 on equal terms: same formula, same fitted numbers, but `P` and `q` come from the map of the sample alone. jaksy9 decided on 1 January 2027 to score them as new rules. The code is [heat_check/rules.py](../heat_check/rules.py), at the commit in the table: `one_map`, `rule_4` and `rule_5`. Words and code say the same; if they ever differ, nothing is scored and jaksy9 is asked.

**How one map is read.** Chiplets of equal power that touch look like one area. Chiplets of equal power are taken for equally large rectangles. For every power value in the map:
1. **Lines.** For each cell with this power, count the cells of the unbroken line with this power that runs through it along the first side, and the same along the second side. Multiply the two. In a chiplet that stands alone, this is its number of cells. Where a line runs on into a chiplet that touches, it is more.
2. **Size of one chiplet, in cells:** the mean of these products over all cells with this power, without products above 1.5 times the smallest one.
3. **Number of chiplets:** connect the cells of equal power over their four sides, as in rule 1. Each connected area holds its number of cells divided by the size of one chiplet, rounded to a whole number (an exact half to the even one), at least one. The size is an exact fraction here, not a rounded decimal number. Add up the areas.
4. `P` is the sum of power value times number. `q` in every cell with this power is power value times number of chiplets, divided by the number of cells with this power times the area of one cell (`W / 63 * H / 63`, in mm²). So each map holds its own `P`.

Everything else is as in [rules 2 and 3](#rules-2-and-3-in-full).

**How this way was chosen.** On S4 `val`, among seven ways: [one-map.md](one-map.md). Nothing was fitted again: `a`, `w` and `c` are those of rules 2 and 3, which were fitted with the total power from many maps. The factor 1.5 was taken over from `chiplets` in the same file, where it is used since rule 1; there it multiplies the median area, here the smallest product. It was not varied.

**What was known before.** The scores of rules 1 to 3 on the unseen packages were public. Their formulas and numbers are not touched here. The way to read a map was chosen on known packages alone.

**What they reach on known packages:** S4 `val`, 120 samples of each package, in K (R2 has no unit). In the mean error rule 4 has 9.12 K where rule 2 has 7.46 K, and rule 5 has 5.78 K where rule 3 has 3.44 K. With one map less is seen, and it shows most at the hottest cells: in Case 1 the peak error of rule 5 is 17.11 K, that of rule 3 is 3.16 K.

Rule 4:

| Case | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 13.73 | 12.50 | 0.526 | 21.67 | 18.37 | 18.75 |
| 2 | 3.84 | 3.30 | 0.882 | 7.96 | 5.30 | 5.30 |
| 3 | 9.78 | 7.89 | 0.853 | 20.17 | 13.84 | 15.20 |
| 4 | 20.38 | 19.34 | 0.359 | 31.11 | 25.22 | 25.39 |
| 5 | 13.66 | 11.97 | 0.742 | 23.48 | 12.10 | 13.14 |
| 6 | 8.56 | 7.52 | 0.765 | 17.34 | 10.51 | 11.14 |
| 7 | 4.37 | 3.58 | 0.924 | 9.74 | 8.40 | 8.85 |
| 8 | 3.35 | 2.70 | 0.954 | 7.63 | 6.40 | 6.67 |
| 9 | 14.95 | 13.76 | 0.590 | 26.08 | 17.67 | 17.59 |
| 10 | 9.80 | 8.62 | 0.834 | 18.94 | 10.83 | 11.11 |
| Mean | 10.24 | 9.12 | 0.743 | 18.41 | 12.87 | 13.31 |

Rule 5:

| Case | RMSE | MAE | R2 | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 12.21 | 11.01 | 0.605 | 19.91 | 17.11 | 17.66 |
| 2 | 2.21 | 1.88 | 0.960 | 5.01 | 1.88 | 1.93 |
| 3 | 4.31 | 3.50 | 0.971 | 12.02 | 3.83 | 3.95 |
| 4 | 14.31 | 12.71 | 0.589 | 26.70 | 19.50 | 21.04 |
| 5 | 8.25 | 7.28 | 0.855 | 17.59 | 8.74 | 7.92 |
| 6 | 5.02 | 4.19 | 0.894 | 13.06 | 5.66 | 7.15 |
| 7 | 3.05 | 2.51 | 0.962 | 7.75 | 2.98 | 3.58 |
| 8 | 2.41 | 1.98 | 0.976 | 6.35 | 1.53 | 1.84 |
| 9 | 8.63 | 7.31 | 0.798 | 20.57 | 10.98 | 15.34 |
| 10 | 6.44 | 5.39 | 0.919 | 15.10 | 5.99 | 8.35 |
| Mean | 6.68 | 5.78 | 0.853 | 14.41 | 7.82 | 8.88 |

Made with the code at `faaa0d7dbc0e95416b29f88912d86641e7970e82`, the data set at `104ea6090fc757f047f441cc0ca7bd20e7870075` and the benchmark's metric file at `ed7d3121c981c83316333741b32654c16d277dae` (20 seconds):

    python tools/one_map.py --data DATASETS --opentherm OPENTHERM

**What can go wrong.** On S4 `val` the map shows too little power in 24 % of the samples and too much in 12 %:

| The last way | Case1 | Case2 | Case3 | Case4 | Case5 | Case6 | Case7 | Case8 | Case9 | Case10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| too little power | 64% | 1% | 2% | 42% | 20% | 18% | 37% | 1% | 22% | 28% |
| too much | 0% | 0% | 0% | 0% | 2% | 1% | 4% | 8% | 30% | 72% |

- **Too little:** two chiplets of equal power that touch in line, edge to edge, look like one larger chiplet. If the map holds no other chiplet of this power that shows the size, nothing tells them apart. Against many maps the rules lose most by this in Cases 1 and 4, where chiplets of 300 W carry most of the power.
- **Too much:** a chiplet of a few cells covers now more and now fewer of them. Case 10 has 36 chiplets of 3 W, 2.0 x 1.2 mm each, on cells of 0.75 mm: they cover about 2 to 6 cells, the size comes out too small, and the large ones are counted twice. Not one map of Case 10 gives the right total power. Too much and too little partly cancel there, so the mean over the maps looks better than the single map is. Unseen packages with many small chiplets can show the same.
- **Either:** if chiplets of equal power differ in size on an unseen package, the count is wrong too.

**How they are scored.** With the same program and the same checks before the temperatures are opened. These checks look at all maps of an unseen package; the rules get nothing from that. Each rule is one run with its own line in [unseen-runs.md](unseen-runs.md), and both are scored, whatever the first one shows. The time per sample contains reading the map. The result also says how often single maps show too little or too much power.
