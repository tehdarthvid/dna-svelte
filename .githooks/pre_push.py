#!/usr/bin/env python3
"""Git pre-push hook: stop a push whose commits hold AI session links or ids (rule core.no-claude-links, ADR-0012).

A push sends every commit the remote does not have yet, not only the newest one, and a later commit
that removes a link does not take it out of the earlier one. So this scans every commit being pushed:
its message and the lines its diff adds. It uses the patterns of the `no-session-links` guard
(`session_links.find`), never its own.

Git runs it with the remote's name and URL as arguments and one line per ref on stdin:
`<local ref> <local sha> <remote ref> <remote sha>`. The commits scanned are those reachable from
each local sha and not from any remote-tracking ref or from the remote's current sha, so a new
branch is scanned from where it left the pushed history.

Skipped: generated rule files under `.standards/rules/`, which quote the rule they come with.

It is soft: `git push --no-verify` skips it, and it runs only in clones where `core.hooksPath` points
at `.githooks` (`pre_push.py --install` sets that). Matched text is never printed, as in the guard: a hit
is shown as the commit's short SHA and where it is, never the commit's subject, and a file whose own
path matches is not named.

Exit code: 1 if anything matches, else 0. Standard library only.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in a project's .githooks/
import session_links  # noqa: E402

ZERO = "0" * 40
HOOKS_PATH = ".githooks"
SKIP_PREFIXES = (".standards/rules/",)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def exists(sha: str) -> bool:
    return subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], capture_output=True).returncode == 0


def commits_to_push(lines: list[str]) -> list[str]:
    """Commits the push would send, oldest first."""
    tips, known = [], []
    for line in lines:
        parts = line.split()
        if len(parts) != 4:
            continue
        _, local_sha, _, remote_sha = parts
        if set(local_sha) == {"0"}:  # deleting a remote ref sends nothing
            continue
        tips.append(local_sha)
        if set(remote_sha) != {"0"} and exists(remote_sha):
            known.append(remote_sha)
    if not tips:
        return []
    out = git("rev-list", "--reverse", "--topo-order", *tips, "--not", "--remotes", *known)
    return out.split()


def added_lines(sha: str) -> dict[str, str]:
    """Lines the commit adds, per file (first parent for a merge), without generated rule files."""
    diff = git("show", "--format=", "--diff-merges=first-parent", "--unified=0", "--no-color",
               "--no-ext-diff", "--no-textconv", "--no-renames", sha)
    files: dict[str, list[str]] = {}
    path = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            name = line[4:]
            path = None if name == "/dev/null" else name[2:] if name.startswith("b/") else name
            if path and path.startswith(SKIP_PREFIXES):
                path = None
        elif line.startswith("+") and path:
            files.setdefault(path, []).append(line[1:])
    return {p: "\n".join(lines) for p, lines in files.items()}


def scan(sha: str) -> list[tuple[str, str]]:
    """(where, kind) for each hit in one commit."""
    hits = [("commit message", kind) for kind in session_links.find(git("log", "-1", "--format=%B", sha))]
    for path, text in added_lines(sha).items():
        where = "a file whose path holds a link or id" if session_links.find(path) else path
        hits += [(where, kind) for kind in session_links.find(text)]
    return hits


def report(found: list[tuple[str, list[tuple[str, str]]]], first: str) -> None:
    err = sys.stderr
    print("pre-push: AI session links or ids in the commits being pushed (rule core.no-claude-links).", file=err)
    for sha, hits in found:
        short = git("rev-parse", "--short", sha).strip()  # never the subject: it may hold the match
        for where, kind in hits:
            print(f"  {short}: {kind} in {where}", file=err)
    parents = git("log", "-1", "--format=%P", first).split()
    base = git("rev-parse", "--short", parents[0]).strip() if parents else None
    print("\nNothing was pushed. A push sends every commit above, so a new commit that removes the link\n"
          "does not help: rewrite the commits before pushing.", file=err)
    if base:
        print(f"  git reset --soft {base}   # undo the unpushed commits, keep their changes staged", file=err)
    else:
        print("  These are the first commits of the repository; amend or recreate them.", file=err)
    print("  then remove the link or id from the files, and commit again with a clean message.\n"
          "Then push again. Skip this check only for a false positive: git push --no-verify", file=err)


def install() -> int:
    """Point core.hooksPath at .githooks, unless that would turn off hooks this clone already uses."""
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
    if not top or not Path(top).samefile(Path.cwd()):  # not a repo, or a folder inside another repo
        print(f"pre-push hook: not the root of a git work tree; skipped. Later run: git config core.hooksPath {HOOKS_PATH}")
        return 0
    current = subprocess.run(["git", "config", "--get", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
    if current == HOOKS_PATH:
        return 0
    if current:
        print(f"pre-push hook: core.hooksPath is already {current!r}; left as is. "
              f"To use the session-link check, call {HOOKS_PATH}/pre-push from that pre-push hook.")
        return 0
    hooks = git("rev-parse", "--git-path", "hooks").strip()
    try:
        active = sorted(p.name for p in Path(hooks).iterdir() if p.is_file() and not p.name.endswith(".sample"))
    except OSError:
        active = []
    if active:
        print(f"pre-push hook: this clone has its own hooks in {hooks} ({', '.join(active)}); left as is. "
              f"Move them to {HOOKS_PATH}/ or call {HOOKS_PATH}/pre-push from yours, then run: "
              f"git config core.hooksPath {HOOKS_PATH}")
        return 0
    git("config", "core.hooksPath", HOOKS_PATH)
    print(f"pre-push hook: enabled (git config core.hooksPath {HOOKS_PATH}).")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--install"]:
        try:
            return install()
        except (OSError, subprocess.CalledProcessError) as e:  # never fail a copier copy or update
            print(f"pre-push hook: could not turn it on ({type(e).__name__}); skipped. "
                  f"Later run: git config core.hooksPath {HOOKS_PATH}")
            return 0
    try:
        commits = commits_to_push(sys.stdin.read().splitlines())
        found = [(sha, hits) for sha in commits if (hits := scan(sha))]
    except subprocess.CalledProcessError as e:
        print(f"pre-push: the session-link check could not run ({e.stderr.strip() or e}). Nothing was pushed.\n"
              "Check the commits by hand (git log -p @{upstream}..), then push with --no-verify.", file=sys.stderr)
        return 1
    if found:
        report(found, commits[0])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
