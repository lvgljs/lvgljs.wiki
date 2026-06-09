# Style relationship check - plan

Two codegen tracks: [Cpp keys to transition keys](#cpp-keys-to-transition-keys) maps C++ handlers to LVGL / transition keys; [Style keys to cpp keys](#style-keys-to-cpp-keys) maps user-facing style keys to those handlers. A later merge can join both for transition alias maps.

**Prerequisite:** [Baseline compare](#phases) (`rel-trans-compare`) - [transition_lvgl_compare.json](transition_lvgl_compare.json) one-to-one `trans_key` <-> `lv_symbol` for v8.3.0 baseline (84/84 matched). Generator: [transition_lvgl_compare.py](transition_lvgl_compare.py).

Editing rules: [Home - Plan conventions](Home#plan-conventions) (no phase numbers in prose; no Changes section).

After every edit under `doc/wiki/`:

```powershell
python scripts/normalize_markdown.py --root doc/wiki
```

Use ASCII `->` / `<->` in wiki text (see `scripts/normalize_common.py`).

## Phases

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 0 | `rel-trans-compare` | Baseline compare | [transition_lvgl_compare.json](transition_lvgl_compare.json) | Done |
| 1 | `rel-cpp-trans` | [Cpp keys to transition keys](#cpp-keys-to-transition-keys) | `cpp_keys` <-> `trans_keys` via `lv_style_set_*` + compare JSON | Done |
| 2 | `rel-style-cpp` | [Style keys to cpp keys](#style-keys-to-cpp-keys) | `style_keys` <-> `cpp_keys` via pipe source | Pending |
| 3 | `rel-codegen` | Codegen and transition map | Wire `rel-style-cpp` into `scripts/codegen.py`; regen transition map + `trans_type.ts` | Pending |
| 4 | `rel-fixtures` | Fixture tests | `rel-style-cpp` fixtures; extend `test_cpp_trans_relationship.py` if needed | Pending |

Each track has its own script, JSON, and markdown report. CI fails only on stale output or compare mismatches. **ERROR** rows are informational: they flag style keys the pipe writes but `StyleManager::styles` in `style.cpp` does not handle yet.

---

## Cpp keys to transition keys

`rel-cpp-trans`.

### Sources

| Input | Path |
|-------|------|
| C++ handler keys | `StyleManager::styles` in `src/render/native/core/style/style.cpp` |
| Setter bodies | `src/render/native/core/style/**/*.cpp` (`lv_style_set_*` per handler) |
| Transition baseline | [transition_lvgl_compare.json](transition_lvgl_compare.json) (`trans_key` -> `lv_symbol`) |

### Per-handler extract

For each `cpp_key`, parse its handler function:

```text
cpp_key -> { setter_count, slots[{ lv_symbol, trans_key }] }
```

Each slot is one `lv_style_set_*` -> `lv_symbol` paired with `trans_key`:

| `trans_key` | Meaning |
|-------------|---------|
| non-empty string | Baseline `lv_symbol` from compare JSON `entries[].lv_symbol` (normal `lv_style_prop_t` slot) |
| `""` | Extended / virtual `lv_symbol` - setter exists but `lv_symbol` is **not** in compare `entries` (flex, grid, custom extend props, ...) |

Today every handler has **0 or 1** slot (no handler sets two different `lv_symbol` values).

Handlers with **0** `lv_style_set_*` calls use `lv_obj_*`, `lv_img_*`, flags, etc. (`display`, `grid-child`, `img-scale`, ...).

### Merge groups

Group `cpp_keys` that share the **same** slot (`lv_symbol` + `trans_key` pair):

```text
["font-size", "font-size-1"] -> { lv_symbol: LV_STYLE_TEXT_FONT, trans_key: font-size }
["width", "width_pct"]       -> { lv_symbol: LV_STYLE_WIDTH, trans_key: width }
```

Report rows are **merged groups**, not one row per raw handler when variants collapse.

### REAL / VIRTUAL

| Status | Rule |
|--------|------|
| **REAL** | Every member has exactly 1 setter -> 1 slot; all share that slot; `slots` is one `{ lv_symbol, trans_key }` with **non-empty** `trans_key`; `lv_symbol` in compare JSON with `match: true`. |
| **VIRTUAL** | Everything else: empty `slots`, 2+ slots, `trans_key` is `""` (extended `lv_symbol`), or compare `match: false`. |

Cardinality on report rows:

- `cpp_keys`: **1 -> many**
- `slots`: **0 -> many** - each element `{ lv_symbol, trans_key }` (`trans_key` `""` when `lv_symbol` is extended / not in compare `entries`)

### Outputs

| Artifact | Path |
|----------|------|
| Script | `doc/wiki/cpp_trans_relationship.py` |
| JSON | `doc/wiki/cpp_trans_relationship.json` |
| Report | `doc/wiki/Cpp-Trans-Relationship-Report.md` |

JSON shape:

```text
keys: { cpp_keys[], baseline[{ trans_key, lv_symbol }] }   # from compare JSON entries
raw:  [{ cpp_key, setter_count, slots[{ lv_symbol, trans_key }] }]
groups: [{ cpp_keys[], slots[{ lv_symbol, trans_key }], status }]
```

Example group (JSON):

```json
{
  "cpp_keys": ["font-size", "font-size-1"],
  "slots": [{ "lv_symbol": "LV_STYLE_TEXT_FONT", "trans_key": "font-size" }],
  "status": "REAL"
}
```

Extended `lv_symbol` (not in compare `entries`):

```json
{
  "cpp_keys": ["flex-flow"],
  "slots": [{ "lv_symbol": "LV_STYLE_FLEX_FLOW", "trans_key": "" }],
  "status": "VIRTUAL"
}
```

Markdown table: one column `lv_symbol / trans_key` (e.g. `LV_STYLE_TEXT_FONT -> font-size`); extended slots as `LV_STYLE_FLEX_FLOW` only; empty `slots` as `-`.

### Examples

| cpp_keys | lv_symbol / trans_key | status |
|----------|------------------------|--------|
| `font-size`, `font-size-1` | `LV_STYLE_TEXT_FONT` -> `font-size` | REAL |
| `width`, `width_pct` | `LV_STYLE_WIDTH` -> `width` | REAL |
| `column-spacing` | `LV_STYLE_PAD_COLUMN` -> `padding-column` | REAL |
| `opacity` | `LV_STYLE_OPA` -> `opacity` | REAL |
| `img-opacity` | `LV_STYLE_IMG_OPA` -> `img-opacity` | REAL |
| `display` | `-` | VIRTUAL |
| `flex-flow` | `LV_STYLE_FLEX_FLOW` (extended) | VIRTUAL |

---

## Style keys to cpp keys

`rel-style-cpp`.

### Sources

| Input | Path |
|-------|------|
| Style key universe | `src/render/react/core/style_type.ts` |
| Style pipe modules | `src/render/react/core/style/**/*.ts` (which `cpp_key` strings each key writes) |
| Valid handlers | [Cpp keys to transition keys](#cpp-keys-to-transition-keys) `keys.cpp_keys` (or `raw[]`) |

### Wiring rules

Collect `cpp_keys` per `style_key` from pipe source:

1. **Direct** - style key name exists in `StyleManager::styles`.
2. **Percent pair** - when `{key}_pct` is also a handler (code-detected).
3. **Pipe redirect / fan-out** - parse pipe modules for keys written under another style name (must exist in `rel-cpp-trans` handler set).

Claimed union = all `cpp_keys` listed on any style row. Orphans = handlers not claimed -> **UNUSED** supplementary rows.

### REAL / VIRTUAL / ERROR / UNUSED

Classification uses [Cpp keys to transition keys](#cpp-keys-to-transition-keys) group status plus wiring shape:

| Status | Rule | Report action |
|--------|------|---------------|
| **ERROR** | Style key in `style_type.ts` but no matching `cpp_key` in `StyleManager::styles`, or pipe names a handler missing from `rel-cpp-trans` | List in report; implement handler in `style.cpp` (does **not** fail CI) |
| **REAL** | Wired; every linked handler belongs to a **REAL** group from `rel-cpp-trans`; collapsed `slots` has exactly one entry with non-empty `trans_key` | - |
| **VIRTUAL** | Wired but not REAL here (shorthand fan-out, mixed `lv_symbol`, `rel-cpp-trans` VIRTUAL handlers, transition bundle keys, ...) | - |
| **UNUSED** | Handler in C++ map but no style parent claims it | - |

Primary rows: one per `style_type.ts` key. Supplementary: one per orphan `cpp_key` (`style_key` column `-`).

### Outputs

| Artifact | Path |
|----------|------|
| Script | `doc/wiki/style_cpp_relationship.py` |
| JSON | `doc/wiki/style_cpp_relationship.json` |
| Report | `doc/wiki/Style-Cpp-Relationship-Report.md` |

### Examples

| style_key | cpp_keys | status |
|-----------|----------|--------|
| `width` | `width`, `width_pct` | REAL |
| `flex-direction` | `flex-flow` | VIRTUAL |
| `padding` | `padding-top`, `padding-right`, `padding-bottom`, `padding-left` | VIRTUAL |
| `scroll-dir` | `-` | ERROR (add handler in `style.cpp`) |
| `-` | `flex-align` | UNUSED |

---

## CI

| Check | Fails when |
|-------|------------|
| `cpp_trans_relationship.py --check` | Stale JSON/MD; compare JSON `summary.mismatched > 0` |
| `style_cpp_relationship.py --check` | Stale JSON/MD only |

**ERROR**, **VIRTUAL**, and **UNUSED** counts are informational and do not fail CI.
