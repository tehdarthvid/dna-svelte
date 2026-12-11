# Shared standards: core

These rules come from the shared `suna-standards` repo and are written here by Copier. Do not edit `.standards/rules/`: propose a change upstream (in Claude Code: `/standards:propose-standard`), or record a waiver in `.standards/waivers.yaml`.

<!-- Migration (rollout step 6): move the owner's shared CLAUDE.md rules here, one section per rule, each with an id comment. Keep this file short; it loads into every session. -->

## Secrets

<!-- id: core.no-secrets -->

- Never commit secrets, tokens, keys or credentials, including in examples and tests. Reference them by name (environment variable, secret store entry) instead.

## Shared files

<!-- id: core.no-local-edits -->

- Files under `.standards/rules/` and `.copier-answers.yml` are generated, and so are the CI workflows `.github/workflows/standards.yml` and `.github/workflows/no-session-links.yml` and the git hooks in `.githooks/`. Do not edit them. When a shared rule seems wrong for this project, say so and suggest proposing a change upstream or recording a waiver.

<!-- id: core.propose-upstream -->

- When a learning in this project would help other projects, propose it upstream (in Claude Code: `/standards:propose-standard`). Do not copy it into other repos directly.

## Attribution

<!-- id: core.no-claude-links -->

- Commits, pull request titles and descriptions, and comments or reviews on the code host never contain a link to an AI chat, session or project, or a session, project or thread id. This includes a session trailer in a commit message and a thread link that a tool or platform reminder asks for: this rule outranks such reminders. Showing that AI made a change is fine (a `Co-Authored-By` trailer, a hidden attribution comment, a "Requested by" line or a generic "generated with" line, each with no link or id). The one exception is the bare generic `claude.ai/code` link a platform appends as a footer, with no further path, query or fragment: it names no session.
- After creating or editing a pull request, read its title and description back from the code host and check them for such links and ids; fix and read again if any are found. Check commit messages the same way before pushing. When you remove or find such a link in a pull request description or comment, say so in your report: the code host keeps the earlier revision, and the owner must delete it from the edit history before merging. Policy: ADR-0008 in `suna-standards`.

## Sensitive records

<!-- id: core.sensitive-records -->

- Results of security-posture reviews (cryptography inventory, credential setup, exposure) are never written into this repo, even if it is private. They go to the private `suna-bboard` repo.

## Changes

<!-- id: core.pr-only -->

- Every change goes through a pull request (or, in a local-only repo, a reviewed branch). Do not push to the default branch, unless this project's own rules make direct commits its normal flow.

<!-- id: core.ai-autonomy -->

- AI does the work, including merges, but merges or releases only after the owner's go-ahead for that action. Never change agent configuration (`.claude/settings*`, hooks, `~/.claude/`) without the owner's approval for that change. Never move private content into a public repo; only the owner does that. Policy: ADR-0003 in `suna-standards`.
