---
name: to-tickets
description: "Break an approved spec into tracer-bullet GitHub issues with blocking edges, using the agent-task template. Use after the spec is approved."
disable-model-invocation: true
---
<!-- Adapted from mattpocock/skills@9169c92 (MIT, see .factory/skills/SOURCES.md) -->

1. Read the approved `docs/spec.md`, `docs/architecture.md` and ADRs. Look for prefactoring that makes later tickets easy; it goes first.
2. Draft **vertical slices**: each cuts a narrow but complete path through every layer, is verifiable on its own, and fits one fresh session (aim for a diff reviewable in about 15 minutes). Give each its **blocking edges**. Wide mechanical refactors use expand, migrate batches, contract instead.
3. For each ticket fill the agent-task fields: goal; spec section and acceptance tests covered; context files; files allowed to change; out of scope; new tests required; verification command; budget (sessions, model); stop conditions; evidence required.
4. Present the numbered list (title, blocked by, what it delivers) and ask: granularity right? edges right? merge or split anything? Iterate until the user approves.
5. Only after approval, create the issues in dependency order with `gh issue create --template agent-task.yml` (in the terminal panel for this account), label `ready` and `size:S|M|L`, and reference blockers as "Blocked by #N". Do not modify any parent issue.
