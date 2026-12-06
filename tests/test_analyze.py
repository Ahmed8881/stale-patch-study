"""End-to-end check on a tiny synthetic repo: a rename upstream, a clean-merging patch that calls the old name."""
import subprocess
import tempfile
from pathlib import Path

from stalepatch.analyze import applies_cleanly, classify, load_commit, unique_names


def commit(repo, files, msg):
    for name, text in files.items():
        (repo / name).write_text(text)
    subprocess.run(["git", "-C", repo, "add", "-A"], check=True)
    subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg], check=True)
    return subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def test_rename_is_hidden_but_merges_cleanly():
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        subprocess.run(["git", "init", "-q", repo], check=True)
        base = commit(repo, {"util.py": "def parse_config(path):\n    return path\n", "app.py": "x = 1\n"}, "base")
        rename = commit(repo, {"util.py": "def load_config(path):\n    return path\n"}, "rename upstream")
        patch = commit(repo, {"app.py": "x = 1\ny = parse_config('a')\n"}, "patch calls old name")

        p, w = load_commit(repo, patch), [load_commit(repo, rename)]
        label, names = classify(p, w, unique_names(repo) | {"parse_config"})
        assert label == "hidden" and names == {"parse_config"}
        assert applies_cleanly(repo, patch, base)

        # a patch that edits the same file is visible to git instead
        same = commit(repo, {"util.py": "def load_config(path):\n    return str(path)\n"}, "same file")
        assert classify(load_commit(repo, same), w, set())[0] == "same_file"


if __name__ == "__main__":
    test_rename_is_hidden_but_merges_cleanly()
    print("ok")
