"""Thin wrappers around git for reading history and file versions."""
import subprocess


def git(repo, *args):
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True)
    return out.stdout.decode("utf-8", "replace")


def py_commits(repo, limit):
    """Last `limit` first-parent commits (a merged PR counts as one patch) on HEAD that touch .py files, oldest first."""
    shas = git(repo, "log", "--first-parent", "--format=%H", f"-{limit}", "HEAD", "--", "*.py").split()
    return shas[::-1]


def changed_py_files(repo, sha):
    """(status, old_path, new_path) for .py files changed by `sha` against its first parent."""
    rows = []
    for line in git(repo, "diff-tree", "--no-commit-id", "-r", "-M", "--name-status", f"{sha}^", sha).splitlines():
        parts = line.split("\t")
        status = parts[0][0]
        old, new = (parts[1], parts[2]) if status == "R" else (parts[1], parts[1])
        if old.endswith(".py") or new.endswith(".py"):
            rows.append((status, old, new))
    return rows


def show(repo, sha, path):
    """File content at `sha`, or "" if it does not exist there."""
    try:
        return git(repo, "show", f"{sha}:{path}")
    except subprocess.CalledProcessError:
        return ""


def added_lines(repo, sha):
    """Lines added by `sha` in .py files (without the leading '+')."""
    diff = git(repo, "diff", "-U0", f"{sha}^", sha, "--", "*.py")
    return [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
