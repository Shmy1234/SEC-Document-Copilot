# Software design reference

The standard every project follows from the first commit. Reviews and audits cite the section names below.

## 1. SOLID, as checks

| Principle | What it means here | How a reviewer checks it |
|---|---|---|
| Single responsibility | A module, class or function has one reason to change. | Describe the unit in one sentence without "and". Two unrelated callers changing it for different reasons is a violation. |
| Open/closed | New behaviour arrives as a new implementation of an existing interface, not as another branch in a central `switch`/`if` chain. | Adding a variant should touch one new file plus one registration line. Type-switches over a closed set of variants are allowed only at a single factory or parser. |
| Liskov substitution | Every implementation honours the full contract of its interface: same preconditions or weaker, same postconditions or stronger, same error behaviour. | Contract tests run once per implementation. No implementation throws "not supported" for a method of its interface. |
| Interface segregation | Interfaces are small and owned by the caller that needs them. | No consumer depends on methods it never calls. Prefer two 2-method interfaces to one 6-method one. |
| Dependency inversion | Core logic depends on abstractions it defines; infrastructure implements them. | Core modules import nothing from I/O, frameworks, databases, clocks or random sources. Concrete wiring happens in one composition root (`main`, app factory). |

## 2. Structure

- **Functional core, imperative shell.** Pure domain logic in the centre; I/O, time, randomness, network and storage at the edges behind interfaces (ports and adapters).
- **Dependency direction is one-way** and written in each repo's `AGENTS.md` (for example `api -> service -> domain`, never back). Cycles fail review.
- **Composition over inheritance.** Inheritance only for true "is-a" with substitutable behaviour; otherwise compose and delegate.
- **Make invalid states unrepresentable.** Use types (enums, sum types, newtypes, value objects) so impossible combinations do not compile or cannot be constructed.
- **Parse, don't validate.** Convert untrusted input into a typed domain value once, at the boundary; the core never re-checks raw input.
- **Explicit dependencies.** Pass collaborators in constructors or function parameters. No globals, singletons, service locators or hidden module state.
- **Immutability by default.** Mutate only local state or state owned by one component.
- **Law of Demeter.** Talk to direct collaborators, not to their internals (`a.b().c().d()` is a smell).
- **Rule of three before abstracting.** Duplicate twice, abstract on the third occurrence when the shared shape is clear. A wrong abstraction costs more than duplication.
- **YAGNI and KISS.** No speculative extension points, flags or layers without a current caller.

## 3. Size and complexity limits

Defaults for every language; a repo may tighten them, loosening needs an ADR.

| Measure | Limit |
|---|---|
| Function body | 40 lines |
| Parameters | 4 (group the rest into a value object) |
| Cyclomatic complexity | 10 per function |
| Nesting depth | 3 |
| File | 400 lines |
| Public surface of a module | as small as the callers need |

## 4. Naming and self-explanatory code

Code carries no comments or docstrings (engineering policy, rule 2). Intent is expressed by:

- Names that state purpose and unit: `timeout_ms`, `reserve_seat`, `is_expired`. No abbreviations beyond well-known ones (`id`, `url`, `db`).
- Small functions whose names read as the steps of the algorithm.
- Types that encode meaning (`OrderId`, `Price`, not `str`, `float`).
- Tests that read as specifications: `test_reservation_is_idempotent_for_same_key`.
- Explanations of *why* (algorithms, trade-offs, rejected alternatives) live in `docs/` and ADRs, linked from the PR.

## 5. Errors

- Fail fast at boundaries with typed errors; never swallow exceptions or ignore returned errors.
- One error model per layer: domain errors are part of the domain's API; infrastructure errors are translated at the adapter.
- No catch-all handlers except at the process boundary, where they log with context and exit or return a 5xx.
- Retries only for operations proven idempotent, with bounded attempts, exponential backoff and jitter.

## 6. System design checklist

Answer each item in `docs/architecture.md` before the first implementation ticket of a component.

1. **Boundaries and contracts.** Components, their APIs (request/response schemas, errors, versioning) and who owns each piece of state.
2. **Data model.** Entities, invariants, keys, consistency requirements, retention.
3. **Consistency and concurrency.** Transactions and isolation level, idempotency keys, ordering guarantees, conflict resolution.
4. **Failure modes.** What happens on timeout, crash, partial write, duplicate delivery, clock skew, full disk. Timeouts on every remote call.
5. **Backpressure and limits.** Queue bounds, rate limits, payload size limits, pagination.
6. **Determinism.** Clock, randomness and I/O injected so tests and simulations replay exactly from a seed.
7. **Observability.** Structured logs with correlation IDs, metrics for rate/errors/duration, traces at component boundaries. Logs never contain secrets or personal data.
8. **Configuration.** Twelve-factor: all deploy-varying settings from environment variables listed in `.env.example`, validated at startup into a typed config object.
9. **Security.** Least privilege, input validation at the boundary, parameterized queries, dependency and secret scanning, no secrets in code or logs.
10. **Performance.** State the target, measure a baseline before optimizing, keep benchmark scripts reproducible, report distributions not single numbers.
11. **Evolution.** Versioned APIs and schemas, forward-only migrations, feature work behind interfaces not flags.

## 7. When to write an ADR

Write `docs/adr/NNNN-title.md` when a choice is hard to reverse, affects more than one module, adds a dependency or runtime, loosens a limit in section 3, or rejects an obvious alternative. Record context, decision, alternatives and consequences.

## Sources

- Robert C. Martin, *Agile Software Development: Principles, Patterns, and Practices* (2002) and *Clean Architecture* (2017).
- Alistair Cockburn, "Hexagonal Architecture" (2005).
- Gary Bernhardt, "Boundaries" (2012), functional core, imperative shell.
- Alexis King, "Parse, don't validate" (2019).
- Martin Kleppmann, *Designing Data-Intensive Applications* (2017).
- Adam Wiggins, "The Twelve-Factor App" (12factor.net).
- Michael Nygard, "Documenting Architecture Decisions" (2011).
