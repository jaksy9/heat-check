# Rule 3: how its new formula was chosen

Task 2 found that the constant in rule 3 is not constant. jaksy9 decided on 31 December 2026 to change the rule before anything is scored on the unseen packages. This page says what replaces the constant, and why. Nothing is frozen here, and nothing of the unseen packages (S5) was opened for it.

**In short.** The constant `c` becomes `c * R_s`. `R_s` follows from the convection resistance and the package size by a published formula ([in full](rules.md)). The rule keeps three fitted numbers. On known packages that were left out of the fit, the mean error falls from 6.63 to 3.63 K, and it falls for each of the ten.

## Where the formula comes from
The heat enters the heatsink on a smaller area than the one that is cooled, and has to spread sideways first. That costs a resistance on top of `R_conv`. It depends on `R_conv` itself: the better the cooling, the less far the heat spreads.
- **Formula:** [S. Lee, Calculating Spreading Resistance in Heat Sinks](https://www.electronics-cooling.com/1998/01/calculating-spreading-resistance-in-heat-sinks/), Electronics Cooling, January 1998, equations 1 and 2 (a web page without page numbers). Heat source: the interposer, `A = W * H`. Plate: the heatsink. It gives the hottest point; Lee says about 5 % accuracy for sides up to 2.5 to 1. Known packages: up to 1.2 to 1.
- **Second source:** [Yovanovich, Culham and Teertstra](https://uwaterloo.ca/microelectronics-heat-transfer-laboratory/sites/default/files/uploads/documents/spreading_resistance_1-mhtl98-2.pdf), IEEE Transactions on Components, Packaging, and Manufacturing Technology A 21(1), 1998: the same formula for round plates, page 172, equations 28 and 29, and page 173, equation 30, "within ±10 %" of the exact solution.
- **`R_s` is the formula minus its value at `R_conv = 0`.** Our own step, not from the sources. The reason we see: the blurred power map already gives every package a part of its level that does not depend on `R_conv`. The whole formula has such a part too, and one factor cannot fit both. Without that part the error is smaller for all ten packages (table).
- **Heatsink:** its side is 2 * (W + H), which fits the resistances of S4 ([data.md](data.md)). Conductivity 400 W/(m K) and thickness 6.9 mm are in [HotSpot's own configuration file](https://github.com/uvahotspot/HotSpot/blob/a7a3286e368867c26381e0a23e36b3e273bdeda9/hotspot.config), lines 21 and 23, and in the old ATPlace2.5D package ([stage-2.md](stage-2.md)). They are not fitted.

## The comparison
One command prints every number here (about 50 seconds). It reads S4 `train` and `val`, not `test`:

    python tools/compare_rests.py --data DATASETS --cases ATPLACE/cases --opentherm OPENTHERM

Made with the code at `8120fa6c37303856b04ec3b85d63bdb6c6bf8a19`, the data set at `9c7b07781e3f47de77b0feed3b262d30392e6189`, the benchmark at `ed7d3121c981c83316333741b32654c16d277dae` and ATPlace2.5D at `fe3dbfdaf78dc0ddeac3a2cfc3a85ff0971f88df`.

`a`, `w` and `c` are fitted on `train` by least squares over all cells. "All ten": scored on `val` of the same packages. "Left out": fitted on nine packages and scored on `val` of the tenth, ten times. This one decided, because the unseen packages are left out in the same way. `R` is `R_conv`, "area" is `W * H`. All values are the mean absolute error in K.

| Rest | All ten | Left out | Case 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no rest (rule 2) | 7.52 | 7.68 | 6.2 | 3.3 | 8.1 | 13.7 | 11.3 | 7.0 | 3.3 | 2.8 | 13.0 | 8.0 |
| `c` (rule 3 until now) | 6.54 | 6.63 | 5.3 | 3.3 | 5.5 | 12.8 | 7.8 | 6.5 | 2.7 | 2.4 | 12.3 | 7.7 |
| `c / area` | 7.46 | 7.69 | 6.0 | 3.3 | 7.9 | 13.7 | 11.0 | 7.0 | 3.2 | 3.5 | 13.0 | 8.1 |
| `c / √area` | 7.32 | 7.70 | 5.6 | 3.3 | 6.6 | 14.0 | 11.5 | 6.6 | 4.4 | 4.5 | 12.7 | 7.7 |
| `c * √R` | 4.71 | 5.23 | 3.2 | 1.8 | 5.9 | 8.1 | 9.2 | 3.5 | 4.4 | 4.4 | 8.2 | 3.5 |
| `c * R^(1/3)` | 4.10 | 4.38 | 3.1 | 2.1 | 4.2 | 7.4 | 7.0 | 3.5 | 3.3 | 3.2 | 6.5 | 3.6 |
| `c * R^(1/4)` | 4.24 | 4.40 | 3.4 | 2.3 | 3.9 | 8.0 | 6.2 | 3.9 | 2.6 | 2.5 | 7.0 | 4.1 |
| `c * log(R / smallest R)` | 4.04 | 4.49 | 3.1 | 1.7 | 4.9 | 7.1 | 8.5 | 3.0 | 3.5 | 3.4 | 6.9 | 2.9 |
| `c * √R / area^(1/4)` | 5.81 | 6.54 | 4.1 | 2.0 | 8.0 | 10.4 | 11.2 | 4.0 | 5.3 | 5.8 | 10.5 | 4.1 |
| `c` times the whole formula | 4.09 | 4.32 | 3.6 | 2.2 | 4.2 | 7.0 | 7.5 | 3.6 | 2.9 | 2.7 | 5.7 | 3.9 |
| **`c * R_s` (new rule 3)** | **3.46** | **3.63** | 3.0 | 1.9 | 3.7 | 6.0 | 6.1 | 3.2 | 2.3 | 2.0 | 4.9 | 3.3 |
| the same, heatsink 5 mm thick | 3.51 | 3.75 | 2.9 | 1.8 | 3.7 | 6.0 | 6.9 | 3.0 | 2.6 | 2.3 | 5.2 | 3.1 |
| the same, heatsink 9 mm thick | 3.57 | 3.66 | 3.2 | 1.9 | 3.5 | 6.2 | 5.5 | 3.4 | 2.2 | 1.9 | 5.1 | 3.7 |
| two factors, so four fitted numbers | 2.95 | 3.13 | 2.2 | 1.4 | 3.2 | 4.7 | 4.4 | 2.7 | 2.7 | 3.4 | 4.0 | 2.7 |

Every metric of the benchmark, on S4 `val`, fitted on all ten:

| Rest | RMSE | MAE | R² | MaxAE | Peak error | Top-50 MAE |
|---|---:|---:|---:|---:|---:|---:|
| no rest (rule 2) | 8.55 | 7.52 | 0.877 | 15.94 | 10.19 | 10.53 |
| `c` (rule 3 until now) | 7.25 | 6.54 | 0.904 | 14.63 | 7.99 | 8.34 |
| **`c * R_s` (new rule 3)** | 4.19 | 3.46 | 0.973 | 10.92 | 4.24 | 4.83 |

The fit gives `w` = 5.5 mm, `a` = 38.3 K mm²/W and `c` = 0.543. They are fitted again when the rule is frozen.

## What this does not show
- **On known packages the networks are far better.** The best one misses S4 `test` by 0.585 K ([results](https://github.com/Day333/OpenTherm/blob/ed7d3121c981c83316333741b32654c16d277dae/docs/RESULTS.md)). Whether the rule is any good on unseen packages is not known.
- **The winner of many tries looks a little too good.** The forms were compared on the same `val` samples that the table shows.
- **Much of what is left is pattern, not level.** With the best possible level for every single sample, which no rule can know, the blurred power map still misses by 2.70 K.
- **A fourth number would help a little:** 3.13 in place of 3.63 K. README.md promises at most three, so it is only an idea in the [roadmap](../ROADMAP.md).
- **The heatsink's thickness and conductivity are not confirmed for the benchmark.** With 5 or 9 mm in place of 6.9 the error changes by at most 0.12 K. The copper spreader under the heatsink is not in the formula.
- **Tried once, outside the command, and worse:** fitting the heatsink's conductivity or its thickness in place of the factor `c`.

## Still open until rules 2 and 3 are frozen
Here `q` is the power of a chiplet divided by its area, in W/mm², with no power outside the interposer. Total power and chiplet areas came from the case files, which only the known packages have. How `P` and `q` are made from the input channels alone has to be written down before the rules are frozen.
