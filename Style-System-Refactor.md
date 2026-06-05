# Style System Refactor

Route **all** style properties through a numeric batch channel (`StylePropBatch`: `[[propId, valueObj], ...]`). TypeScript normalizes CSS; C++ reads typed value objects and calls `lv_style_set_prop` or existing `CompSet*` handlers.

During [C++ batch bridge](#c-batch-bridge) through [Handler pipe migration](#handler-pipe-migration), transitional Symbol side channels on the style `result` object carry batch and transition data: `lvgljs.stylePropBatch` (numeric props + CSS handler groups) and `lvgljs.stylePropTransition` (transition descriptor array). [Batch-only native API](#batch-only-native-api) removes both Symbols, string-key `result`, and the legacy `keys` / `keys.length` native API.

**Goal:** remove `StyleManager::styles` (`std::unordered_map<std::string, CompSetStyle*>`).

**Constraint:** keep legacy string dispatch until every pipe migrates. Add batch alongside; delete string path only in [Batch-only native API](#batch-only-native-api).

Editing rules: [Home - Plan conventions](Home#plan-conventions) (no Changes section; no ghost references to removed items).

## Milestones

`#` is display order only. **ID** is the stable checklist slug; **Title** is the section heading and link text. Use `[Title](#title-slug)` where the slug matches VS Code / GitHub rules (e.g. `[TypeScript batch API](#typescript-batch-api)`). Renumber rows when milestones are inserted or removed.

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `style-prerequisites` | [Style prerequisites](#style-prerequisites) | Manifest, codegen, `LV_STYLE_CSS_*` extend, CI gate | Done |
| 2 | `style-ts-batch-api` | [TypeScript batch API](#typescript-batch-api) | `prop.ts` batch API | Done |
| 3 | `style-cpp-batch-bridge` | [C++ batch bridge](#c-batch-bridge) | C++ batch in `style.cpp` + CSS handlers + `padding.ts` E2E | Done |
| 4 | `style-native-pipes` | [Native pipe migration](#native-pipe-migration) | Native-route pipes -> `Process*Prop` / batch | Not started |
| 5 | `style-handler-pipes` | [Handler pipe migration](#handler-pipe-migration) | Handler-route pipes + `TRANSITION_PROP` in `trans.ts` | Not started |
| 6 | `style-batch-only` | [Batch-only native API](#batch-only-native-api) | Drop string dispatch and Symbol side channels | Not started |
| 7 | `style-optional-cleanup` | [Optional cleanup](#optional-cleanup) | Optional shrink/cleanup | Not started |

Milestones are additive until [Batch-only native API](#batch-only-native-api).

---

## Current status

**[Style prerequisites](#style-prerequisites)** through [C++ batch bridge](#c-batch-bridge) are complete. **Next:** [Native pipe migration](#native-pipe-migration) (native-route pipe batch migration).

Verify from repo root:

```powershell
yarn run gen:all:check
```

| Metric | Value |
|--------|-------|
| `LvStyleProp` count | 123 symbols (native + virtual `LV_STYLE_CSS_*` from `lv_conf.cpp`) |
| `STYLE_PROP` | 71 entries (61 native keys + 10 handler groups) |
| `TRANSITION_PROP` | 120 tokens + `resolveTransitionProp()` |
| `PROP_VALUE_KIND` | TS-only kind map (includes ptr props not yet in pipes) |
| `lv_conf.ts` exports | 289 constants in 25 sections |
| `style_keys` maps | 12 generated files under `src/render/react/core/style_keys/` |
| Pipe migration | **22 / 82** manifest batch keys still write `result["css-key"]` |
| Native-route dual-path | **15** keys fail `style_migration_check.py --native` |
| Handler-route dual-path | **8** keys fail `style_migration_check.py --handler` |
| `Process*Prop` in pipes | `padding.ts` only (batch); `trans.ts` uses `STYLE_PROP_TRANSITION` |
| C++ batch | `style.cpp`: batch bridge + `NativeStyleInit` |
| C++ transition | `comp.cpp`: `STYLE_PROP_TRANSITION` in `setStyle` |
| `trans.ts` transition ids | Still uses hand `transitionProperty` map ([Handler pipe migration](#handler-pipe-migration): switch to `resolveTransitionProp`) |

**CI gate:** `yarn run gen:all:check` (orchestrated by `scripts/codegen.py --check`).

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

### Current

```
CSS -> TS pipeline -> result
  +-- result[STYLE_PROP_BATCH]                     -> apply_style_props_batch_from_obj
  +-- result[STYLE_PROP_TRANSITION]                -> comp.cpp setStyle -> setTransition
  +-- result["padding-top"], result["display"], ...  -> comp.cpp keys loop -> StyleManager::styles (unmigrated)
  +-- post.ts                                      -> setBackgroundImage / setArcImage (async)
```

String dispatch: `Object.keys(result)` -> `StyleManager::styles[key]` -> `CompSet*`.

### Target

```
CSS -> TS pipeline
  -> batch: [[propId, valueObj], ...]
  -> transition?: [count, props[], duration, func, delay]
  -> nativeSetStyle(result, keys, ..., styleType, isInit)   // transitional Symbol side channels
  -> apply_style_props_batch_from_obj(ctx, instance, style, style_obj, style_type)
       read STYLE_PROP_BATCH -> apply_style_props_batch
       per entry: parse_style_value -> switch (tag)
         Css   -> g_css_prop_handlers[prop](instance, style, ctx, css)  // 9 CompSet*; not transition
         Num   -> lv_style_set_prop(..., { num })
         Color -> lv_style_set_prop(..., { color })
         Ptr   -> lv_style_set_prop(..., { ptr })
  -> comp.cpp setStyle reads STYLE_PROP_TRANSITION -> setTransition
```

**Transitional period** ([C++ batch bridge](#c-batch-bridge) through [Handler pipe migration](#handler-pipe-migration)): TS stores batch on `result[STYLE_PROP_BATCH]` and transition on `result[STYLE_PROP_TRANSITION]` (`Symbol.for(...)`); C++ reads both via file-local `JSAtom`s (init once in `NativeStyleInit`). `index.ts` still passes legacy string `result` + `Object.keys(result)` for unmigrated props. Transition is **not** in the batch and **not** a `result["transition"]` string key.

**[Batch-only native API](#batch-only-native-api):** remove both Symbols, both C++ atoms, string-key `result`, and `keys` / `keys.length`. Pipeline passes batch (+ transition) directly; `nativeSetStyle(batch, styleType, isInit)` only.

**Apply order in `comp.cpp::setStyle`:** legacy `StyleManager::styles` string loop, then `apply_style_props_batch_from_obj`, then `STYLE_PROP_TRANSITION` side channel (`setTransition`). **`PostProcessStyle`** in `index.ts` runs after `nativeSetStyle` (async images unchanged).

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

---

## Codegen

| File | Role |
|------|------|
| `scripts/style_prop_manifest.json` | Source of truth |
| `scripts/style_prop_gen.py` | Emits `lv_style_prop.ts` |
| `scripts/style_prop_validate.py` | Manifest coverage + stale check for `lv_style_prop.ts` |
| `scripts/style_keys_manifest.json` | Enum map source of truth |
| `scripts/style_keys_gen.py` / `style_keys_validate.py` | Enum maps under `style_keys/` (12 maps) |
| `scripts/lv_conf_gen.py` | LVGL constants -> `lv_conf.ts` / `lv_conf.cpp` |
| `scripts/event_map_gen.py` | Event name -> id map |
| `scripts/style_migration_check.py` | Pipe migration progress / dual-path guards |
| `scripts/markdown_normalize.py` | Enforce ASCII `-` instead of em/en dashes in `doc/**/*.md`, `src/**/*.md`, and comments in `src/**/*.{ts,cpp,h,hpp}` |
| `src/render/react/core/lv_style_prop.ts` | Generated - do not edit |

**yarn scripts** (`package.json`)

| Script | Purpose |
|--------|---------|
| `yarn run gen:all` | Regenerate all outputs (writes files) |
| `yarn run gen:all:check` | CI gate: codegen validators + `markdown_normalize.py --check` (no writes) |
| `yarn run bundle` | Bundle demo/test JSX via `build.js` |
| `yarn run typecheck` | `tsc --noEmit` (also run by `codegen.py`) |

**`gen:all:check` steps** (via `scripts/codegen.py --check`): `lv_conf_gen`, `style_prop_validate`, `style_keys_validate`, `enum_alias_gen`, `style_migration_check`, `markdown_normalize`.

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

`ProcessCoordProp` replaces `ProcessPxOrPercent` in pipes (uses `NormalizeCoord` from `util.ts`).

Enum string maps live in `src/render/react/core/style_keys/` (import from `../../style_keys` in pipes).

---

## Handler batch (9 groups in `STYLE_PROP_BATCH`)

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

## Transition side channel (`STYLE_PROP_TRANSITION`)

| Field | Value |
|-------|-------|
| Symbol | `Symbol.for("lvgljs.stylePropTransition")` |
| Payload | `[count, props[], durationMs, timingFunctionName, delayMs]` |
| C++ | `g_style_prop_transition_atom` in `comp.cpp`; `setStyle` -> `setTransition` |

Not routed through `LV_STYLE_CSS_TRANSITION` or `STYLE_PROP_BATCH`. Manifest may still list `transition` under handler groups for codegen; pipes must use `STYLE_PROP_TRANSITION`.

### Transition property ids (unify with `STYLE_PROP`)

**Goal:** delete the 84-entry hand map in `trans.ts`. Resolve `transition-property` tokens to **`lv_style_prop_t` values from codegen** (`STYLE_PROP` + generated aliases), same source as batch native props.

`trans.ts` writes transition payloads on **`STYLE_PROP_TRANSITION`**, not on `STYLE_PROP_BATCH` or `result["transition"]`:

```typescript
result[STYLE_PROP_TRANSITION] = [
  count,
  props[],
  durationMs,
  timingFunctionName,
  delayMs,
];
```

C++ reads the same symbol in `comp.cpp::setStyle` (`g_style_prop_transition_atom`, lazy init) -> `BasicComponent::setTransition`.

`props[]` must hold **`lv_style_prop_t` values** (what C++ `setTransition` casts to). Those values must come from the **same codegen registry as batch style** (`STYLE_PROP` / `LvStyleProp`), not a second hand-maintained ordinal map.

| Today | Target |
|-------|--------|
| 84-key `transitionProperty` object with bare ordinals (`width: 1`, ...) | Generated **`TRANSITION_PROP`** in `lv_style_prop.ts` |
| Lookup: `transitionProperty[item]` | `resolveTransitionProp(item)` -> `TRANSITION_PROP[item]` |
| Drift vs manifest / `STYLE_PROP` | One manifest drives batch + transition |

| Milestone | Transition work |
|-----------|-----------------|
| [Style prerequisites](#style-prerequisites) (done) | Manifest `transition_aliases` + `transition_only`; `style_prop_gen.py` emits **`TRANSITION_PROP`**; `lv_conf` **meta flag** symbols in `lv_style_prop_meta` |
| [C++ batch bridge](#c-batch-bridge) (done) | C++ `STYLE_PROP_TRANSITION` side channel; no `LV_STYLE_CSS_TRANSITION` batch handler; TS `result[STYLE_PROP_TRANSITION]`; no `comp.cpp` `"transition"` loop |
| [Native pipe migration](#native-pipe-migration) | `trans.ts` transforms -> native batch only |
| [Handler pipe migration](#handler-pipe-migration) | `TRANSITION_PROP` / `resolveTransitionProp()` in `trans.ts`; **remove `transitionProperty`**; smoke proves `props[]` full `LvStyleProp` values |
| [Optional cleanup](#optional-cleanup) (optional) | Drop legacy alias keys once docs/apps use manifest css names; dev warning on unknown token |

#### Codegen (`style_prop_gen.py`)

**Done:** `TRANSITION_PROP` = all `STYLE_PROP` entries + aliases + `transition_only` (**120** tokens). `resolveTransitionProp(token)` exported from `lv_style_prop.ts`.

Emit alongside `STYLE_PROP`:

1. **`TRANSITION_PROP`** - `Record<string, LvStylePropId>`:
   - Every native manifest `css` key -> `LvStyleProp.<lv>` (same as `STYLE_PROP`)
   - Every handler group name used in transitions -> same id as `STYLE_PROP` (e.g. `display`, `font-size`)
   - **`transition_aliases`** in manifest: legacy token -> alias target css key, then resolve like `STYLE_PROP`
   - **`transition_only`**: tokens with no batch css key but valid `lv` symbol (e.g. `align` -> `LV_STYLE_ALIGN`)

2. **`resolveTransitionProp(token: string): LvStylePropId | undefined`** - thin lookup + optional dev warning ([Optional cleanup](#optional-cleanup))

Validate in `style_prop_validate.py`: alias targets exist; `transition_only.lv` in `lv_conf` export set.

#### `trans.ts` target ([Handler pipe migration](#handler-pipe-migration))

```typescript
import { STYLE_PROP_TRANSITION } from "../prop";
import { resolveTransitionProp } from "../../lv_style_prop";

const properties = style["transition-property"]
  .split(",")
  .map((s) => s.trim())
  .map((token) => resolveTransitionProp(token))
  .filter((id): id is number => id !== undefined);

result[STYLE_PROP_TRANSITION] = [
  properties.length,
  properties,
  NormalizeTime(duration),
  func,
  delay,
];
```

**Breaking change ([Handler pipe migration](#handler-pipe-migration)):** legacy `transitionProperty` used stripped ids (`width: 1`). `STYLE_PROP["width"]` is `LV_STYLE_WIDTH` (`1 | LV_STYLE_PROP_LAYOUT_REFR`, etc.). C++ `setTransition` already stores `lv_style_prop_t`; full values are the correct contract. PR for [Handler pipe migration](#handler-pipe-migration) must include transition smoke (see checklist).

**Not in `TRANSITION_PROP`:** handler-only tokens without an lv target (rare); `transition` meta id `102` is descriptor metadata, not a user `transition-property` token.

#### Manifest fields (`style_prop_manifest.json`)

Also supports `transition_exclude_tokens`. Example:

```json
"transition_aliases": {
  "shadow-ofs-x": "shadow-offset-x",
  "shadow-ofs-y": "shadow-offset-y",
  "translate-x": "translateX",
  "translate-y": "translateY",
  "transform-scale": "scale",
  "transform-rotate": "rotate",
  "padding-row": "row-spacing",
  "padding-column": "column-spacing",
  "background-grad-dir": "background-grad-color-dir",
  "text-decor": "text-decoration",
  "line-height": "line-spacing",
  "boder-post": "border-side"
},
"transition_only": [
  { "token": "align", "lv": "LV_STYLE_ALIGN" },
  { "token": "base-dir", "lv": "LV_STYLE_BASE_DIR" },
  { "token": "clip-corner", "lv": "LV_STYLE_CLIP_CORNER" },
  { "token": "background-main-stop", "lv": "LV_STYLE_BG_MAIN_STOP" },
  { "token": "background-grad-stop", "lv": "LV_STYLE_BG_GRAD_STOP" },
  { "token": "background-dither-mode", "lv": "LV_STYLE_BG_DITHER_MODE" },
  { "token": "background-image-opacity", "lv": "LV_STYLE_BG_IMG_OPA" },
  { "token": "background-image-recolor", "lv": "LV_STYLE_BG_IMG_RECOLOR" },
  { "token": "background-image-recolor-opacity", "lv": "LV_STYLE_BG_IMG_RECOLOR_OPA" },
  { "token": "background-image-tiled", "lv": "LV_STYLE_BG_IMG_TILED" },
  { "token": "line-dash-width", "lv": "LV_STYLE_LINE_DASH_WIDTH" },
  { "token": "line-dash-gap", "lv": "LV_STYLE_LINE_DASH_GAP" },
  { "token": "line-opacity", "lv": "LV_STYLE_LINE_OPA" },
  { "token": "text-opacity", "lv": "LV_STYLE_TEXT_OPA" },
  { "token": "color-filter-opacity", "lv": "LV_STYLE_COLOR_FILTER_OPA" },
  { "token": "animate-time", "lv": "LV_STYLE_ANIM_TIME" },
  { "token": "animate-speed", "lv": "LV_STYLE_ANIM_SPEED" },
  { "token": "blend-mode", "lv": "LV_STYLE_BLEND_MODE" }
]
```

Legacy hand map had `transform-pivot-x` / `transform-pivot-y` (110/111) with no matching `lv_style_prop_t` in LVGL - audit usage before adding to `transition_only` or drop as unsupported.

Adjust `transition_only` after auditing real `transition-property` usage (some legacy keys may be typos kept only for compat).

**Ptr / post props** (`background-image`, `arc-image`, `background-grad`, `color-filter-dsc`): keep as `transition_only` only if C++ transition path supports them; otherwise omit and document as unsupported.

Do not reintroduce a parallel id column in the manifest; the only numeric id is `LvStyleProp.LV_STYLE_*` from `lv_conf`.

#### `lv_conf` exports

| Need | Action |
|------|--------|
| All `transition_only.lv` symbols | Already in `lv_style_prop_t` enum section or `unmapped` list - must stay exported |
| Meta flags (`LV_STYLE_PROP_LAYOUT_REFR`, ...) | Optional `lv_conf_manifest.json` **symbols** section `lv_style_prop_meta` from `misc/lv_style.h` - useful for docs/tests, **not** required for `TRANSITION_PROP` lookup |
| Virtual handler ids (`display`, `font-size`) | Already via `LV_STYLE_CSS_*` in extend section |

Run `yarn run gen:all` after manifest / `lv_conf_manifest` edits.

#### Timing functions

Unchanged: `linear`, `ease-in`, `ease-out`, `ease-in-out`, `overshoot`, `bounce`, `step` (`timing_function` in `trans.ts` until moved to `style_keys`).

#### Legacy map reference (alias audit)

The old hand map in `trans.ts` listed **84** tokens. After unification:

- **~61** resolve via `STYLE_PROP` css keys
- **~10** via `transition_aliases` (legacy names)
- **remainder** via `transition_only` or dropped as unsupported

---

## C++ batch bridge

Implement the batch bridge in **`style.cpp` only** (no `style_batch.cpp`). Transition side channel is read in **`comp.cpp::setStyle`** after `apply_style_props_batch_from_obj`. **`style.hpp`** exports only `NativeStyleInit` and `apply_style_props_batch_from_obj`.

**Transitional period:** TypeScript writes `result[STYLE_PROP_BATCH]` and `result[STYLE_PROP_TRANSITION]` (`prop.ts`). C++ batch via `g_style_prop_batch_atom` in `NativeStyleInit`; transition via `g_style_prop_transition_atom` in `comp.cpp` (lazy init on first `setStyle`). Do not call `JS_NewSymbol` / `JS_ValueToAtom` per `setStyle`.

### `apply_style_props_batch` (anonymous namespace)

| Helper | Role |
|--------|------|
| `parse_style_value` | Reads `css` / `num` / `color` / `ptr` from value object (`css` wins if multiple keys) |
| `free_parsed_style_value` | Frees dup'd `css` JSValue after each entry |
| `init_css_prop_handlers` | Fills `g_css_prop_handlers` once in `NativeStyleInit` (after `lvgljs_style_css_prop_init`) |

Per batch entry, `switch (parsed.tag)`:

| Tag | C++ action |
|-----|------------|
| `Css` | `g_css_prop_handlers.find(prop)` -> `CompSet*(instance, style, ctx, css)` or log skip |
| `Num` / `Color` / `Ptr` | Build `lv_style_value_t`, `lv_style_set_prop(style, prop, lv_v)` |

**No** prop-id range check (`lvgljs_is_lv_style_css_prop` removed). **No** wrapper functions (`apply_css_handler`, `native_style_set_prop`); dispatch is inline in the switch.

### `g_css_prop_handlers` (9 entries, transition excluded)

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

Composite handlers (`CompSetScroll`, `CompSetGridLayout`, `CompSetImgTransform`, `CompSetChartZoom`) live in the anonymous namespace and delegate to existing file-scope `CompSet*` helpers.

**[Batch-only native API](#batch-only-native-api)**: drop both TS Symbols, both C++ atoms, and transitional `keys` / `keys.length` API. `NativeCompSetStyle` receives batch (+ optional transition) and `(styleType, isInit)`.

Transition uses `this->setTransition` in `BasicComponent::setStyle` (no `user_data` indirection).

---

## Component-aware routing

| Pipe | Behavior |
|------|----------|
| `opacity.ts` | Image -> `STYLE_PROP["img-opacity"]`, else `opacity` |
| `trans.ts` | Image `scale` -> img-transform ([Handler pipe migration](#handler-pipe-migration)), else native `scale` |
| `flex.ts` | Native flex props only when `display === "flex"` |

---


## Style prerequisites
| Deliverable | Status |
|-------------|--------|
| `scripts/style_prop_manifest.json` (+ `transition_aliases`, `transition_only`) | Done |
| `scripts/style_prop_gen.py` + `style_prop_validate.py` | Done |
| Generated `src/render/react/core/lv_style_prop.ts` | Done |
| `lv_conf_manifest.json` - `lv_style_prop_meta` symbols (`LV_STYLE_PROP_*` flags) | Done |
| `scripts/codegen.py` - `gen:all` / `gen:all:check` | Done |
| `style_migration_check.py` in `gen:all:check` | Done |
| `lv_style_prop_extend.h` / `.cpp` (virtual `LV_STYLE_CSS_*`) | Done |
| `yarn run gen:all:check` green | Done |


## TypeScript batch API
| Deliverable | Status |
|-------------|--------|
| `src/render/react/core/style/prop.ts` - `STYLE_PROP_BATCH`, `STYLE_PROP_TRANSITION`, value types, `StyleAppendProp*`, all `Process*Prop`, `ProcessCssProp`, `compactStylePropBatch`, `assertNoLegacyKey` | Done |
| `NormalizeCoord` in `util.ts` (auto / % / px for batch path) | Done |
| `yarn run bundle` + `yarn run gen:all:check` | Done (API only; pipes not wired) |

Handler group keys in generated `STYLE_PROP` (`display`, `position`, `scroll`, `grid-layout`, `grid-cell`, `font-size`, `text-overflow`, `img-transform`, `chart-zoom`; `transition` id remains in manifest but **pipes use `STYLE_PROP_TRANSITION`**, not batch) come from [Style prerequisites](#style-prerequisites) codegen, not pipe migration.


## C++ batch bridge
| Deliverable | Status |
|-------------|--------|
| Batch bridge in **`style.cpp`** (no separate `style_batch.cpp`; helpers in anonymous namespace) | Done |
| **`style.hpp`** - `NativeStyleInit`, `apply_style_props_batch_from_obj` only (signature: `instance`, no `BasicComponent*`) | Done |
| CSS handler dispatch: `g_css_prop_handlers` maps 9 `LV_STYLE_CSS_*` ids to `CompSet*`; `{ css }` tag only; **no** `LV_STYLE_CSS_TRANSITION` handler | Done |
| `apply_style_props_batch`: `switch (parsed.tag)` inline dispatch | Done |
| Transition side channel: `g_style_prop_transition_atom` in `comp.cpp::setStyle` -> `setTransition` | Done |
| `comp.cpp`: legacy string loop, then batch, then `STYLE_PROP_TRANSITION` | Done |
| `render_bootstrap` calls `NativeStyleInit` | Done |
| `index.ts` compacts `result[STYLE_PROP_BATCH]` | Done |
| `padding.ts` E2E via `ProcessCoordProp` (no `result["padding-*"]`) | Done |
| `trans.ts` E2E via `result[STYLE_PROP_TRANSITION]` (no `result["transition"]`) | Done |

All batch logic lives in **`style.cpp`** (file-local `parse_style_value` / `apply_style_props_batch` in an anonymous namespace). Do **not** add `style_batch.cpp`.

### Infrastructure (prep for [C++ batch bridge](#c-batch-bridge) through [Batch-only native API](#batch-only-native-api))

These reduce magic numbers and drift; they do **not** replace batch dispatch.

| Area | Deliverable |
|------|-------------|
| Codegen | `scripts/codegen.py` - single entry `gen:all` / `gen:all:check` |
| Style keys | 12 enum maps under `src/render/react/core/style_keys/` (`flex`, `grid`, `text`, `scroll`, ...) |
| Enum aliases | `part_type_map`, `state_type_map`, `align_type_map`, `style_type_map` via `enum_alias_gen` |
| LVGL config | `lv_conf_gen` - 289 constants / 25 sections from LVGL headers |
| Validation | `style_prop_validate` + `style_prop_gen` (check vs write split); `style_keys_validate`; `style_migration_check` |
| Docs gate | `markdown_normalize` - ASCII `-` in `gen:all:check` |
| Pipe hardening | `LV_SIZE_CONTENT`, `LV_GRID_FR`, percent encoding, `scroll.ts` (renamed from `scoll.ts`), `STYLE_TYPE` in components |
| Platform | MSVC build, Windows CI, txiki 26.5, GUI screenshot harness |


## Native pipe migration
Migrate manifest `route: native` keys. Rule: no `result["key"]` for a key that also has a batch entry.

| Order | Pipes |
|-------|-------|
| 1 | `padding.ts` (done in [C++ batch bridge](#c-batch-bridge)), `opacity.ts` |
| 2 | `pos.ts`, `flex.ts` |
| 3 | `background.ts`, `border.ts`, `outline.ts`, `shadow.ts`, `line.ts`, `arc.ts` |
| 4 | `text.ts` (not `font-size`) |
| 5 | `trans.ts` (**transform** only; not `transition-property`) |
| 6 | `misc.ts` |

**Out of scope:** `display.ts` (handler only; see [Handler pipe migration](#handler-pipe-migration)).

**Done when:** all native manifest keys use `Process*Prop`; no `ProcessPxOrPercent` in pipes; `python scripts/style_migration_check.py --native` passes.


## Handler pipe migration
| Pipe | Batch keys |
|------|------------|
| `display.ts` | `display` |
| `pos.ts` | `position` |
| `scroll.ts` | `scroll` (include `dir`) |
| `text.ts` | `font-size`, `text-overflow` - drop `font-size-1` |
| `grid.ts` | `grid-layout`, `grid-cell` |
| `trans.ts` | `img-transform`, `chart-zoom` (batch); `transition-property` via `TRANSITION_PROP` / `resolveTransitionProp()` |

**Done when:** no handler string keys from pipes; `style_migration_check.py --handler` passes; `trans.ts` has no `transitionProperty` object; smoke: grid, transition, scroll, Window.


## Batch-only native API

1. `comp.cpp::setStyle` - batch + transition only; drop legacy string-key loop (`StyleManager::styles`)
2. Delete `StyleManager::styles`
3. `prop.ts` / pipes - remove `STYLE_PROP_BATCH` and `STYLE_PROP_TRANSITION` Symbols; pipeline passes plain batch + optional transition array
4. `index.ts` - `comp.nativeSetStyle(batch, styleType, isInit)` (or merged payload); remove `Object.keys(result)`, style `result` object, and `keys` / `keys.length`
5. `WRAPPED_JS_SETSTYLE` - 3-arg API: `(batch, styleType, isInit)`; drop style object + keys array + length (same for Window)
6. Remove C++ `g_style_prop_batch_atom`, `g_style_prop_transition_atom`, and `apply_style_props_batch_from_obj`


## Optional cleanup
Inline small handlers, grid/font/transition pure batch, rename `CompSetTextOverFLow`, drop `CompSetFontSize1`, shrink `transition_aliases`, dev warning for unknown `transition-property` tokens.

### Pipe migration gates

| Route | Check | Current |
|-------|--------|---------|
| All | `python scripts/style_migration_check.py` | **22 / 82** dual-path keys |
| native | `--native` | 15 failing keys |
| handler | `--handler` | 8 failing keys |

---

## Key decisions

| Topic | Decision |
|-------|----------|
| **scroll-dir** | Support via grouped `STYLE_PROP["scroll"]` -> `{ css: { dir?, - } }`; C++ unpack in [C++ batch bridge](#c-batch-bridge) |
| **font-size-1** | Drop in [Handler pipe migration](#handler-pipe-migration); single `ProcessCssProp(..., STYLE_PROP["font-size"], ...)` |
| **Batch transport (transitional)** | **TS:** `result[STYLE_PROP_BATCH]` (`Symbol.for("lvgljs.stylePropBatch")`). **C++:** `apply_style_props_batch_from_obj` -> `switch (parsed.tag)`; `{ css }` -> `g_css_prop_handlers`; else `lv_style_set_prop` |
| **Batch dispatch** | By value tag (`css` / `num` / `color` / `ptr`), not `lvgljs_is_lv_style_css_prop` prop-id range |
| **Transition transport (transitional)** | **TS:** `result[STYLE_PROP_TRANSITION]`. **C++:** `comp.cpp::setStyle` reads `g_style_prop_transition_atom` -> `setTransition` |
| **Batch file layout** | Single translation unit: **`style.cpp`** for batch + transition bridge + legacy `CompSet*` + `StyleManager::styles`; no `style_batch.cpp` |
| **[Batch-only native API](#batch-only-native-api) transport** | Remove `STYLE_PROP_BATCH` and `STYLE_PROP_TRANSITION` Symbols, both C++ atoms, legacy `result` string keys, and `keys` / `keys.length` from `nativeSetStyle` |
| **transition-property ids** | Single registry: **`TRANSITION_PROP` generated from manifest**. [Handler pipe migration](#handler-pipe-migration): `trans.ts` drops hand map; `props[]` uses full `LvStyleProp` values. Transport stays on `STYLE_PROP_TRANSITION` (not `LV_STYLE_CSS_TRANSITION` batch). [Optional cleanup](#optional-cleanup): optional alias cleanup |

---

## Expected outcome

| Milestone | State |
|-----------|-------|
| After [C++ batch bridge](#c-batch-bridge) (now) | C++ applies native and CSS handler batch entries; unmigrated pipes still use string loop |
| After [Native pipe migration](#native-pipe-migration) | Native props via batch; handler string keys still active |
| After [Handler pipe migration](#handler-pipe-migration) | All pipes emit batch only (dual-path count **0 / 82**); string loop still runs for safety until [Batch-only native API](#batch-only-native-api) |
| After [Batch-only native API](#batch-only-native-api) | Batch-only dispatch; no `StyleManager::styles`; `nativeSetStyle(batch, styleType, isInit)` - no Symbol, no string-key `result`, no `keys` / `keys.length` |

---

## Pitfalls

1. Do not delete `StyleManager::styles` while pipes still emit `result["key"]`.
2. Do not double-emit batch + string key for the same property ([Native pipe migration](#native-pipe-migration) / [Handler pipe migration](#handler-pipe-migration)).
3. Do not hand-roll `StyleAppendProp*` in pipes - use `Process*Prop`.
4. Do not use `Number(ptr)` - use `bigint`.
5. `value.css` must match what existing `CompSet*` already parse.
6. Do not hand-edit `lv_style_prop.ts`.
7. Recursive `StylePropValueCSS` must use an interface for the object branch - `Record<string, StylePropValueCSS>` on a self-referencing type alias triggers TS circular-reference errors.

---

## Verification

```powershell
yarn run gen:all:check
python scripts/style_migration_check.py --native
python scripts/style_migration_check.py --handler
```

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

| File | After [C++ batch bridge](#c-batch-bridge) (now) | After [Batch-only native API](#batch-only-native-api) |
|------|---------------------|---------------|
| `lv_style_prop.ts` | 71 `STYLE_PROP` from codegen | unchanged |
| `prop.ts` | batch API + `STYLE_PROP_BATCH` + `STYLE_PROP_TRANSITION` Symbols | batch helpers only; no Symbols |
| `util.ts` | + `NormalizeCoord`; legacy `Process*` wrappers remain | normalizers only |
| `pipe/*.ts` | mostly legacy `result["key"]`; `padding.ts` on batch | batch only |
| `style.cpp` | legacy `CompSet*` + batch bridge (single TU) | batch only; no `StyleManager::styles` |
| `style.hpp` | minimal batch entry points | `NativeStyleInit`, `apply_style_props_batch_from_obj` only |
| `index.ts` | `nativeSetStyle(result, keys, keys.length, -)` + Symbol batch | `nativeSetStyle(batch, styleType, isInit)` |

---

## Documentation conventions

Markdown under `doc/` must use ASCII hyphen (`-`) instead of Unicode em dash (U+2014) or en dash (U+2013). Enforced by `markdown_normalize.py --check` in `gen:all:check`. After editing docs locally, run `yarn run gen:all` if CI reports stale punctuation.

**Plan pages:** do not add a "Changes" or changelog section. Edit history belongs in git; use milestone status and checkboxes for completed work. When removing content from a plan, delete all remaining references to it (no ghost links or stale status). See [Home - Plan conventions](Home#plan-conventions).

Related docs:

| Doc | Contents |
|-----|----------|
| [Style Refactor Migration Checklist](Style-Refactor-Migration-Checklist) | Phase checkboxes, verification commands |
| Property guides (`display.md`, `flex.md`, `grid.md`, ...) | CSS-to-LVGL mapping per property group |
