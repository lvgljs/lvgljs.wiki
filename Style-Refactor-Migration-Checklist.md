# Style Refactor - Migration Checklist

Phases are additive until [Batch-only native API](#batch-only-native-api). See [Style System Refactor](Style-System-Refactor) for design detail. Editing rules: [Home - Plan conventions](Home#plan-conventions) (no Changes section; no ghost references to removed items).

## Phases

`#` is display order only. **ID** is the stable slug; **Title** is the section heading and link text. Use `[Title](#id)` for links. Renumber rows when phases are inserted or removed.

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `style-prerequisites` | [Style prerequisites](#style-prerequisites) | Manifest, codegen, `LV_STYLE_CSS_*` extend, CI gate | Done |
| 2 | `style-ts-batch-api` | [TypeScript batch API](#typescript-batch-api) | `prop.ts` batch API (not pipe migration) | Done |
| 3 | `style-cpp-batch-bridge` | [C++ batch bridge](#c-batch-bridge) | C++ batch bridge + CSS handlers + `padding.ts` E2E spike | Partial |
| 4 | `style-native-pipes` | [Native pipe migration](#native-pipe-migration) | Native-route pipe batch migration | Not started |
| 5 | `style-handler-pipes` | [Handler pipe migration](#handler-pipe-migration) | Handler-route pipes -> `Process*Prop` / batch | Not started |
| 6 | `style-transition-property-improve` | [Transition-property improvements](#transition-property-improvements) | **`trans.ts`**: side channel, transform batch, timing wire, smoke | Partial |
| 7 | `style-batch-only` | [Batch-only native API](#batch-only-native-api) | Drop string dispatch and Symbol side channels | Partial |
| 8 | `style-optional-cleanup` | [Optional cleanup](#optional-cleanup) | Optional shrink/cleanup | Not started |

- [Style prerequisites](#style-prerequisites)
- [TypeScript batch API](#typescript-batch-api)
- [C++ batch bridge](#c-batch-bridge)
- [Native pipe migration](#native-pipe-migration)
- [Handler pipe migration](#handler-pipe-migration)
- [Transition-property improvements](#transition-property-improvements)
- [Batch-only native API](#batch-only-native-api)
- [Optional cleanup](#optional-cleanup)

---


## Style prerequisites
- [x] `scripts/style_prop_manifest.json`
- [x] `transition_typo_hints` + `transition_only` in manifest; generated `lv_style_prop.ts` + `style_prop_helpers.ts`
- [ ] `src/render/react/core/style/pipe/trans.ts` - **`ResolveTransitionProperties(style)`** wired (helpers/codegen done)
- [x] `lv_conf_manifest.json` `lv_style_prop_meta` symbols (`LV_STYLE_PROP_*` flags from `misc/lv_style.h`)
- [x] `scripts/style_prop_gen.py` + `style_prop_validate.py` (emit / validate `lv_style_prop.ts`)
- [x] Generated `lv_style_prop.ts` - **72** `STYLE_PROP` entries (62 native keys + 10 handler groups) and `PROP_VALUE_KIND`
- [x] `scripts/codegen.py` - `yarn run gen:all` / `gen:all:check`
- [x] `scripts/style_migration_check.py` in `gen:all:check`
- [x] `lv_style_prop_extend.h` / `.cpp` (virtual `LV_STYLE_CSS_*` props)

---


## TypeScript batch API
- [x] `src/render/react/core/style/prop.ts` - `STYLE_PROP_TRANSITION`, `StylePipelineFn`, value types, `StyleAppendProp*`, all `Process*Prop`, `CompactStylePropBatch`
- [x] `NormalizeCoord` in `util.ts`
- [x] `yarn run bundle` succeeds
- [x] `yarn run gen:all:check`

Handler keys in `STYLE_PROP` are codegen output from [Style prerequisites](#style-prerequisites); wiring pipes to batch starts at [C++ batch bridge](#c-batch-bridge).

---


## C++ batch bridge
**Partial.** C++ dispatch and direct-arg `nativeSetStyle` wiring are done; **no pipe returns batch entries yet** (`padding.ts` E2E pending). Batch code is in **`style.cpp` only** (no `style_batch.cpp`). **`style.hpp`** exports `NativeStyleInit` + `apply_style_props_batch`.

### C++ native batch (`style.cpp`)

| Function / symbol | Purpose |
|----------|---------|
| `parse_style_value`, `free_parsed_style_value` | Parse `{ css \| num \| color \| ptr }`; `css` key wins if multiple |
| `apply_style_props_batch` | Iterates `batch` native arg; `switch (parsed.tag)`: `Css` -> handler map; `Num`/`Color`/`Ptr` -> `lv_style_set_prop` |
| `NativeStyleInit` | Populates `g_css_prop_handlers` once at bootstrap |

### C++ CSS handlers

- [x] `g_css_prop_handlers` (**9** `CompSet*` entries; transition excluded); dispatch when value has `css` key, not prop-id range
- [x] Removed `lvgljs_is_lv_style_css_prop`, `lvgljs_lv_style_css_first` / `_last` from `lv_style_prop_extend`
- [x] Renamed composite handlers: `CompSetScroll`, `CompSetGridLayout`, `CompSetImgTransform`, `CompSetChartZoom`
- [x] Inlined dispatch (no `apply_css_handler`, `native_style_set_prop`, `css_prop_handler` template)
- [x] Transition via `transition` native arg -> `setTransition` (not `LV_STYLE_CSS_TRANSITION` batch)

### Wiring

- [x] `comp.cpp` - legacy string loop, then `batch` arg, then `transition` arg
- [x] `index.ts` - `StyleSheet.transform` collects pipe batch; `nativeSetStyle(result, transition, batch, styleType, isInit)`
- [x] `render_bootstrap.cpp` - `NativeStyleInit` after `lvgljs_style_css_prop_init` / `Native_lv_conf_Init`
- [ ] `padding.ts` E2E - pipe returns batch via `ProcessCoordProp`; no `result["padding-*"]`
- [ ] `trans.ts` - **`ResolveTransitionProperties(style)`**; no hand `transitionProperty` map
- [x] `ninja` succeeds

---


## Native pipe migration
**Rule:** migrated pipe must not write the same key to `result["key"]`.

Replace `ProcessPx` / `ProcessPxOrPercent` -> `ProcessCoordProp(batch, STYLE_PROP[key], value)`; pipe returns batch entries (no `result["key"]` for migrated keys).

**Order:**

1. `padding.ts`, `opacity.ts` *(padding E2E spike is last [C++ batch bridge](#c-batch-bridge) gate)*
2. `pos.ts`, `flex.ts`
3. `background.ts`, `border.ts`, `outline.ts`, `shadow.ts`, `line.ts`, `arc.ts`
4. `text.ts` (not `font-size`)
5. `misc.ts`

**Out of scope:** `display.ts` (handler only); **`trans.ts`** ([Transition-property improvements](#transition-property-improvements)).

### Done when

- [ ] All native manifest keys use `Process*Prop`
- [ ] No `ProcessPxOrPercent` in pipes
- [ ] `python scripts/style_migration_check.py --native` passes

---


## Handler pipe migration
| Pipe | Batch keys |
|------|------------|
| `display.ts` | `display` |
| `pos.ts` | `position` |
| `scroll.ts` | `scroll` (include `dir`) |
| `text.ts` | `font-size`, `text-overflow` - **drop `font-size-1`** |
| `grid.ts` | `grid-layout`, `grid-cell` |

**Out of scope:** **`trans.ts`** - [Transition-property improvements](#transition-property-improvements).

### Done when

- [ ] No handler string keys from pipes
- [ ] `python scripts/style_migration_check.py --handler` passes
- [ ] Smoke: grid, scroll, Window

---


## Transition-property improvements

**ID:** `style-transition-property-improve`. All **`trans.ts`** work. See [Style System Refactor - Transition-property improvements](Style-System-Refactor#transition-property-improvements).

### Baseline

- [x] **`TRANSITION_PROP`**, **`TRANSITION_TYPO_HINTS`**, codegen helpers
- [x] **`HintMiswrittenTransitionProp`**, **`HintUnknownTransitionProp`**, **`ResolveTransitionProperties(style)`** (generated)
- [x] C++ `transition` native arg -> `setTransition`
- [ ] **`trans.ts`** uses **`ResolveTransitionProperties`** (still has hand `transitionProperty` map with stripped ids)
- [x] **`trans.ts`** writes **`STYLE_PROP_TRANSITION`** on `result` (passed as native arg)

### TransStyle migration (not started)

- [ ] Native transforms (`translate*`, `scale`, `rotate`, `transform-width`, `transform-height`) -> batch `Process*Prop`
- [ ] Image: `scale` / `rotate` / `transform-origin` -> **`STYLE_PROP["img-transform"]`** batch
- [ ] Chart: `scaleX` / `scaleY` -> **`STYLE_PROP["chart-zoom"]`** batch
- [ ] Drop **`result["img-origin"]`** and other legacy string keys from **`trans.ts`**
- [ ] **`ApplyTransitionDescriptor`** + **`ApplyTransformStyle`** split

### P0 - C++ delay

- [ ] **`CompSetTransition`**: pass **`delay`** to **`lv_style_transition_dsc_init`**

### P1 - Resolver hardening

- [ ] Dedupe **`LvStylePropId`** in **`ResolveTransitionProperties`**
- [ ] **`transition-property: none`** semantics + **`doc/style/transition.md`**
- [ ] Drop-summary dev hint when tokens ignored
- [ ] Interim warn on unknown **`transition-timing-function`**

### P2 - Transition timing functions

- [ ] Manifest **`transition_timing_functions`** + **`ResolveTransitionTimingFunction`**
- [ ] Wire slot 3 numeric index; C++ static pointer array

### P3 - Audit and smoke

- [ ] Manifest **`transition_unsupported`** (optional) after LVGL audit
- [x] Token audit table: [TRANSITION_PROP token audit](Style-System-Refactor#transition_prop-token-audit) (`scripts/transition_prop_audit_gen.py`)
- [ ] Smoke: typo, unknown, mixed tokens; full **`LvStyleProp`** ids in C++
- [ ] Update **`doc/style/transition.md`** per [User docs plan hint](Style-System-Refactor#user-docs-plan-hint-docstyletransitionmd)

### Done when

- [ ] No legacy string keys from **`trans.ts`**; transforms on batch
- [ ] C++ **`transition-delay`** works end-to-end
- [ ] P1-P2 complete; transition smoke matrix passes

---


## Batch-only native API

**Partial:** batch and transition are already direct `nativeSetStyle` args.

1. `comp.cpp::setStyle` - batch + transition only; drop legacy **string-key** loop (`StyleManager::styles`)
2. Delete `StyleManager::styles`
3. `prop.ts` / pipes - remove `STYLE_PROP_TRANSITION` Symbol; pipeline passes plain transition array
4. `index.ts` - `comp.nativeSetStyle(batch, transition?, styleType, isInit)`; remove transitional `result` object
5. `WRAPPED_JS_SETSTYLE` - 3- or 4-arg API: `(batch, styleType, isInit)` or `(batch, transition, styleType, isInit)`; drop `result` (same for Window)
6. Remove legacy `Process*` wrappers from `util.ts`; keep normalizers

### Done when

- [ ] No string-key style dispatch (`StyleManager::styles` gone)
- [ ] No `Symbol.for("lvgljs.stylePropTransition")`; no transitional `result` object
- [x] Batch and transition passed as direct native args (no C++ Symbol atoms)
- [ ] Full widget demo passes

---


## Optional cleanup
Inline small handlers, grid/font pure batch, rename `CompSetTextOverFLow`, drop `CompSetFontSize1`, shrink typo-hint maps, [Per-component style applicability](Style-System-Refactor#per-component-style-applicability-future). All **`trans.ts`** work: [Transition-property improvements](Style-System-Refactor#transition-property-improvements).

### Per-component style applicability (future)

- [ ] Manifest + codegen: applicable style/transition keys per **`compName`**
- [ ] **`HintInapplicableStyleKey`**, **`HintInapplicableTransitionProp`** (separate from typo / unknown hints)
- [ ] Wire into **`StyleSheet.transform`** and **`ResolveTransitionProperties(style, compName)`**

See [Style System Refactor - Per-component style applicability](Style-System-Refactor#per-component-style-applicability-future).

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

| File | After [TypeScript batch API](#typescript-batch-api) | After [Batch-only native API](#batch-only-native-api) |
|------|---------------------------|---------------|
| `lv_style_prop.ts` | 72 `STYLE_PROP`, `TRANSITION_TYPO_HINTS`, `TRANSITION_PROP`, `PROP_VALUE_KIND` from codegen | unchanged |
| `style_prop_helpers.ts` | `HintMiswrittenTransitionProp`, **`ResolveTransitionProperties`** from codegen | unchanged |
| `style/index.ts` | `StyleSheet.transform`; `nativeSetStyle(result, keys, ...)` + Symbol batch | `nativeSetStyle(batch, styleType, isInit)` |
| `prop.ts` | batch API + `STYLE_PROP_BATCH` + `STYLE_PROP_TRANSITION` Symbols | batch helpers only; no Symbols |
| `pipe/trans.ts` | **`ResolveTransitionProperties(style)`** + `STYLE_PROP_TRANSITION` | unchanged |
| `util.ts` | + `NormalizeCoord`; legacy `Process*` wrappers remain | normalizers only |
| `pipe/*.ts` | still legacy `result["key"]` | batch only |
| `style.cpp` | legacy `CompSet*` + batch bridge (single TU) | batch only; no `StyleManager::styles` |
| `style.hpp` | minimal batch entry points | `NativeStyleInit`, `apply_style_props_batch_from_obj` only |

---

## Doc sanity (auto-verified)

Last verified: 2026-06-05 against repo generators and `yarn run gen:all:check`.

| Metric | Value |
|--------|-------|
| `style_prop_manifest.json` props | 84 (61 native route + 19 handler route entries) |
| `STYLE_PROP` (gen) | 71 (61 native keys + 10 handler groups) |
| `lv_conf` manifest sections | 25 |
| `lv_conf.ts` exports | 289 |
| `style_keys` maps | 12 generated files under `src/render/react/core/style_keys/` |
| Pipe migration | Manifest batch keys with legacy result[...] writes: 22/82 |
| C++ batch + transition | `style.cpp` batch atom; `comp.cpp` transition atom in `setStyle` |

**Codegen:** `yarn run gen:all` / `yarn run gen:all:check` (`package.json`); orchestrated by `scripts/codegen.py` (see [Style System Refactor](Style-System-Refactor)).
