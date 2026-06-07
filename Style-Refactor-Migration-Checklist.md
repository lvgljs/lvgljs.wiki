# Style Refactor - Migration Checklist

Phases are additive until [Batch-only native API](#batch-only-native-api). See [Style System Refactor](Style-System-Refactor) for design detail. Editing rules: [Home - Plan conventions](Home#plan-conventions) (no Changes section; no ghost references to removed items).

## Phases

`#` is display order only. **ID** is the stable slug; **Title** is the section heading and link text. Use `[Title](#id)` for links. Renumber rows when phases are inserted or removed.

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `style-prerequisites` | [Style prerequisites](#style-prerequisites) | Manifest, codegen, `LV_STYLE_CSS_*` extend, CI gate | Done |
| 2 | `style-ts-batch-api` | [TypeScript batch API](#typescript-batch-api) | `prop.ts` batch API (not pipe migration) | Done |
| 3 | `style-cpp-batch-bridge` | [C++ batch bridge](#c-batch-bridge) | C++ batch bridge + payload `nativeSetStyle` | Done |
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
- [ ] `yarn run gen:all:check` fully green - blocked on `tsc --noEmit` (`Disposable` in `@txikijs/types`)

---


## TypeScript batch API
- [x] `src/render/react/core/style/prop.ts` - `STYLE_PROP_TRANSITION`, `StylePipelineFn`, value types, `StyleAppendProp*`, all `Process*Prop`, `CompactStylePropBatch`
- [x] `NormalizeCoord` in `util.ts`
- [x] `yarn run bundle` (API only; **no pipe E2E**)

Handler keys in `STYLE_PROP` are codegen output from [Style prerequisites](#style-prerequisites); pipe wiring starts at [Native pipe migration](#native-pipe-migration).

---


## C++ batch bridge
**Done.** C++ dispatch and payload `nativeSetStyle` wiring complete. **No pipe E2E in this phase** - batch is empty at runtime until [Native pipe migration](#native-pipe-migration). Batch code is in **`style.cpp` only** (no `style_batch.cpp`). **`style.hpp`** exports `NativeStyleInit` + `apply_style_props_batch`.

### C++ native batch (`style.cpp`)

| Function / symbol | Purpose |
|----------|---------|
| `parse_style_value`, `free_parsed_style_value` | Parse `{ css \| num \| color \| ptr }`; `css` key wins if multiple |
| `apply_style_props_batch` | Iterates `payload.batch`; `switch (parsed.tag)`: `Css` -> handler map; `Num`/`Color`/`Ptr` -> `lv_style_set_prop` |
| `NativeStyleInit` | Populates `g_css_prop_handlers` once at bootstrap |

### C++ CSS handlers

- [x] `g_css_prop_handlers` (**9** `CompSet*` entries; transition excluded); dispatch when value has `css` key, not prop-id range
- [x] Removed `lvgljs_is_lv_style_css_prop`, `lvgljs_lv_style_css_first` / `_last` from `lv_style_prop_extend`
- [x] Renamed composite handlers: `CompSetScroll`, `CompSetGridLayout`, `CompSetImgTransform`, `CompSetChartZoom`
- [x] Inlined dispatch (no `apply_css_handler`, `native_style_set_prop`, `css_prop_handler` template)
- [x] Transition via `payload.transition` -> `setTransition` (not `LV_STYLE_CSS_TRANSITION` batch)

### Wiring

- [x] `comp.cpp` - legacy loop on `payload.styles`, then `apply_style_props_batch(payload.batch)`, then `payload.transition`
- [x] `index.ts` - `payload = { batch, styles: result, transition? }`; `nativeSetStyle(payload, styleType, isInit)`
- [x] `render_bootstrap.cpp` - `NativeStyleInit` after `lvgljs_style_css_prop_init` / `Native_lv_conf_Init`
- [x] `ninja` succeeds

All **`trans.ts`** work: [Transition-property improvements](#transition-property-improvements). **`padding.ts`** and other pipes: [Native pipe migration](#native-pipe-migration).

---


## Native pipe migration
**Rule:** migrated pipe must not write the same key to `result` (including via `util.ts` `Process*` helpers).

### Pipe return contract (prerequisite)

`StyleSheet.transform` only merges pipe return values when they are **arrays**. Today pipes return `result` (object), so batch is always `[]`.

Each migrated pipe must:

1. Allocate `const batch: StylePropBatch = []`
2. Call `Process*Prop(batch, STYLE_PROP[...], value)` instead of legacy `ProcessPx` / `ProcessPxOrPercent` / etc.
3. **Return `batch`** (or `void`) - not `result`
4. Stop writing migrated keys to `result`

First commit: migrate `padding.ts`, verify non-empty `payload.batch` in C++.

Replace `ProcessPx` / `ProcessPxOrPercent` -> `ProcessCoordProp(batch, STYLE_PROP[key], value)`; pipe returns batch entries.

**Order:**

1. `padding.ts`, `opacity.ts`
2. `pos.ts`, `flex.ts`
3. `background.ts`, `border.ts`, `outline.ts`, `shadow.ts`, `line.ts`, `arc.ts`
4. `text.ts` (not `font-size`)
5. `misc.ts`

**Out of scope:** `display.ts` (handler only); **`trans.ts`** ([Transition-property improvements](#transition-property-improvements)).

### Done when

- [ ] All native manifest keys use `Process*Prop`
- [ ] No legacy `Process*` imports in `pipe/*.ts`
- [ ] All migrated pipes return `StylePropBatch` (not `result`)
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

**Note:** full **`--handler`** pass also requires **`trans.ts`** migration in the transition phase (e.g. `img-origin`).

### Done when

- [ ] No handler string keys from the listed pipes
- [ ] Smoke: grid, scroll, Window
- [ ] Full **`python scripts/style_migration_check.py --handler`** green after **`trans.ts`** migrates

---


## Transition-property improvements

**ID:** `style-transition-property-improve`. All **`trans.ts`** work. See [Style System Refactor - Transition-property improvements](Style-System-Refactor#transition-property-improvements).

### Baseline

- [x] **`TRANSITION_PROP`**, **`TRANSITION_TYPO_HINTS`**, codegen helpers
- [x] **`HintMiswrittenTransitionProp`**, **`HintUnknownTransitionProp`**, **`ResolveTransitionProperties(style)`** (generated)
- [x] C++ `payload.transition` -> `setTransition`
- [ ] **`trans.ts`** uses **`ResolveTransitionProperties`** (still has hand `transitionProperty` map with stripped ids)
- [x] **`trans.ts`** writes **`STYLE_PROP_TRANSITION`** on `result`; **`index.ts`** copies to **`payload.transition`**

### TransStyle migration (not started)

- [ ] Native transforms (`translate*`, `scale`, `rotate`, `transform-width`, `transform-height`) -> batch `Process*Prop`
- [ ] Image: `scale` / `rotate` / `transform-origin` -> **`STYLE_PROP["img-transform"]`** batch
- [ ] Chart: `scaleX` / `scaleY` -> **`STYLE_PROP["chart-zoom"]`** batch
- [ ] Drop **`result["img-origin"]`** and other legacy string keys from **`trans.ts`**
- [ ] **`ApplyTransitionDescriptor`** + **`ApplyTransformStyle`** split

### P0 - C++ delay

- [ ] **`CompSetTransition`**: pass **`delay`** to **`lv_style_transition_dsc_init`** (today hardcoded `0`)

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

**Partial:** batch and transition are on `payload` (hybrid 3-arg `nativeSetStyle` wiring done).

1. `comp.cpp::setStyle` - skip legacy loop on `payload.styles`; `payload` is `{ batch, transition? }` only
2. Delete `StyleManager::styles`
3. `prop.ts` / pipes - remove `STYLE_PROP_TRANSITION` Symbol; `trans.ts` sets `payload.transition` directly
4. `index.ts` - `comp.nativeSetStyle({ batch, transition? }, styleType, isInit)`; stop building `styles: result`
5. `WRAPPED_JS_SETSTYLE` - unchanged **3-arg** API: `(payload, styleType, isInit)` (same for Window)
6. `lvgljs.d.ts` - declare `nativeSetStyle(payload: StylePayload, styleType, isInit)` on components
7. Remove legacy `Process*` wrappers from `util.ts`; keep normalizers

### Done when

- [ ] No string-key style dispatch (`StyleManager::styles` gone)
- [ ] No `Symbol.for("lvgljs.stylePropTransition")`; no `payload.styles`
- [x] Batch and transition on `payload` (no C++ Symbol atoms)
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
python scripts/style_migration_check.py
python scripts/style_migration_check.py --native
python scripts/style_migration_check.py --handler
```

**Note:** `gen:all:check` may fail on `tsc --noEmit` until `@txikijs/types` `Disposable` is resolved. Codegen validators pass independently.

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

| File | After [C++ batch bridge](#c-batch-bridge) (hybrid) | After [Batch-only native API](#batch-only-native-api) |
|------|---------------------|---------------|
| `lv_style_prop.ts` | 72 `STYLE_PROP`, `TRANSITION_TYPO_HINTS`, `TRANSITION_PROP`, `PROP_VALUE_KIND` from codegen | unchanged |
| `style_prop_helpers.ts` | **`ResolveTransitionProperties`**; + `ResolveTransitionTimingFunction` (planned) | unchanged |
| `style/index.ts` | `nativeSetStyle({ batch, styles: result, transition? }, styleType, isInit)` | `nativeSetStyle({ batch, transition? }, styleType, isInit)` |
| `prop.ts` | batch API + `STYLE_PROP_TRANSITION` Symbol (copied to `payload.transition`) | batch helpers only; no Symbols |
| `lvgljs.d.ts` | `StylePayload`, `StylePropBatch`, `StylePropTransition` | add `nativeSetStyle` on component instances |
| `pipe/trans.ts` | legacy `transitionProperty` map + Symbol on `result` | batch transforms; `payload.transition` directly |
| `util.ts` | + `NormalizeCoord`; legacy `Process*` wrappers remain | normalizers only |
| `pipe/*.ts` | legacy `util.ts` `Process*`; return `result` not batch | return `StylePropBatch`; no legacy writes |
| `comp.cpp` / `comp.hpp` | `setStyle(ctx, payload, type, isInit)`; reads `payload.styles`, `payload.batch`, `payload.transition` | `payload` is `{ batch, transition? }` only |
| `style.cpp` | legacy `CompSet*` + batch bridge (single TU) | batch only; no `StyleManager::styles` |
| `style.hpp` | `NativeStyleInit`, `apply_style_props_batch` | unchanged |

---

## Doc sanity (auto-verified)

Last verified: 2026-06-07 against repo generators and migration scripts.

| Metric | Value |
|--------|-------|
| `style_prop_manifest.json` props | 85 (62 native route + 19 handler route + 2 legacy_only + 2 post) |
| `STYLE_PROP` (gen) | 72 (62 native keys + 10 handler groups) |
| `lv_conf` manifest sections | 25 |
| `lv_conf.ts` exports | 289 |
| `style_keys` maps | 12 generated files under `src/render/react/core/style_keys/` |
| Explicit `result["key"]` writes | **22 / 83** (quoted literals only) |
| Legacy `Process*` in pipes | **16 / 16** pipes |
| `Process*Prop` in pipes | **0 / 16** pipes |
| C++ batch + transition | `StylePayload` `{ batch, styles, transition? }`; 3-arg `nativeSetStyle` (no Symbol atoms on `result`) |
| `gen:all:check` | Codegen validators pass; `tsc --noEmit` blocked on `@txikijs/types` |

**Codegen:** `yarn run gen:all` / `yarn run gen:all:check` (`package.json`); orchestrated by `scripts/codegen.py` (see [Style System Refactor](Style-System-Refactor)).
