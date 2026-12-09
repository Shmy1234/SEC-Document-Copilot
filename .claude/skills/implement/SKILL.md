---
name: implement
description: "Implement ONE approved GitHub issue (ticket) in this repository, test-first, ending in a PR with verification evidence. Use when told to implement / work on issue #N."
disable-model-invocation: true
---
<!-- Adapted from mattpocock/skills@9169c92 (MIT, see .factory/skills/SOURCES.md) -->

Implement exactly one ticket. If you were not given an issue number, ask for it.

1. **Load the contract.** Run `gh issue view <N> --comments`. State its title. Read the linked spec section and acceptance tests. Read `PROGRESS.md`. If acceptance criteria, files allowed, or verification command are missing or ambiguous, stop and ask: do not guess.
2. **Check the starting state.** On branch `agent/<N>-<slug>` (create it from `main` if needed). Run `./verify --fast`. If it is red before you change anything, stop and report.
3. **Build test-first.** Use the `tdd` skill at the seams the issue names. Red, then green, one slice at a time. Only touch the files the issue allows. Never edit `acceptance/`, CI config, lint/coverage configs or lockfiles; if one looks wrong, stop and explain.
4. **Verify.** Run single tests while working and `./verify --full` at the end. Do not proceed on red. Stop rules: the same check failing 3 times with no new information, a needed file outside the allowed list, a missing permission, a new dependency, or context above about half: write the state into `PROGRESS.md` and the issue, then stop.
5. **Commit** on the task branch with a message that says what and why and ends with `Refs #<N>`.
6. **Review.** Run the `code-review` skill against `main`. Fix findings that are in scope; list the rest. Commit fixes on top.
7. **Hand off.** Rewrite `PROGRESS.md`. Push the branch and open a PR (GitHub actions for this account run in the terminal panel) whose body contains the evidence block from `.github/pull_request_template.md`: issue, commit, verify summary, acceptance tests unchanged, what was NOT verified. Do not merge.
