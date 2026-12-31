# The rules, as they are frozen

A rule stands here, on `main`, **before** it is scored on the unseen packages. After that it is not changed; a new idea becomes a new rule with a new number.

Words used below: `T_amb` is the ambient temperature, `P` the total power of the package, `R_conv` the convection resistance, `q` the power map, and `G(w) * q` the power map blurred with a Gaussian of width `w`. Which channel holds what, and in which unit, is settled in task 2 ([data.md](data.md)).

| Rule | Temperature of a cell | Fitted numbers | Frozen (date, commit) |
|---|---|---|---|
| 1. Energy balance | `T_amb + P * R_conv` | none | not yet |
| 2. Energy balance plus spreading | `T_amb + P * R_conv + a * (G(w) * q)` | `a`, `w` | not yet |
| 3. Rule 2 plus package constant | `T_amb + P * (R_conv + c) + a * (G(w) * q)` | `a`, `w`, `c` | not yet |

These are the rules as planned on 31 December 2026. Task 2 may show that a formula needs another unit or channel. Such a change is made here before the rule is frozen, never after.

**Why these could work.** In a steady state all the heat that goes in must leave through the cooler, so the level of the temperature follows from the total power. Heat conduction is linear in the power, so the pattern is a blurred copy of the power map. Both statements need their source before task 3 is done.
