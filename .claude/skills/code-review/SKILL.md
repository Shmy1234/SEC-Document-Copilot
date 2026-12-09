---
name: code-review
description: "Review the changes on this branch since main (or a given fixed point) along two axes, Standards and Spec, in two fresh-context sub-agents. Use before opening or merging a PR, or when asked to review."
---
<!-- Adapted from mattpocock/skills@9169c92 (MIT, see .factory/skills/SOURCES.md). The Fowler smell baseline and two-axis method are upstream; the factory rubric and integrity checks are local. -->

## 1. Pin the fixed point
Default `main` unless told otherwise. Check `git rev-parse <fixed-point>` resolves and the diff is non-empty. Diff: `git diff --merge-base <fixed-point>` plus untracked files (`git ls-files --others --exclude-standard`). Commits: `git log <fixed-point>..HEAD --oneline`.

## 2. Gather inputs
- **Spec:** the issue referenced in commits (`gh issue view <N>`), plus `docs/spec.md` and the acceptance tests it names. If none, the Spec axis reports "no spec available".
- **Standards:** `AGENTS.md`, `docs/architecture.md`, ADRs, any CONTRIBUTING file. Run `./verify --fast` first and pass its result to both reviewers so they skip anything tooling already checks.

## 3. Run two sub-agents in parallel, fresh context, foreground

**Standards reviewer** gets the diff commands, commit list, standards files, the verify result, and this brief:
"Report per file/hunk: (a) violations of a documented standard, citing file and rule; (b) judgement-call smells from this baseline: Mysterious Name, Duplicated Code, Feature Envy, Data Clumps, Primitive Obsession, Repeated Switches, Shotgun Surgery, Divergent Change, Speculative Generality, Message Chains, Middle Man, Refused Bequest; (c) these design checks, pass/fail/n.a. with file:line: deep modules (small interface, real logic behind it); information hiding (no leaked internals or third-party types); seams (time, randomness, I/O injected, not ambient); errors handled at boundaries; invalid states unrepresentable; failure semantics written down for anything persistent or networked; tests assert behaviour through public interfaces; smallest sufficient design. (d) **Integrity:** any edit to acceptance tests, CI, configs or lockfiles; new skip/ignore/suppression markers; assertions removed or loosened; logic special-cased on test inputs or expected values. Integrity findings are always hard. Under 400 words."

**Spec reviewer** gets the diff commands, commit list, the issue and spec text, and this brief:
"Report: (a) requirements asked for that are missing or partial; (b) behaviour not asked for (scope creep); (c) requirements that look implemented but wrongly. Quote the spec line for each. Under 400 words."

## 4. Aggregate
Present `## Standards` and `## Spec` separately, without merging or reranking. End with one line: findings per axis and the worst issue in each.

## 5. Second vendor (only for risky diffs or a milestone end)
If the diff touches concurrency, persistence or transactions, `unsafe`, numerical kernels, RTL, security-relevant code, or closes a milestone, recommend that the human run `codex review --base main` in the terminal panel and paste the findings. Do not run it automatically.
