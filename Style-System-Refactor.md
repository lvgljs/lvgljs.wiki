# Style System Refactor

Route **all** style properties through a numeric batch channel (`StylePropBatch`: `[[propId, valueObj], ...]`). TypeScript normalizes CSS; C++ reads typed value objects and calls `lv_style_set_prop` or existing `CompSet*` handlers.

**Batch-only dispatch** ([Batch bridge](#batch-bridge) through [Batch-only native API](#batch-only-native-api)): `index.ts` passes **`payload = { batch, transition? }`** to `nativeSetStyle` (3-arg binding). C++ reads `payload.batch` and `payload.transition` only; **`StyleManager::styles`** and string-key loop removed. **`trans.ts`** sets **`result.transition`** -> **`payload.transition`**.

**Goal:** remove `StyleManager::styles` - **done** ([Batch-only native API](#batch-only-native-api)).

**Goal:** replace the hand-maintained `transitionProperty` map in `trans.ts` with generated **`TRANSITION_PROP`** / **`ResolveTransitionProperties()`** - **done**. Remaining in-plan **`trans.ts`** scope: [Transition-property improvements](#transition-property-improvements) (smoke). Numeric timing wire is **out of plan** - see repo **`TODO.md`**.

Editing rules: [Home - Plan conventions](Home#plan-conventions) (no Changes section; no ghost references to removed items).

## Phases

`#` is display order only. **ID** is the stable checklist slug; **Title** is the section heading and link text. Use `[Title](#title-slug)` where the slug matches VS Code / GitHub rules (e.g. `[Batch bridge](#batch-bridge)`). Renumber rows when phases are inserted or removed.

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `style-prerequisites` | [Style prerequisites](#style-prerequisites) | Manifest, codegen, `LV_STYLE_CSS_*` extend, CI gate | Done |
| 2 | `style-batch-bridge` | [Batch bridge](#batch-bridge) | `prop.ts` batch API + C++ batch in `style.cpp` + payload `nativeSetStyle` | Done |
| 3 | `style-native-pipes` | [Native pipe migration](#native-pipe-migration) | Native-route pipes -> `Process*Prop` / batch | Done |
| 4 | `style-handler-pipes` | [Handler pipe migration](#handler-pipe-migration) | Handler-route pipes -> `Process*Prop` / batch | Done |
| 5 | `style-transition-property-improve` | [Transition-property improvements](#transition-property-improvements) | **`trans.ts`**: side channel, transform batch, resolver hints, smoke | Partial (smoke expansion optional; timing numeric wire **out of plan**) |
| 6 | `style-batch-only` | [Batch-only native API](#batch-only-native-api) | Drop string dispatch and `payload.old` | Done |
| 7 | `style-optional-cleanup` | [Optional cleanup](#optional-cleanup) | Typo-map shrink, [Per-component style applicability](#per-component-style-applicability-future) | Not started |

Phases are additive until [Batch-only native API](#batch-only-native-api).

---

## Current status

**[Style prerequisites](#style-prerequisites)** through **[Batch-only native API](#batch-only-native-api)** are complete. All **16 / 16** pipes use **`Process*Prop`** / **`StyleAppendProp*`** from **`prop.ts`**. **`trans.ts`** hosts **`ResolveTransitionProperties`**, interim **`ResolveTransitionTimingFunction`**, **`result.transition`**, and batch transforms. C++ **`CompSetTransition`** forwards **`transition-delay`**. **Next (in plan):** optional smoke expansion; then [Optional cleanup](#optional-cleanup). **Out of plan:** numeric transition timing wire - repo root **`TODO.md`**.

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
| Explicit `result["key"]` writes | **0 / 83** manifest keys (`style_migration_check.py` - quoted literals only) |
| Legacy `util.ts` `Process*` in pipes | **0 / 16** pipes (normalizers only: `NormalizePx`, `NormalizeTime`, `PixelOrPercent`) |
| `Process*Prop` / `StyleAppendProp*` in pipes | **16 / 16** pipes use batch API from `prop.ts` |
| Native-route dual-path | **`style_migration_check.py --native`** passes |
| Handler-route dual-path | **`style_migration_check.py --handler`** passes |
| Batch at runtime | All pipes append to **`payload.batch`**; no **`payload.old`** |
| C++ batch | `style.cpp`: `NativeStyleInit`, `apply_style_props_batch` - 9 CSS handlers; batch from `payload.batch` |
| C++ transition | `comp.cpp`: reads `payload.transition` -> `setTransition`; **`CompSetTransition`** passes **`delay`** to **`lv_style_transition_dsc_init`** |
| Bootstrap | `render_bootstrap.cpp`: `NativeStyleInit` after `lvgljs_style_css_prop_init` / `Native_lv_conf_Init` |
| `index.ts` | `payload = { batch, transition? }`; `nativeSetStyle(payload, styleType, isInit)` |
| `trans.ts` transition ids | **`ResolveTransitionProperties`** -> full **`LvStylePropId`** values; append-all valid tokens (LVGL dedupes at state change) |
| `trans.ts` timing (interim) | Local **`ResolveTransitionTimingFunction`**; unknown name -> **`console.warn`** + **`linear`**; slot 3 **string** (numeric wire: **`TODO.md`**, out of plan) |
| Dead `CompSet*` handlers | Removed from **`style.cpp`** (batch-only); 9 CSS composites + scroll/img/chart helpers remain |

**CI gate:** `yarn run gen:all:check` (orchestrated by `scripts/codegen.py --check`) is green (codegen validators + `tsc --noEmit` + `normalize_markdown`).

After manifest or `lv_conf` changes:

```powershell
yarn run gen:all
```

---

## Runtime flow (batch-only)

```
CSS -> TS pipeline
  -> StyleTransformResult { batch, transition? }   // shared object; pipes mutate in place
  -> result.batch: [[propId, valueObj], ...]       // all pipes via Process*Prop
  -> result.transition                           // trans.ts side channel -> payload.transition
  -> payload = { batch, transition? }
  -> nativeSetStyle(payload, styleType, isInit)
       apply_style_props_batch(ctx, instance, style, payload.batch, type)
       setTransition(ctx, payload.transition, ...) when payload.transition is an array
  -> post.ts                            -> setBackgroundImage / setArcImage (async)
```

**`nativeSetStyle`:** fixed **3**-arg binding `(payload, styleType, isInit)`. **`StylePayload`** in **`lvgljs.d.ts`**: `{ batch, transition? }` only. No **`payload.old`**, no **`StyleManager::styles`**.

**`payload.transition` wire (today):** `[count, props[], durationMs, timingFunc, delayMs]` - slot 3 is a **string** (`linear`, `ease-in`, ...). Numeric index deferred - repo **`TODO.md`** ([Transition timing functions](#transition-timing-functions)).

**Apply order in `comp.cpp::setStyle`:** `apply_style_props_batch(payload.batch)`, then `setTransition` when `payload.transition` is an array. **`PostProcessStyle`** in `index.ts` runs after `nativeSetStyle` (async images unchanged).

**Style attach:** batch runs on every `setStyle` call; `lv_obj_add_style` only when style slot is new (`is_new` in `comp.cpp`).

### Batch dispatch (C++)

```
apply_style_props_batch(ctx, instance, style, payload.batch, type)
  per entry: parse_style_value -> switch (tag)
    Css   -> g_css_prop_handlers[prop](instance, style, ctx, css)  // 9 CompSet*; not transition
    Num   -> lv_style_set_prop(..., { num })
    Color -> lv_style_set_prop(..., { color })
    Ptr   -> lv_style_set_prop(..., { ptr })
setTransition(ctx, transition, ...)
  CompSetTransition(..., time, delay)  // delay forwarded to lv_style_transition_dsc_init
```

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
| `StylePayload` | `nativeSetStyle` arg 0: `{ batch, transition? }` |

---

## Codegen

| File | Role |
|------|------|
| `scripts/style_prop_manifest.json` | Source of truth |
| `scripts/style_prop_gen.py` | Emits `lv_style_prop.ts` (transition resolver helpers live in `pipe/trans.ts`) |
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

Coverage: gen verifies manifest keys cover former string-dispatch surface (+ `transition`).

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
| `src/render/react/core/style/pipe/trans.ts` - **`ResolveTransitionProperties(style)`** (typo/unknown hints inline; no hand `transitionProperty` map) | Done |
| `lv_conf_manifest.json` - `lv_style_prop_meta` symbols (`LV_STYLE_PROP_*` flags) | Done |
| `scripts/codegen.py` - `gen:all` / `gen:all:check` | Done |
| `style_migration_check.py` in `gen:all:check` | Done |
| `lv_style_prop_extend.h` / `.cpp` (virtual `LV_STYLE_CSS_*`) | Done |
| `yarn run gen:all:check` green | Done |


## Batch bridge

**Done.** TypeScript batch API and C++ dispatch + payload `nativeSetStyle` wiring complete. **No pipe E2E in this phase** - batch is empty at runtime until [Native pipe migration](#native-pipe-migration). Batch code is in **`style.cpp` only** (no `style_batch.cpp`). **`style.hpp`** exports `NativeStyleInit` + `apply_style_props_batch`.

Implement the batch bridge in TypeScript (`prop.ts`, `index.ts`) and C++ (`style.cpp` only). Transition is applied in **`comp.cpp::setStyle`** from **`payload.transition`** (after `apply_style_props_batch`).

**Wiring:** `WRAPPED_JS_SETSTYLE` passes three args: `(payload, styleType, isInit)`. C++ unpacks `payload.batch` and `payload.transition` ([Batch-only native API](#batch-only-native-api) - no `payload.old`).

**Bootstrap init** (`render_bootstrap.cpp`): after `lvgljs_style_css_prop_init()` and `Native_lv_conf_Init(ctx, obj)`, call `NativeStyleInit(ctx)` so `LV_STYLE_CSS_*` ids exist before `g_css_prop_handlers` is populated.

### TypeScript (`prop.ts`, `index.ts`)

| Deliverable | Status |
|-------------|--------|
| `src/render/react/core/style/prop.ts` - `StylePipelineFn`, value types, `StyleAppendProp*`, all `Process*Prop`, `ProcessCssProp`, `CompactStylePropBatch` | Done |
| `NormalizeCoord` in `util.ts` (auto / % / px for batch path) | Done |
| `index.ts`: `StyleSheet.transform` collects pipe batch entries; `CompactStylePropBatch`; `nativeSetStyle({ batch, transition? }, styleType, isInit)` | Done |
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
| `comp.cpp`: `apply_style_props_batch(payload.batch)`, then `payload.transition` -> `setTransition` | Done |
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

Composite handlers (`CompSetScroll`, `CompSetGridLayout`, `CompSetImgTransform`, `CompSetChartZoom`) are file-scope in `style.cpp` and delegate to scroll/img/chart/position/display helpers. Unused per-prop **`CompSet*`** handlers were removed in [Batch-only native API](#batch-only-native-api).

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

**Status:** Done.

Migrate manifest `route: native` keys. Rule: no `result["key"]` or `util.ts` `Process*` write for a key that also has a batch entry.

### Pipe mutation contract

`StyleSheet.transform` passes one shared **`StyleTransformResult`** (`{ batch: [], transition?: ... }`) through **`StylePipelineList`**. Each pipe mutates that object in place; return values are ignored.

Each migrated pipe must:

1. Use `const batch = result.batch` (or receive typed `result: StyleTransformResult`)
2. Call `Process*Prop(batch, STYLE_PROP[...], value)` instead of `ProcessPx` / `ProcessPxOrPercent` / `ProcessColor` / etc. from `util.ts`
3. Stop writing migrated keys as string properties on `result` (including indirect writes via `util.ts` helpers)

Example (`padding.ts` - done):

```typescript
export function PaddingStyle(style: PaddingStyleType, result: StyleTransformResult) {
  const batch = result.batch;
  ProcessCoordProp(batch, STYLE_PROP.padding_top, style["padding-top"]);
  // ...
}
```

First migration commit (`padding.ts`): verify non-empty `payload.batch` reaches `apply_style_props_batch` in C++.

| Order | Pipes | Status |
|-------|-------|--------|
| 1 | `padding.ts`, `opacity.ts` | Done |
| 2 | `pos.ts`, `flex.ts` | Done |
| 3 | `background.ts`, `border.ts`, `outline.ts`, `shadow.ts`, `line.ts`, `arc.ts` | Done |
| 4 | `text.ts` (not `font-size`) | Done |
| 5 | `misc.ts` | Done |

**Out of scope:** `display.ts` (handler only); **`trans.ts`** (see [Transition-property improvements](#transition-property-improvements)).

**Done when:** all native manifest keys use `Process*Prop`; no legacy `Process*` imports in `pipe/*.ts`; `python scripts/style_migration_check.py --native` passes.


## Handler pipe migration

**Status:** Done.

| Pipe | Batch keys | Status |
|------|------------|--------|
| `display.ts` | `display` | Done |
| `pos.ts` | `position` | Done |
| `scroll.ts` | `scroll` (include `dir`); **`IsNullish`** + generated map key types | Done |
| `text.ts` | `font-size`, `text-overflow` - drop `font-size-1` | Done |
| `grid.ts` | `grid-layout`, `grid-cell` | Done |

**Out of scope:** **`trans.ts`** - see [Transition-property improvements](#transition-property-improvements).

**Done when:** no handler string keys from the listed pipes; smoke: grid, scroll, Window. **`python scripts/style_migration_check.py --handler`** passes.


## Transition-property improvements

**ID:** `style-transition-property-improve`. **Status:** Partial (core migration + resolver hardening + user docs done; optional smoke expansion).

**Scope:** all in-plan **`trans.ts`** work - `transition-property` side channel, transform CSS, handler transform keys (`img-transform`, `chart-zoom`), and resolver hardening. Separate from [Per-component style applicability](#per-component-style-applicability-future) (widget-type allowlists). **Not in this plan:** numeric **`transition-timing-function`** wire - tracked in repo **`TODO.md`**.

### Phases

| Phase | Focus | Status |
|-------|-------|--------|
| Prerequisites | Manifest `transition_typo_hints`, `transition_only`; codegen **`TRANSITION_PROP`**, helpers | Done |
| Batch bridge | `payload.transition` in `setStyle` -> `setTransition`; no batch handler for transition | Done |
| Baseline runtime | **`ResolveTransitionProperties(style)`** + typo/unknown hints wired in **`trans.ts`** | Done |
| **TransStyle migration** | Native transforms -> batch; handler keys -> batch; drop legacy string keys | Done |
| Hardening | C++ delay, timing warn, append-all props, user docs, smoke | Partial (delay, interim timing warn, append-all + LVGL dedup, **`transition.md`**, **`test/style/transition/2-4`** done; optional button smoke) |

### Transition side channel

| Field | Value |
|-------|-------|
| TS staging | `result.transition` on shared **`StyleTransformResult`**; `index.ts` copies to **`payload.transition`** |
| Wire field | `payload.transition` on `nativeSetStyle` arg 0 |
| Value | `[count, props[], durationMs, timingFunc, delayMs]` - slot 3 **string** today; numeric index out of plan (**`TODO.md`**) |
| C++ | `setStyle(ctx, payload, type, isinit)` -> `setTransition` when `payload.transition` is an array |

Not routed through `LV_STYLE_CSS_TRANSITION` or the batch array. Manifest may still list `transition` under handler groups for codegen; **`trans.ts`** sets **`result.transition`** (done).

**Apply order in `comp.cpp::setStyle`:** `apply_style_props_batch(payload.batch)`, then `payload.transition` (`setTransition`).

### Transition property ids (unify with `STYLE_PROP`)

**Goal:** delete the 84-entry hand map in `trans.ts`. Resolve `transition-property` tokens to **`lv_style_prop_t` values from codegen** (`STYLE_PROP` + `transition_only`), same source as batch native props.

```typescript
result.transition = [
  properties.length,
  properties,
  NormalizeTime(duration) ?? 0,
  func, // interim string; numeric index -> TODO.md
  NormalizeTime(delay) ?? 0,
];
```

`props[]` must hold full **`LvStylePropId`** values (what C++ `setTransition` casts to), not stripped ordinals.

| Before | Now |
|--------|-----|
| 84-key hand `transitionProperty` map | Generated **`TRANSITION_PROP`** in `lv_style_prop.ts` |
| Lookup: `transitionProperty[item]` | **`ResolveTransitionProperties(style)`** -> **`TRANSITION_PROP`** |
| Drift vs manifest / `STYLE_PROP` | One manifest drives batch + transition |

### Codegen (`style_prop_gen.py`)

**Done:** **`TRANSITION_PROP`** = all `STYLE_PROP` entries + `transition_only` (**106** tokens). **`TRANSITION_TYPO_HINTS`** (**15**, typed **`Record<string, TransitionPropToken>`** + **`as const`**). **`ResolveTransitionProperties`** in **`pipe/trans.ts`** (not codegen).

| Output | Role |
|--------|------|
| **`TRANSITION_TYPO_HINTS`** | Mis-written **transition-property** token -> valid token (generated in **`lv_style_prop.ts`**) |
| **`ResolveTransitionProperties`** | Hand-maintained in **`pipe/trans.ts`**; inline typo/unknown hints; **`ApplyTransitionDescriptor`** prints |
| **`TRANSITION_PROP`** | Generated token -> **`LvStylePropId`** map |

Validate in **`style_prop_validate.py`**: typo-hint targets exist; `transition_only.lv` in `lv_conf` export set.

### Transition-property runtime

**Gate:** `TransStyle` runs the transition block only when `style["transition-property"]` is truthy. Sibling keys (`transition-duration`, `transition-timing-function`, `transition-delay`) are ignored without it.

**Per-token resolution** inside **`ResolveTransitionProperties(style)`**:

| Input | Behavior |
|-------|----------|
| Mis-written token (`TRANSITION_TYPO_HINTS`) | Queue hint; drop token |
| Unknown token (not in **`TRANSITION_PROP`**) | Queue hint; drop token |
| Valid token in **`TRANSITION_PROP`** | Append prop id (append-all; duplicate ids allowed in **`props[]`**) |

**Duplicate prop ids:** TypeScript does **not** dedupe. **`lv_obj_set_state`** in LVGL skips props already in the active transition set when the state changes. Matches legacy append-all behavior.

**After filter:** when the gate passes, **`ApplyTransitionDescriptor`** sets **`result.transition`** even if `props.length === 0` (timing/duration still flow). Unknown tokens are dropped with hints. No special **`none`** token handling (legacy: empty **`props[]`** with timing/duration still applied).

### TransStyle migration (`trans.ts`)

**Done.** **`TransStyle`** split into **`ApplyTransitionDescriptor`** + **`ApplyTransformStyle`**.

| Route | Keys | Status |
|-------|------|--------|
| Side channel | `transition-property`, `transition-duration`, `transition-timing-function`, `transition-delay` | Done - **`result.transition`** via **`ResolveTransitionProperties`** |
| Native batch | `translateX`, `translateY` (from CSS `translate()`), `scale`, `scaleX`, `scaleY`, `rotate`, `transform-width`, `transform-height` | Done - `ProcessPxProp` / `ProcessScaleProp` / `ProcessDegProp` |
| Handler batch | `img-transform` (Image scale/rotate/origin), `chart-zoom` (Chart scaleX/scaleY) | Done - `ProcessCssProp(..., STYLE_PROP.img_transform` / `STYLE_PROP.chart_zoom, ...)` |
| Legacy drop | `result["img-origin"]` string key | Done - folded into **`img-transform`** `{ pivot }` batch |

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
  // ... build result.transition
}

export function TransStyle(style, result, compName) {
  ApplyTransitionDescriptor(style, result);
  ApplyTransformStyle(style, result, compName);
}
```

**Breaking change (landed):** legacy `transitionProperty` used stripped ids; **`ResolveTransitionProperties`** now emits full **`LvStylePropId`** values (correct C++ contract).

### LVGL / C++ transition support

**lvgljs C++:** no prop filter on **`props[]`**. **`CompSetTransition`** -> **`lv_style_transition_dsc_init`**.

| Prop kind | LVGL `trans_anim_cb` | Examples |
|-----------|---------------------|----------|
| color | `lv_color_mix` | `background-color`, `border-color` |
| num | linear interpolate | `width`, `opacity`, `translateX`, `scale` |
| enum / flags | step at 50% | `border-side`, `blend-mode` |
| ptr | snap (no blend) | `background-image`, `text-font` |
| meta | descriptor only | `transition` (id 102) - not a user token |

Per-widget applicability for transition tokens is [Optional cleanup](#per-component-style-applicability-future).

### Transition token reference

**`TRANSITION_PROP`** (106 tokens) is the spelling registry. C++ **`setTransition`** accepts any listed id; LVGL **`trans_anim_cb`** defines whether animation is smooth (color/num), stepped (enum), snap (ptr), or ineffective (handler virtual ids such as **`scroll`**, **`display`**, **`chart-zoom`**).

**Runtime today:** typo and unknown tokens get **`console.warn`** hints in **`ResolveTransitionProperties`**. Valid tokens are appended and passed through.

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

Legacy hand map had **84** tokens (~61 via **`STYLE_PROP`**, ~10 typo hints, remainder **`transition_only`**). Do not reintroduce a parallel id column; ids come from **`LvStyleProp.LV_STYLE_*`** only.

### Transition timing functions

**Out of plan scope.** Tracked in repo root **`TODO.md`** (manifest **`transition_timing_functions`** -> codegen -> numeric slot 3 in TS + C++).

**Interim (in plan, done):** **`ResolveTransitionTimingFunction`** in **`trans.ts`** validates CSS names, warns, falls back to **`linear`**. Wire slot 3 remains a **string**; C++ uses `JS_ToCStringLen` + string map in **`CompSetTransition`**.

| Layer | Today |
|-------|-------|
| TS `trans.ts` | Slot 3 **string**; local **`timing_function`** list + warn on unknown |
| C++ `setTransition` | `JS_ToCStringLen` on slot 3 |
| C++ `CompSetTransition` | string map lookup; unknown -> `linear` (silent) |
| Duplicates | Same 7 names in `trans.ts`, `style.cpp`, `animate.cpp` |

Do **not** implement manifest/codegen numeric wire under [Transition-property improvements](#transition-property-improvements); use **`TODO.md`** when scheduling that work.

### P0 - Runtime bug

| Item | File | Detail | Status |
|------|------|--------|--------|
| C++ **delay** fix | `style.cpp` **`CompSetTransition`** | **`lv_style_transition_dsc_init(..., time, delay, NULL)`** forwards **`delay`** from JS | Done |

### P1 - Resolver hardening

| Item | File | Detail | Status |
|------|------|--------|--------|
| Append-all prop ids | `trans.ts` | Valid tokens append every mapped id; no TS **`seen`** dedup (LVGL dedupes at runtime) | Done |
| Drop-summary hint | `trans.ts` | Dev hint when tokens dropped (typo/unknown) | Done |
| Timing name warn (interim) | `trans.ts` | Warn on unknown timing function; fallback **`linear`** | Done |

### P3 - Smoke and docs

| Item | Detail | Status |
|------|--------|--------|
| Smoke | **`test/style/transition`**, **`test/style/transition/2-4`**: typo, unknown, mixed | Done |
| User docs | **`doc/style/transition.md`** | Done |
| Optional smoke | **`test/button/*`** pressed transition | Not started |

### User docs plan hint (`doc/style/transition.md`)

Draft user-facing guide landed in main repo **`doc/style/transition.md`**. Sync when numeric timing wire lands (**`TODO.md`**, not this plan).

**Sections**

| Section | Content |
| ------- | ------- |
| Feature | Time, delay, easing path, animated properties |
| Value | Four transition keys (see below) |
| Usage | JSX example: `style` + `onPressedStyle` with all four keys |

**Value - `transition-property`** (use sub-bullets; parent line is the key name
only)

- Comma-separated **lvgljs style keys** (must match **`TRANSITION_PROP`**).
- Registry **`TRANSITION_PROP`**; **`ResolveTransitionProperties(style)`** ->
  **`{ properties, hints }`** (typo + unknown + drop summary); caller prints
  hints.
- Duplicate tokens may repeat in **`props[]`**; LVGL dedupes when applying
  state transitions.
- Not every registry token animates equally on every widget (handler virtual ids
  such as **`scroll`**, **`display`** do not interpolate via LVGL style
  transitions).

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

- C++ **`transition-delay`** applied correctly - **done**
- Resolver append-all; drop-summary + interim timing warn - **done**
- **`doc/style/transition.md`** + resolver smoke demos **`test/style/transition/2-4`** - **done**
- **`gen:all:check`** green - **done**

Numeric timing wire (slot 3 index) is **not** a plan exit criterion - see **`TODO.md`**.

### Suggested order

1. ~~C++ delay fix~~ - done
2. ~~Append-all props + drop-summary + interim timing warn~~ - done
3. ~~User docs + transition smoke demos~~ - done
4. [Optional cleanup](#optional-cleanup) (includes per-widget **`ResolveTransitionProperties(style, compName?)`** hints)

Numeric transition timing functions: repo **`TODO.md`** (out of plan).


## Batch-only native API

**Done.** `nativeSetStyle({ batch, transition? }, styleType, isInit)`; legacy string dispatch removed.

| Deliverable | Status |
|-------------|--------|
| `comp.cpp::setStyle` - no legacy loop on `payload.old` | Done |
| Delete `StyleManager::styles` | Done |
| `index.ts` - `{ batch, transition? }` only | Done |
| `WRAPPED_JS_SETSTYLE` - unchanged **3-arg** API | Done |
| `lvgljs.d.ts` - `StylePayload` type | Done |
| `util.ts` - legacy `Process*` removed; normalizers kept | Done |
| Dead per-prop `CompSet*` in `style.cpp` | Done - removed; 9 CSS handler composites remain |


## Optional cleanup
Inline small handlers, grid/font pure batch, rename `CompSetTextOverFLow`, drop `CompSetFontSize1`, shrink typo-hint maps, dev warning for unknown style keys, [Per-component style applicability](#per-component-style-applicability-future). All **`trans.ts`** work: [Transition-property improvements](#transition-property-improvements).

### Per-component style applicability (future)

**Status:** Not started. **Separate from** [Transition-property improvements](#transition-property-improvements) typo/unknown hints.

A style key can be valid globally (in **`STYLE_PROP`** or **`TRANSITION_PROP`**) but not meaningful on a given widget type (e.g. `arc-color` on `Button`, `flex-flow` on plain `Image`, `chart-zoom` on `Text`). Today the pipeline accepts all keys; LVGL may ignore them with no dev feedback. **`StyleSheet.transform(style, compName)`** already receives **`compName`** and passes it to pipes; hint helpers do not use it yet.

| Approach | Status |
|----------|--------|
| Typo hints (inline in **`ResolveTransitionProperties`**) | Done |
| Unknown transition token (inline in **`ResolveTransitionProperties`**) | Done |
| "Key missing on this style object" / `indirectStyleKey` / `HintTransitionPropNotInStyle` | Removed - wrong model |
| Per-widget applicability (`HintInapplicableStyleKey`, `HintInapplicableTransitionProp`; optional **`ResolveTransitionProperties(style, compName?)`**) | Future |

**Target (sketch):** manifest per-component allowlists; codegen **`COMPONENT_STYLE_KEYS`** / **`COMPONENT_TRANSITION_TOKENS`**; helpers return hint strings (callers print); **`ResolveTransitionProperties(style, compName)`** when transition hints need component context. Audit from LVGL part usage, pipe routing, and [Bridge & Component Alignment Plan](Bridge-&-Component-Alignment-Plan). Dev hints only until validated on real widgets.

### Pipe migration gates

| Route | Check | Current |
|-------|--------|---------|
| All (quoted literals) | `python scripts/style_migration_check.py` | **0 / 83** explicit `result["key"]` writes |
| Legacy `Process*` in pipes | grep `pipe/*.ts` for `util.ts` `ProcessColor` / `ProcessPx` / `ProcessEnum` imports | **0 / 16** pipes |
| `Process*Prop` in pipes | grep `pipe/*.ts` for `prop.ts` batch API | **16 / 16** pipes |
| native | `--native` | passes |
| handler | `--handler` | passes |

`style_migration_check.py` matches quoted `result["key"]` literals only.

---

## Key decisions

| Topic | Decision |
|-------|----------|
| **scroll-dir** | Support via grouped `STYLE_PROP["scroll"]` -> `{ css: { dir?, - } }`; C++ unpack in [Batch bridge](#batch-bridge) |
| **font-size-1** | Drop in [Handler pipe migration](#handler-pipe-migration); single `ProcessCssProp(..., STYLE_PROP["font-size"], ...)` |
| **Batch transport** | **TS:** pipes append to shared **`result.batch`**. **Native:** `nativeSetStyle({ batch, transition? }, styleType, isInit)`. **C++:** `apply_style_props_batch` then `setTransition` |
| **Batch dispatch** | By value tag (`css` / `num` / `color` / `ptr`), not prop-id range |
| **Transition transport** | **TS:** `result.transition`; **`index.ts`** -> **`payload.transition`**. **C++:** `setTransition` when array. Slot 3 **string** (interim); numeric index **`TODO.md`** |
| **Pipe migration** | All pipes on **`result.batch`**; **`style_migration_check.py`** green |
| **Batch file layout** | Single TU: **`style.cpp`** (batch dispatch + 9 CSS handler composites); no `style_batch.cpp`, no **`StyleManager::styles`** |
| **transition-property ids** | **`TRANSITION_PROP`** + **`ResolveTransitionProperties(style)`** -> **`{ properties, hints }`**; append-all valid ids (LVGL dedupes); interim timing validate in **`trans.ts`**. Per-widget applicability: [future](#per-component-style-applicability-future) |
| **transition-timing-function** | User CSS stays string; interim validate in **`trans.ts`**. Numeric wire + codegen: **`TODO.md`** (out of plan) |

---

## Expected outcome

| Phase | State |
|-----------|-------|
| After [Batch bridge](#batch-bridge) | C++ applies batch + transition side channels; TS wiring in `index.ts` |
| After [Native pipe migration](#native-pipe-migration) | All native props via batch - **done** |
| After [Handler pipe migration](#handler-pipe-migration) | Listed handler pipes on batch - **done** |
| After [Batch-only native API](#batch-only-native-api) | No string dispatch; **`nativeSetStyle({ batch, transition? }, ...)`** - **done** |
| After [Transition-property improvements](#transition-property-improvements) | Resolver, docs, smoke demos - **done** (optional button smoke); numeric timing wire in **`TODO.md`** - **not started** |
| After [Optional cleanup](#optional-cleanup) | Typo-map shrink, applicability hints - **not started** |

---

## Pitfalls

1. Do not reintroduce string-key dispatch or **`payload.old`** while batch path is live.
2. Do not double-emit batch + string key for the same property ([Native pipe migration](#native-pipe-migration) / [Handler pipe migration](#handler-pipe-migration)).
3. Do not hand-roll `StyleAppendProp*` in pipes - use `Process*Prop`.
4. Do not allocate a local batch array - append to shared **`result.batch`** per [pipe mutation contract](#pipe-mutation-contract).
5. Do not use `Number(ptr)` - use `bigint`.
6. `value.css` must match what existing `CompSet*` already parse.
7. Do not hand-edit `lv_style_prop.ts`.
8. Recursive `StylePropValueCSS` must use an interface for the object branch - `Record<string, StylePropValueCSS>` on a self-referencing type alias triggers TS circular-reference errors.
9. Do not treat **0 / 83** as full migration progress - it counts quoted `result["key"]` literals only; dynamic `result[key]` writes via `util.ts` would not be counted.

---

## Verification

```powershell
yarn run gen:all:check
python scripts/style_migration_check.py
python scripts/style_migration_check.py --native
python scripts/style_migration_check.py --handler
```

**Note:** `gen:all:check` runs `tsc --noEmit` as part of the gate. Codegen validators (`style_prop_validate`, `style_migration_check`, etc.) can also be run individually via `python scripts/codegen.py --check` steps.

### Smoke matrix

| Area | Check |
|------|-------|
| Coords | `width: auto`, `50%`, `left: 10` |
| Flex | `display: flex`, justify/align |
| Grid | template + cell |
| Transition | property + duration + delay + timing-function |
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

## File impact (current)

| File | Role |
|------|------|
| `lv_style_prop.ts` | Generated: `STYLE_PROP`, `TRANSITION_PROP`, `TRANSITION_TYPO_HINTS`, `PROP_VALUE_KIND` |
| `style/index.ts` | `nativeSetStyle({ batch, transition? }, styleType, isInit)` |
| `prop.ts` | `StyleTransformResult` + batch API (`Process*Prop`, `CompactStylePropBatch`) |
| `pipe/trans.ts` | **`ResolveTransitionProperties`** (inline typo/unknown hints); batch transforms; interim **`ResolveTransitionTimingFunction`**; **`result.transition`** |
| `pipe/scroll.ts` | Handler **`scroll`** batch; **`IsNullish`** guards; **`style_keys`** map key types |
| `lvgljs.d.ts` | `StylePayload`, `StylePropBatch`, `StylePropTransition` |
| `comp.cpp` / `comp.hpp` | `setStyle`: `payload.batch` + optional `payload.transition` |
| `render_bootstrap.cpp` | `NativeStyleInit` after LVGL / `lv_conf` init |
| `util.ts` | Normalizers only (`NormalizePx`, `NormalizeTime`, `NormalizeCoord`, ...) |
| `pipe/*.ts` | All 16 pipes mutate **`result.batch`** |
| `style.cpp` | Batch dispatch + 9 CSS handler composites; dead per-prop **`CompSet*`** removed |
| `style.hpp` | `NativeStyleInit`, `apply_style_props_batch`, `CompSetTransition`, `CompSetAnimation` |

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
