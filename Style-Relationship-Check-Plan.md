# Style relationship check - plan

Generate a **valid style relationship report**: every **style_type key** (primary) traced through pipe, internal **cppKey** routing, `lv_style_set_*`, `lv`, and `transition`, classified as **REAL**, **VIRTUAL**, **ERROR**, or **UNUSED** (orphan cppKeys).

**Prerequisite (done):** [transition_lvgl_compare.json](transition_lvgl_compare.json) - one-to-one `trans_key` <-> `LV_STYLE_*` for v8.3.0 baseline (84/84 matched). Generator: `doc/wiki/transition_lvgl_compare.py`.

**Previous attempt removed:** `style_relationship_collect.py`, `style_relationship_check.py`, `style_relationship_parsers.py`, `collected.json`, `style_prop_manifest.json`, `Style-Relationship-Report.md`. Redo with the design below.

After every edit under `doc/wiki/`:

```powershell
python scripts/normalize_markdown.py --root doc/wiki
```

Use ASCII `->` / `<->` in wiki text (see `scripts/normalize_common.py`).

---

## Goal

One script produces a report developers can trust:

- Shows the full chain per **style_type key** (`key` -> internal `cppKey`(s) -> `lv` -> `transition`). cppKey is implementation detail, not the user-facing name.
- Classifies each primary row **REAL**, **VIRTUAL**, or **ERROR**; orphan C++ handlers as **UNUSED**.
- Does **not** re-derive transition <-> LVGL at check time; reads `transition_lvgl_compare.json` only.
- Fails CI on stale output, compare JSON mismatches, or any **ERROR** row; does **not** fail on VIRTUAL or **UNUSED** rows.

---

## REAL / VIRTUAL / ERROR / UNUSED classifier

### Full picture

**Primary rows:** one per style_type key. **Supplementary rows:** one per orphan cppKey. cppKey is an internal routing name (pipe + C++), never the user-facing identity.

```text
style_type key -> pipe -> internal cppKey(s) -> lv_style_set_* -> lv -> transition
                              |                       |                    ^
                              v                       v                    |
                         style_pipe_map.json     style/**/*.cpp     transition_lvgl_compare.json

C++ map key not in claimed-cppKeys union (any style_type parent)
                              |
                              v
                           UNUSED
```

### Classifier flow

**Primary rows** (one per style_type key): test **ERROR** first, then **REAL**. If neither, **VIRTUAL**.

**Supplementary rows** (one per orphan cppKey): any C++ map key not in the claimed-cppKeys union -> **UNUSED**.

```text
                          style_type key
                                |
              Is wiring broken? (no cppKey, or
              redirect/fan-out target not in C++ map)
                                |
                       yes -----+----- no
                        |              |
                        v              v
                     ERROR     Is it a clean baseline slot?
                                 - every cppKey has exactly 1 lv_style_set_*
                                 - all cppKeys share ONE lv_symbol
                                 - that lv is in compare JSON with match: true
                                       |
                              yes -----+----- no
                               |              |
                               v              v
                             REAL          VIRTUAL

        C++ StyleManager key not in claimed-cppKeys union
                                |
                                v
                             UNUSED
```

### Status meaning

**ERROR**, **REAL**, and **UNUSED** have positive definitions. **VIRTUAL** is the default for wired style_type keys that are not ERROR and not REAL.

| Status | Definition | Fails CI |
|--------|------------|:--------:|
| **ERROR** | Wiring broken: no internal cppKey for the style_type key at all, or a redirect/fan-out names a cppKey not in the C++ map | Yes |
| **REAL** | Every internal cppKey has exactly 1 `lv_style_set_*`, all collapse to the **same** baseline `lv_symbol`, and the compare row has `match: true` | No |
| **VIRTUAL** | **Not ERROR and not REAL.** Wired but not one clean baseline slot (0 or >=2 setters, extension lv, shorthand with mixed lv, no compare row, `match` false, ...) | No |
| **UNUSED** | C++ map has a cppKey that no style_type key claims (not direct, variant, redirect target, shorthand fan-out, or component branch). Handler exists; pipe never routes to it. | No |

### ERROR vs UNUSED (opposite directions)

| Direction | Status | Meaning |
|-----------|--------|---------|
| style_type key -> no cppKey | **ERROR** | User-facing key is unwired |
| cppKey -> no style_type key | **UNUSED** | C++ handler exists but no style_type parent |

### Pipe wiring patterns (from code)

| Pattern | What pipe does | Status effect | Examples (source) |
|---------|----------------|---------------|--------------------|
| **Direct** | style_type name is itself a C++ map key | classify that handler | `column-spacing` (`pos.ts` -> C++ `column-spacing`) |
| **Redirect** | `foo` -> `bar`; pipe writes `bar`, `bar` in C++ map | status from `bar`'s handler | `flex-direction`, `flex-wrap` -> `flex-flow` (`flex.ts`) |
| **Variant (same lv)** | pipe writes one of several cppKeys at runtime, all hit the **same** setter/lv | REAL (collapses to one lv) | `width`/`width_pct`, `left`/`left_pct` (`ProcessPxOrPercent`, `util.ts`); `font-size`/`font-size-1` (`text.ts` comp branch) |
| **Component branch** | same style_type key writes different cppKeys by `compName` | variants under parent key; not UNUSED | `opacity` -> `opacity` or `img-opacity` (`opacity.ts`); `transform` -> `scale`/`img-scale`/`chart-scaleX` (`trans.ts`) |
| **Composite redirect** | several style_type keys feed one cppKey | parent keys list shared cppKey | `grid-template-columns` + `grid-template-rows` -> `grid-template`; grid `justify-content`/`align-items` -> `grid-align` (`grid.ts`) |
| **Shorthand (diff lv)** | one key expands to several cppKeys with **different** lv | VIRTUAL for the shorthand; each side is its own row | `padding` -> `padding-top/right/bottom/left` (`padding.ts`); `transform` -> `translateX/translateY/scale/rotate/...` (`trans.ts` `TransStyle`) |
| **Unwired** | key in `style_type.ts` but pipe writes no C++ cppKey | ERROR | `scroll-dir` (pipe writes it; not in C++ map today) |
| **Orphan cppKey** | cppKey in C++ map but not in claimed-cppKeys union | UNUSED (supplementary row) | `flex-align` (handler in `style.cpp`; write commented out in `flex.ts`) |

**Variant list (same lv -> REAL):** `width`, `height`, `min-width`, `max-width`, `min-height`, `max-height`, `left`, `top` each pair with their `_pct` cppKey; `font-size` pairs with `font-size-1`.

**Component branch list (claimed under parent, not UNUSED):** `opacity` pairs with `img-opacity`; `transform` pairs with `img-scale`, `img-rotate`, `img-origin`, `chart-scaleX`, `chart-scaleY`.

`transition != key` is just a column difference (`column-spacing` -> transition `padding-column`), not a separate status.

### Report row

| key | cppKeys | lv | transition | status |

| Column | Source |
|--------|--------|
| key | `style_type.ts` name (one primary row per key); `-` for UNUSED supplementary rows |
| cppKeys | internal C++ handlers pipe may write (comma-separated); orphan handler name on UNUSED rows; `-` when none |
| lv | collapsed `LV_STYLE_*` when all variants agree; `-` when none or mixed |
| transition | `trans_key` from `transition_lvgl_compare.json` via `lv` |
| status | REAL, VIRTUAL, ERROR, or UNUSED |

### Examples the script must emit

**Primary rows:**

| key | cppKeys | lv | transition | status |
|-----|---------|----|------------|--------|
| `width` | `width`, `width_pct` | `LV_STYLE_WIDTH` | `width` | REAL |
| `font-size` | `font-size`, `font-size-1` | `LV_STYLE_TEXT_FONT` | `font-size` | REAL |
| `left` | `left`, `left_pct` | `LV_STYLE_X` | `left` | REAL |
| `column-spacing` | `column-spacing` | `LV_STYLE_PAD_COLUMN` | `padding-column` | REAL |
| `opacity` | `opacity`, `img-opacity` | `LV_STYLE_OPA` / `LV_STYLE_IMG_OPA` | `opacity` / `img-opacity` | VIRTUAL |
| `display` | `display` | - | `display` | VIRTUAL |
| `flex-direction` | `flex-flow` | `LV_STYLE_FLEX_FLOW` | - | VIRTUAL |
| `padding` | `padding-top`, `padding-right`, `padding-bottom`, `padding-left` | - | - | VIRTUAL |
| `padding-top` | `padding-top` | `LV_STYLE_PAD_TOP` | `padding-top` | REAL |
| `transform` | `translateX`, `translateY`, `scale`, `rotate`, `img-scale`, `img-rotate`, `chart-scaleX`, `chart-scaleY`, `transform-width`, `transform-height`, `img-origin` | - | - | VIRTUAL |
| `scroll-dir` | `scroll-dir` | - | - | ERROR |

**UNUSED supplementary rows** (`key` `-` = no style_type parent):

| key | cppKeys | lv | transition | status |
|-----|---------|----|------------|--------|
| `-` | `flex-align` | `LV_STYLE_FLEX_MAIN_PLACE` | - | UNUSED |

Variant and component-branch cppKeys (`width_pct`, `img-opacity`, `font-size-1`, ...) are **not** UNUSED when listed under a parent style_type key.

---

## Script design (to implement)

### Entry point

```powershell
python doc/wiki/style_relationship.py
python doc/wiki/style_relationship.py --check
```

Wire into `scripts/codegen.py` after `transition_lvgl_compare.py`.

### Pipeline

```text
extract -> classify -> render
   |          |           |
   |          |           +-> doc/wiki/Style-Relationship-Report.md
   |          |           +-> doc/wiki/style_relationship_report.json
   |          +-> rows + REAL|VIRTUAL|ERROR|UNUSED
   +-> rows: key, internal cppKeys[], lv_symbols[]; claimed union; orphan cppKeys[]
```

| Stage | Responsibility |
|-------|----------------|
| **extract** | Parse sources; build one row per **style_type key**; collect internal cppKey lists from pipe + C++; compute claimed-cppKeys union |
| **classify** | Collapse variants to `lv`; join `transition_lvgl_compare.json`; apply REAL/VIRTUAL/ERROR rules; emit UNUSED for orphan cppKeys |
| **render** | Single markdown table + JSON; optional appendices |

No intermediate `collected.json` or `style_prop_manifest.json`. Valid cppKeys come from `StyleManager::styles` in C++; style_type keys map via direct name match, auto `{key}_pct` pairing when both handlers exist, plus `routes` in `doc/wiki/style_pipe_map.json`.

### Extract: sources

| Input | Path | Extract |
|-------|------|---------|
| style_type keys | `src/render/react/core/style_type.ts` | all `*StyleType` object keys |
| cppKey handlers | `src/render/native/core/style/style.cpp` `StyleManager::styles` | valid cppKey set |
| pipe map | `doc/wiki/style_pipe_map.json` | `routes` |
| cppKey setters | `src/render/native/core/style/**/*.cpp` | `lv_style_set_*` per handler |
| transition hub | `doc/wiki/transition_lvgl_compare.json` | read-only at classify time |

**Collect internal cppKeys per style_type key** (see [wiring patterns](#pipe-wiring-patterns-from-code) above):

1. **Direct** - style_type name exists in `StyleManager::styles`.
2. **Percent pair** - when `{key}_pct` also exists in handlers (e.g. `min-height` + `min-height_pct`), both attach to the style_type row; detected in code, not in JSON.
3. **Routes** - extra cppKeys from `style_pipe_map.json` `routes` (must exist in handlers).

Every collected cppKey must exist in the C++ map; otherwise **ERROR**.

**Claimed-cppKeys union** (for UNUSED detection):

```text
claimed = union of all cppKeys listed on every style_type primary row
orphans = C++ StyleManager keys - claimed
```

**Row coverage:**

- One primary row per **style_type key** in `style_type.ts`.
- Variant and component-branch cppKeys belong to the parent style_type row, not separate primary rows.
- One supplementary row per **orphan cppKey** in `orphans`. Status **UNUSED**; `key` column `-`.
- Scan **all** `style/**/*.cpp` (e.g. `font/font.cpp` for `font-size` / `font-size-1`).

### Classify: transition join

Build indexes once from compare JSON:

| Index | Use |
|-------|-----|
| `by_lv_symbol[lv_symbol]` | primary lookup after parsing sole `lv_style_set_*` |
| `by_trans_key[name]` | fallback when `style_key` or `cppKey` equals a transition key |

Baseline vs extension: a symbol is **baseline** when it appears as `lv_symbol` in compare JSON. FLEX / GRID / CSS -> VIRTUAL.

**Classify per style_type key:** map every internal cppKey to its `lv_symbol`; if all variants share one baseline lv and each handler has exactly 1 setter -> REAL; mixed lv across variants -> VIRTUAL (shorthand); extension lv -> VIRTUAL.

**Classify orphans:** each cppKey in `orphans` -> supplementary row, status **UNUSED**, resolve `lv` from handler when present.

### Key registries and flow

Top-level `keys` in [style_relationship_report.json](style_relationship_report.json) lists three complete indexes (counts in `summary.*_count`):

| Field | Source | Detection |
|-------|--------|-----------|
| `style_keys` | `src/render/react/core/style_type.ts` | `parse_style_type_keys()` - all `*StyleType` / `*StyleProp` optional property names |
| `cpp_keys` | `StyleManager::styles` in `style.cpp` | `parse_cpp_handlers()` - `{"key", &Handler}` map entries + `lv_style_set_*` from `style/**/*.cpp` |
| `trans_keys` | [transition_lvgl_compare.json](transition_lvgl_compare.json) | map `trans_key` -> `lv_symbol` (LVGL v8.3.0 baseline) |

Per-row wiring:

- **cpp_keys** - `cpp_keys_for_style_key()`: direct name, auto `{key}_pct` pair, plus [style_pipe_map.json](style_pipe_map.json) `routes`.
- **trans_keys** - `resolve_transition_keys()`: lookup per linked cpp_key via compare JSON / `lv` symbols; not a full copy of all 84 trans_keys.

```text
style_type.ts          style.cpp StyleManager::styles     transition_lvgl_compare.json
      |                            |                                    |
      v                            v                                    v
  style_keys (81)            cpp_keys (88)                      trans_keys (84 -> lv_symbol)
      |                            |                                    |
      +-------- cpp_keys_for_style_key + routes ----------------------+
      |                            |                                    |
      v                            v                                    v
              rows[]: { style_key, cpp_keys[], trans_keys[], lv[], status }
```

**In short:** `style_keys` and `cpp_keys` are parsed from TypeScript and C++; `trans_keys` is the compare JSON map of `trans_key` -> `lv_symbol`. Rows connect them with direct match, `_pct` auto-pairing, pipe-map routes, and transition lookup. They are three separate universes, not three names for the same 81 keys.

### Render: report shape

**JSON:** top-level `keys`: `style_keys` and `cpp_keys` arrays, `trans_keys` map (`trans_key` -> `lv_symbol`); `rows` link one style_key to its cpp_keys/trans_keys/lv/status.

**Main table:** `style_key | cpp_keys | lv | trans_keys | status` (primary style_type rows, then UNUSED orphan rows)

**Title:** `# Style relationship report (N style keys, M cpp_keys, T trans_keys)`

**Summary line:** `REAL n, VIRTUAL m, ERROR k, UNUSED u` | transition `84/84` matched

**Appendix - internal cppKeys per lv:** variant groups from code (`width` + `width_pct` -> `LV_STYLE_WIDTH`, `font-size` + `font-size-1` -> `LV_STYLE_TEXT_FONT`, ...).

**Appendix - lv_conf (optional):** submodule drift for `lv_conf.ts` exports vs worktree `lv_style.h`; separate from REAL/VIRTUAL; does not block on VIRTUAL rows.

---

## Implementation phases

| Phase | Task | Status |
|-------|------|--------|
| 0 | `transition_lvgl_compare.json` baseline map | Done |
| 1 | `doc/wiki/style_pipe_map.json` (`routes`) | Done |
| 2 | `extract`: parsers for style_type, pipe, `style/**/*.cpp`; claimed-cppKeys union | Done |
| 3 | `classify`: join compare JSON + REAL/VIRTUAL/ERROR classifier + UNUSED orphans | Done |
| 4 | `render`: single-table `Style-Relationship-Report.md` + JSON | Done |
| 5 | `doc/wiki/style_relationship.py` CLI + `--check` + `codegen.py` hook | Done |
| 6 | Fixture tests (width/font-size variant REAL, padding + transform shorthand VIRTUAL, padding-top REAL, flex-flow VIRTUAL, scroll-dir ERROR, flex-align UNUSED) | Done |

---

## Lessons from previous attempt (do not repeat)

| Problem | Fix in redo |
|---------|-------------|
| Three scripts + `collected.json` + `style_prop_manifest.json` | Single `doc/wiki/style_relationship.py`, no sidecar manifests |
| Pipe redirects guessed from regex over pipe source | Explicit `style_pipe_map.json` `routes` table |
| C++ scan missed handlers outside `style.cpp` | Glob `style/**/*.cpp` |
| Statuses OK / ALIAS / BUG / INTERNAL / REAL_BUG | **REAL \| VIRTUAL \| ERROR \| UNUSED** |
| Report centered on internal cppKey rows | **style_type key primary;** collapse variant cppKeys to one `lv`; orphan cppKeys as UNUSED rows |
| Re-parsed `trans.ts` at check time | Read `transition_lvgl_compare.json` only |
| Multiple report sections by status | One table; sort by status or cppKey |
| Orphan C++ handlers invisible | **UNUSED** supplementary rows with `key` `-` |

---

## CI

`doc/wiki/style_relationship.py --check` fails when:

- `Style-Relationship-Report.md` or `style_relationship_report.json` is stale
- `transition_lvgl_compare.json` has `summary.mismatched > 0`

Fails on any **ERROR** row (style_type key with no internal cppKey, or redirect target missing from C++ map). Does **not** fail on VIRTUAL or **UNUSED** count. Optional `--strict-submodule` for lv_conf enum drift.

---

## Open decisions

| Item | Decision |
|------|----------|
| pct / alias / component cppKeys | Listed under parent style_type key `cppKeys` column; not separate primary rows; not UNUSED |
| `display` + `LV_STYLE_LAYOUT` | VIRTUAL (0 setters); transition column may still show `display` from fallback lookup |
| `flex-align` | UNUSED until `flex.ts` uncomments `result['flex-align']` and `routes` claims it under flex alignment keys |
| UNUSED row sort | Append after primary rows; sort orphans by cppKey name |
| Package vs single file | Start as `doc/wiki/style_relationship.py`; split `extract` / `classify` / `render` modules if it grows |
