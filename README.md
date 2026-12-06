# stale-patch-study

How often does a code patch, written on an older base commit, still merge without
a git conflict but depend on code that changed upstream in the meantime?

Coding agents and developers often work on a local copy or worktree. Outside
changes do not reach them during the task, but the main branch keeps moving.
When the patch is merged, git only reports *textual* conflicts. A patch can
merge cleanly and still call a function whose signature was changed, or that
was renamed or removed, by a commit it never saw.

This repo measures that gap on real Python projects.
