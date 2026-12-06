"""Run the study on local clones and write results/summary.csv and results/hidden.csv.

Usage: python run_study.py <clones_dir> [--commits 300] [--lags 5,20,50]
"""
import argparse
import csv
from pathlib import Path

from stalepatch import gitlog
from stalepatch.analyze import applies_cleanly, classify, load_commit, unique_names

ap = argparse.ArgumentParser()
ap.add_argument("clones", type=Path)
ap.add_argument("--commits", type=int, default=300)
ap.add_argument("--lags", default="5,20,50")
args = ap.parse_args()
lags = [int(x) for x in args.lags.split(",")]
out = Path("results")
out.mkdir(exist_ok=True)

summary, hidden_rows = [], []
for repo in sorted(p for p in args.clones.iterdir() if (p / ".git").exists()):
    shas = gitlog.py_commits(repo, args.commits)
    commits = [load_commit(repo, s) for s in shas]
    unique = unique_names(repo)
    for k in lags:
        counts = {"same_file": 0, "hidden": 0, "independent": 0, "hidden_clean": 0}
        for i in range(k, len(commits)):
            label, names = classify(commits[i], commits[i - k:i], unique)
            counts[label] += 1
            if label == "hidden":
                stale_base = f"{commits[i - k].sha}^"
                clean = applies_cleanly(repo, commits[i].sha, stale_base)
                counts["hidden_clean"] += clean
                hidden_rows.append([repo.name, k, commits[i].sha[:10], " ".join(sorted(names)), clean])
        n = len(commits) - k
        summary.append([repo.name, k, n, counts["same_file"], counts["hidden"], counts["hidden_clean"],
                        counts["independent"]])
        print(repo.name, k, n, counts)

with open(out / "summary.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["repo", "lag", "patches", "same_file", "hidden", "hidden_applies_cleanly", "independent"])
    w.writerows(summary)
with open(out / "hidden.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["repo", "lag", "patch", "names", "applies_cleanly"])
    w.writerows(hidden_rows)
