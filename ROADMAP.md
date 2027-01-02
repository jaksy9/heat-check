# Roadmap

**Goal.** Find out whether fast temperature predictors for stacked chips can be trusted on chip packages they have never seen.

**What we have.** All rules are scored, and [one page](docs/write-up.md) says what was found (rules [1](results/rule1.md), [2](results/rule2.md), [3](results/rule3.md), [4](results/rule4.md), [5](results/rule5.md)). On the unseen packages the mean error is 19.78 K with nothing fitted, 4.83 K with two fitted numbers and 2.24 K with three. Rules 2 and 3 beat all eight networks there in all six metrics of the paper, but not on every package. Rule 1 loses to four of them, for the hottest cell to seven. Rules 1 to 3 see many power maps of a package, a network one. With one map rules 2 and 3 win there too, and again not on every package: rules 4 and 5, which are rules 2 and 3 with one map, miss by 4.81 and 2.22 K ([one-map.md](docs/one-map.md)). On the known packages rules 1 to 3 miss by 29.09, 7.48 and 3.45 K, rules 4 and 5 by 8.96 and 5.55 K. All eight networks beat rules 1, 2, 4 and 5 there, seven beat rule 3. The benchmark [OpenTherm](https://github.com/Day333/OpenTherm) compares eight neural networks. On packages like the ones they trained on, the best one misses by 0.585 K. On five unseen packages the best one misses by 8.00 K and the second-best family by 17.37 K. The benchmark itself compares no simple physics rule.

**The approved scope (31 December 2026)**
- Stage 1: enter simple physics rules into the unseen-package test.
- Stage 2: run the simulator that made the data on a coarser grid, and compare accuracy per millisecond.

**What we do not build**
- a neural network of our own, a tool or a website. These are later stages and need a new OK from jaksy9
- anything about behaviour over time, chip design or cooling hardware
- anything that needs a paid simulator, a rented GPU or measurements of our own
- a result without the commit of the code and the version of the data

## Tasks
Only one task is "now". Order and content are decided by jaksy9. Stage 1 is finished. jaksy9 approved the [plan for stage 2](docs/stage-2.md) on 1 January 2027. As the plan recommends, its first step came alone (task 8, done). The rest waits for a second OK, so no task is "now".

### 8. Find the settings of the simulator (done, [page](docs/hotspot.md))
Step 1 of the [plan](docs/stage-2.md#how-it-would-go): run HotSpot 6.0 on a few known samples (S4 `train`) with each variant of the open settings, and see which one gives the benchmark's temperatures back.
**Done when:** [docs/hotspot.md](docs/hotspot.md) says how close every variant comes, and whether the best one keeps the limits that were written there before the first run. If none does: stop and ask jaksy9.

### 1. Check the workplace (done, [table](docs/workplace.md))
Try every tool once in a cloud session: the tests and the check, fetching the benchmark at its fixed commit, one file from the private data set, one small upload to it, web search, web fetch, the sub-agents. No repairs, only a table.
**Done when:** `docs/workplace.md` has one row per tool: works or not, and what was tried.

### 2. Check the data (done, [note](docs/data.md#what-task-2-found))
Read the four data sets as the [dataset guide](docs/data.md) describes them. Settle the units: does the mean temperature rise follow total power times convection resistance on the known packages?
**Done when:** a short note in `docs/data.md` confirms shapes, channel order, sample counts and the split, names the unit of every channel with the evidence, and says what does not match the guide. The temperatures of the unseen packages are not looked at.

### 3. Score rule 1 (done, [table](results/rule1.md))
Energy balance: every cell gets ambient temperature plus total power times convection resistance. Nothing is fitted. Freeze it in `docs/rules.md` first.
**Done when:** one command makes its table for the known packages (S4 test) and the unseen packages (S5, overall and per package), with every metric of the benchmark and the runtime per sample, beside the networks' published scores.

### 4. Fit and score rules 2 and 3 (done, [rule 2](results/rule2.md), [rule 3](results/rule3.md))
Rule 2 adds the power map blurred by a heat-spreading kernel (two fitted numbers). Rule 3 adds how much the spreading resistance of the heatsink grows with `R_conv`: built from a published formula, with one fitted factor (three in total, [how it was chosen](docs/rule-3.md)).
**Done when:** both are fitted on the known packages only, frozen in `docs/rules.md`, and then scored once like rule 1.

### 7. Score rules 2 and 3 with one map (done, [rule 4](results/rule4.md), [rule 5](results/rule5.md))
Decided by jaksy9 on 1 January 2027. Rules 2 and 3 see many power maps of a package, a network one. Rules 4 and 5 are the same rules with the map of the sample alone. Nothing is fitted again.
**Done when:** the way to read one map is chosen on the known packages, both rules are frozen in `docs/rules.md`, and then scored once like rules 2 and 3.

### 5. Write-up (done, [page](docs/write-up.md))
**Done when:** one page in `docs/` says what was found, with the table, and what it does not show: the truth in the benchmark is itself a simplified simulator, so a physics rule has home advantage.

### 6. Plan for stage 2 (done, [plan](docs/stage-2.md))
**Done when:** one page names the version of the HotSpot simulator, its licence read in full, the settings we have and the ones we lack, and what jaksy9 has to decide. Nothing is built.

## Ideas
Not decided. Add one line each.
- Offer the scores to the maintainers of the benchmark. Only jaksy9 decides this.
- A rule with a fourth fitted number: a second factor in the rest of rule 3 brings 3.13 K in place of 3.63 K on known packages left out of the fit, but is worse for the two smallest ([rule-3.md](docs/rule-3.md)). README.md promises at most three. Only jaksy9 decides this.
- `requirements.txt` does not name `huggingface_hub`, which the scoring program needs (`heat_check/score.py`). Without it the program stops before it opens any data.
- With ten simulated examples of each unseen package four networks are better than rule 5 in the mean error and seven in the peak error ([write-up](docs/write-up.md#what-they-do-not-show)). A rule with its numbers fitted on the same examples would be the fair match. That fits on the unseen packages, so it is another test than stage 1. Only jaksy9 decides this.
