# Every run on the unseen packages

One line per run on S5 (Cases 11 to 15), also a failed or repeated one. Newest last. A rule is scored here once; a second run needs a reason.

| Date | Rule | Commit of this code | Version of the data | Why | Result file |
|---|---|---|---|---|---|
| 2026-12-31 | 1 | `93e6068a53af342f1336a9f534e6f175f3417f64` | `f8a1db750acc37811bb377bc9fcef209f1b26b5b` | The one scoring run of the frozen rule. All checks on the inputs passed | [rule1.json](../results/rule1.json), [rule1.md](../results/rule1.md) |
| 2026-12-31 | 1 | `93e6068a53af342f1336a9f534e6f175f3417f64` | `f8a1db750acc37811bb377bc9fcef209f1b26b5b` | A repeat by the sub-agent `checker` that only checks the numbers, same command and commit. All scores and total powers are the same, to the last digit | none of its own, compared with [rule1.json](../results/rule1.json) |
| 2026-12-31 | 1 | `93e6068a53af342f1336a9f534e6f175f3417f64` | `f8a1db750acc37811bb377bc9fcef209f1b26b5b` | A repeat by the sub-agent `reviewer` that only checks the numbers, same command and commit. All scores and total powers are the same, to the last digit | none of its own, compared with [rule1.json](../results/rule1.json) |
