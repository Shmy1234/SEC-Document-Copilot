---
name: to-spec
description: "Turn an agreed conversation or interview result into docs/spec.md for this repository (no new interview). Use after factory-interview, or when asked to write the spec."
disable-model-invocation: true
---
<!-- Adapted from mattpocock/skills@9169c92 (MIT, see .factory/skills/SOURCES.md), with section list from addyosmani/agent-skills spec-driven-development (MIT). -->

Synthesize what has already been decided; do not interview. Unknowns go under Open questions.

1. Read `AGENTS.md`, `GLOSSARY.md` (if any) and ADRs; use the project's vocabulary.
2. Propose the **seams** where behaviour will be tested (prefer the highest, fewest seams) and confirm them with the user.
3. Write `docs/spec.md` with these sections:
   - **Problem** (user's perspective)
   - **Users and workflow** (concrete journey)
   - **Scope**: required core / first release / later
   - **Non-goals**
   - **Functional requirements** (numbered, testable)
   - **Nonfunctional requirements** and resource envelope (default 2 vCPU, 4 GB RAM, 10 GB disk, CPU only)
   - **Success criteria**: each maps to an acceptance test in `acceptance/` (name it)
   - **Research hypothesis and evaluation protocol** (if the project has one): hypothesis, baselines, metrics, seeds, repeats
   - **Testing decisions**: seams, what makes a good test here, prior art
   - **Open questions**
4. No file paths or code in the spec (they go in `docs/architecture.md` and the code), except a short schema or type shape that states a decision more precisely than prose.
5. Show the user the spec and the list of acceptance tests it implies. It is not approved until the user says so; record approval as a line at the top: `Status: approved <date>`.
