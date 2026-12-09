---
name: architecture-review
description: "Review a design or a change against the system design checklist, SOLID at module level and the repo's dependency rules; decide whether an ADR is needed. Use before the first ticket of a component, for M/L tickets, and at milestone ends."
disable-model-invocation: true
---

Review the shape of the system, not individual lines.

1. **Load the intent.** Read `docs/context.md`, `docs/spec.md` (if it exists), `docs/architecture.md` and `docs/adr/`. State the component under review and its responsibility in one sentence.
2. **Map the actual structure.** List modules and their imports. Draw the dependency graph as a Mermaid diagram from real imports, not from the docs. Flag cycles and any arrow that points against the direction in `AGENTS.md`.
3. **Walk the checklist** in `docs/engineering/software-design.md` section 6: boundaries and contracts, data model, consistency and concurrency, failure modes, backpressure, determinism, observability, configuration, security, performance, evolution. For each item record: answered in docs (where), answered only in code, or unanswered.
4. **Module-level SOLID.** Does each module have one reason to change? Are ports owned by the core and implemented by adapters? Can a second implementation be added without editing the core?
5. **Fit to constraints.** Online-first, CPU-only, deterministic seeds, no paid services, labelled evidence. Any design that silently needs a GPU, a paid API or physical hardware is a blocker.
6. **ADR decision.** Name every hard-to-reverse choice in the change. Each one without an ADR becomes a required ADR in the review.
7. **Verdict.** `approve`, `approve with required ADRs`, or `redesign`, with the top three risks and the diagram. Write it to `artifacts/reviews/<date>-architecture-<component>.md`.
