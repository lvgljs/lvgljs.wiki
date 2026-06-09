# Style relationship check - plan

Two **audit** tracks: [Baseline compare](#baseline-compare) freezes legacy `transitionProperty` ids against LVGL; [Cpp keys to LVGL symbols](#cpp-keys-to-lvgl-symbols) maps C++ handlers to `LV_STYLE_*` / `LV_STYLE_CSS_*` symbols. Relationship scripts emit JSON + markdown reports only - they do **not** generate TypeScript.

See [Retired artifacts](#retired-artifacts) for paths that must **not** be recreated (including retired `rel-style-cpp` and `rel-style-maps` work).

**Prerequisite:** [Baseline compare](#baseline-compare) (`rel-trans-compare`) - [transition_lvgl_compare.json](transition_lvgl_compare.json) is the canonical `trans_key` <-> `lv_symbol` catalog (84/84 matched at `source.lvgl_ref`). The [Cpp keys to LVGL symbols](#cpp-keys-to-lvgl-symbols) audit does not read it.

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
| 1 | `rel-cpp-trans` | [Cpp keys to LVGL symbols](#cpp-keys-to-lvgl-symbols) | [cpp_lv_symbol_mapping.json](cpp_lv_symbol_mapping.json); self-contained scan (REAL/VIRTUAL + `value_kind`) | Done |
| 2 | `rel-fixtures` | Fixture tests | `test_cpp_lv_symbol_mapping.py` | Done |

Each audit script emits JSON + a markdown report; `--check` fails on stale JSON **or** MD. CI fails only on stale audit output or compare mismatches.

Run audits from repo root:

```powershell
python doc/wiki/transition_lvgl_compare.py
python doc/wiki/cpp_lv_symbol_mapping.py
```

---

## Baseline compare

`rel-trans-compare`.

Legacy `transitionProperty` numeric ids are frozen in [transition_lvgl_compare.json](transition_lvgl_compare.json). [transition_lvgl_compare.py](transition_lvgl_compare.py) reads retired `trans.ts` from a fixed git ref (`source.transition_property_ref`) and LVGL `lv_style.h` at `source.lvgl_ref`; it does not emit TypeScript.

**Do not edit** [transition_lvgl_compare.py](transition_lvgl_compare.py). The frozen git ref and parser are intentional - live `trans.ts` / `trans_type.ts` may diverge. Regenerate outputs only by running the script; fix downstream audits or codegen against the JSON, not the compare script.

### Sources

| Input | Path / ref |
|-------|------------|
| Legacy transition map | `source.transition_property` at `source.transition_property_ref` (`git show`) |
| LVGL enum baseline | `source.lvgl_header` at `source.lvgl_ref` in `deps/lvgl` |

### JSON shape

```text
source: { transition_property, transition_property_ref, lvgl_header, lvgl_ref }
summary: { entry_count, matched, mismatched }
entries: [{ trans_key, trans_id, lv_symbol, lv_base, match }]
```

- **`trans_key`** / **`trans_id`** - CSS-style names and numeric ids from frozen `trans.ts`.
- **`lv_symbol`** / **`lv_base`** - `lv_style_prop_t` name and base id at that index in `lv_style.h`.
- **`match`** - `trans_id` equals `lv_base` (CI fails when `summary.mismatched > 0`).

### Outputs

| Artifact | Path |
|----------|------|
| Script | `doc/wiki/transition_lvgl_compare.py` |
| JSON | `doc/wiki/transition_lvgl_compare.json` |
| Report | `doc/wiki/Transition-LVGL-Compare-Table.md` |

[Cpp keys to LVGL symbols](#cpp-keys-to-lvgl-symbols) does **not** read this JSON. It remains available for human review and any future codegen that needs the frozen `trans_key` catalog.

---

## Retired artifacts

Do **not** recreate these deleted paths or parallel generators:

| Retired | Was |
|---------|-----|
| `doc/wiki/transition_codegen.py` | Separate transition map + `trans_type.ts` generator |
| `doc/wiki/transition_map.json` | Handler/alias map emitted by transition_codegen |
| `doc/wiki/Transition-Map-Report.md` | Markdown report for transition_map |
| `doc/wiki/test_transition_codegen.py` | Tests for transition_codegen |
| `scripts/transition_property_gen.py` | Legacy `trans_type.ts` generator |
| `scripts/transition_lvgl_map.json` | Manifest for transition_property_gen |
| `scripts/style_prop_gen.py` | Separate `lv_style_prop.ts` generator |
| `src/render/react/core/trans_type.ts` | Hand-maintained transition map |
| `src/render/react/core/lv_style_prop.ts` | Hand-maintained style/transition registry |
| `scripts/style_relationship_report.json` | Overlay manifest for lv_conf sections |
| `doc/wiki/style_cpp_relationship.py` | Style keys to cpp keys audit (`rel-style-cpp`) |
| `doc/wiki/style_cpp_relationship.json` | Machine-readable output for `rel-style-cpp` |
| `doc/wiki/Style-Cpp-Relationship-Report.md` | Markdown report for `rel-style-cpp` |
| `doc/wiki/test_style_cpp_relationship.py` | Fixture tests for `rel-style-cpp` |
| `src/render/react/core/style_prop_maps.ts` | Planned unified runtime maps (`rel-style-maps`) |

Relationship JSONs ([transition_lvgl_compare.json](transition_lvgl_compare.json), [cpp_lv_symbol_mapping.json](cpp_lv_symbol_mapping.json)) and their markdown reports stay as **audit inputs** for human review. The audit scripts themselves never write TS.

**Frozen generator:** [transition_lvgl_compare.py](transition_lvgl_compare.py) - do not edit; see [Baseline compare](#baseline-compare).

---

## Cpp keys to LVGL symbols

`rel-cpp-trans`.

This audit is **self-contained**: its only inputs are `style.cpp` (the live audit target) and the LVGL value-kind scan read at a pinned git ref. It does **not** read [transition_lvgl_compare.json](transition_lvgl_compare.json); there is no `trans_key` and no REAL_EXTENDED.

### Sources

| Input | Path |
|-------|------|
| C++ handler keys | `StyleManager::styles` in `src/render/native/core/style/style.cpp` |
| Setter bodies | `src/render/native/core/style/**/*.cpp` (`lv_style_set_*` and `lv_obj_*` dispatch per handler) |
| LVGL value kind | `deps/lvgl/src/core/lv_obj_style_gen.c` at `sources.lvgl_ref` (`lv_style_value_t` field per `LV_STYLE_*`) |
| LVGL extend value kind | Same pattern at `sources.lvgl_ref` in `deps/lvgl/src/misc/lv_style_gen.c`, `.../extra/layouts/flex/lv_flex.c`, `.../extra/layouts/grid/lv_grid.c` (symbols not in `lv_obj_style_gen.c`) |

LVGL files are read via `git show <lvgl_ref>:<relpath>` (`LVGL_REF = v8.3.0`) so the scan is stable when the `deps/lvgl` submodule is checked out at another version - the same pinning pattern as [Baseline compare](#baseline-compare).

### Per-handler extract

For each `cpp_key`, parse its handler function:

```text
cpp_key -> { setter_count, slots[{ lv_symbol, value_kind }], status, cpp_lv_symbol }
```

Each slot is one **real** LVGL style property written via `lv_style_set_*`. Slots never hold a `LV_STYLE_CSS_*` id; obj-dispatch handlers have **0** slots.

`cpp_lv_symbol` is the single canonical symbol per `cpp_key`:

| status | `cpp_lv_symbol` |
|--------|-----------------|
| **REAL** | `slots[0].lv_symbol` (the real `LV_STYLE_*` it writes) |
| **VIRTUAL** | inferred from the handler key (`LV_STYLE_CSS_<CPP_KEY>`, see [CSS obj dispatch](#css-obj-dispatch-virtual-lv_symbol)) |

Slot sources:

1. **`lv_style_set_*`** in handler body -> `lv_symbol` from setter suffix (**REAL** when exactly one).
2. **`lv_obj_*` / layout dispatch** with no `lv_style_set_*` -> 0 slots; `cpp_lv_symbol` is the inferred `LV_STYLE_CSS_*` (**VIRTUAL** path).

A handler has **0** slots (obj-dispatch), **1** slot (REAL), or **2+** slots (multi-slot grid, VIRTUAL).

### CSS obj dispatch (virtual `lv_symbol`)

Handlers that call `lv_obj_*` (not `lv_style_set_*`) write no real style property, so they have **0** slots and stay **VIRTUAL** with `value_kind: CSS`. Their `cpp_lv_symbol` is a registered **`LV_STYLE_CSS_*`** batch id inferred from the handler key: hyphen -> underscore, camelCase split (`chart-scaleX` -> `LV_STYLE_CSS_CHART_SCALE_X`, `overflow` -> `LV_STYLE_CSS_OVERFLOW`). `transition` is not a `StyleManager::styles` handler and is omitted.

Multi-slot VIRTUAL handlers (e.g. `grid-template`) keep their real grid slots **and** also get an inferred `cpp_lv_symbol` (`LV_STYLE_CSS_GRID_TEMPLATE`); they are **not** treated as obj-dispatch.

`cpp_lv_symbol_mapping.py` validates that every empty-slot handler is an obj-dispatch call (`lv_obj_*` / `lv_chart_*` / `lv_img_*` / `lv_label_*`). The **obj-dispatch set** = rows where `len(slots) == 0`. Two derived views (computed from `raw[]`, not stored as separate top-level keys):

- **css_obj_dispatch**: `{ cpp_key -> cpp_lv_symbol }` for each empty-slot row.
- **css_extend_symbols**: sorted unique `cpp_lv_symbol` over empty-slot rows (compare against hand-maintained `lv_style_prop_extend.h`).

`src/render/native/core/lv_conf/lv_style_prop_extend.h` / `.cpp` are **hand-maintained**. The audit `css_extend_symbols` view flags drift when a new obj-dispatch handler needs a registered `LV_STYLE_CSS_*` id. `scripts/lv_conf_gen.py` exports symbols already declared in that header via the manifest `extern_type` section (no codegen from audit JSON).

Example obj-dispatch rows (`raw[]` excerpt):

```json
{ "cpp_key": "display", "slots": [], "status": "VIRTUAL", "value_kind": "CSS", "cpp_lv_symbol": "LV_STYLE_CSS_DISPLAY" }
{ "cpp_key": "flex-align", "slots": [], "status": "VIRTUAL", "value_kind": "CSS", "cpp_lv_symbol": "LV_STYLE_CSS_FLEX_ALIGN" }
```

`flex-align` is **not** `LV_STYLE_FLEX_MAIN_PLACE` / `LV_STYLE_FLEX_CROSS_PLACE` - it sets three align values in one `lv_obj_set_flex_align` call, so it stays obj-dispatch (0 slots), not a flex REAL slot.

### Merge groups

Group `cpp_keys` that share the **same** slot (`lv_symbol`):

```text
["font-size", "font-size-1"] -> { lv_symbol: LV_STYLE_TEXT_FONT }
["width", "width_pct"]       -> { lv_symbol: LV_STYLE_WIDTH }
```

Report rows are **merged groups**, not one row per raw handler when variants collapse.

### REAL / VIRTUAL

| Status | Rule | `value_kind` |
|--------|------|--------------|
| **REAL** | Handler writes **exactly one** real LVGL style property: 1 slot, `lv_symbol` is `LV_STYLE_*` (not `LV_STYLE_CSS_*`). Covers normal props (`width` -> `LV_STYLE_WIDTH`) and extended props (`flex-flow` -> `LV_STYLE_FLEX_FLOW`, `align-items` -> `LV_STYLE_FLEX_CROSS_PLACE`); no frozen-baseline check. | `Num` / `Color` / `Ptr` from LVGL `lv_style_value_t` scan |
| **VIRTUAL** | Obj-dispatch (0 slots, `cpp_lv_symbol` is `LV_STYLE_CSS_*`) or 2+ slots (multi-slot grid). | always `CSS` (`StylePropValueKind.CSS`) |

Cardinality on report rows:

- `cpp_keys`: **1 -> many**
- `slots`: **0 -> many** - each element `{ lv_symbol, value_kind }` (all real `LV_STYLE_*`)

### Outputs

`rel-cpp-trans` writes **one** JSON file (no sidecar JSONs).

| Artifact | Path |
|----------|------|
| Script | `doc/wiki/cpp_lv_symbol_mapping.py` |
| JSON | `doc/wiki/cpp_lv_symbol_mapping.json` |
| Report | `doc/wiki/Cpp-Lv-Symbol-Mapping-Report.md` |

The JSON is intentionally minimal - only metadata plus the per-handler `raw[]` array. Every downstream view (`css_obj_dispatch`, `css_extend_symbols`, `cpp_keys`, merged `groups`, `prop_value_kind`) is **derived from `raw[]`**, so the file stays self-sufficient without duplicated indexes.

```text
generated_by                     # script identity
sources: { ..., lvgl_ref }       # input paths + pinned LVGL ref (v8.3.0)
summary: { cpp_key_count, real, virtual }
raw: [{
  cpp_key,
  handler,
  setter_count,
  slots: [{ lv_symbol, value_kind }],   # real LVGL props only (0 for obj-dispatch)
  status,                                # REAL | VIRTUAL
  value_kind,                            # row kind: Num/Color/Ptr (REAL) or CSS (VIRTUAL)
  cpp_lv_symbol                          # canonical symbol per cpp_key (REAL slot or inferred CSS id)
}]
```

### Value kind extract

Extend `cpp_lv_symbol_mapping.py` to build `lv_style_value_t` kind per `LV_STYLE_*` from LVGL generated setters (not from lvgljs handler heuristics).

**Primary scan:** `deps/lvgl/src/core/lv_obj_style_gen.c`. Each `lv_obj_set_style_<suffix>` wraps:

```c
lv_style_value_t v = { .num = ... };   // or .color / .ptr
lv_obj_set_local_style_prop(obj, LV_STYLE_<SUFFIX>, v, selector);
```

Parse every such function into:

```text
lvgl_value_kind: { LV_STYLE_*: Num | Color | Ptr }   # from .num / .color / .ptr in v = { ... }
```

| `value_kind` | LVGL source |
|--------------|-------------|
| `Num` | `lv_style_value_t v = { .num = ... }` |
| `Color` | `lv_style_value_t v = { .color = ... }` |
| `Ptr` | `lv_style_value_t v = { .ptr = ... }` (e.g. `LV_STYLE_TEXT_FONT`, `LV_STYLE_BG_IMG_SRC`, `LV_STYLE_BG_GRAD`, `LV_STYLE_TRANSITION`, `LV_STYLE_COLOR_FILTER_DSC`, `LV_STYLE_ANIM`) |

All LVGL files are read at `sources.lvgl_ref` (`v8.3.0`) via `git show`, not from the working tree.

**Extend scan:** symbols not in `lv_obj_style_gen.c` (flex, grid, ...) - same `.num` / `.color` / `.ptr` pattern in `lv_style_gen.c` and layout `.c` files. Used for **REAL** extended props.

**`CSS`:** not from LVGL scan. Every `raw[]` row with `"status": "VIRTUAL"` gets `value_kind: "CSS"` (maps to `StylePropValueKind.CSS` in generated TS). Covers `LV_STYLE_CSS_*` obj-dispatch handlers (`flex-align`, `display`, ...) and multi-slot handlers.

Attach kind to audit JSON:

- **REAL** row: `value_kind` = `lvgl_value_kind[lv_symbol]` (`Num` / `Color` / `Ptr`) on the slot and the row.
- **VIRTUAL** row: `value_kind` = `CSS` on the row (and on each real slot of a multi-slot handler).

`prop_value_kind` is **derived from `raw[]`** in the audit script (report/MD only): REAL `cpp_lv_symbol` -> scanned kind; VIRTUAL `cpp_lv_symbol` (`LV_STYLE_CSS_*`) -> `CSS`.

Rules:

- REAL slot: kind from the LVGL scan; symbol missing from the scan -> fail audit.
- VIRTUAL: always `CSS`; `cpp_lv_symbol` is the inferred `LV_STYLE_CSS_*`.
- Same `lv_symbol` tagged both LVGL-scanned and CSS-virtual: fail audit with handler list.
- Same `lv_symbol`, different scanned kinds across LVGL files: fail audit with symbol list.

Example REAL row (`raw[]`):

```json
{
  "cpp_key": "font-size",
  "slots": [{ "lv_symbol": "LV_STYLE_TEXT_FONT", "value_kind": "Ptr" }],
  "status": "REAL",
  "value_kind": "Ptr",
  "cpp_lv_symbol": "LV_STYLE_TEXT_FONT"
}
```

Extended REAL prop via `lv_style_set_*`:

```json
{
  "cpp_key": "flex-flow",
  "slots": [{ "lv_symbol": "LV_STYLE_FLEX_FLOW", "value_kind": "Num" }],
  "status": "REAL",
  "value_kind": "Num",
  "cpp_lv_symbol": "LV_STYLE_FLEX_FLOW"
}
```

VIRTUAL obj-dispatch (0 slots, inferred `cpp_lv_symbol`):

```json
{
  "cpp_key": "flex-align",
  "slots": [],
  "status": "VIRTUAL",
  "value_kind": "CSS",
  "cpp_lv_symbol": "LV_STYLE_CSS_FLEX_ALIGN"
}
```

Markdown report column shows `cpp_lv_symbol` (e.g. `LV_STYLE_TEXT_FONT`, `LV_STYLE_CSS_FLEX_ALIGN`); multi-slot VIRTUAL rows list their real grid slots after the `cpp_lv_symbol`.

### Examples

| cpp_keys | cpp_lv_symbol | status | value_kind |
|----------|---------------|--------|------------|
| `font-size`, `font-size-1` | `LV_STYLE_TEXT_FONT` | REAL | Ptr |
| `width`, `width_pct` | `LV_STYLE_WIDTH` | REAL | Num |
| `column-spacing` | `LV_STYLE_PAD_COLUMN` | REAL | Num |
| `opacity` | `LV_STYLE_OPA` | REAL | Num |
| `img-opacity` | `LV_STYLE_IMG_OPA` | REAL | Num |
| `flex-flow` | `LV_STYLE_FLEX_FLOW` | REAL | Num |
| `align-items` | `LV_STYLE_FLEX_CROSS_PLACE` | REAL | Num |
| `justify-content` | `LV_STYLE_FLEX_MAIN_PLACE` | REAL | Num |
| `display` | `LV_STYLE_CSS_DISPLAY` | VIRTUAL | CSS |
| `flex-align` | `LV_STYLE_CSS_FLEX_ALIGN` | VIRTUAL | CSS |
| `grid-align` | `LV_STYLE_CSS_GRID_ALIGN` | VIRTUAL | CSS |
| `grid-template` | `LV_STYLE_CSS_GRID_TEMPLATE` (real slots: `LV_STYLE_GRID_COLUMN_DSC_ARRAY`, `LV_STYLE_GRID_ROW_DSC_ARRAY`) | VIRTUAL | CSS |
| `grid-child` | `LV_STYLE_CSS_GRID_CHILD` (real slots: `LV_STYLE_GRID_CELL_*`) | VIRTUAL | CSS |

### Checklist

**`rel-cpp-trans`:**

- [x] Discover obj-dispatch handlers (0 slots) + infer `LV_STYLE_CSS_*` `cpp_lv_symbol`
- [x] Scan `lv_obj_style_gen.c` (+ flex/grid extend) for value kind; emit `value_kind` on slots/raw + `cpp_lv_symbol` per row
- [x] Make the audit self-contained: drop `compare_json` / `trans_key`, fold REAL_EXTENDED into REAL (REAL = one real slot, VIRTUAL otherwise)
- [x] Pin the LVGL scan to a fixed git ref (`v8.3.0` via `git show`) so output is stable across submodule versions
- [x] Trim JSON to `generated_by` / `sources` / `summary` / `raw` (downstream views derived from `raw[]`)
- [x] Update `test_cpp_lv_symbol_mapping.py` for REAL/VIRTUAL + obj-dispatch rows (`display`, `flex-align`, `grid-align`)

---

## CI

| Check | Status | Fails when |
|-------|--------|------------|
| `transition_lvgl_compare.py --check` | Active | Stale compare JSON/MD; `summary.mismatched > 0` |
| `cpp_lv_symbol_mapping.py --check` | Active | Stale JSON/MD only (independent of compare baseline) |
| `lv_conf_gen.py --check` | Active | Stale `lv_conf.cpp` / `lv_conf.ts` |
