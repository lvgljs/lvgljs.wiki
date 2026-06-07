# Style System Refactor

Route **all** style properties through a numeric batch channel (`StylePropBatch`: `[[propId, valueObj], ...]`). TypeScript normalizes CSS; C++ reads typed value objects and calls `lv_style_set_prop` or existing `CompSet*` handlers.

**Hybrid transitional period** ([Batch bridge](#batch-bridge) through [Handler pipe migration](#handler-pipe-migration)): `index.ts` passes **`payload = { batch, styles: result, transition? }`** as the sole style object to `nativeSetStyle` (3-arg binding); C++ reads `payload.batch`, `payload.styles`, and `payload.transition` without Symbol atoms. Unmigrated pipes still write string keys on **`result`** (shipped as `payload.styles`) for the legacy `StyleManager::styles` loop. **`trans.ts`** still stages transition on **`result[STYLE_PROP_TRANSITION]`** (`Symbol.for("lvgljs.stylePropTransition")`); `index.ts` copies it to **`payload.transition`**. [Batch-only native API](#batch-only-native-api) drops `payload.styles`, the transition Symbol, and string dispatch.

**Goal:** remove `StyleManager::styles` (`std::unordered_map<std::string, CompSetStyle*>`).

**Goal:** replace the hand-maintained `transitionProperty` map in `trans.ts` with generated **`TRANSITION_PROP`** / **`ResolveTransitionProperties()`**. Full **`trans.ts`** scope: [Transition-property improvements](#transition-property-improvements).

**Constraint:** keep legacy string dispatch until every pipe migrates. Add batch alongside; delete string path only in [Batch-only native API](#batch-only-native-api).

Editing rules: [Home - Plan conventions](Home#plan-conventions) (no Changes section; no ghost references to removed items).

## Phases

`#` is display order only. **ID** is the stable checklist slug; **Title** is the section heading and link text. Use `[Title](#title-slug)` where the slug matches VS Code / GitHub rules (e.g. `[Batch bridge](#batch-bridge)`). Renumber rows when phases are inserted or removed.

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `style-prerequisites` | [Style prerequisites](#style-prerequisites) | Manifest, codegen, `LV_STYLE_CSS_*` extend, CI gate | Done |
| 2 | `style-batch-bridge` | [Batch bridge](#batch-bridge) | `prop.ts` batch API + C++ batch in `style.cpp` + payload `nativeSetStyle` | Done |
| 3 | `style-native-pipes` | [Native pipe migration](#native-pipe-migration) | Native-route pipes -> `Process*Prop` / batch | Not started |
| 4 | `style-handler-pipes` | [Handler pipe migration](#handler-pipe-migration) | Handler-route pipes -> `Process*Prop` / batch | Not started |
| 5 | `style-transition-property-improve` | [Transition-property improvements](#transition-property-improvements) | **`trans.ts`**: side channel, transform batch, timing wire, smoke | Partial |
| 6 | `style-batch-only` | [Batch-only native API](#batch-only-native-api) | Drop string dispatch and Symbol side channels | Partial |
| 7 | `style-optional-cleanup` | [Optional cleanup](#optional-cleanup) | Typo-map shrink, [Per-component style applicability](#per-component-style-applicability-future) | Not started |

Phases are additive until [Batch-only native API](#batch-only-native-api).

---

## Current status

**[Style prerequisites](#style-prerequisites)** and **[Batch bridge](#batch-bridge)** are complete (infra only - no pipe E2E in those phases). **No pipe returns batch arrays yet** (batch is always `[]` at runtime because pipes return `result`, not `StylePropBatch`). All **16** pipes still use legacy `util.ts` `Process*` helpers. **Next:** [Native pipe migration](#native-pipe-migration) - fix [pipe return contract](#pipe-return-contract), then migrate `padding.ts` first.

Verify from repo root:

```powershell
yarn run gen:all:check
python scripts/style_migration_check.py
python scripts/style_migration_check.py --native
python scripts/style_migration_check.py --handler
```

| Metric | Value |
|--------|-------|
| `LvStyleProp` count | 123 symbols (native + virtual `LV_STYLE_CSS_*` from `lv_conf.cpp`) |
| `STYLE_PROP` | 72 entries (62 native keys + 10 handler groups) |
| `TRANSITION_PROP` | 106 canonical tokens + **`ResolveTransitionProperties()`** |
| `TRANSITION_TYPO_HINTS` | 15 mis-written transition tokens (console hint only) |
| `PROP_VALUE_KIND` | TS-only kind map (includes ptr props not yet in pipes) |
| `lv_conf.ts` exports | 289 constants in 25 sections |
| `style_keys` maps | 12 generated files under `src/render/react/core/style_keys/` |
| Explicit `result["key"]` writes | **22 / 83** manifest keys (`style_migration_check.py` - quoted literals only) |
| Legacy `util.ts` `Process*` in pipes | **16 / 16** pipes still import legacy helpers (`pos.ts`, `background.ts`, ...) |
| `Process*Prop` in pipes | **0 / 16** pipes use batch API from `prop.ts` |
| Native-route dual-path | **15** keys fail `style_migration_check.py --native` |
| Handler-route dual-path | **8** keys fail `style_migration_check.py --handler` |
| Batch at runtime | **0** pipes return batch arrays; `apply_style_props_batch` runs on `[]` |
| C++ batch | `style.cpp`: `NativeStyleInit`, `apply_style_props_batch` - 9 CSS handlers; batch from `payload.batch` |
| C++ transition | `comp.cpp`: reads `payload.transition` -> `setTransition` |
| Bootstrap | `render_bootstrap.cpp`: `NativeStyleInit` after `lvgljs_style_css_prop_init` / `Native_lv_conf_Init` |
| `index.ts` | `payload = { batch, styles: result, transition? }`; `nativeSetStyle(payload, styleType, isInit)` |
| `trans.ts` transition ids | Legacy 84-key `transitionProperty` map with stripped ordinals (codegen resolver not wired yet) |

**CI gate:** `yarn run gen:all:check` (orchestrated by `scripts/codegen.py --check`). Codegen validators pass; **full gate currently fails** on `tsc --noEmit` (`Disposable` / `AsyncDisposable` missing in `@txikijs/types` - fix `tsconfig` `lib` or pin types before claiming green).

After manifest or `lv_conf` changes:

```powershell
yarn run gen:all
```

### Dual-path keys still on legacy `result[...]`

| Route | Keys (pipe) |
|-------|-------------|
| native (15) | `opacity`, `img-opacity`, `background-opacity`, `border-opacity`, `outline-opacity`, `recolor-opacity`, `shadow-opacity`, `arc-opacity` (`opacity.ts`); `flex-flow`, `justify-content`, `align-items`, `align-content`, `flex-grow` (`flex.ts`); `line-rounded` (`line.ts`); `style-transition-time` (`misc.ts`) |
| handler (8) | `display` (`display.ts`, `grid.ts`); `font-size`, `font-size-1` (`text.ts`); `grid-template`, `grid-align`, `grid-child` (`grid.ts`); `img-origin` (`trans.ts`) |

---

## Current vs target

### Current (hybrid)

```
CSS -> TS pipeline
  -> batch: [[propId, valueObj], ...]   // collected from pipe return values; empty until pipes migrate
  -> result["padding-top"], ...         // legacy string keys via result + util.ts Process* (all pipes today)
  -> result[STYLE_PROP_TRANSITION]      // trans.ts only (TS Symbol; copied to payload.transition)
  -> payload = { batch, styles: result, transition? }
  -> nativeSetStyle(payload, styleType, isInit)
       comp.cpp legacy string-key loop on payload.styles
       apply_style_props_batch(ctx, instance, style, payload.batch, type)
       setTransition(ctx, payload.transition, ...) when payload.transition is an array
  -> post.ts                            -> setBackgroundImage / setArcImage (async)
```

String dispatch: `JS_GetOwnPropertyNames(payload.styles)` -> `StyleManager::styles[key]` -> `CompSet*`.

During migration, migrated pipes **return** batch arrays and stop writing migrated keys to `result` (including via `util.ts` helpers) until `style_migration_check.py` is green for that key.

**`nativeSetStyle` signatures:**

| Stage | TS call | C++ args (`WRAPPED_JS_SETSTYLE`) |
|-------|---------|----------------------------------|
| Hybrid (now) | `nativeSetStyle({ batch, styles: result, transition? }, styleType, isInit)` in `index.ts` | `(payload, type, isInit)` - legacy loop reads `payload.styles`, batch reads `payload.batch`, transition reads `payload.transition` |
| Batch-only target | `nativeSetStyle({ batch, transition? }, styleType, isInit)` - drop `styles` key | same **3**-arg binding; skip legacy loop when `payload.styles` absent |

**`StylePayload`** type in **`lvgljs.d.ts`**. Batch-only drops `payload.styles` and the transition Symbol; `trans.ts` writes `payload.transition` directly (or `index.ts` builds it without Symbol).

### Target

```
CSS -> TS pipeline
  -> batch: [[propId, valueObj], ...]
  -> payload.transition?: [count, props[], duration, funcIndex, delay]
  -> nativeSetStyle({ batch, transition? }, styleType, isInit)
  -> apply_style_props_batch(ctx, instance, style, payload.batch, type)
       per entry: parse_style_value -> switch (tag)
         Css   -> g_css_prop_handlers[prop](instance, style, ctx, css)  // 9 CompSet*; not transition
         Num   -> lv_style_set_prop(..., { num })
         Color -> lv_style_set_prop(..., { color })
         Ptr   -> lv_style_set_prop(..., { ptr })
  -> setTransition(ctx, transition, ...)
```

**[Batch-only native API](#batch-only-native-api):** drop `payload.styles`, `StyleManager::styles`, and `STYLE_PROP_TRANSITION` Symbol. `nativeSetStyle({ batch, transition? }, styleType, isInit)` - **3** fixed args (`payload.transition` omitted when absent).

**Apply order in `comp.cpp::setStyle`:** legacy `StyleManager::styles` loop on `payload.styles` (until batch-only), then `apply_style_props_batch(payload.batch)`, then `setTransition` when `payload.transition` is an array. **`PostProcessStyle`** in `index.ts` runs after `nativeSetStyle` (async images unchanged). Legacy `result["transition"]` string dispatch is disabled (`#if 0` in `comp.cpp`).

**Style attach:** batch runs on every `setStyle` call; `lv_obj_add_style` only when style slot is new (`is_new` in `comp.cpp`).

---

## Glossary

| Term | Meaning |
|------|---------|
| `STYLE_PROP` | CSS key or handler group name -> numeric prop id |
| `LvStyleProp` | Native `LV_STYLE_*` + virtual `LV_STYLE_CSS_*` |
| `CompSet*` | C++ handler mutating `lv_style_t` or `lv_obj_t` |
| `route: "native"` | Batch `{ num \| color \| ptr }` -> `lv_style_set_prop` |
| `route: "handler"` | Batch `{ css }` via `LV_STYLE_CSS_*` |
| `css_handler_groups` | Group name -> `LV_STYLE_CSS_*` + legacy string keys |
| `StylePayload` | `nativeSetStyle` arg 0: `{ batch, styles?, transition? }` - hybrid includes `styles`; batch-only is `{ batch, transition? }` |

---

## Codegen

| File | Role |
|------|------|
| `scripts/style_prop_manifest.json` | Source of truth |
| `scripts/style_prop_gen.py` | Emits `lv_style_prop.ts` + `style_prop_helpers.ts` |
| `scripts/style_prop_validate.py` | Manifest coverage + stale check for both style_prop outputs |
| `scripts/style_keys_manifest.json` | Enum map source of truth |
| `scripts/style_keys_gen.py` / `style_keys_validate.py` | Enum maps under `style_keys/` (12 maps) |
| `scripts/lv_conf_gen.py` | LVGL constants -> `lv_conf.ts` / `lv_conf.cpp` |
| `scripts/event_map_gen.py` | Event name -> id map |
| `scripts/style_migration_check.py` | Pipe migration progress / dual-path guards |
| `scripts/normalize_markdown.py` | Enforce ASCII `-` instead of em/en dashes in `doc/**/*.md`, `src/**/*.md`, and comments in `src/**/*.{ts,cpp,h,hpp}` |
| `src/render/react/core/lv_style_prop.ts` | Generated - do not edit |

**yarn scripts** (`package.json`)

| Script | Purpose |
|--------|---------|
| `yarn run gen:all` | Regenerate all outputs (writes files) |
| `yarn run gen:all:check` | CI gate: codegen validators + `normalize_markdown.py --check` (no writes) |
| `yarn run bundle` | Bundle demo/test JSX via `build.js` |
| `yarn run typecheck` | `tsc --noEmit` (also run by `codegen.py`) |

**`gen:all:check` steps** (via `scripts/codegen.py --check`): `lv_conf_gen`, `style_prop_validate`, `style_keys_validate`, `enum_alias_gen`, `style_migration_check`, `normalize_markdown`.

**`gen:all` write steps** (additional): `style_prop_gen`, `style_keys_gen`, `enum_alias_gen` (no `--check`), plus normalize.

Coverage: gen verifies every `StyleManager::styles` key appears in manifest (+ `transition`).

---

## Value schema

```typescript
interface StylePropValueCSSMap {
  readonly [key: string]: StylePropValueCSS;
}

type StylePropValueCSS =
  | string | number | boolean
  | readonly StylePropValueCSS[]
  | StylePropValueCSSMap;

type StylePropValue =
  | { num: number }
  | { color: number }
  | { ptr: bigint }
  | { css: StylePropValueCSS };

type StylePropEntry = [prop: LvStylePropId, value: StylePropValue];
type StylePropBatch = StylePropEntry[];
```

**C++ does not mirror `PROP_VALUE_KIND`.** Infer tag from value object keys: `{ css }` dispatches to `g_css_prop_handlers`; otherwise `{ num | color | ptr }` -> `lv_style_set_prop`.

**Malformed values:** if multiple of `num` / `color` / `ptr` / `css` are set, C++ uses fixed precedence: `css` first, then `num`, `color`, `ptr`.

### Batch invariants (`prop.ts`)

| Rule | Behavior |
|------|----------|
| Upsert | Same `propId` twice -> replace prior entry (last wins) |
| Skip invalid | Normalization returns null -> do not append |
| Dev guard | Set `globalThis.__LVGLJS_STYLE_BATCH_DEBUG__` to throw on batch + legacy key for same manifest css name |

### Pointer props (not in `STYLE_PROP` yet)

Grid dsc arrays, `LV_STYLE_TRANSITION`, fonts, bg/arc images - see manifest `ptr_props`. Images stay on `post.ts` through [Batch-only native API](#batch-only-native-api).

---

## TypeScript API (`prop.ts`)

**Low-level (pipes should not call):** `StyleAppendPropNum`, `StyleAppendPropColor`, `StyleAppendPropPtr`, `StyleAppendPropCss`

**Pipe-facing:** `ProcessPxProp`, `ProcessCoordProp`, `ProcessEnumProp`, `ProcessColorProp`, `ProcessOpacityProp`, `ProcessScaleProp`, `ProcessDegProp`, `ProcessTimeProp`, `ProcessBooleanProp`, `ProcessCssProp`

`ProcessCoordProp` replaces `ProcessPx` / `ProcessPxOrPercent` in pipes (uses `NormalizeCoord` from `util.ts`).

Enum string maps live in `src/render/react/core/style_keys/` (import from `../../style_keys` in pipes).

---

## Handler batch (9 groups in `STYLE_PROP`)

| Batch key | `{ css: - }` | Update semantics |
|-----------|--------------|------------------|
| `display` | `"flex" \| "grid" \| ...` | full |
| `position` | `"absolute" \| "fixed"` | full |
| `scroll` | partial `{ overflow?, momentum?, snapX?, snapY?, snapable?, dir? }` | per-field |
| `font-size` | font index | full |
| `text-overflow` | enum | full |
| `grid-layout` | `{ columns, rows, columnAlign, rowAlign }` | **full snapshot** |
| `grid-cell` | 6-tuple | full |
| `img-transform` | partial `{ scale?, rotate?, pivot? }` | per-field |
| `chart-zoom` | `{ x, y }` | pair together |

Legacy per-field keys (`overflow`, `grid-template`, -) are **not** `STYLE_PROP` entries; pipes collapse them in [Handler pipe migration](#handler-pipe-migration).

---

**`trans.ts`** (transform CSS, `transition-property`, handler transform keys): see [Transition-property improvements](#transition-property-improvements).

---

## Component-aware routing

| Pipe | Behavior |
|------|----------|
| `opacity.ts` | Image -> `STYLE_PROP["img-opacity"]`, else `opacity` |
| `trans.ts` | Image `scale` / `rotate` -> img-transform; Chart `scaleX` / `scaleY` -> chart-zoom; see [Transition-property improvements](#transition-property-improvements) |
| `flex.ts` | Native flex props only when `display === "flex"` |

---


## Style prerequisites
| Deliverable | Status |
|-------------|--------|
| `scripts/style_prop_manifest.json` (+ `transition_typo_hints`, `transition_only`) | Done |
| `scripts/style_prop_gen.py` + `style_prop_validate.py` | Done |
| Generated `src/render/react/core/lv_style_prop.ts` (`TRANSITION_TYPO_HINTS`, `TRANSITION_PROP`, `STYLE_PROP`, `PROP_VALUE_KIND`) | Done |
| Generated `src/render/react/core/style_prop_helpers.ts` (`HintMiswrittenTransitionProp`, `HintUnknownTransitionProp`, **`ResolveTransitionProperties`**) | Done |
| `src/render/react/core/style/pipe/trans.ts` - **`ResolveTransitionProperties(style)`** (no hand `transitionProperty` map) | Pending - owned by [Transition-property improvements](#transition-property-improvements) |
| `lv_conf_manifest.json` - `lv_style_prop_meta` symbols (`LV_STYLE_PROP_*` flags) | Done |
| `scripts/codegen.py` - `gen:all` / `gen:all:check` | Done |
| `style_migration_check.py` in `gen:all:check` | Done |
| `lv_style_prop_extend.h` / `.cpp` (virtual `LV_STYLE_CSS_*`) | Done |
| `yarn run gen:all:check` green | Blocked - codegen validators pass; `tsc --noEmit` fails on `@txikijs/types` `Disposable` |


## Batch bridge

**Done.** TypeScript batch API and C++ dispatch + payload `nativeSetStyle` wiring complete. **No pipe E2E in this phase** - batch is empty at runtime until [Native pipe migration](#native-pipe-migration). Batch code is in **`style.cpp` only** (no `style_batch.cpp`). **`style.hpp`** exports `NativeStyleInit` + `apply_style_props_batch`.

Implement the batch bridge in TypeScript (`prop.ts`, `index.ts`) and C++ (`style.cpp` only). Transition is applied in **`comp.cpp::setStyle`** from **`payload.transition`** (after `apply_style_props_batch`).

**Wiring:** `WRAPPED_JS_SETSTYLE` passes three args: `(payload, styleType, isInit)`. C++ unpacks `payload.batch`, `payload.old`, and `payload.transition`. C++ does not read batch or transition from Symbols or atoms on `result`.

**Bootstrap init** (`render_bootstrap.cpp`): after `lvgljs_style_css_prop_init()` and `Native_lv_conf_Init(ctx, obj)`, call `NativeStyleInit(ctx)` so `LV_STYLE_CSS_*` ids exist before `g_css_prop_handlers` is populated.

### TypeScript (`prop.ts`, `index.ts`)

| Deliverable | Status |
|-------------|--------|
| `src/render/react/core/style/prop.ts` - `StylePipelineFn`, value types, `StyleAppendProp*`, all `Process*Prop`, `ProcessCssProp`, `CompactStylePropBatch` | Done |
| `NormalizeCoord` in `util.ts` (auto / % / px for batch path) | Done |
| `index.ts`: `StyleSheet.transform` collects pipe batch entries; `CompactStylePropBatch`; `nativeSetStyle({ batch, transition?, old }, styleType, isInit)` | Done |
| `yarn run bundle` + `yarn run gen:all:check` | Done (API only; **no pipe wiring or E2E** in this phase) |

Handler group keys in generated `STYLE_PROP` (`display`, `position`, `scroll`, `grid-layout`, `grid-cell`, `font-size`, `text-overflow`, `img-transform`, `chart-zoom`; `transition` id remains in manifest but **pipes use `payload.transition`**, not batch) come from [Style prerequisites](#style-prerequisites) codegen, not pipe migration.

Pipe-facing API reference: [TypeScript API (`prop.ts`)](#typescript-api-propts).

### C++ (`style.cpp`)

| Deliverable | Status |
|-------------|--------|
| Batch bridge in **`style.cpp`** (no separate `style_batch.cpp`) | Done |
| **`style.hpp`** - `NativeStyleInit`, `apply_style_props_batch(ctx, instance, style, batch, style_type)` | Done |
| CSS handler dispatch: `g_css_prop_handlers` maps 9 `LV_STYLE_CSS_*` ids to `CompSet*`; `{ css }` tag only; **no** `LV_STYLE_CSS_TRANSITION` handler | Done |
| Composite handlers: `CompSetScroll`, `CompSetGridLayout`, `CompSetImgTransform`, `CompSetChartZoom` | Done |
| `apply_style_props_batch`: `switch (parsed.tag)` inline dispatch (`css` -> handler map; else `lv_style_set_prop`) | Done |
| `NativeStyleInit` populates `g_css_prop_handlers` once at bootstrap | Done |
| `comp.cpp`: legacy loop on `payload.old`, then `apply_style_props_batch(payload.batch)`, then `payload.transition` -> `setTransition`; legacy `result["transition"]` loop `#if 0` | Done |
| `render_bootstrap.cpp`: `NativeStyleInit` after `lvgljs_style_css_prop_init` / `Native_lv_conf_Init` | Done |

#### `apply_style_props_batch`

Public **`apply_style_props_batch(ctx, instance, style, batch, style_type)`** iterates the `batch` array arg directly.

| Helper | Role |
|--------|------|
| `parse_style_value` | Reads `css` / `num` / `color` / `ptr` from value object (`css` wins if multiple keys) |
| `free_parsed_style_value` | Frees dup'd `css` JSValue after each entry |
| `NativeStyleInit` | Fills `g_css_prop_handlers` once (after `lvgljs_style_css_prop_init`) |

Per batch entry, `switch (parsed.tag)`:

| Tag | C++ action |
|-----|------------|
| `Css` | `g_css_prop_handlers.find(prop)` -> `CompSet*(instance, style, ctx, css)` or log skip |
| `Num` / `Color` / `Ptr` | Build `lv_style_value_t`, `lv_style_set_prop(style, prop, lv_v)` |

**No** prop-id range check (`lvgljs_is_lv_style_css_prop` removed). **No** wrapper functions (`apply_css_handler`, `native_style_set_prop`); dispatch is inline in the switch. `style_type` is reserved for future use.

#### `g_css_prop_handlers` (9 entries, transition excluded)

| `LV_STYLE_CSS_*` | Handler |
|------------------|---------|
| `DISPLAY` | `CompSetDisplay` |
| `POSITION` | `CompSetPosition` |
| `SCROLL` | `CompSetScroll` |
| `FONT_SIZE` | `CompSetFontSize` |
| `TEXT_OVERFLOW` | `CompSetTextOverFLow` |
| `GRID_LAYOUT` | `CompSetGridLayout` |
| `GRID_CELL` | `CompSetGridChild` |
| `IMG_TRANSFORM` | `CompSetImgTransform` |
| `CHART_ZOOM` | `CompSetChartZoom` |

Composite handlers (`CompSetScroll`, `CompSetGridLayout`, `CompSetImgTransform`, `CompSetChartZoom`) are file-scope in `style.cpp` and delegate to existing `CompSet*` helpers.

**[Batch-only native API](#batch-only-native-api)**: drop `payload.old` and transition Symbol side channels. `NativeCompSetStyle` keeps **3** fixed args; hybrid `payload` becomes `{ batch, transition? }` only.

Transition uses `this->setTransition` in `BasicComponent::setStyle` (no `user_data` indirection).

No pipe migration or E2E in this phase - pipes start in [Native pipe migration](#native-pipe-migration).

All **`trans.ts`** work (resolver, transforms, side channel) is owned by [Transition-property improvements](#transition-property-improvements), not this phase.

All batch logic lives in **`style.cpp`** (`parse_style_value` + inline switch in `apply_style_props_batch`). Do **not** add `style_batch.cpp`.

### Infrastructure (prep for [Batch bridge](#batch-bridge) through [Batch-only native API](#batch-only-native-api))

These reduce magic numbers and drift; they do **not** replace batch dispatch.

| Area | Deliverable |
|------|-------------|
| Codegen | `scripts/codegen.py` - single entry `gen:all` / `gen:all:check` |
| Style keys | 12 enum maps under `src/render/react/core/style_keys/` (`flex`, `grid`, `text`, `scroll`, ...) |
| Enum aliases | `part_type_map`, `state_type_map`, `align_type_map`, `style_type_map` via `enum_alias_gen` |
| LVGL config | `lv_conf_gen` - 289 constants / 25 sections from LVGL headers |
| Validation | `style_prop_validate` + `style_prop_gen` (check vs write split); `style_keys_validate`; `style_migration_check` |
| Docs gate | `normalize_markdown` - ASCII `-` in `gen:all:check` |
| Pipe hardening | `LV_SIZE_CONTENT`, `LV_GRID_FR`, percent encoding, `scroll.ts` (renamed from `scoll.ts`), `STYLE_TYPE` in components |
| Platform | MSVC build, Windows CI, txiki 26.5, GUI screenshot harness |


## Native pipe migration
Migrate manifest `route: native` keys. Rule: no `result["key"]` or `util.ts` `Process*` write for a key that also has a batch entry.

### Pipe return contract

`StyleSheet.transform` only merges pipe return values when they are **arrays** (`StylePropBatch`). Today every pipe that returns anything returns `result` (an object), so batch is always empty at runtime.

Each migrated pipe must:

1. Allocate `const batch: StylePropBatch = []` locally
2. Call `Process*Prop(batch, STYLE_PROP[...], value)` instead of `ProcessPx` / `ProcessPxOrPercent` / `ProcessColor` / etc. from `util.ts`
3. **Return `batch`** (or `void`) - not `result`
4. Stop writing migrated keys to `result` (including indirect writes via `util.ts` helpers)

Example target (`padding.ts`):

```typescript
export function PaddingStyle(style, result, compName): StylePropBatch {
  const batch: StylePropBatch = [];
  if (style["padding-top"] !== void 0) {
    ProcessPxProp(batch, STYLE_PROP.padding_top, style["padding-top"]);
  }
  // ...
  return batch;
}
```

First migration commit: migrate `padding.ts`, verify non-empty `payload.batch` reaches `apply_style_props_batch` in C++.

| Order | Pipes |
|-------|-------|
| 1 | `padding.ts`, `opacity.ts` |
| 2 | `pos.ts`, `flex.ts` |
| 3 | `background.ts`, `border.ts`, `outline.ts`, `shadow.ts`, `line.ts`, `arc.ts` |
| 4 | `text.ts` (not `font-size`) |
| 5 | `misc.ts` |

**Out of scope:** `display.ts` (handler only); **`trans.ts`** (see [Transition-property improvements](#transition-property-improvements)).

**Done when:** all native manifest keys use `Process*Prop`; no legacy `Process*` imports in `pipe/*.ts`; `python scripts/style_migration_check.py --native` passes.


## Handler pipe migration
| Pipe | Batch keys |
|------|------------|
| `display.ts` | `display` |
| `pos.ts` | `position` |
| `scroll.ts` | `scroll` (include `dir`) |
| `text.ts` | `font-size`, `text-overflow` - drop `font-size-1` |
| `grid.ts` | `grid-layout`, `grid-cell` |

**Out of scope:** **`trans.ts`** - see [Transition-property improvements](#transition-property-improvements).

**Note:** this phase covers the five pipes above only. Full **`--handler`** pass (including **`trans.ts`** keys such as `img-origin`) requires [Transition-property improvements](#transition-property-improvements).

**Done when:** no handler string keys from the listed pipes; smoke: grid, scroll, Window. Full **`python scripts/style_migration_check.py --handler`** green after **`trans.ts`** migrates in the transition phase.


## Transition-property improvements

**ID:** `style-transition-property-improve`. **Status:** Partial (codegen resolver + C++ transition side channel done; **`trans.ts`** wire-up + **TransStyle** batch migration + hardening not started).

**Scope:** all **`trans.ts`** work - `transition-property` side channel, transform CSS, handler transform keys (`img-transform`, `chart-zoom`), and resolver hardening. Separate from [Per-component style applicability](#per-component-style-applicability-future) (widget-type allowlists).

### Phases

| Phase | Focus | Status |
|-------|-------|--------|
| Prerequisites | Manifest `transition_typo_hints`, `transition_only`; codegen **`TRANSITION_PROP`**, helpers | Done |
| Batch bridge | `payload.transition` in `setStyle` -> `setTransition`; no batch handler for transition | Done |
| Baseline runtime | **`ResolveTransitionProperties(style)`** + typo/unknown hints wired in **`trans.ts`** | Pending |
| **TransStyle migration** | Native transforms -> batch; handler keys -> batch; drop legacy string keys | Not started |
| Hardening | Dedupe, `none`, C++ delay, timing wire, smoke | Not started |

### Side channel (`STYLE_PROP_TRANSITION`)

| Field | Value |
|-------|-------|
| Symbol (TS only, interim) | `Symbol.for("lvgljs.stylePropTransition")` on `result`; copied to `payload.transition` in `index.ts` |
| Wire field | `payload.transition` on `nativeSetStyle` arg 0 |
| Value | `[count, props[], durationMs, timingFuncIndex, delayMs]` (today slot 3 is still a string; target: number - see [Transition timing functions](#transition-timing-functions)) |
| C++ | `setStyle(ctx, payload, type, isinit)` -> `setTransition` when `payload.transition` is an array |

Not routed through `LV_STYLE_CSS_TRANSITION` or the batch array. Manifest may still list `transition` under handler groups for codegen; pipes must use **`STYLE_PROP_TRANSITION`** / **`payload.transition`**, not `result["transition"]`.

**Apply order in `comp.cpp::setStyle`:** legacy string loop on `payload.styles`, then `apply_style_props_batch(payload.batch)`, then `payload.transition` (`setTransition`).

### Transition property ids (unify with `STYLE_PROP`)

**Goal:** delete the 84-entry hand map in `trans.ts`. Resolve `transition-property` tokens to **`lv_style_prop_t` values from codegen** (`STYLE_PROP` + `transition_only`), same source as batch native props.

```typescript
result[STYLE_PROP_TRANSITION] = [
  properties.length,
  properties,
  NormalizeTime(duration) ?? 0,
  func, // target: ResolveTransitionTimingFunction(...) index
  NormalizeTime(delay) ?? 0,
];
```

`props[]` must hold full **`LvStylePropId`** values (what C++ `setTransition` casts to), not stripped ordinals.

| Today | Target |
|-------|--------|
| 84-key hand `transitionProperty` map | Generated **`TRANSITION_PROP`** in `lv_style_prop.ts` |
| Lookup: `transitionProperty[item]` | **`ResolveTransitionProperties(style)`** -> **`TRANSITION_PROP`** |
| Drift vs manifest / `STYLE_PROP` | One manifest drives batch + transition |

### Codegen (`style_prop_gen.py`)

**Done:** **`TRANSITION_PROP`** = all `STYLE_PROP` entries + `transition_only` (**106** tokens). **`TRANSITION_TYPO_HINTS`** (**15**). Helpers in **`style_prop_helpers.ts`**.

| Output | Role |
|--------|------|
| **`TRANSITION_TYPO_HINTS`** | Mis-written **transition-property** token -> valid token |
| **`HintMiswrittenTransitionProp`** / **`HintUnknownTransitionProp`** / **`ResolveTransitionProperties`** | Generated in **`style_prop_helpers.ts`**; **`Hint*`** return messages; callers print |
| **`TRANSITION_PROP`** | `Record<string, LvStylePropId>` |

Validate in **`style_prop_validate.py`**: typo-hint targets exist; `transition_only.lv` in `lv_conf` export set.

### Transition-property runtime

**Gate:** `TransStyle` runs the transition block only when `style["transition-property"]` is truthy. Sibling keys (`transition-duration`, `transition-timing-function`, `transition-delay`) are ignored without it.

**Per-token resolution** inside **`ResolveTransitionProperties(style)`**:

| Input | `Hint*` | Behavior |
|-------|---------|----------|
| Mis-written token | **`HintMiswrittenTransitionProp`** | Queue hint; drop token |
| Unknown token | **`HintUnknownTransitionProp`** | Queue hint; drop token |
| Valid token in **`TRANSITION_PROP`** | - | Append prop id |

**After filter:** when the gate passes, **`TransStyle`** sets **`STYLE_PROP_TRANSITION`** even if `props.length === 0` (timing/duration still flow).

### TransStyle migration (`trans.ts`)

**Not started.** Split **`TransStyle`** into transition descriptor vs transform paths.

| Route | Keys | Target |
|-------|------|--------|
| Side channel (C++ done; TS pending) | `transition-property`, `transition-duration`, `transition-timing-function`, `transition-delay` | **`STYLE_PROP_TRANSITION`** via **`ResolveTransitionProperties`** |
| Native batch | `translateX`, `translateY` (from CSS `translate()`), `scale`, `scaleX`, `scaleY`, `rotate`, `transform-width`, `transform-height` | `ProcessPxProp` / `ProcessScaleProp` / `ProcessDegProp` - no legacy `result[...]` writes |
| Handler batch | `img-transform` (Image scale/rotate/origin), `chart-zoom` (Chart scaleX/scaleY) | `ProcessCssProp(..., STYLE_PROP["img-transform"]` / `STYLE_PROP["chart-zoom"], ...)` |
| Legacy drop | `result["img-origin"]` string key | Fold into **`img-transform`** `{ pivot }` batch |

**Component-aware routing** (keep in **`trans.ts`**):

| Component | Transform input | Batch target |
|-----------|-----------------|--------------|
| Default | `scale`, `rotate`, `translate*` | native transform props |
| `Image` | `scale`, `rotate`, `transform-origin` | **`STYLE_PROP["img-transform"]`** |
| `Chart` | `scaleX`, `scaleY` | **`STYLE_PROP["chart-zoom"]`** |

**Refactor target:**

```typescript
function ApplyTransitionDescriptor(style, result) {
  const { properties, hints } = ResolveTransitionProperties(style);
  for (const hint of hints) console.warn(hint);
  // ... build STYLE_PROP_TRANSITION
}

export function TransStyle(style, result, compName) {
  ApplyTransitionDescriptor(style, result);
  ApplyTransformStyle(style, result, compName);
}
```

**Breaking change (on `trans.ts` wire-up):** legacy `transitionProperty` used stripped ids; full **`LvStyleProp`** values are the correct C++ contract once **`ResolveTransitionProperties`** replaces the hand map.

### LVGL / C++ transition support

**lvgljs C++:** no prop filter on **`props[]`**. **`CompSetTransition`** -> **`lv_style_transition_dsc_init`**.

| Prop kind | LVGL `trans_anim_cb` | Examples |
|-----------|---------------------|----------|
| color | `lv_color_mix` | `background-color`, `border-color` |
| num | linear interpolate | `width`, `opacity`, `translateX`, `scale` |
| enum / flags | step at 50% | `border-side`, `blend-mode` |
| ptr | snap (no blend) | `background-image`, `text-font` |
| meta | descriptor only | `transition` (id 102) - not a user token |

**Not yet in manifest:** **`transition_unsupported`** after ptr/snap audit; per-widget applicability is [Optional cleanup](#per-component-style-applicability-future).

### TRANSITION_PROP token audit

<!-- transition-prop-audit:begin -->
Per-token analysis for **`transition-property`**. Registry: **`TRANSITION_PROP`** (106 tokens). C++ `setTransition` accepts any id; LVGL `trans_anim_cb` defines interpolate behavior. **Verdict** is lvgljs guidance, not a runtime block.

Regenerate: `python scripts/transition_prop_audit_gen.py` after manifest/codegen changes.

**Verdict legend:** **Yes** - good for state transitions; **Yes*** - interpolate, check widget/part; **Caution** - part/layout/enum-step; **Snap** - ptr; **Weak** - transition_only; **Misleading** - widget anim timing; **No** - handler virtual id.

| Verdict | Count |
|---------|------:|
| Yes | 30 |
| Yes* | 20 |
| Caution | 13 |
| Snap | 4 |
| Weak | 14 |
| Misleading | 2 |
| No | 23 |
| **Total** | **106** |

Planned: manifest **`transition_unsupported`** + dev hints from this audit.

| Token | LV symbol | Source | Route | Pipe | LVGL interp | Typical widgets | Verdict | Notes |
|-------|-----------|--------|-------|------|-------------|-----------------|---------|-------|
| `align` | `LV_STYLE_ALIGN` | transition_only | native | - | num-lerp | object align API (not CSS) | **Caution** | transition_only; object align, no CSS style key. |
| `align-content` | `LV_STYLE_FLEX_TRACK_PLACE` | STYLE_PROP | native | flex.ts | num-lerp | flex container (display:flex) | **Caution** | Enum/num on style; layout refr. Needs flex context. |
| `align-items` | `LV_STYLE_FLEX_CROSS_PLACE` | STYLE_PROP | native | flex.ts | num-lerp | flex container (display:flex) | **Caution** | Enum/num on style; layout refr. Needs flex context. |
| `animate-speed` | `LV_STYLE_ANIM_SPEED` | transition_only | native | - | num-lerp | Label scroll (rare) | **Misleading** | Not transition-duration. Widget-internal anim timing; num-lerp only if states differ. |
| `arc-color` | `LV_STYLE_ARC_COLOR` | STYLE_PROP | native | arc.ts | color-mix | Arc, Slider, Switch, ProgressBar, ... | **Yes** | Common pressed/hover transitions. |
| `arc-image` | `LV_STYLE_ARC_IMG_SRC` | transition_only | post | post.ts | ptr-snap | Arc, Slider, Switch, ProgressBar, ... | **Snap** | Ptr prop: LVGL snaps at end, no blend. Images often from post.ts async. |
| `arc-opacity` | `LV_STYLE_ARC_OPA` | STYLE_PROP | native | opacity.ts | num-lerp | Arc, Slider, Switch, ProgressBar, ... | **Yes** | Common pressed/hover transitions. |
| `arc-rounded` | `LV_STYLE_ARC_ROUNDED` | STYLE_PROP | native | arc.ts | num-lerp | Arc, Slider, Switch, ProgressBar, ... | **Caution** | Arc part only; ignored on widgets without arc part. |
| `arc-width` | `LV_STYLE_ARC_WIDTH` | STYLE_PROP | native | arc.ts | num-lerp | Arc, Slider, Switch, ProgressBar, ... | **Caution** | Arc part only; ignored on widgets without arc part. |
| `background-color` | `LV_STYLE_BG_COLOR` | STYLE_PROP | native | background.ts | color-mix | most widgets | **Yes** | Common pressed/hover transitions. |
| `background-dither-mode` | `LV_STYLE_BG_DITHER_MODE` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `background-grad` | `LV_STYLE_BG_GRAD` | transition_only | native | - | ptr-snap | most widgets | **Snap** | Ptr prop: LVGL snaps at end, no blend. Images often from post.ts async. |
| `background-grad-color` | `LV_STYLE_BG_GRAD_COLOR` | STYLE_PROP | native | background.ts | color-mix | most widgets | **Yes** | Common pressed/hover transitions. |
| `background-grad-color-dir` | `LV_STYLE_BG_GRAD_DIR` | STYLE_PROP | native | background.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `background-grad-stop` | `LV_STYLE_BG_GRAD_STOP` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `background-image` | `LV_STYLE_BG_IMG_SRC` | transition_only | post | post.ts | ptr-snap | most widgets | **Snap** | Ptr prop: LVGL snaps at end, no blend. Images often from post.ts async. |
| `background-image-opacity` | `LV_STYLE_BG_IMG_OPA` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `background-image-recolor` | `LV_STYLE_BG_IMG_RECOLOR` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `background-image-recolor-opacity` | `LV_STYLE_BG_IMG_RECOLOR_OPA` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `background-image-tiled` | `LV_STYLE_BG_IMG_TILED` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `background-main-stop` | `LV_STYLE_BG_MAIN_STOP` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `background-opacity` | `LV_STYLE_BG_OPA` | STYLE_PROP | native | opacity.ts | num-lerp | most widgets | **Yes** | Common pressed/hover transitions. |
| `base-dir` | `LV_STYLE_BASE_DIR` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `blend-mode` | `LV_STYLE_BLEND_MODE` | transition_only | native | - | enum-step | most widgets | **Caution** | LVGL steps at 50%, no smooth blend. |
| `border-color` | `LV_STYLE_BORDER_COLOR` | STYLE_PROP | native | border.ts | color-mix | most widgets | **Yes** | Common pressed/hover transitions. |
| `border-opacity` | `LV_STYLE_BORDER_OPA` | STYLE_PROP | native | opacity.ts | num-lerp | most widgets | **Yes** | Common pressed/hover transitions. |
| `border-post` | `LV_STYLE_BORDER_POST` | STYLE_PROP | native | border.ts | enum-step | most widgets | **Caution** | LVGL steps at 50%, no smooth blend. |
| `border-radius` | `LV_STYLE_RADIUS` | STYLE_PROP | native | border.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `border-side` | `LV_STYLE_BORDER_SIDE` | STYLE_PROP | native | border.ts | enum-step | most widgets | **Caution** | LVGL steps at 50%, no smooth blend. |
| `border-width` | `LV_STYLE_BORDER_WIDTH` | STYLE_PROP | native | border.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `chart-scaleX` | `LV_STYLE_CSS_CHART_ZOOM` | STYLE_PROP | handler (legacy alias) | trans.ts | handler-id | Chart | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `chart-scaleY` | `LV_STYLE_CSS_CHART_ZOOM` | STYLE_PROP | handler (legacy alias) | trans.ts | handler-id | Chart | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `chart-zoom` | `LV_STYLE_CSS_CHART_ZOOM` | transition_only | handler | - | handler-id | Chart | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `clip-corner` | `LV_STYLE_CLIP_CORNER` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `color-filter-dsc` | `LV_STYLE_COLOR_FILTER_DSC` | transition_only | native | - | ptr-snap | most widgets | **Snap** | Ptr prop: LVGL snaps at end, no blend. Images often from post.ts async. |
| `color-filter-opacity` | `LV_STYLE_COLOR_FILTER_OPA` | transition_only | native | - | num-lerp | most widgets | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `column-spacing` | `LV_STYLE_PAD_COLUMN` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `display` | `LV_STYLE_CSS_DISPLAY` | STYLE_PROP | handler (legacy alias) | display.ts | handler-id | flex container (display:flex) | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `flex-flow` | `LV_STYLE_FLEX_FLOW` | STYLE_PROP | native | flex.ts | num-lerp | flex container (display:flex) | **Caution** | Enum/num on style; layout refr. Needs flex context. |
| `flex-grow` | `LV_STYLE_FLEX_GROW` | STYLE_PROP | native | flex.ts | num-lerp | flex container (display:flex) | **Caution** | Enum/num on style; layout refr. Needs flex context. |
| `font-size` | `LV_STYLE_CSS_FONT_SIZE` | STYLE_PROP | handler (legacy alias) | text.ts | handler-id | Text, Textarea, ... | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `grid-align` | `LV_STYLE_CSS_GRID_LAYOUT` | STYLE_PROP | handler (legacy alias) | grid.ts | handler-id | grid container / grid child | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `grid-cell` | `LV_STYLE_CSS_GRID_CELL` | transition_only | handler | - | handler-id | grid container / grid child | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `grid-child` | `LV_STYLE_CSS_GRID_CELL` | STYLE_PROP | handler (legacy alias) | grid.ts | handler-id | grid container / grid child | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `grid-layout` | `LV_STYLE_CSS_GRID_LAYOUT` | transition_only | handler | - | handler-id | grid container / grid child | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `grid-template` | `LV_STYLE_CSS_GRID_LAYOUT` | STYLE_PROP | handler (legacy alias) | grid.ts | handler-id | grid container / grid child | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `height` | `LV_STYLE_HEIGHT` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `img-opacity` | `LV_STYLE_IMG_OPA` | STYLE_PROP | native | opacity.ts | num-lerp | Image | **Yes** | Common pressed/hover transitions. |
| `img-origin` | `LV_STYLE_CSS_IMG_TRANSFORM` | STYLE_PROP | handler (legacy alias) | trans.ts | handler-id | Image | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `img-rotate` | `LV_STYLE_CSS_IMG_TRANSFORM` | STYLE_PROP | handler (legacy alias) | trans.ts | handler-id | Image | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `img-scale` | `LV_STYLE_CSS_IMG_TRANSFORM` | STYLE_PROP | handler (legacy alias) | trans.ts | handler-id | Image | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `img-transform` | `LV_STYLE_CSS_IMG_TRANSFORM` | transition_only | handler | - | handler-id | Image | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `justify-content` | `LV_STYLE_FLEX_MAIN_PLACE` | STYLE_PROP | native | flex.ts | num-lerp | flex container (display:flex) | **Caution** | Enum/num on style; layout refr. Needs flex context. |
| `left` | `LV_STYLE_X` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `letter-spacing` | `LV_STYLE_TEXT_LETTER_SPACE` | STYLE_PROP | native | text.ts | num-lerp | Text, Textarea, ... | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `line-color` | `LV_STYLE_LINE_COLOR` | STYLE_PROP | native | line.ts | color-mix | Line | **Yes** | Common pressed/hover transitions. |
| `line-dash-gap` | `LV_STYLE_LINE_DASH_GAP` | transition_only | native | - | num-lerp | Line | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `line-dash-width` | `LV_STYLE_LINE_DASH_WIDTH` | transition_only | native | - | num-lerp | Line | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `line-opacity` | `LV_STYLE_LINE_OPA` | transition_only | native | - | num-lerp | Line | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `line-rounded` | `LV_STYLE_LINE_ROUNDED` | STYLE_PROP | native | line.ts | num-lerp | Line | **Caution** | Line widget part only. |
| `line-spacing` | `LV_STYLE_TEXT_LINE_SPACE` | STYLE_PROP | native | text.ts | num-lerp | Text, Textarea, ... | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `line-width` | `LV_STYLE_LINE_WIDTH` | STYLE_PROP | native | line.ts | num-lerp | Line | **Caution** | Line widget part only. |
| `max-height` | `LV_STYLE_MAX_HEIGHT` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `max-width` | `LV_STYLE_MAX_WIDTH` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `min-height` | `LV_STYLE_MIN_HEIGHT` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `min-width` | `LV_STYLE_MIN_WIDTH` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `opacity` | `LV_STYLE_OPA` | STYLE_PROP | native | opacity.ts | num-lerp | most widgets | **Yes** | Common pressed/hover transitions. |
| `outline-color` | `LV_STYLE_OUTLINE_COLOR` | STYLE_PROP | native | outline.ts | color-mix | most widgets | **Yes** | Common pressed/hover transitions. |
| `outline-opacity` | `LV_STYLE_OUTLINE_OPA` | STYLE_PROP | native | opacity.ts | num-lerp | most widgets | **Yes** | Common pressed/hover transitions. |
| `outline-padding` | `LV_STYLE_OUTLINE_PAD` | STYLE_PROP | native | outline.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `outline-width` | `LV_STYLE_OUTLINE_WIDTH` | STYLE_PROP | native | outline.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `overflow` | `LV_STYLE_CSS_SCROLL` | STYLE_PROP | handler (legacy alias) | scroll.ts | handler-id | scrollable widgets | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `overflow-scrolling` | `LV_STYLE_CSS_SCROLL` | STYLE_PROP | handler (legacy alias) | scroll.ts | handler-id | scrollable widgets | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `padding-bottom` | `LV_STYLE_PAD_BOTTOM` | STYLE_PROP | native | padding.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `padding-left` | `LV_STYLE_PAD_LEFT` | STYLE_PROP | native | padding.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `padding-right` | `LV_STYLE_PAD_RIGHT` | STYLE_PROP | native | padding.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `padding-top` | `LV_STYLE_PAD_TOP` | STYLE_PROP | native | padding.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `position` | `LV_STYLE_CSS_POSITION` | STYLE_PROP | handler (legacy alias) | pos.ts | handler-id | most widgets | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `recolor` | `LV_STYLE_IMG_RECOLOR` | STYLE_PROP | native | text.ts | color-mix | Image | **Yes** | Common pressed/hover transitions. |
| `recolor-opacity` | `LV_STYLE_IMG_RECOLOR_OPA` | STYLE_PROP | native | opacity.ts | num-lerp | Image | **Yes** | Common pressed/hover transitions. |
| `rotate` | `LV_STYLE_TRANSFORM_ANGLE` | STYLE_PROP | native | trans.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `row-spacing` | `LV_STYLE_PAD_ROW` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `scale` | `LV_STYLE_TRANSFORM_ZOOM` | STYLE_PROP | native | trans.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `scroll` | `LV_STYLE_CSS_SCROLL` | transition_only | handler | - | handler-id | scrollable widgets | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `scroll-dir` | `LV_STYLE_CSS_SCROLL` | STYLE_PROP | handler (legacy alias) | scroll.ts | handler-id | scrollable widgets | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `scroll-enable-snap` | `LV_STYLE_CSS_SCROLL` | STYLE_PROP | handler (legacy alias) | scroll.ts | handler-id | scrollable widgets | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `scroll-snap-x` | `LV_STYLE_CSS_SCROLL` | STYLE_PROP | handler (legacy alias) | scroll.ts | handler-id | scrollable widgets | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `scroll-snap-y` | `LV_STYLE_CSS_SCROLL` | STYLE_PROP | handler (legacy alias) | scroll.ts | handler-id | scrollable widgets | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `shadow-color` | `LV_STYLE_SHADOW_COLOR` | STYLE_PROP | native | shadow.ts | color-mix | most widgets | **Yes** | Common pressed/hover transitions. |
| `shadow-offset-x` | `LV_STYLE_SHADOW_OFS_X` | STYLE_PROP | native | shadow.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `shadow-offset-y` | `LV_STYLE_SHADOW_OFS_Y` | STYLE_PROP | native | shadow.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `shadow-opacity` | `LV_STYLE_SHADOW_OPA` | STYLE_PROP | native | opacity.ts | num-lerp | most widgets | **Yes** | Common pressed/hover transitions. |
| `shadow-spread` | `LV_STYLE_SHADOW_SPREAD` | STYLE_PROP | native | shadow.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `shadow-width` | `LV_STYLE_SHADOW_WIDTH` | STYLE_PROP | native | shadow.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `style-transition-time` | `LV_STYLE_ANIM_TIME` | STYLE_PROP | native | misc.ts | num-lerp | Bar, Switch, Roller, Textarea cursor, ProgressBar | **Misleading** | Not transition-duration. Widget-internal anim timing; num-lerp only if states differ. |
| `text-align` | `LV_STYLE_TEXT_ALIGN` | STYLE_PROP | native | text.ts | num-lerp | Text, Textarea, ... | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `text-color` | `LV_STYLE_TEXT_COLOR` | STYLE_PROP | native | text.ts | color-mix | Text, Textarea, ... | **Yes** | Common pressed/hover transitions. |
| `text-decoration` | `LV_STYLE_TEXT_DECOR` | STYLE_PROP | native | text.ts | num-lerp | Text, Textarea, ... | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `text-opacity` | `LV_STYLE_TEXT_OPA` | transition_only | native | - | num-lerp | Text, Textarea, ... | **Weak** | transition_only alias; no STYLE_PROP pipe. Works if native value differs per state. |
| `text-overflow` | `LV_STYLE_CSS_TEXT_OVERFLOW` | STYLE_PROP | handler (legacy alias) | text.ts | handler-id | Text, Textarea, ... | **No** | Virtual handler prop id; CompSet* mutates lv_obj, not lv_style. LVGL transition reads style - no meaningful interpolate. |
| `top` | `LV_STYLE_Y` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `transform-height` | `LV_STYLE_TRANSFORM_HEIGHT` | STYLE_PROP | native | trans.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `transform-width` | `LV_STYLE_TRANSFORM_WIDTH` | STYLE_PROP | native | trans.ts | num-lerp | most widgets | **Yes*** | Numeric interpolate; verify widget/part applies prop. |
| `translateX` | `LV_STYLE_TRANSLATE_X` | STYLE_PROP | native | trans.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `translateY` | `LV_STYLE_TRANSLATE_Y` | STYLE_PROP | native | trans.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
| `width` | `LV_STYLE_WIDTH` | STYLE_PROP | native | pos.ts | num-lerp | most widgets | **Yes** | Smooth numeric interpolate; may trigger layout/ext-draw refresh. |
<!-- transition-prop-audit:end -->

### Manifest fields (`style_prop_manifest.json`)

Supports **`transition_exclude_tokens`**, **`transition_typo_hints`**, **`transition_only`**. Example:

```json
"transition_typo_hints": {
  "line-height": "line-spacing",
  "padding-row": "row-spacing",
  "animate-time": "style-transition-time"
},
"transition_only": [
  { "token": "align", "lv": "LV_STYLE_ALIGN" },
  { "token": "blend-mode", "lv": "LV_STYLE_BLEND_MODE" }
]
```

Legacy hand map had **84** tokens (~61 via **`STYLE_PROP`**, ~10 typo hints, remainder **`transition_only`** or unsupported). Do not reintroduce a parallel id column; ids come from **`LvStyleProp.LV_STYLE_*`** only.

### Transition timing functions

**Status:** Not started (P2). User-facing CSS stays string-based; resolve once in TS; pass **numeric index** on wire slot 3.

| Layer | Today |
|-------|-------|
| TS `trans.ts` | Hand `timing_function` array unused; slot 3 string |
| C++ `setTransition` | `JS_ToCStringLen` on slot 3 |
| C++ `CompSetTransition` | string map lookup; unknown -> `linear` (silent) |
| Duplicates | Same 7 names in `trans.ts`, `style.cpp`, `animate.cpp` |

**Manifest + codegen:** add **`transition_timing_functions`** list; emit **`TRANSITION_TIMING_FUNCTIONS`**, **`TRANSITION_TIMING_FUNC`**, **`ResolveTransitionTimingFunction(name?)`** in **`style_prop_helpers.ts`**.

**Wire:** slot 3 `string` -> `number` (`0`..`n-1`). C++: `JS_ToInt32` + bounds-checked static **`kTransitionPaths[]`** matching manifest order. During migration, C++ may accept number or string until all callers emit indices.

**Follow-up (optional):** share indices with **`animate.cpp`** / **`EAnimateEasingFunc`**.

### P0 - Runtime bug

| Item | File | Detail |
|------|------|--------|
| C++ **delay** fix | `style.cpp` **`CompSetTransition`** | **`lv_style_transition_dsc_init(..., time, 0, NULL)`** ignores **`delay`** param; TS **`transition-delay`** never applied |

### P1 - Resolver hardening

| Item | File | Detail |
|------|------|--------|
| Dedupe prop ids | `style_prop_helpers.ts` | Duplicate tokens / ids -> once in **`props[]`** |
| **`transition-property: none`** | resolver + `trans.ts` | Skip side channel vs empty **`props[]`**; document in **`doc/style/transition.md`** |
| Drop-summary hint | `style_prop_helpers.ts` | Dev hint when tokens dropped (typo/unknown) |
| Timing name warn (interim) | `trans.ts` | Until P2: warn on unknown timing function |
| Resolver API (optional) | `style_prop_helpers.ts` | Raw string arg and/or optional **`compName`** for future applicability |

### P3 - Audit and smoke

| Item | Detail |
|------|--------|
| **`transition_unsupported`** | Manifest + codegen from [TRANSITION_PROP token audit](#transition_prop-token-audit) |
| Token audit | [TRANSITION_PROP token audit](#transition_prop-token-audit) (generated; **`scripts/transition_prop_audit_gen.py`**) |
| Smoke | **`test/style/transition`**, **`test/button/*`**: typo, unknown, mixed; full ids in C++ |
| User docs | **`doc/style/transition.md`** ([plan hint](#user-docs-plan-hint-docstyletransitionmd)) |

### User docs plan hint (`doc/style/transition.md`)

Draft user-facing guide (partial in main repo). Keep in sync when P1 resolver
hardening lands.

**Sections**

| Section | Content |
| ------- | ------- |
| Feature | Time, delay, easing path, animated properties |
| Value | Four transition keys (see below) |
| Usage | JSX example: `style` + `onPressedStyle` with all four keys |

**Value - `transition-property`** (use sub-bullets; parent line is the key name
only)

- Comma-separated **lvgljs style keys**, or **`none`** to disable transitions on
  that style object (no **`STYLE_PROP_TRANSITION`** side channel).
- Registry **`TRANSITION_PROP`**; **`ResolveTransitionProperties(style)`** ->
  **`{ properties, hints }`** (typo + unknown + drop summary); caller prints
  hints.
- Duplicate tokens resolve to a single prop id.
- Not every registry token is equally valid for state transitions - link
  [TRANSITION_PROP token audit](#transition_prop-token-audit)
  (106-token verdict table).

**Value - other keys**

| Key | Notes |
| --- | --- |
| `transition-duration` | Millisecond or second units |
| `transition-timing-function` | `linear`, `ease-in`, `ease-out`, ... |
| `transition-delay` | Millisecond or second units |

Timing enum also includes `overshoot`, `bounce`, `step`.

**Markdown**

- Blank line before each list (**MD032**).
- Wrap long bullets; split **`transition-property`** detail into sub-bullets
  (**MD013**, 80 cols).
- ASCII `-` only in prose (**`normalize_markdown.py`** / **`gen:all:check`**).

### Out of scope

| Idea | Why defer |
|------|-----------|
| CSS **`transition-property: all`** | No LVGL equivalent |
| Auto-infer props from style diff | Not pipe responsibility |
| Per-widget applicability | [Per-component style applicability](#per-component-style-applicability-future) |
| Style-object presence / **`indirectStyleKey`** | Removed - wrong model |

### Done when

- **TransStyle migration:** no legacy string keys from **`trans.ts`**; transforms on batch
- C++ **`transition-delay`** applied correctly
- Resolver dedupes; **`none`** documented
- Transition timing functions: numeric slot 3
- Transition smoke matrix passes; **`gen:all:check`** green

### Suggested order

1. **Baseline runtime** - wire **`ResolveTransitionProperties`**; **`ApplyTransitionDescriptor`** split
2. **TransStyle migration** (native + handler transform batch)
3. C++ delay fix
4. Dedupe + **`none`** + drop-summary + interim timing warn
5. Transition timing functions (manifest + numeric wire)
6. **`transition_unsupported`** audit + smoke expansion


## Batch-only native API

**Partial:** batch and transition are already on `payload` (hybrid 3-arg `nativeSetStyle` wiring done). Remaining work:

1. `comp.cpp::setStyle` - skip legacy string-key loop on `payload.styles`; hybrid `payload` becomes `{ batch, transition? }` only
2. Delete `StyleManager::styles`
3. `prop.ts` / pipes - remove `STYLE_PROP_TRANSITION` Symbol; `trans.ts` sets `payload.transition` directly (plain array)
4. `index.ts` - stop building `styles: result`; `comp.nativeSetStyle({ batch, transition? }, styleType, isInit)`
5. `WRAPPED_JS_SETSTYLE` - unchanged **3-arg** API: `(payload, styleType, isInit)` (same for Window)
6. `lvgljs.d.ts` - declare `nativeSetStyle(payload: StylePayload, ...)` on component instances
7. Remove legacy `Process*` wrappers from `util.ts`; keep normalizers


## Optional cleanup
Inline small handlers, grid/font pure batch, rename `CompSetTextOverFLow`, drop `CompSetFontSize1`, shrink typo-hint maps, dev warning for unknown style keys, [Per-component style applicability](#per-component-style-applicability-future). All **`trans.ts`** work: [Transition-property improvements](#transition-property-improvements).

### Per-component style applicability (future)

**Status:** Not started. **Separate from** [Transition-property improvements](#transition-property-improvements) typo/unknown hints.

A style key can be valid globally (in **`STYLE_PROP`** or **`TRANSITION_PROP`**) but not meaningful on a given widget type (e.g. `arc-color` on `Button`, `flex-flow` on plain `Image`, `chart-zoom` on `Text`). Today the pipeline accepts all keys; LVGL may ignore them with no dev feedback. **`StyleSheet.transform(style, compName)`** already receives **`compName`** and passes it to pipes; hint helpers do not use it yet.

| Approach | Status |
|----------|--------|
| Typo hints (`HintMiswrittenTransitionProp`) | Done |
| Unknown transition token (`HintUnknownTransitionProp`) | Done |
| "Key missing on this style object" / `indirectStyleKey` / `HintTransitionPropNotInStyle` | Removed - wrong model |
| Per-widget applicability (`HintInapplicableStyleKey`, `HintInapplicableTransitionProp`) | Future |

**Target (sketch):** manifest per-component allowlists; codegen **`COMPONENT_STYLE_KEYS`** / **`COMPONENT_TRANSITION_TOKENS`**; helpers return hint strings (callers print); **`ResolveTransitionProperties(style, compName)`** when transition hints need component context. Audit from LVGL part usage, pipe routing, and [Bridge & Component Alignment Plan](Bridge-&-Component-Alignment-Plan). Dev hints only until validated on real widgets.

### Pipe migration gates

| Route | Check | Current |
|-------|--------|---------|
| All (quoted literals) | `python scripts/style_migration_check.py` | **22 / 83** explicit `result["key"]` writes |
| Legacy `Process*` in pipes | grep `pipe/*.ts` for `util.ts` imports | **16 / 16** pipes |
| `Process*Prop` in pipes | grep `pipe/*.ts` for `prop.ts` `Process*Prop` | **0 / 16** pipes |
| native | `--native` | 15 failing keys |
| handler | `--handler` | 8 failing keys |

`style_migration_check.py` matches quoted `result["key"]` literals only; keys routed through `result[key] =` inside `util.ts` helpers are not counted in the **22 / 83** figure.

---

## Key decisions

| Topic | Decision |
|-------|----------|
| **scroll-dir** | Support via grouped `STYLE_PROP["scroll"]` -> `{ css: { dir?, - } }`; C++ unpack in [Batch bridge](#batch-bridge) |
| **font-size-1** | Drop in [Handler pipe migration](#handler-pipe-migration); single `ProcessCssProp(..., STYLE_PROP["font-size"], ...)` |
| **Batch transport (transitional)** | **TS:** `StyleSheet.transform` collects `StylePropBatch` from pipe **return values** (arrays only). **Native:** `nativeSetStyle({ batch, styles: result, transition? }, styleType, isInit)`. **C++:** `setStyle(payload, ...)` -> legacy loop on `payload.styles`, then `apply_style_props_batch(payload.batch)` |
| **Batch dispatch** | By value tag (`css` / `num` / `color` / `ptr`), not `lvgljs_is_lv_style_css_prop` prop-id range |
| **Transition transport (transitional)** | **TS:** `result[STYLE_PROP_TRANSITION]` interim; **`index.ts`** copies to **`payload.transition`**. **C++:** `setTransition` when `payload.transition` is an array. Batch-only: drop Symbol; set `payload.transition` directly |
| **Pipe migration (transitional)** | Migrated pipes **return** `StylePropBatch` and stop writing migrated keys to `result` until `style_migration_check.py` is green. **`StylePayload`** in **`lvgljs.d.ts`** |
| **Batch file layout** | Single translation unit: **`style.cpp`** for batch dispatch + legacy `CompSet*` + `StyleManager::styles`; no `style_batch.cpp` |
| **[Batch-only native API](#batch-only-native-api) transport** | Remove `STYLE_PROP_TRANSITION` Symbol and `payload.styles`; fixed **3-arg** `nativeSetStyle({ batch, transition? }, styleType, isInit)` |
| **transition-property ids** | Single registry: **`TRANSITION_PROP`**. **`Hint*`** return hint strings; **`ResolveTransitionProperties(style)`** -> **`{{ properties, hints }}`**; **`trans.ts`** prints hints. Per-widget applicability: [future](#per-component-style-applicability-future), not style-object presence. |
| **transition-timing-function** | User CSS stays string; TS **`ResolveTransitionTimingFunction()`** from manifest; wire slot 3 numeric index ([Transition-property improvements - Transition timing functions](#transition-timing-functions)). |

---

## Expected outcome

| Phase | State |
|-----------|-------|
| After [Batch bridge](#batch-bridge) | C++ applies batch + transition side channels; TS wiring in `index.ts`; batch empty until pipe migration |
| After [Native pipe migration](#native-pipe-migration) | Native props via batch; handler string keys still active |
| After [Handler pipe migration](#handler-pipe-migration) | Listed handler pipes on batch; **`trans.ts`** may still dual-path until transition phase |
| After [Transition-property improvements](#transition-property-improvements) | **TransStyle** on batch; resolver hardened; C++ delay + timing index; dual-path **0 / 83**; transition smoke green |
| After [Batch-only native API](#batch-only-native-api) | Batch-only dispatch; no `StyleManager::styles`; fixed 3-arg `nativeSetStyle({ batch, transition? }, styleType, isInit)` - no Symbol, no `payload.styles` |

---

## Pitfalls

1. Do not delete `StyleManager::styles` while pipes still emit legacy keys on `result` / `payload.styles`.
2. Do not double-emit batch + string key for the same property ([Native pipe migration](#native-pipe-migration) / [Handler pipe migration](#handler-pipe-migration)).
3. Do not hand-roll `StyleAppendProp*` in pipes - use `Process*Prop`.
4. Do not return `result` from pipes expecting batch collection - return `StylePropBatch` per [pipe return contract](#pipe-return-contract).
5. Do not use `Number(ptr)` - use `bigint`.
6. `value.css` must match what existing `CompSet*` already parse.
7. Do not hand-edit `lv_style_prop.ts`.
8. Recursive `StylePropValueCSS` must use an interface for the object branch - `Record<string, StylePropValueCSS>` on a self-referencing type alias triggers TS circular-reference errors.
9. Do not treat **22 / 83** as full migration progress - it counts quoted `result["key"]` literals only; most pipes still write via `util.ts` `Process*` helpers.

---

## Verification

```powershell
yarn run gen:all:check
python scripts/style_migration_check.py
python scripts/style_migration_check.py --native
python scripts/style_migration_check.py --handler
```

**Note:** `gen:all:check` runs `tsc --noEmit` and may fail until `@txikijs/types` `Disposable` / `AsyncDisposable` are resolved (e.g. add `"lib": ["ES2020", "ESNext.Disposable"]` to `tsconfig.json`). Codegen validators (`style_prop_validate`, `style_migration_check`, etc.) can be run individually via `python scripts/codegen.py --check` steps if typecheck is blocked.

### Smoke matrix

| Area | Check |
|------|-------|
| Coords | `width: auto`, `50%`, `left: 10` |
| Flex | `display: flex`, justify/align |
| Grid | template + cell |
| Transition | property + duration |
| Scroll | overflow, snap, `scroll-dir` |
| Image | opacity, `transform: scale()` |
| Window | styled chrome |

### Build (Windows MSVC + Ninja)

```powershell
& "${env:ProgramFiles}\Microsoft Visual Studio\2022\Community\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -SkipAutomaticLocation
cd build/x64-pc-windows-msvc
ninja
.\lvgljs.exe run .\demo\widgets\index.js
```

TS-only changes (`prop.ts`, pipes, gen) do not need native rebuild unless `lv_conf` changes.

---

## File impact

| File | After [Batch bridge](#batch-bridge) (now) | After [Batch-only native API](#batch-only-native-api) |
|------|---------------------|---------------|
| `lv_style_prop.ts` | 72 `STYLE_PROP`, `TRANSITION_TYPO_HINTS`, `TRANSITION_PROP`, `PROP_VALUE_KIND` from codegen | unchanged |
| `style_prop_helpers.ts` | **`ResolveTransitionProperties`**; + `ResolveTransitionTimingFunction` (planned) | unchanged |
| `style/index.ts` | `nativeSetStyle({ batch, styles: result, transition? }, styleType, isInit)` | `nativeSetStyle({ batch, transition? }, styleType, isInit)` |
| `prop.ts` | batch API + `STYLE_PROP_TRANSITION` Symbol on `result` (copied to `payload.transition`) | batch helpers only; no Symbols |
| `pipe/trans.ts` | legacy `transitionProperty` map + `STYLE_PROP_TRANSITION` on `result` | batch transforms; sets `payload.transition` directly |
| `lvgljs.d.ts` | `StylePayload`, `StylePropBatch`, `StylePropTransition` | add `nativeSetStyle(payload, styleType, isInit)` on components |
| `comp.cpp` / `comp.hpp` | `setStyle(ctx, payload, type, isInit)`; reads `payload.styles`, `payload.batch`, `payload.transition` | `payload` is `{ batch, transition? }` only; no `StyleManager::styles` |
| `render_bootstrap.cpp` | `NativeStyleInit` + `NativeCompInit` after LVGL / `lv_conf` init | unchanged |
| `util.ts` | + `NormalizeCoord`; legacy `Process*` wrappers remain | normalizers only |
| `pipe/*.ts` | legacy `util.ts` `Process*` + some `result["key"]` (return `result`, not batch) | return `StylePropBatch`; no legacy writes |
| `style.cpp` | legacy `CompSet*` + batch bridge (single TU) | batch only; no `StyleManager::styles` |
| `style.hpp` | minimal batch entry points (`NativeStyleInit`, `apply_style_props_batch`) | `NativeStyleInit`, `apply_style_props_batch` (batch array arg, no symbol read) |

---

## Documentation conventions

Markdown under `doc/` must use ASCII hyphen (`-`) instead of Unicode em dash (U+2014) or en dash (U+2013). Enforced by `normalize_markdown.py --check` in `gen:all:check`. After editing docs locally, run `yarn run gen:all` if CI reports stale punctuation.

**Plan pages:** do not add a "Changes" or changelog section. Edit history belongs in git; use phase status and checkboxes for completed work. When removing content from a plan, delete all remaining references to it (no ghost links or stale status). See [Home - Plan conventions](Home#plan-conventions).

Related docs:

| Doc | Contents |
|-----|----------|
| [Style Refactor Migration Checklist](Style-Refactor-Migration-Checklist) | Phase checkboxes, verification commands |
| Property guides (`display.md`, `flex.md`, `grid.md`, ...) | CSS-to-LVGL mapping per property group |
| `transition.md` | See [plan hint](#user-docs-plan-hint-docstyletransitionmd) |
