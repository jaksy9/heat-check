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
| 1. Energy balance | `T_amb + P * R_conv` | none | not yet |
| 2. Energy balance plus spreading | `T_amb + P * R_conv + a * (G(w) * q)` | `a`, `w` | not yet |
| 3. Rule 2 plus heatsink spreading | `T_amb + P * (R_conv + c * R_s) + a * (G(w) * q)` | `a`, `w`, `c` | not yet |

These are the rules as planned on 31 December 2026. Task 2 may show that a formula needs another unit or channel. Such a change is made here before the rule is frozen, never after.

**Why these could work.** In a steady state all the heat that goes in must leave through the cooler, so the level of the temperature follows from the total power. Heat conduction is linear in the power, so the pattern is a blurred copy of the power map. Both statements need their source before task 3 is done.
