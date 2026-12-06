# stale-patch-study

How often does a code patch, written on an older base commit, still merge without
a git conflict but depend on code that changed upstream in the meantime?

Coding agents and developers often work on a local copy or worktree. Outside
changes do not reach them during the task, but the main branch keeps moving.
When the patch is merged, git only reports *textual* conflicts. A patch can
merge cleanly and still call a function whose signature was changed, or that
was renamed or removed, by a commit it never saw.

This repo measures that gap on real Python projects.

## Method

For each project I take the last 300 first-parent commits on the main branch that
touch Python files (a merged pull request counts as one patch). For a patch `C_i`
and a lag `k`, I pretend the patch was written on a base that is `k` patches old,
so the window `C_{i-k} .. C_{i-1}` landed upstream without the patch seeing it.
Each patch is then put in one of three groups:

- **same file**: the patch touches a `.py` file that the window also changed.
  For these I also check, with `git apply --check` on a temporary index, whether
  the patch still applies to the stale base with no conflict. If it does, git
  would merge it silently even though the code the author read has changed.
- **hidden dependency**: no shared files, but the patch calls a function or class
  whose definition the window removed or changed the signature of (found with
  `ast`; only names defined once in the repo are counted).
- **independent**: neither.

## Results

Five projects (attrs, click, flask, httpx, requests), 300 patches each:

| Lag (patches) | Patches | Touch a file changed upstream | ...and still apply cleanly | Hidden cross-file dependency |
|---|---|---|---|---|
| 5  | 1,475 | 990 (67%)   | 340 (34% of those) | 2 (0.1%) |
| 20 | 1,400 | 1,295 (92%) | 304 (23%)          | 2 (0.1%) |
| 50 | 1,250 | 1,226 (98%) | 169 (14%)          | 1 (0.1%) |

Per-project numbers are in `results/summary.csv` and the hidden cases in
`results/hidden.csv`.

What this suggests:

1. Working on a stale base is the normal case, not an edge case. Even five
   patches behind, two thirds of patches touch a file that changed upstream.
2. A large share of those still merge with no conflict (about a quarter of all
   patches at lag 5 and 20). Git is silent, but the file contents the author
   (or an agent) based the patch on are out of date. This is the situation
   where an agent should re-read the changed code and re-run the tests before
   submitting.
3. Cross-file API breaks, at least the simple kind measured here (a removed or
   re-signed function called from another file), are rare in these libraries.
   Most staleness is local to the files the patch touches.

## Limitations

- The patch is replayed as written on its real base; a developer on the stale
  base might have written it differently.
- `git apply --check` is stricter than a three-way merge, so the clean-merge
  numbers are a lower bound.
- The hidden-dependency check only matches direct calls by name and ignores
  changes in behaviour without a signature change, so it undercounts.
- Five mature, well-maintained libraries; results may differ for applications
  or monorepos.

## Run it

```
git clone https://github.com/psf/requests clones/requests   # and any others
python run_study.py clones --commits 300 --lags 5,20,50
python -m tests.test_analyze
```

Requires Python 3.9+ and git. No other dependencies.
