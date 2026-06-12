# Style Refactor Review Report

Code review findings for the style pipeline refactor (commit `3ee42ad` / `64d14e9`, "Centralize StyleProps and CSS helper types in style/type.ts") and the fixes applied during review. Test coverage for every finding: [Style Pipeline Test Plan](Style-Pipeline-Test-Plan). Design background: [Style System Refactor](Style-System-Refactor).

Overall: the refactor direction is sound - typed pipes pushing directly into `StyleBatch`, centralized `StyleProps` types, strict TypeScript for `core/`. The review found two type-level regressions, three behavior regressions, and several cleanups; all are fixed on the branch.

## Regressions found and fixed

| # | File | Finding | Fix |
|---|------|---------|-----|
| 1 | `style/type.ts` | `StyleType` flattened `Display/Flex/Grid` into one intersection: `display` collapsed to `never`, shared keys (`justify-content`) over-narrowed; `{ display: "flex" }` failed to typecheck | Restored `& (DisplayStyleType \| FlexStyleType \| GridStyleType)` union |
| 2 | `style/util.ts` | `NormalizePx` returned `NaN` instead of `null` for garbage input; leaked through `!== null` filters into `grid-template` arrays and `img-origin` tuples | Restored `NaN -> null` contract (see [NaN handling design](#nan-handling-design)) |
| 3 | `style/index.ts` | `as const as readonly StylePipelineFn[]` double-cast masked required-vs-optional prop mismatches in pipe signatures | Made all style props optional; single documented cast |
| 4 | `style/pipe/trans.ts` | `if (!transform) return;` / `if (!matches) return;` skipped the `transform-origin` block, which was independent in the original code; `{ "transform-origin": "10 20" }` without `transform` lost `img-origin` | Removed early returns; `matches` defaults to `[]` so flow always reaches the origin block |
| 5 | `style/post.ts` | Builtin-symbol `background-image` hit `return`, skipping `arc-image` processing in the same sheet | Deduplicated into `applyImageSource`; both images always processed |

## Cleanups

| File | Change |
|------|--------|
| `style/index.ts` | One-static-method `StyleSheet` class -> plain `transformStyle` function; fixed indentation |
| `style/pipe/grid.ts` | Extracted `parseGridTemplate` (was copy-pasted for columns/rows); replaced `(pos ?? NaN) + ...` and `pos!` non-null assertions with explicit null checks |
| `style/pipe/trans.ts` | Removed special-cased delay handling (`NormalizeTime` covers numbers); replaced dead `nativeKey` nested ternary with explicit branches - `translate-x`/`translate-y` now work on all components (previously dropped for non-Image) |
| `style/pipe/flex.ts` | `flex-flow` defaults to `row_nowrap` like the pre-refactor code (was silently skipped for unknown direction/wrap combos) |
| `style/pipe/text.ts` | Skip pushing font index `-1` for sizes not in the builtin list (e.g. fractional sizes surviving even-rounding) |
| `style/type.ts` | `` `${number}px` \| (string & {}) `` keeps template-literal IDE hints (bare `\| string` collapses the union); `IsNullish(value: unknown)`; removed unused `isFlexFlowMapKey` |

## NaN handling design

Settled across review iterations:

| Layer | Contract |
|-------|----------|
| `StyleBatch.push` | Central NaN gate: coerces `Number()` for Num and Color kinds; drops any scalar `NaN` value (also covers CSS-kind scalars: `img-scale`, `img-rotate`, `chart-scaleX/Y`). Cannot inspect numbers nested in CSS arrays (`grid-template`, `img-origin`, `grid-child`) |
| `style/util.ts` `Normalize*` | Every function maps nullish and `NaN` input to `null`, never returns `NaN`; shared guard `IsNullishOrNaN` in `type.ts` (typed `unknown` because `Number.isNaN` rejects `string \| number` under strict mode). Consumers outside the batch path (CSS composites, transition side-channel) rely on `!== null` |
| `style/color.ts` `colorTransform` | Returns `number` only; `NaN` for invalid input (batch Color gate drops it). Also fixed: malformed `rgb()` previously returned `Number("") === 0` - silently black |

Deliberate behavior change: `NormalizeTime(0)` returns `0` instead of `null` (old `!value` conflated falsy with invalid); callers use `?? 0`, so transition tuples are identical.

## Known gaps (not fixed, documented)

- `scroll-dir` is typed in `ScrollStyleType` but has no `NATIVE_STYLE_PROP_INTM` entry and no native handler - dead since the batch refactor. Wire to native or drop from the type.
- `NormalizeCoord` applies `excludeNegative` to numbers and parsed px/% strings, so `-10`, `"-10px"`, and `"-10%"` all return `null` while `NormalizePx` accepts negatives.
- `display` is pushed twice for grid layouts (once by `GridStyle` before `grid-template`, once by `DisplayStyle`); harmless duplicate, kept so layout is set before template.

## Review process lesson

The `transform-origin` regression (finding 4) survived the initial review. Cause: `if (cond) { ... }` -> `if (!cond) return` was pattern-matched as an equivalent guard-clause refactor without checking whether the original block was the last statement in the function. Checklist rule going forward: every early-return conversion requires verifying nothing follows the original block, and behavioral review should simulate inputs (e.g. "origin set, transform absent"), not just read the new code for internal consistency.

## Verification

- `yarn typecheck` (base + strict `core` project) green after every fix
- `prettier` applied to all edited files
- Unit-test coverage for each finding tracked in [Style Pipeline Test Plan](Style-Pipeline-Test-Plan) (regression anchors in `util.test.ts`, `grid.test.ts`, `trans.test.ts`, `post.test.ts`, `type.test.ts`)
