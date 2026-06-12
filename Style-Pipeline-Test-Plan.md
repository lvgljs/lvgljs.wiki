# Style Pipeline Test Plan

Test suites for the style refactor: centralized types in `src/render/react/core/style/type.ts`, direct `StyleBatch` pushes in pipe modules, `Normalize*` helpers in `util.ts`, strict core TypeScript (`src/render/react/core/tsconfig.json`), and the `transformStyle` pipeline in `index.ts`.

Related: [Style System Refactor](Style-System-Refactor), [Style Refactor Migration Checklist](Style-Refactor-Migration-Checklist). Editing rules: [Home - Plan conventions](Home#plan-conventions).

## Phases

`#` is display order only. **ID** is the stable slug; **Title** is the section heading and link text.

| # | ID | Title | Focus | Effort |
|---|-----|-------|-------|--------|
| 1 | `style-test-tooling` | [Tooling](#tooling) | Vitest, scripts, test helpers, export `transformStyle` | 0.5 d |
| 2 | `style-test-normalizers` | [Normalizers and batch](#normalizers-and-batch) | `util.test.ts`, `color.test.ts`, `batch.test.ts` | 0.5 d |
| 3 | `style-test-critical-pipes` | [Critical pipes](#critical-pipes) | grid, flex, trans, padding | 1 d |
| 4 | `style-test-remaining-pipes` | [Remaining pipes](#remaining-pipes) | one `*.test.ts` per pipe module | 1 d |
| 5 | `style-test-integration` | [Integration and types](#integration-and-types) | `transform.test.ts`, `post.test.ts`, `type.test.ts` | 0.5 d |
| 6 | `style-test-ci` | [CI gate](#ci-gate) | `yarn typecheck && yarn test:style` | 0.25 d |
| 7 | `style-test-visual` | [Visual smoke (optional)](#visual-smoke-optional) | extend `test/style/` demos | 0.5 d |

Phases 1-3 (~2 days) cover the highest-risk regressions. Full coverage ~4 days.

- [Tooling](#tooling)
- [Normalizers and batch](#normalizers-and-batch)
- [Critical pipes](#critical-pipes)
- [Remaining pipes](#remaining-pipes)
- [Integration and types](#integration-and-types)
- [CI gate](#ci-gate)
- [Visual smoke (optional)](#visual-smoke-optional)

---

## Goals

1. Normalizers (`NormalizePx`, `NormalizeCoord`, `NormalizeEnum`, `NormalizeTime`, `NormalizeOpacity`, `NormalizeScale`, `NormalizeDeg`, `NormalizeBoolean`) and `colorTransform` behave predictably for valid, missing, and invalid input.
2. Each pipe pushes the expected native prop ids and values, or skips when input is absent or invalid.
3. Full pipeline output (batch + transition side-channel) matches pre-refactor behavior for merged styles.
4. Public `StyleType` accepts flex, grid, and block layouts without union collapse.
5. Regressions from review stay covered:
   - `StyleType` display / `justify-content` union
   - `NormalizePx` returns `null` (not `NaN`) for garbage input
   - Grid template parsing (`auto`, `Nfr`, px; invalid tracks filtered)
   - Flex `flex-flow` default `row_nowrap`
   - Font index `-1` is never sent for non-builtin sizes
   - `PostProcessStyle` handles both `background-image` and `arc-image` (no early return)

## Current state

There are no unit tests under `src/render/react/core/style`. Root `package.json` has no TS test script. Strict checking exists via `yarn typecheck:react`. Visual demos live under `test/style/` and related folders but are manual only. `scripts/cli-test-runner.js` exists for runtime tests, but `test/runtime/` is empty and needs the lvgljs binary.

Recommended approach: add Node unit tests (Vitest) for pure TypeScript first; keep JSX demos as smoke tests; add runtime tests only where native LVGL behavior must be verified.

## Test layers

```mermaid
flowchart TB
  visual[Visual JSX demos - manual smoke]
  pipeline[transformStyle integration]
  pipes[Pipe modules per file]
  core[util color batch maps]
  visual --> pipeline
  pipeline --> pipes
  pipes --> core
```

Highest value first: normalizers and batch, then grid/flex/trans pipes, then full pipeline and post-process.

---

## Tooling

1. Add dev dependencies at repo root:
   ```bash
   yarn add -D vitest @vitest/coverage-v8
   ```
2. Add `vitest.config.ts` at repo root:
   - `test.environment: "node"`
   - `include: ["src/render/react/core/**/*.test.ts"]`
   - TypeScript via Vitest built-in support (no DOM needed)
3. Add scripts to root `package.json`:
   ```json
   "test:style": "vitest run src/render/react/core/style",
   "test:style:watch": "vitest src/render/react/core/style"
   ```
4. Add helpers at `src/render/react/core/style/__test__/helpers.ts`:
   - `emptyResult()` -> `{ batch: new StyleBatch(), transition: undefined }`
   - `batchToMap(batch)` -> `{ [nativeKey]: value }` for assertions (reverse `NATIVE_STYLE_PROP_INTM` by prop id)
   - Shared fixtures in `fixtures.ts`
5. Export `transformStyle` from `src/render/react/core/style/index.ts` for integration tests (or wire pipes in a test-only module).

---

## Normalizers and batch

### `util.test.ts`

Table-driven tests. Each function gets valid input, `null`/`undefined`, and invalid strings.

| Function | Notable cases |
|----------|---------------|
| `NormalizePx` | `12`, `"12px"`, `" -3.5px "`, `""`, `"foo"`, `"12%"` -> `null` |
| `NormalizeCoord` | `"auto"` -> `LV_SIZE_CONTENT`, `"50%"` -> `lv_pct(50)`, px, invalid |
| `NormalizeEnum` | known key, unknown key, `null`, with/without default |
| `NormalizeTime` | `200`, `"200ms"`, `"1.5s"`, `0`, `"bad"` |
| `NormalizeOpacity` | `0`, `0.5`, `1`, `1.5` -> `255`, `-1` -> `0`, `NaN` -> `null` |
| `NormalizeScale` | `1` -> `256`, `0.5` -> `128`, `NaN` -> `null` |
| `NormalizeDeg` | `90`, `"90deg"`, invalid -> `null` |
| `NormalizeBoolean` | `true`, `false`, `undefined` |

Regression anchors: every `Normalize*` function maps nullish and `NaN` input to `null`, never `NaN` (consumers outside the batch path rely on `!== null`). `colorTransform` returns `number` only (`NaN` for invalid input). `StyleBatch.push` drops `NaN` for scalar Num, Color, and CSS values as a defense-in-depth gate.

### `color.test.ts`

`colorTransform`: each builtin color key, `#RRGGBB`, `#RGB`, `rgb()`, invalid, `null`, `undefined` -> `null`.

### `batch.test.ts`

- `push(id, null)` and `push(id, undefined)` -> no entry, returns `true`
- `push(id, NaN)` for Num, Color, and scalar CSS kinds -> no entry (central NaN gate)
- Color kind coerces value via `Number()` like Num kind
- valid push -> keys/values length increases
- buffer overflow (small `maxBytes`) -> returns `false`, batch cleared

---

## Critical pipes

Shared pattern for every `pipe/*.test.ts`:

```ts
const result = emptyResult();
SomeStyle(inputStyle, result, compName);
expect(batchToMap(result.batch)).toEqual({ "expected-key": expectedValue });
```

### `grid.test.ts`

- `display: "grid"` without both templates -> no grid-template push
- `"1fr auto 100px"` / `"auto 2fr"` -> correct parsed arrays
- garbage track -> filtered via `NormalizePx` -> `null`
- `grid-child: true` without positions -> no push
- valid grid-child -> 6-tuple with align defaults

### `flex.test.ts`

- skip when not flex
- default `row_nowrap` for direction/wrap
- align fallbacks when wrap is `nowrap`
- `flex-grow` only when set

### `trans.test.ts`

- transition on `result.transition`, not in batch
- property list parsing, whitespace, aliases, typo hints
- `translate(10px, 20px)`, `translate-x`/`translate-y` on non-Image
- Image vs Chart scale/rotate routing
- `transform-origin` on Image with invalid px skipped
- `transform-origin` on Image WITHOUT `transform` (and with unparseable
  `transform`) still pushes img-origin - regression: early `return` on missing
  transform skipped the origin block

### `padding.test.ts`

- longhand keys
- shorthand `padding: number` -> all four sides
- shorthand `"10"`, `"10 20"`, `"10 20 30"`, `"10 20 30 40"` -> correct CSS side mapping

---

## Remaining pipes

| File | Focus |
|------|-------|
| `arc.test.ts` | width, color, rounded |
| `background.test.ts` | color, grad-color, grad-dir |
| `border.test.ts` | radius, width, color, side composites |
| `display.test.ts` | flex / grid / block |
| `pos.test.ts` | percent, auto, px, position |
| `scroll.test.ts` | overflow, snap, momentum; `scroll-dir` as `it.todo` until native key exists |
| `opacity.test.ts` | Image vs default opacity; Arc/Image-gated props |
| `misc.test.ts` | recolor gated on Image; style-transition-time |
| `text.test.ts` | even rounding, clamp, skip index `-1`, Text vs font-size-1 |
| `line.test.ts`, `shadow.test.ts`, `outline.test.ts` | happy path + absent keys |

---

## Integration and types

### `transform.test.ts`

Full `transformStyle(merged, compName)`:

- empty `{}` -> empty batch, no transition
- flex layout -> display + flex-flow + align props
- grid container + child -> grid-template, grid-align, grid-child
- transition + background-color -> batch color + transition side-channel
- array merge order matches `setStyle`

### `post.test.ts`

Mock `comp` and asset loaders:

- builtin symbol -> `setBackgroundImage(null, type, symbol)`
- local path -> `loadLocalAsset`
- remote url -> `fetchAssetBinary`
- both `background-image` and `arc-image` in one sheet -> both setters called
- array `styleSheet` merged like `setStyle`

### `type.test.ts`

Use `expectTypeOf` or compile-time `@ts-expect-error`:

```ts
expectTypeOf({ display: "flex", "justify-content": "flex-start" }).toMatchTypeOf<StyleType>();
expectTypeOf({ display: "grid", "justify-content": "start" }).toMatchTypeOf<StyleType>();
// @ts-expect-error flex justify-content on grid keyword
const bad: StyleType = { display: "flex", "justify-content": "start" };
```

Keep `yarn typecheck:react` as the primary type gate in CI.

---

## CI gate

```bash
yarn typecheck && yarn test:style
```

Optional: 80% coverage threshold on `src/render/react/core/style/`.

---

## Visual smoke (optional)

Run via `yarn bundle` and simulator; not automated until a screenshot harness exists.

Existing: `test/style/background`, border, shadow, text, transition, outline, size.

Add:

- `test/style/flex/index.jsx` - wrap, align-content, flex-grow
- `test/style/grid/index.jsx` - template + grid-child
- `test/style/opacity/index.jsx` - layered opacity
- `test/style/transform/index.jsx` - translate / scale / rotate

---

## File layout

```
src/render/react/core/style/
  __test__/
    helpers.ts
    fixtures.ts
  util.test.ts
  color.test.ts
  batch.test.ts
  post.test.ts
  transform.test.ts
  type.test.ts
  pipe/
    arc.test.ts
    background.test.ts
    ... (one file per pipe)
```

---

## Acceptance criteria

- [ ] `yarn test:style` passes locally and in CI
- [ ] `yarn typecheck:react` passes
- [ ] Every `Normalize*` function has null and invalid cases
- [ ] Grid, flex, trans, padding match pre-refactor behavior
- [ ] PostProcessStyle dual-image regression test passes
- [ ] StyleType union validated (flex vs grid `justify-content`)
- [ ] `scroll-dir` documented as untested until wired to native

## Out of scope

- Native LVGL pixel/rendering correctness
- `setStyle` reference-equality fast path
- Batch resize performance benchmarks
- Fuzzing CSS transform strings

## References

| Path | Role |
|------|------|
| `src/render/react/core/style/index.ts` | Pipeline entry, `setStyle`, `transformStyle` |
| `src/render/react/core/style/type.ts` | `StyleType`, `StyleProps`, runtime maps |
| `src/render/react/core/style_prop.ts` | `NATIVE_STYLE_PROP_INTM`, transition maps |
| `src/render/react/core/tsconfig.json` | Strict core TypeScript |
