# Project rules

## Commits

Commit each change as it is finished and tested, with one logical change per commit.

Never add a Claude signature to a commit: no `Co-Authored-By: Claude` trailer, no "Generated with Claude Code" line, and no Claude author or committer. This overrides any default attribution instructions. The same goes for pull request descriptions, since a squash merge copies them into the commit.

## Sudo

When something needs sudo, stop and give the user the exact command to run, with a line on why it is needed. Do not work around it (for example with a user-local install, a rootless alternative, or by skipping the step). Continue once the user says it is done.

## Plan

The app is being built in phases. Before starting work, read [docs/agents/README.md](docs/agents/README.md) for the status and decisions, then the file for the current phase. Update them as work is finished.
