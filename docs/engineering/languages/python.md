# Python

Used by: Axiom, VitalShift, CatalogLift (primary); Onboard, Forkcache, FleetSim, SensorLake, Chronos, ChipForge, Rota (supporting).

## Toolchain
| Purpose | Tool | Setting |
|---|---|---|
| Runtime | CPython 3.11 (devcontainer and CI) | `requires-python = ">=3.11"` |
| Environment | `venv` + pinned `requirements-dev.txt` | exact `==` pins, refreshed deliberately |
| Format | `ruff format` | line length 100 |
| Lint | `ruff check` | `select = ["E","F","W","I","B","UP","C90","BLE","S","PT","SIM","RET","ARG","PL"]`, `max-complexity = 10`, per-file ignores `S101` and `PLR2004` for `tests/**` and `acceptance/**` only. Never select `D` (docstring) rules: code carries no docstrings. |
| Types | `mypy --strict` | over `src`, `tests`, `acceptance`, `scripts` |
| Tests | `pytest` | `xfail_strict = true` |
| Property tests | `hypothesis` | for every invariant and numeric routine |
| Coverage | `coverage.py` via `pytest --cov` | report, not a gate by itself |
| Mutation | `mutmut` | on core modules at milestone ends |

`verify` runs these when `pyproject.toml` exists. Layout: `src/<package>/`, `tests/`, `acceptance/`, a `py.typed` marker.

## Design idioms
- Interfaces are `typing.Protocol` classes owned by the consumer; concrete adapters live in an `adapters` or `infra` package.
- Value objects are `@dataclass(frozen=True, slots=True)`; closed sets are `enum.Enum`; unions of variants use `match` at one factory.
- Inject `Clock`, `random.Generator`/`numpy.random.Generator` and I/O ports through constructors. No module-level state, no `datetime.now()` in the core.
- Configuration: one typed settings object built from environment variables at startup; fail fast on missing values.
- Errors: a small exception hierarchy per package (`class AxiomError(Exception)`); never `except Exception` outside the process boundary; never bare `except`.
- Prefer pure functions and comprehensions; keep functions under 40 lines.
- Numerics: `numpy` with explicit dtypes; test extreme parameters with `-W error`.

## Avoid
Mutable default arguments, `from x import *`, `global`, `assert` for runtime validation, `print` for logging (use `logging` with structured fields), `type: ignore` and `noqa` (the guard flags them), docstrings and comments.

## Sources
PEP 8, PEP 484, PEP 544 (Protocols), PEP 621 (pyproject metadata); docs for ruff, mypy, pytest, hypothesis.
