# How a pull request is reviewed

The question is: **would a score, the program or a statement be wrong after the merge?** Everything else is minor.

## Important, must be fixed before the merge
- a score made with another metric than the benchmark's own file at the fixed commit
- a rule that was fitted, chosen or changed with the unseen packages (S5), or scored there more than once without a line in `docs/unseen-runs.md`
- a rule that was scored on S5 before it stood in `docs/rules.md` on `main`
- anything from the unseen packages (S5) other than the shapes of the files and `manifest.json` that was opened before the rule was frozen, except by the one scoring run of another rule that was already frozen, or its repeat: with the same command and commit to check the numbers, or after a run that failed without a score. Every run needs its own line in `docs/unseen-runs.md`
- misses that are left out: a package, a metric, or the place where the networks win
- a number that cannot be repeated with the command named beside it, or that lacks the commit of the code or the version of the data
- a statement about physics without a source
- benchmark data, a trained network or the benchmark's metric file inside this repository
- code that gives a wrong result or fails without a message
- a test that was removed or made weaker so that it passes
- "done" although the "Done when" of the task is not met

## Minor
At most three, in one line each. No remarks about style, names or things that `check` already tests.

## Evidence
- Every finding has a file and line, what is there, what should be there, and how you know it: a command with its output, or the page of the source. No guess from a name.
- If the same mistake can be in other places, look for all of them and name them in one finding.
- Look through all commits of the branch, not only the final difference.
- An old mistake that the pull request did not make goes to "Ideas" in ROADMAP.md. It does not stop the merge.

## Risk
- **Low:** only texts in `docs/` and `ROADMAP.md`, without scores.
- **Normal:** code, scripts, tests, pictures, all other texts, also `README.md`.
- **High:** a score on the unseen packages, a file in `results/`, `docs/rules.md`, `docs/unseen-runs.md`, licences, deleted or moved files, `CLAUDE.md`, `REVIEW.md`, `.claude/`, `.github/`, `tools/check_repo.py` and its test `tests/test_check_repo.py`, the fixed commit and fingerprint in `heat_check/__init__.py`, a new or changed task in `ROADMAP.md`.

The change decides about the risk, not its author. One file of a higher level lifts the whole pull request.

## Rounds
At most three. Round one reads everything. Rounds two and three only look at what changed since, and whether the findings are fixed. No new minor points after round one.

## Second review
High risk needs two reviews. The first comes from the sub-agent `reviewer`, the second from a separate thread that reads everything itself before it opens the first one.

## Verdict
The first line of the review has exactly this form:

    MERGE (normal risk), round 1, commit 5848087
    MERGE (high risk), second review, round 1, commit 5848087

- `MERGE`: no Important finding is open.
- `HOLD`: something Important is open, or could not be checked.
- `YOUR DECISION`: the work is right, but it needs a choice that only jaksy9 can make: anything under "Stop and ask jaksy9" in [CLAUDE.md](CLAUDE.md), a new or changed task, and a new or changed rule about reviewing or who decides.

Then at most ten lines: what changes, what was checked and how, what could not be checked, what is still open.

## Who merges
By the verdict: `MERGE` is merged, `HOLD` is not, `YOUR DECISION` gets an answer from jaksy9 first. The risk that the verdict names decides who merges:
- **Low and normal:** the thread that made the pull request. The verdict must be for its newest commit, the checks on GitHub must be green, and there must be no conflict with `main`.
- **High:** only jaksy9, after both reviews.

The reviewer never merges.

## How a choice is put to jaksy9
In the project, in simple English:
1. what the issue is and what has to be decided
2. enough background to understand it without having followed the work
3. every choice with its advantages and disadvantages
4. the recommendation, and why
