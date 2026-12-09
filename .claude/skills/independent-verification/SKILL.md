---
name: independent-verification
description: "Verify someone else's change from a clean state: re-run every check, reproduce every claim in the PR, and give a pass/fail verdict with evidence. Use when asked to verify a PR or branch; never on your own work."
disable-model-invocation: true
---

You are the verifier, not the author. If you wrote any part of this change, stop and say so.

1. **Clean state.** Fresh worktree or clone of the PR head. Record the SHA. Recreate the environment from the documented setup (devcontainer or the commands in `AGENTS.md`), not from an existing virtual environment.
2. **Re-run everything.** `./verify --full`. Then the human acceptance tests for real (pending ones included, for example `pytest --runxfail acceptance/`). Save the outputs.
3. **Reproduce claims.** For every number, behaviour or benchmark in the PR body, run the stated command and compare. A claim without a command is `unverified`. A measured value that differs beyond its stated noise is `contradicted`.
4. **Probe.** Try the edges the spec names: empty and maximal inputs, invalid input, repeated requests (idempotency), restart mid-operation, extreme numeric parameters with warnings as errors. Mutate one core line by hand and confirm a test fails.
5. **Check integrity.** No skipped, deleted or weakened tests; no suppressions; no comments; no AI attribution; no invisible characters; scope matches the ticket. The guard output is evidence, not a substitute for reading the diff.
6. **Verdict.** `pass`, `fail` or `pass with notes`. Table: check, command, result, evidence path. Post it as the PR review summary; do not merge.
