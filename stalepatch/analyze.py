"""Classify each patch against the commits it would have missed on a stale base.

For a patch commit C_i and a lag k, the window is C_{i-k} .. C_{i-1}: the commits
that land upstream if the patch was started k commits earlier, on the parent of C_{i-k}.
"""
import builtins
import os
import subprocess
import tempfile
from collections import Counter
from dataclasses import dataclass

from . import gitlog
from .symbols import broken_interfaces, calls, definitions, short

IGNORE = set(dir(builtins))


@dataclass
class Commit:
    sha: str
    files: set      # .py paths touched (old and new names)
    broken: set     # unqualified names whose interface this commit removed or changed
    called: set     # unqualified names called in added lines


def load_commit(repo, sha):
    files, broken = set(), set()
    for status, old, new in gitlog.changed_py_files(repo, sha):
        files |= {old, new}
        old_src = gitlog.show(repo, f"{sha}^", old) if status != "A" else ""
        new_src = gitlog.show(repo, sha, new) if status != "D" else ""
        broken |= {short(n) for n in broken_interfaces(old_src, new_src)}
    return Commit(sha, files, broken, calls(gitlog.added_lines(repo, sha)))


def unique_names(repo):
    """Unqualified names defined exactly once in the repo at HEAD, so a call site maps to one definition."""
    counts = Counter()
    for path in gitlog.git(repo, "ls-files", "*.py").split():
        counts.update(short(n) for n in definitions(gitlog.show(repo, "HEAD", path)))
    return {n for n, c in counts.items() if c == 1}


def applies_cleanly(repo, patch_sha, base_sha):
    """True if the patch's diff applies to base_sha's tree with no conflict (checked in a temporary index)."""
    diff = subprocess.run(["git", "-C", str(repo), "diff", "--binary", f"{patch_sha}^", patch_sha],
                          capture_output=True, check=True).stdout
    fd, index = tempfile.mkstemp()
    os.close(fd)
    env = {**os.environ, "GIT_INDEX_FILE": index}
    try:
        subprocess.run(["git", "-C", str(repo), "read-tree", base_sha], env=env, check=True, capture_output=True)
        res = subprocess.run(["git", "-C", str(repo), "apply", "--cached", "--check", "-"], input=diff, env=env,
                             capture_output=True)
        return res.returncode == 0
    finally:
        os.remove(index)


def classify(patch, window, unique):
    """'same_file' if git would see the overlap, 'hidden' if the patch calls a name the window broke
    in a file the patch never touched, else 'independent'. Returns (label, names)."""
    w_files = set().union(*(c.files for c in window))
    if patch.files & w_files:
        return "same_file", set()
    w_broken = set().union(*(c.broken for c in window))
    hit = (patch.called & w_broken & unique) - patch.broken - IGNORE
    hit = {n for n in hit if not n.startswith("__") and len(n) > 3}
    return ("hidden", hit) if hit else ("independent", set())
