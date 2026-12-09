# TypeScript

Used by: Onboard (primary); Axiom, FleetSim, DropQueue, VitalShift, Rota, CatalogLift, Chronos (supporting, mostly web UIs and SDKs).

## Toolchain
| Purpose | Tool | Setting |
|---|---|---|
| Runtime | Node.js LTS (devcontainer and CI) | `"engines": {"node": ">=22"}`, `"type": "module"` |
| Packages | npm with committed `package-lock.json` | `npm ci` only in CI |
| Format | Prettier | defaults, `printWidth` 100 |
| Lint | ESLint flat config + `typescript-eslint` `strictTypeChecked` | `complexity: ["error", 10]`, `max-lines-per-function: ["error", 40]`, `max-params: ["error", 4]`, `no-warning-comments` |
| Types | `tsc --noEmit` | `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitOverride`, `noFallthroughCasesInSwitch` |
| Tests | Vitest | unit and integration |
| Property tests | fast-check | invariants, parsers, reducers |
| End to end | Playwright | browser flows |
| Mutation | StrykerJS | core modules at milestone ends |

`package.json` scripts `verify` expects: `format:check`, `lint`, `typecheck`, `test`. A missing script shows as `skip`, so add all four with the first manifest.

## Design idioms
- Interfaces describe ports; adapters implement them; one composition root wires them.
- Model variants as discriminated unions with exhaustive `switch` and a `never` check.
- Parse untrusted input at the boundary with a schema library (for example zod) into branded or readonly types.
- `readonly` fields and arrays by default; no classes for plain data.
- Errors: typed result objects for expected failures, exceptions only for bugs and the process boundary.
- Inject clock and randomness; no `Date.now()` or `Math.random()` in core logic.

## Avoid
`any`, non-null assertions (`!`), `as` casts except at validated boundaries, default exports, enums (prefer union literals), `@ts-ignore`/`@ts-expect-error` and `eslint-disable` (the guard flags them), TSDoc and other comments.

## Sources
TypeScript handbook (strict options), typescript-eslint docs, Vitest, fast-check and Playwright docs.
