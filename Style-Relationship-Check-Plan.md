# Style relationship check - plan

Two-step codegen: **Step 1** maps C++ handlers to LVGL / transition keys; **Step 2** maps user-facing style keys to those handlers. A small merge step (later) can join both for transition alias maps.

**Prerequisite:** [transition_lvgl_compare.json](transition_lvgl_compare.json) - one-to-one `trans_key` <-> `LV_STYLE_*` for v8.3.0 baseline (84/84 matched). Generator: [transition_lvgl_compare.py](transition_lvgl_compare.py).

After every edit under `doc/wiki/`:

```powershell
python scripts/normalize_markdown.py --root doc/wiki
```

Use ASCII `->` / `<->` in wiki text (see `scripts/normalize_common.py`).

---

## Goal

| Step | Relationship | Question answered |
|------|--------------|-------------------|
| **1** | `cpp_keys` <-> `trans_keys` | Which LVGL slot and transition name does each C++ handler touch? |
| **2** | `style_keys` <-> `cpp_keys` | Which user-facing style key routes to which handler(s)? |

Each step has its own script, JSON, and markdown report. CI fails on stale output; Step 2 also fails on **ERROR** rows (broken pipe wiring).

---

## Step 1 - `cpp_keys` <-> `trans_keys`

### Sources

| Input | Path |
|-------|------|
| C++ handler keys | `StyleManager::styles` in `src/render/native/core/style/style.cpp` |
| Setter bodies | `src/render/native/core/style/**/*.cpp` (`lv_style_set_*` per handler) |
| Transition baseline | [transition_lvgl_compare.json](transition_lvgl_compare.json) (`trans_key` -> `lv_symbol`) |

### Per-handler extract

For each `cpp_key`, parse its handler function:

```text
cpp_key -> { setter_count, lv_symbols[] }
```

Today every handler has **0 or 1** distinct `lv_symbol` (no handler sets two different LV slots).

Handlers with **0** `lv_style_set_*` calls use `lv_obj_*`, `lv_img_*`, flags, etc. (`display`, `grid-child`, `img-scale`, ...).

### Merge groups

Group `cpp_keys` that share the **same** single `lv_symbol`:

```text
["font-size", "font-size-1"] -> LV_STYLE_TEXT_FONT
["width", "width_pct"]       -> LV_STYLE_WIDTH
```

Report rows are **merged groups**, not one row per raw handler when variants collapse.

### REAL / VIRTUAL (Step 1)

| Status | Rule |
|--------|------|
| **REAL** | Every member has exactly 1 setter -> 1 `lv_symbol`; all share that symbol; symbol is in compare JSON with `match: true`; reverse lookup yields **exactly 1** `trans_key`. |
| **VIRTUAL** | Everything else: 0 setters, extension / missing compare row, 0 or 2+ `trans_keys`, `match: false`. |

Cardinality on report rows:

- `cpp_keys`: **1 -> many** (merged list)
- `trans_keys`: **0 -> many** (array)

### Step 1 outputs

| Artifact | Path |
|----------|------|
| Script | `doc/wiki/cpp_trans_relationship.py` |
| JSON | `doc/wiki/cpp_trans_relationship.json` |
| Report | `doc/wiki/Cpp-Trans-Relationship-Report.md` |

JSON shape:

```text
keys: { cpp_keys[], trans_keys{ trans_key -> lv_symbol } }
raw:  [{ cpp_key, setter_count, lv_symbols[] }]     # one per handler
groups: [{ cpp_keys[], lv, trans_keys[], status }]  # merged rows
```

### Step 1 examples

| cpp_keys | lv | trans_keys | status |
|----------|-----|------------|--------|
| `font-size`, `font-size-1` | `LV_STYLE_TEXT_FONT` | `font-size` | REAL |
| `width`, `width_pct` | `LV_STYLE_WIDTH` | `width` | REAL |
| `column-spacing` | `LV_STYLE_PAD_COLUMN` | `padding-column` | REAL |
| `opacity` | `LV_STYLE_OPA` | `opacity` | REAL |
| `img-opacity` | `LV_STYLE_IMG_OPA` | `img-opacity` | REAL |
| `display` | `-` | `-` | VIRTUAL |
| `flex-flow` | `LV_STYLE_FLEX_FLOW` | `-` | VIRTUAL |

---

## Step 2 - `style_keys` <-> `cpp_keys`

### Sources

| Input | Path |
|-------|------|
| Style key universe | `src/render/react/core/style_type.ts` |
| Style pipe modules | `src/render/react/core/style/**/*.ts` (which `cpp_key` strings each key writes) |
| Valid handlers | Step 1 `keys.cpp_keys` (or `raw[]`) |

### Wiring rules

Collect `cpp_keys` per `style_key` from pipe source:

1. **Direct** - style key name exists in `StyleManager::styles`.
2. **Percent pair** - when `{key}_pct` is also a handler (code-detected).
3. **Pipe redirect / fan-out** - parse pipe modules for keys written under another style name (must exist in Step 1 handler set).

Claimed union = all `cpp_keys` listed on any style row. Orphans = handlers not claimed -> **UNUSED** supplementary rows.

### REAL / VIRTUAL / ERROR / UNUSED (Step 2)

Step 2 classification uses Step 1 group status plus wiring shape:

| Status | Rule | Fails CI |
|--------|------|:--------:|
| **ERROR** | No `cpp_key` for the style key, or pipe names a handler missing from Step 1 | Yes |
| **REAL** | Wired; every linked handler belongs to a Step 1 **REAL** group; all groups collapse to one `lv` / one `trans_key` set | No |
| **VIRTUAL** | Wired but not Step 2 REAL (shorthand fan-out, mixed lv, Step 1 VIRTUAL handlers, transition bundle keys, ...) | No |
| **UNUSED** | Handler in C++ map but no style parent claims it | No |

Primary rows: one per `style_type.ts` key. Supplementary: one per orphan `cpp_key` (`style_key` column `-`).

### Step 2 outputs

| Artifact | Path |
|----------|------|
| Script | `doc/wiki/style_cpp_relationship.py` |
| JSON | `doc/wiki/style_cpp_relationship.json` |
| Report | `doc/wiki/Style-Cpp-Relationship-Report.md` |

### Step 2 examples

| style_key | cpp_keys | status |
|-----------|----------|--------|
| `width` | `width`, `width_pct` | REAL |
| `flex-direction` | `flex-flow` | VIRTUAL |
| `padding` | `padding-top`, `padding-right`, `padding-bottom`, `padding-left` | VIRTUAL |
| `scroll-dir` | `-` | ERROR |
| `-` | `flex-align` | UNUSED |

---

## Implementation phases

| Phase | Task | Status |
|-------|------|--------|
| 0 | `transition_lvgl_compare.json` baseline | Done |
| 1 | `cpp_trans_relationship.py` extract + merge + REAL/VIRTUAL + report | Pending |
| 2 | `style_cpp_relationship.py` pipe parse + ERROR/UNUSED + report | Pending |
| 3 | Wire Step 1 + Step 2 into `scripts/codegen.py`; recreate transition map + `trans_type.ts` gen from Step 2 | Pending |
| 4 | Fixture tests (width/font-size REAL merge, display VIRTUAL, scroll-dir ERROR, flex-align UNUSED) | Pending |

---

## CI

| Check | Fails when |
|-------|------------|
| `cpp_trans_relationship.py --check` | Stale JSON/MD; compare JSON `summary.mismatched > 0` |
| `style_cpp_relationship.py --check` | Stale JSON/MD; any **ERROR** row |

Neither step fails on VIRTUAL or UNUSED counts.
