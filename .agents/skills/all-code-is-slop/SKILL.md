---
name: "all-code-is-slop"
description: "Set up automatic quality checks (lint rule, smoke test with screenshot, one check command, agent rule) in any repo, any tech stack, proving each step."
---

# All code is slop

Assume every change is broken until a machine proves otherwise. Set up checks that agents must pass before saying a task is done.

Do one step at a time. Show the result of each step before moving on.

## 0. Detect the stack
Read the repo (package.json, pyproject.toml, project.godot, Cargo.toml, go.mod, etc.). Pick the stack's standard tools:
- Linter: ESLint (JS/TS), Ruff (Python), gdlint (Godot), clippy (Rust), golangci-lint (Go).
- Smoke test runner: Playwright (web), pytest (Python), GUT or a headless Godot scene (Godot), the native test runner otherwise.
- Type check if the stack has one: tsc, mypy/pyright, cargo check, go vet.
State the picks in one line before step 1.

## 1. Lint rule for the project's worst footgun
Find this project's own repeat mistake first: look through past fixes in the git history, open issues, lessons notes and the code. Say what it is and how many times it shows up. Then add one custom lint rule that bans it. If nothing repeats, ask the user. Don't fall back on a popular rule for the stack. The error message must say what to do instead. If existing code breaks it, use the linter's baseline/suppress-all feature once (e.g. `npx eslint . --suppress-all`), never by disabling the rule.

## 2. Smoke test with proof
Add one test that launches the app's main entry (home page, main scene, CLI --help, server health route), fails on any runtime/console error, and saves a screenshot or output capture to proof/ (e.g. proof/home.png).

## 3. One check command
Add a single command that runs type check, lint, then tests, in that order, stopping on failure: `npm run check`, `make check`, `just check`, or a `scripts/check` script, whichever fits the stack.

## 4. Agent rule
Add to AGENTS.md (and CLAUDE.md for Claude Code), using the real command name:
"Before saying a task is done, run `<check command>` and fix the cause of every failure. Never disable a rule or weaken a test."

## 5. Prove it works
Add a throwaway file that breaks the step 1 rule. Run the check and show it failing. Delete the file, run again, show it passing. Commit only the setup, never the throwaway file.