# The workplace: which tools work

Every tool was tried once in a cloud session on 31 December 2026. Nothing was repaired.

Made with: this code at commit `7b3d98e5a5d97c921256edfba7abe14ad2f7f08e`, the private data set at version `ccf34247ada88b1e3f051d1788d36b442e02391d`, the benchmark at commit `ed7d3121c981c83316333741b32654c16d277dae`.

| Tool | Works | What was tried |
|---|---|---|
| Tests | yes | `python -m pytest -q`: 12 passed. `numpy` 2.5.3, `h5py` 3.16.0 and `pytest` 9.1.1 were already installed. The session has Python 3.13, the check on GitHub uses 3.12. |
| Check | yes | `python tools/check_repo.py`: "All rules hold." |
| Benchmark at its fixed commit | yes | `git fetch --depth 1 origin ed7d3121c981c83316333741b32654c16d277dae` from its repository. The SHA-256 of `utils/metrics.py` is the one in `heat_check/__init__.py`. The file was not run. |
| One file from the private data set | yes | `hf download` with `--revision`: `datasets/level2_steady/output.mat`, 246 MB in about 4 seconds. The SHA-256 is the one that Hugging Face lists. `h5py` opens it: `data`, shape (15000, 1, 64, 64), `float32`. Only the shape was read. |
| Small upload to the data set | yes | `HF_TOKEN=hf_dummy hf upload` of one text file to `tests/workplace-check-2026-12-31.txt`. Downloaded again, it is the same file (SHA-256 `ca8c4cd0fdaa6fb2ecdd5fdf5a1e1e52fdbaaed98fde807298b4274ae187965d`). The upload made the new version `ceeb8bcaba970391fb369d222bd3c0db5d970913`; nothing else changed. |
| Web search | yes | One search for the convection resistance in HotSpot. It found the simulator's configuration files (on a mirror) and papers. |
| Web fetch | yes | The benchmark's results page: the S5 numbers it gave are the ones in the fetched repository. The page behind the benchmark's DOI: needed a second call, because the DOI forwards to another site. The answer is a summary by a small model, so a number from it has to be compared with the source. |
| Download from other sites in the shell (`curl`) | in part | arxiv.org, raw.githubusercontent.com and the HotSpot licence page at lava.cs.virginia.edu: yes. zenodo.org: no, error 403 from the session's own network proxy: it lets only requests through that a plugin lists, and it could not read such a list. Web fetch can read Zenodo. |
| Private notes repository | yes | When this was tried, the repository was not yet part of the project. The session added it to itself with its tool `add_repo` (read access, for this session only), cloned it and read its `CLAUDE.md`. Nothing was written there, and writing was not tried. jaksy9 added it to the project afterwards; whether a new session then has it from the start was not tried. |
| Sub-agent `checker` | yes | It repeated the rows above and found two things to correct in this table, which are corrected. It had Read, Bash, web search and web fetch. Grep and Glob, which `.claude/agents/checker.md` also names, were missing; Bash can do the same. |
| Sub-agent `reviewer` | yes | A short trial without a pull request: it read `REVIEW.md`, ran the tests and the check, and read from GitHub with `gh api`. Grep and Glob were missing here too. Writing a comment on GitHub was not part of the trial. |
