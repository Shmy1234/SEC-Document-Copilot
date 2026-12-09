---
name: code-simplification
description: "Make working code smaller and clearer without changing behaviour, one refactoring at a time, on its own ticket. Use for refactor or cleanup tickets, or after an audit."
disable-model-invocation: true
---

Behaviour stays identical. If behaviour must change, stop: that is a feature or fix ticket.

1. **Preconditions.** A refactor ticket exists. `./verify --fast` is green. The code you will touch is covered by tests that exercise its behaviour; if not, add characterization tests first in a separate commit.
2. **Pick targets** from the ticket or audit, in this order of payoff: dead code, duplication, long functions, long parameter lists, needless abstraction (one implementation, no test double), defensive checks the types already rule out, deep nesting, primitive obsession.
3. **One refactoring per step,** named after the catalog in `docs/engineering/code-smells.md` (extract function, inline, move function, introduce parameter object, replace conditional with polymorphism, delete dead code). Run the tests after every step. Commit each green step.
4. **Prefer deletion** to addition. A simplification that adds more lines than it removes needs a reason in the PR.
5. **Do not** change public APIs, file layout beyond the ticket, formatting by hand, or tests' assertions. Test counts must not fall.
6. **Finish.** `./verify --full` green; PR body lists each refactoring with before/after size (lines, complexity) taken from tool output.
