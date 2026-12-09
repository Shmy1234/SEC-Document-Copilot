# Code smells reference

A smell is a signal, not a verdict. Each entry gives the signal, why it hurts and the usual refactoring (names from Fowler, *Refactoring*, 2nd ed., 2018). Audits cite entries by their heading.

## Classic smells

| Smell | Signal | Usual refactoring |
|---|---|---|
| Mysterious name | A reader needs the body to know what something does. | Rename; extract function with a purpose name. |
| Duplicated code | The same shape in two or more places, changed together. | Extract function; pull up; replace with a shared value object. |
| Long function | Over the 40-line limit, or several levels of abstraction in one body. | Extract function; decompose conditional; replace temp with query. |
| Long parameter list | More than 4 parameters, or the same group passed around. | Introduce parameter object; preserve whole object. |
| Global or mutable shared data | State reachable from anywhere; changes from many places. | Encapsulate variable; pass explicitly; make immutable. |
| Divergent change | One module changes for several unrelated reasons. | Split by responsibility (single responsibility). |
| Shotgun surgery | One change needs edits across many modules. | Move function or field to gather the behaviour. |
| Feature envy | A function uses another object's data more than its own. | Move function to the data it uses. |
| Data clumps | The same fields travel together. | Extract class or value object. |
| Primitive obsession | Strings and numbers stand in for domain concepts (IDs, money, units). | Replace primitive with value object or newtype. |
| Repeated switches | The same `switch`/`if` chain on a type tag in several places. | Replace conditional with polymorphism; one factory owns the mapping. |
| Speculative generality | Hooks, parameters or layers with no current caller. | Inline; remove dead parameters (YAGNI). |
| Temporary field | A field set only in some code paths. | Extract class; pass as parameter. |
| Message chains | `a.b().c().d()` | Hide delegate; move behaviour closer to the data. |
| Middle man | A class that only forwards calls. | Remove middle man; inline. |
| Large class | Many fields and methods with weak cohesion. | Extract class by responsibility. |
| Refused bequest | A subclass ignores or overrides away parent behaviour. | Replace inheritance with delegation. |
| Comments | Code needs a comment to be understood. | Rename, extract function, introduce explaining variable; move rationale to `docs/`. |
| Dead code | Unreachable or unused functions, parameters, branches, flags. | Delete. Version control remembers. |
| Magic values | Unnamed literals with meaning. | Named constant or configuration. |

## Smells common in AI-generated code

Evidence and sources: `ai-code-quality-research.md`. Watch for these in every review of agent output.

| Smell | Signal | Response |
|---|---|---|
| Hallucinated API or package | Calls a function, flag or package that does not exist or has a different signature. | Build and type-check must pass; new dependencies need approval and a registry check. |
| Defensive bloat | Null checks, try/except and fallbacks for cases the types already exclude. | Delete; trust the types; validate once at the boundary. |
| Silent failure | `except: pass`, ignored error returns, broad catch that logs and continues. | Propagate a typed error; the guard flags suppressions. |
| Test weakening | Assertions loosened, tests skipped or deleted, expected values copied from output. | The guard flags skips and falling test counts; review every assertion change. |
| Tautological or over-mocked tests | Tests that mock the unit under test or assert what the mock returns. | Test behaviour through public interfaces; use fakes, not mocks, for owned collaborators. |
| Copy-paste variants | Near-identical functions differing in one literal. | Parameterize; extract shared function. |
| Needless abstraction | Interfaces with one implementation and no test double need, factories for one type. | Inline until a second implementation exists. |
| Inconsistent conventions | Mixed error styles, naming, logging or layering within one repo. | Follow the repo's existing pattern; record exceptions in an ADR. |
| Plausible but wrong numerics | Formula correct in textbooks but unstable (overflow, cancellation). | Property tests over extreme inputs with warnings as errors. |
| Placeholder logic | `TODO`, stub returns, hard-coded fixture data in production paths. | Not mergeable; implement or remove. |
| Unrequested scope | Files, features or dependencies the ticket did not ask for. | Revert to the ticket's scope. |

## Review order

1. Correctness and contract (does it do what the spec and acceptance tests say).
2. Tests (do they fail without the change; do they test behaviour).
3. Design (SOLID, dependency direction, smells above).
4. Simplicity (could it be smaller).
5. Style is the formatter's job, not the reviewer's.
