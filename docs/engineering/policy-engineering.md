# Policy: engineering standards

Applies to every project repository from its first commit. The guard (`scripts/guard.py`) and `./verify` enforce the parts marked **[enforced]**; reviews enforce the rest.

1. **Design.** SOLID, one-way dependency direction, functional core with injected I/O, clock and randomness, and the size limits in `references/software-design.md` section 3. **[review; lint limits enforced per language]**
2. **No comments.** Source files carry no comments and no docstrings. Allowed: shebang lines, build or parser directives (`//go:build`, `/// <reference`, `# syntax=`), and `SPDX-License-Identifier` lines. Explanations of algorithms, trade-offs and rejected alternatives go in `docs/` and ADRs. **[enforced on added lines]**
3. **No suppressions.** No `type: ignore`, `noqa`, `@ts-ignore`, `eslint-disable`, `#[allow]`, `NOLINT`, `nolint`, `lint_off`. Fix the cause or change the shared configuration through a protected-change PR. **[enforced]**
4. **Tests guard behaviour.** Failing test first; tests are never skipped, deleted or weakened to pass; test counts never fall. **[enforced]**
5. **Protected paths** change only with the `protected-change` label as the owner's approval. **[enforced]**
6. **One ticket, one branch, one PR**, with `./verify --full` evidence in the PR body. Refactors are separate tickets.
7. **Evidence labels.** Results are labelled measured, simulated or estimated; nothing is claimed without a reproducible command.
