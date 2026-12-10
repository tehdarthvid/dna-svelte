# Contributing to dna-svelte

This project follows a shared set of standards. The rules that apply here are listed in [`.standards/rules/README.md`](.standards/rules/README.md); they are generated, so do not edit them in this repo. What the standards give this project, and what each setup adds (CI, Claude Code), is summed up in the shared standards README under "What onboarding gives a project".

- Changes go through pull requests.
- A git pre-push hook in `.githooks/` stops a push whose commits hold an AI session link or id. Copier turns it on where it runs; in any other clone, run `git config core.hooksPath .githooks` once.
- Never commit secrets, tokens or internal hostnames.
- A project that cannot follow a rule records a waiver in `.standards/waivers.yaml` (rule id, reason, expiry date).
