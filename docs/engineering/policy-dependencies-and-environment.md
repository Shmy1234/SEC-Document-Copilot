# Policy: dependencies, toolchains and environment

## Toolchains (online-first)
- Every repository has `.devcontainer/devcontainer.json` that installs exactly the toolchains its required release needs. Codespaces (free monthly quota on a personal account) or any devcontainer host is the primary development environment, per the master plan's online-first rule.
- CI installs the same toolchain versions. Local installs on the laptop are optional and never the only route.
- Toolchain versions are pinned in the manifest the language uses: `requires-python`, `engines.node`, `rust-toolchain.toml`, the `go`/`toolchain` lines in `go.mod`, `CMAKE_*_STANDARD` plus the compiler image.

## Dependencies
- No new runtime or dev dependency without approval in the ticket. The PR states why an existing dependency or the standard library is not enough.
- Exact pins in lockfiles (`requirements-dev.txt`, `package-lock.json`, `Cargo.lock`, `go.sum`); lockfiles are protected paths.
- Licenses must be compatible with the repository license (MIT, Apache-2.0, BSD and similar are allowed; GPL-family and non-commercial licenses need an ADR).
- Confirm every new package exists in its official registry, has a real maintainer and recent releases; reject near-miss names (package hallucination risk).
- Vulnerability scanning per language: `pip-audit`, `npm audit --omit=dev`, `cargo deny`, `govulncheck`.

## Environment variables
- Twelve-factor configuration: everything that varies between environments comes from environment variables. Nothing else reads the environment.
- `.env.example` lists every variable with a safe placeholder. `docs/environment.md` explains each one (required or optional, purpose, default).
- Real values live only in a local, git-ignored `.env` or in GitHub/Codespaces secrets. A tracked `.env` file fails the guard; secret-like strings in added lines fail the guard.
- The application builds one typed configuration object at startup and fails fast on missing or invalid values.
- `APP_ENV`, `LOG_LEVEL` and `RANDOM_SEED` exist in every project; `RANDOM_SEED` drives every random source so runs replay exactly.
