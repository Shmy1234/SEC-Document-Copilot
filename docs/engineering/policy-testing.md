# Policy: testing and verification

1. **Layers.** Unit tests for pure logic, integration tests against real dependencies (real PostgreSQL, real files, real processes), end-to-end tests of the user workflow, acceptance tests owned by the human in `acceptance/`.
2. **Specialized tests where the domain needs them:** property-based tests for invariants and numerics, fuzzing for parsers and decoders, concurrency tests under the race detector or ThreadSanitizer, deterministic fault injection with seeds, accessibility checks for UIs, evaluation regression tests for ML and research code.
3. **Test quality.** Tests use public interfaces, fail without the change they cover, use fakes for owned collaborators and mocks only at system boundaries. No sleeps; inject a clock. Every flaky test is a bug ticket, not a retry.
4. **Mutation testing** on core modules at each milestone end; surviving mutants become tests or are explained in the milestone report.
5. **Independent verification.** The agent that wrote the code does not verify it. A separate session runs `./verify --full`, the acceptance tests and the claims in the PR, using the `independent-verification` skill.
6. **Regressions.** Every bug gets a reproducing test before the fix (`regression-prevention` skill). Benchmarks keep a baseline in `artifacts/` and the factory's `reports/benchmarks/`; a slowdown beyond the stated noise band fails review.
7. **Evidence.** `./verify --full` writes logs, JUnit XML and the environment to `artifacts/verify/<timestamp>/`; CI uploads them. PR bodies quote the summary, never paraphrase it.
