#!/usr/bin/env python3
"""Find AI session links and ids in pull request text (rule core.no-claude-links, ADR-0008).

Reads only pull request metadata (title, body, commit messages), never repository files, so the
rule text, this script and the workflow cannot trip it.

In CI (the `no-session-links` action): reads the pull request from GITHUB_EVENT_PATH and its commit
messages from the API (GITHUB_REPOSITORY, GITHUB_TOKEN, GITHUB_API_URL), prints a `::warning::` for
each kind of hit and where it is, and exits 1. The workflow is not a required check, so this warns
without blocking the merge. Matched text is never printed: the log of a public repo is public too.

Locally, for the read-back step: `session_links.py FILE...` or `... | session_links.py -` scans text,
for example the output of `gh pr view --json title,body,commits`.

Exit code: 1 if anything matches, else 0. Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request

# Deliberately narrow, so prose that names a prefix (a backticked `chan_`, `session_id`) does not
# match. Real ids are a prefix plus a run of id characters. Extend here, and only here.

# Any claude.ai URL with a scheme. Prose that names the host or a path in backticks does not match.
PLATFORM_LINK = re.compile(r"https?://(?:www\.)?claude\.ai/[\w-]\S*", re.I)
# The one exception: the generic footer link to the code product, with no further path, query or
# fragment. The cloud GitHub API appends it on every pull request write, agents cannot strip it, and it
# names no session (ADR-0008, amended 2026-12-09).
GENERIC_FOOTER = re.compile(r"https://claude\.ai/code/?", re.I)
# Punctuation that ends a URL in prose or Markdown, not part of it: `(https://claude.ai/code).`
URL_END = ".,;:!?)]}>*_'\"`"


def platform_link(text: str) -> bool:
    """True if `text` has a claude.ai URL other than the bare generic footer link."""
    return any(not GENERIC_FOOTER.fullmatch(m.group().rstrip(URL_END)) for m in PLATFORM_LINK.finditer(text))


# The platform's session, project and thread id prefixes and the run of id characters after them.
ID_RUN = re.compile(r"\b(?:session|chan|cmsg)_([0-9A-Za-z]+)")


def session_id(text: str) -> bool:
    """True if a prefix is followed by an id: a run of 16 or more id characters, or a shorter one of 6
    or more that mixes a digit and a capital letter, as a real id cut short does (real ids start `01`
    and mix cases). Words that follow a prefix in prose and code (`session_id`, `session_token`,
    `chan_name`) are lowercase, so they do not match; nor do all-lowercase test markers under 16."""
    return any(
        len(run) >= 16 or (len(run) >= 6 and re.search(r"[0-9]", run) and re.search(r"[A-Z]", run))
        for run in ID_RUN.findall(text)
    )


PATTERNS = {
    "AI platform link": platform_link,
    "session trailer": re.compile(r"^[ \t]*claude-session[ \t]*:", re.I | re.M).search,
    "session, project or thread id": session_id,
}


def find(text: str) -> list[str]:
    """The kinds of link or id found in `text`, in PATTERNS order."""
    return [kind for kind, found in PATTERNS.items() if found(text or "")]


def pull_request_texts() -> list[tuple[str, str]]:
    """(where, text) for the pull request in the current GitHub Actions event."""
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        pr = json.load(f)["pull_request"]
    texts = [("title", pr.get("title") or ""), ("description", pr.get("body") or "")]
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    url = f"{api}/repos/{os.environ['GITHUB_REPOSITORY']}/pulls/{pr['number']}/commits?per_page=100"
    headers = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"}
    page = 1
    while True:
        with urllib.request.urlopen(urllib.request.Request(f"{url}&page={page}", headers=headers)) as r:
            commits = json.load(r)
        texts += [(f"commit {c['sha'][:7]}", c["commit"]["message"]) for c in commits]
        if len(commits) < 100:
            return texts
        page += 1


def main(argv: list[str]) -> int:
    if argv:
        texts = [(name, sys.stdin.read() if name == "-" else open(name, encoding="utf-8").read()) for name in argv]
        ci = False
    else:
        texts = pull_request_texts()
        ci = True
    hits = [(where, kind) for where, text in texts for kind in find(text)]
    for where, kind in hits:
        message = f"{kind} in the pull request {where}. Remove it (rule core.no-claude-links)."
        print(f"::warning title=AI session link::{message}" if ci else message)
    if not hits:
        print("No AI session links or ids found.")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
