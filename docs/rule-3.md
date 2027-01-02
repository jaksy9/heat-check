# Rule 3: how its new formula was chosen

Task 2 found that the constant in rule 3 is not constant. jaksy9 decided on 31 December 2026 to change the rule before anything is scored on the unseen packages. This page says what replaces the constant, and why. It was frozen the same day ([in full](rules.md#rules-2-and-3-in-full)). Nothing of the unseen packages (S5) was opened for this page except `manifest.json`.

**In short.** The constant `c` becomes `c * R_s`. `R_s` follows from the convection resistance and the package size ([in full](rules.md)). It is built from a published formula, with one step of our own. The rule keeps three fitted numbers. On known packages that were left out of the fit, the mean error falls from 6.63 to 3.63 K, and it falls for each of the ten.

## Where the formula comes from
The heat enters the heatsink on a smaller area than the one that is cooled, and has to spread sideways first. That costs a resistance on top of `R_conv`. It depends on `R_conv` itself: by equation 1 it grows with it and levels off.
- **Formula:** [S. Lee, Calculating Spreading Resistance in Heat Sinks](https://www.electronics-cooling.com/1998/01/calculating-spreading-resistance-in-heat-sinks/), Electronics Cooling, January 1998, equations 1 and 2 (a web page without page numbers). Heat source: the interposer, `A = W * H`. Plate: the heatsink. It gives the hottest point; Lee says about 5 % accuracy for sides up to 2.5 to 1. Known packages: up to 1.2 to 1.
- **Second source:** [Yovanovich, Culham and Teertstra](https://uwaterloo.ca/microelectronics-heat-transfer-laboratory/sites/default/files/uploads/documents/spreading_resistance_1-mhtl98-2.pdf), IEEE Transactions on Components, Packaging, and Manufacturing Technology A 21(1), 1998: the same formula for round plates, page 172, equations 28 and 29, and page 173, equation 30, "within ±10 %" of the exact solution.
- **Our own step, not in the sources: `R_s` is the formula minus its value at `R_conv = 0`.** It was chosen by the score: the mean absolute error is smaller for all ten packages. As published, the formula reaches 4.32 K, hardly better than a plain `R^(1/3)` with 4.38 K. It does not help everywhere ([below](#what-this-does-not-show)). Why the step helps is not settled. A first guess was that the blurred power map already holds the part that does not depend on `R_conv`. The fit with two factors speaks against that as the whole reason: it gives the part at `R_conv = 0` a factor of its own, and that comes out as -1.02, not near zero.
- **Heatsink:** its side is 2 * (W + H), which fits the resistances of S4 ([data.md](data.md)). Thickness 6.9 mm and conductivity 400 W/(m K) are in [HotSpot's own configuration file](https://github.com/uvahotspot/HotSpot/blob/a7a3286e368867c26381e0a23e36b3e273bdeda9/hotspot.config), lines 21 and 23, and in the old ATPlace2.5D package ([stage-2.md](stage-2.md)). They are not fitted.

## The comparison
One command prints every number here (about 50 seconds), and also every metric for each package in every row of the table. It reads S4 `train` and `val`, not `test`:

    python tools/compare_rests.py --data DATASETS --cases ATPLACE/cases --opentherm OPENTHERM

Made with the code at `18fa943ec916f287b91097baac47b9db4108075e`, the data set at `9c7b07781e3f47de77b0feed3b262d30392e6189`, the benchmark at `ed7d3121c981c83316333741b32654c16d277dae` and ATPlace2.5D at `fe3dbfdaf78dc0ddeac3a2cfc3a85ff0971f88df`.

`a`, `w` and `c` are fitted on `train` by least squares over all cells, `w` on a grid (steps of 0.5 mm up to 14.5, then 2.5 mm up to 40). "All ten": scored on `val` of the same packages. "Left out": fitted on nine packages and scored on `val` of the tenth, ten times. This one decided, because the unseen packages are left out in the same way. `R` is `R_conv`, "area" is `W * H`. In the row with the logarithm, 0.00087 is the smallest `R` of all ten packages, also in "Left out". That helps this row a little.

**Mean absolute error in K.** The columns "Case 1" to "10" are "Left out" for each package.

| Rest | All ten | Left out | Case 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no rest (rule 2) | 7.52 | 7.68 | 6.2 | 3.3 | 8.1 | 13.7 | 11.3 | 7.0 | 3.3 | 2.8 | 13.0 | 8.0 |
| `c` (rule 3 until now) | 6.54 | 6.63 | 5.3 | 3.3 | 5.5 | 12.8 | 7.8 | 6.5 | 2.7 | 2.4 | 12.3 | 7.7 |
| `c / area` | 7.46 | 7.69 | 6.0 | 3.3 | 7.9 | 13.7 | 11.0 | 7.0 | 3.2 | 3.5 | 13.0 | 8.1 |
| `c / √area` | 7.32 | 7.70 | 5.6 | 3.3 | 6.6 | 14.0 | 11.5 | 6.6 | 4.4 | 4.5 | 12.7 | 7.7 |
| `c * √R` | 4.71 | 5.23 | 3.2 | 1.8 | 5.9 | 8.1 | 9.2 | 3.5 | 4.4 | 4.4 | 8.2 | 3.5 |
| `c * R^(1/3)` | 4.10 | 4.38 | 3.1 | 2.1 | 4.2 | 7.4 | 7.0 | 3.5 | 3.3 | 3.2 | 6.5 | 3.6 |
| `c * R^(1/4)` | 4.24 | 4.40 | 3.4 | 2.3 | 3.9 | 8.0 | 6.2 | 3.9 | 2.6 | 2.5 | 7.0 | 4.1 |
| `c * log(R / 0.00087)` | 4.04 | 4.49 | 3.1 | 1.7 | 4.9 | 7.1 | 8.5 | 3.0 | 3.5 | 3.4 | 6.9 | 2.9 |
| `c * √R / area^(1/4)` | 5.81 | 6.54 | 4.1 | 2.0 | 8.0 | 10.4 | 11.2 | 4.0 | 5.3 | 5.8 | 10.5 | 4.1 |
| `c` times the published formula | 4.09 | 4.32 | 3.6 | 2.2 | 4.2 | 7.0 | 7.5 | 3.6 | 2.9 | 2.7 | 5.7 | 3.9 |
| **`c * R_s` (new rule 3)** | 3.46 | 3.63 | 3.0 | 1.9 | 3.7 | 6.0 | 6.1 | 3.2 | 2.3 | 2.0 | 4.9 | 3.3 |
| the same, heatsink 5 mm thick | 3.51 | 3.75 | 2.9 | 1.8 | 3.7 | 6.0 | 6.9 | 3.0 | 2.6 | 2.3 | 5.2 | 3.1 |
| the same, heatsink 9 mm thick | 3.57 | 3.66 | 3.2 | 1.9 | 3.5 | 6.2 | 5.5 | 3.4 | 2.2 | 1.9 | 5.1 | 3.7 |
| the same, heatsink with 300 W/(m K) | 3.39 | 3.60 | 2.8 | 1.8 | 3.5 | 5.7 | 6.5 | 3.0 | 2.5 | 2.1 | 5.0 | 3.1 |
| the same, heatsink with 500 W/(m K) | 3.63 | 3.72 | 3.2 | 2.0 | 3.6 | 6.2 | 5.8 | 3.4 | 2.2 | 1.9 | 5.2 | 3.7 |
| two factors, so four fitted numbers | 2.95 | 3.13 | 2.2 | 1.4 | 3.2 | 4.7 | 4.4 | 2.7 | 2.7 | 3.4 | 4.0 | 2.7 |

**Every metric, left out, mean of the ten packages** (K, but R² has no unit):

| Rest | RMSE | MAE | R² | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| no rest (rule 2) | 8.68 | 7.68 | 0.847 | 16.02 | 10.21 | 10.54 |
| `c` (rule 3 until now) | 7.37 | 6.63 | 0.884 | 14.84 | 8.08 | 8.44 |
| `c / area` | 8.75 | 7.69 | 0.845 | 16.50 | 10.30 | 10.65 |
| `c / √area` | 8.46 | 7.70 | 0.845 | 15.61 | 8.83 | 9.10 |
| `c * √R` | 5.99 | 5.23 | 0.922 | 12.64 | 6.03 | 6.51 |
| `c * R^(1/3)` | 5.17 | 4.38 | 0.946 | 12.20 | 5.19 | 5.77 |
| `c * R^(1/4)` | 5.20 | 4.40 | 0.947 | 12.26 | 5.25 | 5.78 |
| `c * log(R / 0.00087)` | 5.26 | 4.49 | 0.946 | 12.15 | 5.19 | 5.81 |
| `c * √R / area^(1/4)` | 7.35 | 6.54 | 0.883 | 13.58 | 7.17 | 7.47 |
| `c` times the published formula | 5.11 | 4.32 | 0.948 | 12.07 | 5.14 | 5.71 |
| **`c * R_s` (new rule 3)** | 4.37 | 3.63 | 0.963 | 11.19 | 4.47 | 5.11 |
| the same, heatsink 5 mm thick | 4.50 | 3.75 | 0.961 | 11.32 | 4.48 | 5.17 |
| the same, heatsink 9 mm thick | 4.42 | 3.66 | 0.962 | 11.36 | 4.57 | 5.13 |
| the same, heatsink with 300 W/(m K) | 4.34 | 3.60 | 0.963 | 11.15 | 4.36 | 5.05 |
| the same, heatsink with 500 W/(m K) | 4.48 | 3.72 | 0.961 | 11.39 | 4.67 | 5.22 |
| two factors, so four fitted numbers | 3.91 | 3.13 | 0.968 | 11.02 | 4.43 | 5.08 |

**Every metric, left out, the new rule 3 for each package:**

| Case | RMSE | MAE | R² | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 3.66 | 3.01 | 0.976 | 9.17 | 3.20 | 2.91 |
| 2 | 2.20 | 1.88 | 0.961 | 5.02 | 1.89 | 1.93 |
| 3 | 4.44 | 3.67 | 0.970 | 11.68 | 3.52 | 3.89 |
| 4 | 7.22 | 5.99 | 0.940 | 17.26 | 9.38 | 10.67 |
| 5 | 7.06 | 6.06 | 0.946 | 16.65 | 7.29 | 6.06 |
| 6 | 3.91 | 3.20 | 0.959 | 11.31 | 3.84 | 5.10 |
| 7 | 2.76 | 2.28 | 0.972 | 7.01 | 1.95 | 2.36 |
| 8 | 2.40 | 1.96 | 0.976 | 6.39 | 1.60 | 1.93 |
| 9 | 5.97 | 4.89 | 0.948 | 15.78 | 8.07 | 10.71 |
| 10 | 4.10 | 3.34 | 0.976 | 11.59 | 4.00 | 5.53 |

Fitted on all ten, the new rule has `w` = 5.5 mm, `a` = 38.3 K mm²/W and `c` = 0.543. The frozen numbers are in [rules.md](rules.md).

## What this does not show
- **On known packages the networks are far better.** The best one misses S4 `test` by 0.585 K ([results](https://github.com/Day333/OpenTherm/blob/ed7d3121c981c83316333741b32654c16d277dae/docs/RESULTS.md)). On the unseen packages together the rule is better than every network, but not on Case 12 ([rule3.md](../results/rule3.md)).
- **The new form is not the best everywhere.** Against the old constant it is better in every metric for every package. Against the formula as published it is worse in five places: peak error in Case 7 (1.95 K, as published 1.49) and Case 8 (1.60 and 1.04), Top-50 MAE in Case 3 (3.89 and 3.87), Case 7 (2.36 and 1.77) and Case 8 (1.93 and 1.07). Against the plain `R^(1/3)` it is worse in peak error and Top-50 MAE for Cases 1, 3, 7 and 8.
- **The winner of many tries looks a little too good.** The forms were compared on the same `val` samples that the tables show.
- **Much of what is left is pattern, not level.** Even with the best possible level for every single sample, which no rule can know, and `a` and `w` fitted for that, the blurred power map misses by 2.70 K.
- **The heatsink's thickness and conductivity were not confirmed for the benchmark when this was written.** Since task 8 they are: with them HotSpot gives the labels of known samples back ([hotspot.md](hotspot.md)). With 5 or 9 mm, or with 300 or 500 W/(m K), the mean error is 3.60 to 3.75 K, and Case 5 goes from 6.1 to as much as 6.9 K. We keep HotSpot's values although 300 W/(m K) scores a little better: choosing it by the score would be a fourth fitted number. The spreader between package and heatsink is not in the formula.
- **A fourth fitted number would help on average**, 3.13 in place of 3.63 K, but the two smallest packages, Cases 7 and 8, get worse. README.md promises at most three, so it is only an idea in the [roadmap](../ROADMAP.md).
- **Tried outside the command, and worse on average:** fitting the heatsink's conductivity or its thickness in place of the factor `c`. A few packages get better that way: Cases 5, 7 and 8 with the conductivity, Cases 3, 5 and 7 with the thickness.

## Settled when the rule was frozen
Here `q` is the power of a chiplet divided by its area from the case files, which only the known packages have. The frozen rule makes `P` and `q` from the input channels alone, and its numbers are fitted again with them, `w` in steps of 0.1 mm: [rules.md](rules.md#rules-2-and-3-in-full). The blur is the same: it adds up the 64 x 64 cells with steps of side / 63, and it is not scaled up again at the edge, where a part of the Gaussian lies outside. The numbers on this page are the older ones and differ a little: 3.63 K with a package left out, 3.60 K now.
