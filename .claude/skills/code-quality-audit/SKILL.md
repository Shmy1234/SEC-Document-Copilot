---
name: code-quality-audit
description: "Audit a repository or a diff for design and code quality problems (SOLID, smells, complexity, AI-typical defects) and write a findings report. Read-only. Use when asked to audit, assess quality, or before a milestone ends."
disable-model-invocation: true
---

Produce evidence-backed findings. Do not edit code in this skill.

1. **Scope.** Name the target: whole repo at a commit, a milestone range, or one PR. Record the commit SHA.
2. **Baseline.** Run `./verify --full` and keep the summary. A red baseline is finding #1.
3. **Measure.** For each language present, run the linters with the size limits from `docs/engineering/software-design.md` section 3 and list every function over 40 lines, over 4 parameters, over complexity 10, and every file over 400 lines. Find duplicated blocks (same shape in two or more places).
4. **Inspect design.** Check each item:
   - Dependency direction matches `AGENTS.md`; no cycles; core imports no I/O, framework, clock or random source.
   - Each SOLID check in `docs/engineering/software-design.md` section 1.
   - Each smell in `docs/engineering/code-smells.md`, including the AI-typical table.
   - Error handling: no swallowed errors, typed errors at boundaries.
   - Tests: behaviour through public interfaces, no tautological or over-mocked tests, property tests where invariants exist.
5. **Rank.** Severity `high` (wrong behaviour, data loss, security, broken contract), `medium` (design debt that will spread), `low` (local cleanup). Each finding: location `path:line`, the rule or smell it breaks, the evidence, the smallest fix.
6. **Report.** Write the findings table to `artifacts/audits/<date>-<scope>.md` and paste the high and medium rows into the conversation. Propose one ticket per high finding and one grouped cleanup ticket for the rest. Do not open tickets without approval.

Never report a finding you did not observe in the code or tool output.
