# Skill sources, pins and licences

| Factory skill | Origin | Pinned version | Change |
|---|---|---|---|
| `tdd` (+ tests.md, mocking.md) | github.com/mattpocock/skills `skills/engineering/tdd` | commit `9169c92c5e536f285f006f878095963b4afc675e` (2026-12-08) | unchanged |
| `diagnosing-bugs` | mattpocock/skills `skills/engineering/diagnosing-bugs` | same | unchanged (its optional `scripts/hitl-loop.template.sh` is not copied) |
| `implement` | mattpocock/skills `skills/engineering/implement` | same | rewritten for one GitHub issue per session, verify, PROGRESS.md, PR evidence |
| `code-review` | mattpocock/skills `skills/engineering/code-review` | same | default fixed point `main`; factory design and integrity checks added; optional Codex review |
| `to-spec` | mattpocock/skills `skills/engineering/to-spec` + addyosmani/agent-skills spec section list | same / not pinned (section names only) | writes `docs/spec.md` |
| `to-tickets` | mattpocock/skills `skills/engineering/to-tickets` | same | GitHub issues with the agent-task template |
| `factory-interview` | mattpocock/skills `grilling`, addyosmani/agent-skills `interview-me`, 23jmo/jmo-skills `interview` | grilling at `9169c92`; others not pinned (procedure ideas only) | local combination |

Verbatim upstream copies with the MIT licence text: `upstream/pocock/` (including `LICENSE`).
Both other sources are MIT per research report A; their text was not copied.

**Distribution:** `.factory/scripts/sync-templates.py` copies the chosen skills into a repository's `.claude/skills/`, with this file, so each repo carries its own licence notice and works when cloned alone.

**Updating:** change a pin only deliberately: diff the new upstream against `upstream/`, then re-apply local changes, then sync to repos as a reviewable diff.
