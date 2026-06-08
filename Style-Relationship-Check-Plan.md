# Style relationship check - plan

Generate a **valid style relationship report**: every **style_type key** (primary) traced through pipe, internal **cppKey** routing, `lv_style_set_*`, `lv`, and `transition`, classified as **REAL**, **VIRTUAL**, or **ERROR**.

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
- Classifies each row **REAL**, **VIRTUAL**, or **ERROR** using the classifier below.
- Does **not** re-derive transition <-> LVGL at check time; reads `transition_lvgl_compare.json` only.
- Fails CI on stale output, compare JSON mismatches, or any **ERROR** row; does **not** fail on VIRTUAL rows.

---

## REAL / VIRTUAL / ERROR classifier

### Full picture

**One report row per style_type key.** cppKey is an internal routing name (pipe + C++), never the user-facing identity.

```text
style_type key -> pipe -> internal cppKey(s) -> lv_style_set_* -> lv -> transition
                              |                       |                    ^
                              v                       v                    |
                         style_pipe_map.json     style/**/*.cpp     transition_lvgl_compare.json
```

### Classifier flow

Test for **ERROR** first, then **REAL**. If neither, it is **VIRTUAL**.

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
```

### Status meaning

Only **ERROR** and **REAL** have positive definitions. **VIRTUAL is everything else** (the default).

| Status | Definition | Fails CI |
|--------|------------|:--------:|
| **ERROR** | Wiring broken: no internal cppKey for the key at all, or a redirect/fan-out names a cppKey not in the C++ map (no instance today; guard) | Yes |
| **REAL** | Every internal cppKey has exactly 1 `lv_style_set_*`, all collapse to the **same** baseline `lv_symbol`, and the compare row has `match: true` | No |
| **VIRTUAL** | **Not ERROR and not REAL.** Anything wired that does not form one clean baseline slot (0 or >=2 setters, extension lv, shorthand with mixed lv, no compare row, `match` false, ...) | No |

### Pipe wiring patterns (from code)

| Pattern | What pipe does | Status effect | Examples (source) |
|---------|----------------|---------------|--------------------|
| **Direct** | style_type name is itself a C++ map key | classify that handler | `column-spacing` (`pos.ts` -> C++ `column-spacing`) |
| **Redirect** | `foo` -> `bar`; pipe writes `bar`, `bar` in C++ map | status from `bar`'s handler | `flex-direction`, `flex-wrap` -> `flex-flow` (`flex.ts`) |
| **Variant (same lv)** | pipe writes one of several cppKeys at runtime, all hit the **same** setter/lv | REAL (collapses to one lv) | `width`/`width_pct`, `left`/`left_pct` (`ProcessPxOrPercent`, `util.ts`); `font-size`/`font-size-1` (`text.ts` comp branch) |
| **Shorthand (diff lv)** | one key expands to several cppKeys with **different** lv | VIRTUAL for the shorthand; each side is its own row | `padding` -> `padding-top/right/bottom/left` (`padding.ts`); `transform` -> `translateX/translateY/scale/rotate/...` (`trans.ts` `TransStyle`) |
| **Unwired** | key in `style_type.ts` but pipe writes no C++ cppKey | ERROR | (none today; guard for a future key that pipe never routes) |

**Variant list (same lv -> REAL):** `width`, `height`, `min-width`, `max-width`, `min-height`, `max-height`, `left`, `top` each pair with their `_pct` cppKey; `font-size` pairs with `font-size-1`.

`transition != key` is just a column difference (`column-spacing` -> transition `padding-column`), not a separate status.

### Report row

| key | cppKeys | lv | transition | status |

| Column | Source |
|--------|--------|
| key | `style_type.ts` name (one row per key) |
| cppKeys | internal C++ handlers pipe may write (comma-separated); `-` when none |
| lv | collapsed `LV_STYLE_*` when all variants agree; `-` when none or mixed |
| transition | `trans_key` from `transition_lvgl_compare.json` via `lv` |
| status | REAL, VIRTUAL, or ERROR |

### Examples the script must emit

| key | cppKeys | lv | transition | status |
|-----|---------|----|------------|--------|
| `width` | `width`, `width_pct` | `LV_STYLE_WIDTH` | `width` | REAL |
| `font-size` | `font-size`, `font-size-1` | `LV_STYLE_TEXT_FONT` | `font-size` | REAL |
| `left` | `left`, `left_pct` | `LV_STYLE_X` | `left` | REAL |
| `column-spacing` | `column-spacing` | `LV_STYLE_PAD_COLUMN` | `padding-column` | REAL |
| `display` | `display` | - | `display` | VIRTUAL |
| `flex-direction` | `flex-flow` | `LV_STYLE_FLEX_FLOW` | - | VIRTUAL |
| `padding` | `padding-top`, `padding-right`, `padding-bottom`, `padding-left` | - | - | VIRTUAL |
| `padding-top` | `padding-top` | `LV_STYLE_PAD_TOP` | `padding-top` | REAL |
| `transform` | `translateX`, `translateY`, `scale`, `rotate`, `transform-width`, `transform-height` | - | - | VIRTUAL |

---

## Script design (to implement)

### Entry point

```powershell
python scripts/style_relationship.py
python scripts/style_relationship.py --check
```

Wire into `scripts/codegen.py` after `transition_lvgl_compare.py`.

### Pipeline

```text
extract -> classify -> render
   |          |           |
   |          |           +-> doc/wiki/Style-Relationship-Report.md
   |          |           +-> scripts/style_relationship_report.json
   |          +-> rows + REAL|VIRTUAL|ERROR
   +-> rows: key, internal cppKeys[], lv_symbols[]
```

| Stage | Responsibility |
|-------|----------------|
| **extract** | Parse sources; build one row per **style_type key**; collect internal cppKey variant lists from pipe + C++ |
| **classify** | Collapse variants to `lv`; join `transition_lvgl_compare.json`; apply REAL/VIRTUAL/ERROR rules |
| **render** | Single markdown table + JSON; optional appendices |

No intermediate `collected.json` or `style_prop_manifest.json`. Pipe redirects live in `style_pipe_map.json` (explicit, not regex heuristics).

### Extract: sources

| Input | Path | Extract |
|-------|------|---------|
| style_type keys | `src/render/react/core/style_type.ts` | all `*StyleType` object keys |
| pipe output keys | `src/render/react/core/style/pipe/*.ts` | `result[...]` writes, padding keys, pct suffix keys |
| pipe map | `scripts/style_pipe_map.json` (new) | redirects, variant lists (same lv), shorthand fan-out (diff lv) |
| cppKey handlers | `src/render/native/core/style/**/*.cpp` | StyleManager map key + `lv_style_set_*` symbols per handler |
| transition hub | `doc/wiki/transition_lvgl_compare.json` | read-only at classify time |

**Collect internal cppKeys** (see [wiring patterns](#pipe-wiring-patterns-from-code) above):

1. **Direct** - style_type name exists in C++ StyleManager map.
2. **Variants** - percent suffix (`width` + `width_pct` via `ProcessPxOrPercent`); component branches (`font-size` + `font-size-1`).
3. **Redirect / fan-out** - from pipe source + `style_pipe_map.json`.

Every collected cppKey must exist in the C++ map; otherwise **ERROR**.

**Row coverage:**

- One primary row per **style_type key** in `style_type.ts`.
- Internal cppKeys without a style_type parent are not primary rows; list them under the parent key or in appendix only.
- Scan **all** `style/**/*.cpp` (e.g. `font/font.cpp` for `font-size` / `font-size-1`).

### Classify: transition join

Build indexes once from compare JSON:

| Index | Use |
|-------|-----|
| `by_lv_symbol[lv_symbol]` | primary lookup after parsing sole `lv_style_set_*` |
| `by_trans_key[name]` | fallback when `style_key` or `cppKey` equals a transition key |

Baseline vs extension: a symbol is **baseline** when it appears as `lv_symbol` in compare JSON. FLEX / GRID / CSS -> VIRTUAL.

**Classify per style_type key:** map every internal cppKey to its `lv_symbol`; if all variants share one baseline lv and each handler has exactly 1 setter -> REAL; mixed lv across variants -> VIRTUAL (shorthand); extension lv -> VIRTUAL.

### Render: report shape

**Main table:** `key | cppKeys | lv | transition | status`

**Summary line:** `REAL n, VIRTUAL m, ERROR k` | transition `84/84` matched

**Appendix - internal cppKeys per lv:** variant groups from code (`width` + `width_pct` -> `LV_STYLE_WIDTH`, `font-size` + `font-size-1` -> `LV_STYLE_TEXT_FONT`, ...).

**Appendix - lv_conf (optional):** submodule drift for `lv_conf.ts` exports vs worktree `lv_style.h`; separate from REAL/VIRTUAL; does not block on VIRTUAL rows.

---

## Implementation phases

| Phase | Task | Status |
|-------|------|--------|
| 0 | `transition_lvgl_compare.json` baseline map | Done |
| 1 | Add `scripts/style_pipe_map.json` (redirects, variant lists, shorthand fan-out) | Not started |
| 2 | `extract`: parsers for style_type, pipe, `style/**/*.cpp` | Not started |
| 3 | `classify`: join compare JSON + REAL/VIRTUAL/ERROR classifier | Not started |
| 4 | `render`: single-table `Style-Relationship-Report.md` + JSON | Not started |
| 5 | `style_relationship.py` CLI + `--check` + `codegen.py` hook | Not started |
| 6 | Fixture tests (width/font-size variant REAL, padding + transform shorthand VIRTUAL, padding-top REAL, flex-flow VIRTUAL, synthetic ERROR) | Not started |

---

## Lessons from previous attempt (do not repeat)

| Problem | Fix in redo |
|---------|-------------|
| Three scripts + `collected.json` + `style_prop_manifest.json` | Single `style_relationship.py`, no sidecar manifests |
| Pipe redirects guessed from regex over pipe source | Explicit `style_pipe_map.json` |
| C++ scan missed handlers outside `style.cpp` | Glob `style/**/*.cpp` |
| Statuses OK / ALIAS / BUG / INTERNAL / REAL_BUG | **REAL \| VIRTUAL \| ERROR** |
| Report centered on internal cppKey rows | **style_type key primary;** collapse variant cppKeys to one `lv` |
| Re-parsed `trans.ts` at check time | Read `transition_lvgl_compare.json` only |
| Multiple report sections by status | One table; sort by status or cppKey |

---

## CI

`style_relationship.py --check` fails when:

- `Style-Relationship-Report.md` or `style_relationship_report.json` is stale
- `transition_lvgl_compare.json` has `summary.mismatched > 0`

Fails on any **ERROR** row (style_type key with no internal cppKey). Does **not** fail on VIRTUAL count. Optional `--strict-submodule` for lv_conf enum drift.

---

## Open decisions

| Item | Proposal |
|------|----------|
| `style_pipe_map.json` location | `scripts/style_pipe_map.json` next to other codegen manifests |
| pct / alias cppKeys | Listed under parent style_type key `cppKeys` column; not separate primary rows |
| `display` + `LV_STYLE_LAYOUT` | VIRTUAL (0 setters); transition column may still show `display` from fallback lookup |
| Package vs single file | Start as `scripts/style_relationship.py`; split `extract` / `classify` / `render` modules if it grows |
