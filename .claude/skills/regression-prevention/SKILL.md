---
name: regression-prevention
description: "Turn every bug, review finding or benchmark slowdown into a permanent automated check so the same class of problem cannot return. Use after a bug is found, a review catches a defect, or performance drops."
disable-model-invocation: true
---

Fixing the instance is not enough; close the class.

1. **Reproduce first.** Write a test that fails on the current code and names the behaviour (`test_overdamped_branch_stays_finite_for_large_time`). Commit it red only on the bug branch, then fix.
2. **Find the root cause** with the `diagnosing-bugs` skill. State it in one sentence in the PR: the wrong assumption, not the symptom.
3. **Generalize the test.** If the bug came from an input class (extreme values, empty input, duplicates, reordering, concurrency), add a property-based or fuzz test over that class, not only the single example.
4. **Pick the cheapest permanent guard,** in this order: a type that makes the bad state unrepresentable; a lint rule or compiler flag; a guard check in `scripts/guard.py`; a property test; a review checklist line. Changes to shared tooling are protected changes.
5. **Benchmarks.** For a slowdown, record the baseline and the regression with the same command and repeats, fix it, and add the benchmark to the smoke set with a stated noise band.
6. **Record the lesson.** One line in `AGENTS.md` under "Lessons" only if an agent could repeat the mistake; otherwise in `PROGRESS.md`. Prune lessons that a check now enforces.
