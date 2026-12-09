---
name: factory-interview
description: "Interview the user to settle the decisions behind a spec, plan or factory change. Use when requirements are unresolved, or the user says interview me / grill me."
---
<!-- Local skill combining: mattpocock/skills grilling (MIT), addyosmani/agent-skills interview-me (MIT), 23jmo/jmo-skills interview (MIT). See .factory/skills/SOURCES.md. -->

1. **Find facts yourself first.** Read the repo, `AGENTS.md`, `docs/`, the registry and decision log. Never ask the user something you can look up; use a read-only sub-agent for wider searches. Do not re-ask decisions already recorded as approved.
2. **State your hypothesis** of what the user wants in one sentence, with a confidence level.
3. **Ask a round** of 3-5 independent, non-obvious questions (use AskUserQuestion when available). Each question gives the trade-off in one or two lines and a recommended answer listed first, worded so accepting it is one click. Cover what materially changes the design: scope, risks, verification, interfaces, out of scope. A question that depends on another open question waits for a later round.
4. **Recompute the frontier** after each round. Stop when the frontier is empty, or when you could predict the user's next three answers. Cap at 5 rounds; if not converged, say so and list what remains open.
5. **Restate** the result as a short intent block (outcome, user, success criteria, constraints, out of scope) and require an explicit yes. "Sounds good" or "whatever you think" is not a yes for anything irreversible.
6. **Record** the decisions in the decision log (`.plans/decisions-and-risks.md` at the workspace level, or `docs/adr/` in a repo) and stop. The user chooses the next step.
