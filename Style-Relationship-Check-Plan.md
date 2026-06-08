# Style Relationship Check Plan

Script (or script pair) to analyze relationships between **StyleProps**, style **pipe output**, C++ **StyleManager::styles**, legacy **`transitionProperty`** base IDs in `trans.ts`, and **`lv_style_prop_t`** via `lv_conf.ts`.

Related: [Transition Property Mapping Plan](Transition-Property-Mapping-Plan), [Style System Refactor](Style-System-Refactor), [Transition Property Token Table](Transition-Property-Token-Table).

After every edit to this plan, run from repo root:

```powershell
python scripts/normalize_markdown.py --root doc/wiki
```

---

## Phases

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `rel-trans-lvgl` | [Transition vs LVGL enum](#transition-vs-lvgl-enum) | Compare `transitionProperty` base ids to `lv_style.h` at v8.2, v8.3, v9.0 | Not started |
| 2 | `rel-collect` | [Data extraction](#data-extraction) | StyleProps, pipe, cpp, `lv_conf.ts`; build on phase 1 parsers | Not started |
| 3 | `rel-manifest` | [Canonical manifest](#canonical-manifest) | `style_prop_manifest.json` aliases + transition buckets from phase 1 | Not started |
| 4 | `rel-check` | [Relationship matrix and checks](#relationship-matrix-and-checks) | Full four-layer matrix, status taxonomy | Not started |
| 5 | `rel-cli` | [CLI and CI](#cli-and-ci) | `--check`, JSON report, `codegen.py` wiring | Not started |

---

## Context

Four public layers plus one parallel transition path:

```text
StyleProps (style_type.ts)
        |
        v  style/pipe/*.ts
Pipe output keys (result[...])
        |
        v  setStyle()
StyleManager::styles (style.cpp)
        |
        v  lv_style_set_*()
lv_style_prop_t (lv_conf.ts / LVGL)

transitionProperty (trans.ts) --base id--> lv_style_prop_t
     (parallel path via setTransition)
```

| Layer | Source | Example keys | Role |
|-------|--------|--------------|------|
| A | `style_type.ts` | `background-color`, `flex-direction` | React public API |
| B' | `style/pipe/*.ts` | `translateX`, `grid-template`, `width_pct` | Post-pipeline native keys |
| B | `style.cpp` | `background-color`, `translateX` | C++ handlers at runtime |
| C | `trans.ts` `transitionProperty` | `width` -> 1, `display` -> 10 | Transition animation prop base IDs |
| D | `lv_conf.ts` / LVGL | `LV_STYLE_WIDTH`, `LV_STYLE_BG_COLOR` | LVGL property enum |

### Related code

| File | Role |
|------|------|
| `src/render/react/core/style_type.ts` | Hand-written `StyleProps` / `*StyleType` |
| `src/render/react/core/style/pipe/*.ts` | Pipe transforms, legacy `transitionProperty` |
| `src/render/native/core/style/style.cpp` | `StyleManager::styles` map |
| `src/render/native/core/basic/comp.cpp` | `setTransition` casts base id to `lv_style_prop_t` |
| `src/render/react/core/lv_conf.ts` | Exported `LV_STYLE_*` constants |
| `deps/lvgl/src/misc/lv_style.h` | LVGL enum (git tag refs for analysis) |
| `scripts/codegen_utils.py` | Shared parse helpers |

---

## Critical design facts

### `transitionProperty` stores base IDs only

The active map in `trans.ts` stores **plain base integers**. The commented block below it shows flag bits OR'd in (`LV_STYLE_PROP_*`) - **not used at runtime**.

`BasicComponent::setTransition` casts each value directly:

```cpp
this->trans_props_map[type][i] = (lv_style_prop_t)prop_key;
```

LVGL resolves groups/flags internally (e.g. `_lv_style_get_prop_group` uses `prop & 0x1FF` in 8.3). **Checker rule:** compare `transitionProperty` to enum **base id only** - never expect flag bits in the map.

### LVGL version split - hybrid `transitionProperty` map

The legacy map is **not** aligned to a single LVGL release. Phase 1 compares every `transitionProperty` entry against **`src/misc/lv_style.h`** at three git tags in `deps/lvgl` (no checkout required):

| Tag | LVGL | Base id rule |
|-----|------|--------------|
| `v8.2.0` | 8.2.x (stand-in; no `v8.2.2` tag upstream) | First integer before `\|` (strip flag OR expressions) |
| `v8.3.11` | 8.3.x (runtime target for legacy `trans.ts`) | Plain enum value |
| `v9.0.0` | 9.0 (future / submodule drift reference) | Plain enum value (9.x renumbered layout; e.g. `WIDTH=1`, `HEIGHT=2`, `LAYOUT=22`) |

```powershell
git -C deps/lvgl fetch --tags origin
git -C deps/lvgl show v8.2.0:src/misc/lv_style.h
git -C deps/lvgl show v8.3.11:src/misc/lv_style.h
git -C deps/lvgl show v9.0.0:src/misc/lv_style.h
```

Working-tree `deps/lvgl/src/misc/lv_style.h` is a fourth column (**submodule drift** only), not a version baseline.

#### Bucket 1 - Stable (both 8.2 and 8.3): 53 entries

Base id unchanged: slots **1-9**, **16-21**, **32-52**, **64-84**.

#### Bucket 2 - v8.3.11 layout only: 16 entries

Enum reordered in 8.3; `transitionProperty` uses **8.3 base ids**:

| Key | trans id | v8.3.11 enum | v8.2.0 base (old) |
|-----|----------|--------------|-------------------|
| `display` | 10 | `LV_STYLE_LAYOUT` | 105 |
| `border-radius` | 11 | `LV_STYLE_RADIUS` | 96 |
| `base-dir` | 22 | `LV_STYLE_BASE_DIR` | 106 |
| `clip-corner` | 23 | `LV_STYLE_CLIP_CORNER` | 97 |
| `outline-width` ... `outline-padding` | 53-56 | outline group | 58-61 |
| `text-color` ... `text-align` | 85-91 | text group | 87-93 |
| `opacity` | 96 | `LV_STYLE_OPA` | 98 |

Do **not** flag these as drift when validating against v8.3.11.

#### Bucket 3 - v8.3.11 numeric sequence, misnamed labels: 97-103

Values match 8.3.11 ids 97-103; CSS key names do **not** match enum names:

| trans key | id | Actual v8.3.11 enum at that id |
|-----------|-----|--------------------------------|
| `color-filter-dsc` | 97 | `LV_STYLE_OPA_LAYERED` |
| `color-filter-opacity` | 98 | `LV_STYLE_COLOR_FILTER_DSC` |
| `animate` | 99 | `LV_STYLE_COLOR_FILTER_OPA` |
| `animate-time` | 100 | `LV_STYLE_ANIM` |
| `animate-speed` | 101 | `LV_STYLE_ANIM_TIME` |
| `transition` | 102 | `LV_STYLE_ANIM_SPEED` |
| `blend-mode` | 103 | `LV_STYLE_TRANSITION` |

Checker status: **`LABEL_MISMATCH`** (value OK, name wrong).

#### Bucket 4 - Transform hybrid: 104-111

| trans key | id | v8.3.11 | v8.2.0 base |
|-----------|-----|---------|-------------|
| `transform-width` | 104 | 105 | 10 |
| `transform-height` | 105 | 106 | 11 |
| `translate-x` | 106 | 107 | 12 |
| `translate-y` | 107 | 108 | 13 |
| `transform-scale` | 108 | 109 | 14 |
| `transform-rotate` | 109 | 110 | 15 |
| `transform-pivot-x` | 110 | 111 | *(none)* |
| `transform-pivot-y` | 111 | 112 | *(none)* |

- **104-109**: v8.2 group-0 transform slots **(10-15) + 94** (legacy offset)
- **110-111**: v8.3 pivot props **(111-112) - 1**

Checker status: **`HYBRID`** - custom rules in manifest.

#### ID map (visual)

```text
IDs:  1--------9  10-11  16--23  32----84  85--91  96  97--103  104----111
      [  BOTH  ] [ 8.3 ] [ 8.3 ] [  BOTH  ] [ 8.3 ] [8.3] [8.3 nums] [hybrid]
```

### Submodule vs runtime target

- `deps/lvgl` working tree may differ from v8.3.11 (submodule may sit on 8.2-style enum with flag OR layout).
- `library.json` targets `8.3.0-dev`.
- Legacy `trans.ts` targets **8.3-style base ids** (plus hybrid tail).
- `lv_conf_gen.py` reads working-tree headers - may disagree with `trans.ts` until submodule is pinned.

Report **`SUBMODULE_DRIFT`** separately from **`REAL_BUG`**.

---

## Transition vs LVGL enum

**First implementation step.** Before StyleProps / pipe / C++ matrix work, ship a focused compare of legacy `transitionProperty` vs `lv_style_prop_t` base ids across v8.2, v8.3, and v9.0.

### Inputs

| Source | Path |
|--------|------|
| Legacy map | `src/render/react/core/style/pipe/trans.ts` - active `transitionProperty` object only |
| LVGL enums | `git -C deps/lvgl show <tag>:src/misc/lv_style.h` for `v8.2.0`, `v8.3.11`, `v9.0.0` |
| Semantic aliases | Manifest table (`display` -> `LV_STYLE_LAYOUT`, etc.) - required because CSS keys != C enum names |

### Per-entry output row

| trans key | trans id | lv symbol | v8.2 base | v8.3 base | v9.0 base | best match |
|-----------|----------|-----------|-----------|-----------|-----------|------------|
| `width` | 1 | `LV_STYLE_WIDTH` | 1 | 1 | 1 | ALL |
| `display` | 10 | `LV_STYLE_LAYOUT` | 105 | 10 | 22 | 8.3 |
| `transform-width` | 104 | `LV_STYLE_TRANSFORM_WIDTH` | 10 | 105 | *(TBD)* | HYBRID |

**best match** column (automated):

| Value | Meaning |
|-------|---------|
| `ALL` | trans id equals base id in v8.2, v8.3, and v9.0 |
| `8.2` / `8.3` / `9.0` | matches one tag only |
| `8.2+8.3` | stable across 8.2 and 8.3 (53-entry bucket) |
| `HYBRID` | matches custom offset rule (e.g. 104 = v8.2 slot 10 + 94) |
| `LABEL_MISMATCH` | id matches v8.3 sequence but CSS key != enum name (97-103) |
| `NONE` | no version matches at expected symbol |

### Phase 1 deliverables

```text
scripts/
  transition_lvgl_compare.py       # generator + validator
  transition_lvgl_compare.json     # committed compare snapshot (source of truth for review + phase 3)
```

**Default:** regenerate and write `scripts/transition_lvgl_compare.json` (use `write_if_changed` from `codegen_utils.py` - same pattern as `style_keys_manifest.json` / generated TS).

**CI:** `--check` recomputes in memory and fails if the file is missing or stale vs current `trans.ts` + LVGL tags.

```powershell
python scripts/transition_lvgl_compare.py              # write JSON + print summary
python scripts/transition_lvgl_compare.py --check        # CI: no write; exit 1 if stale
python scripts/transition_lvgl_compare.py --stdout-json  # dump to stdout only (debug)
```

Phase 3 manifest buckets are seeded from **`transition_lvgl_compare.json`** `summary.by_best_match` - not hand-maintained guesses.

### JSON snapshot schema

Path: **`scripts/transition_lvgl_compare.json`**

```json
{
  "generated_by": "scripts/transition_lvgl_compare.py",
  "source": {
    "transition_property": "src/render/react/core/style/pipe/trans.ts",
    "lvgl_header": "src/misc/lv_style.h"
  },
  "lvgl_refs": {
    "v8_2": "v8.2.0",
    "v8_3": "v8.3.11",
    "v9_0": "v9.0.0"
  },
  "summary": {
    "entry_count": 84,
    "by_best_match": {
      "ALL": 53,
      "8.3": 16,
      "LABEL_MISMATCH": 7,
      "HYBRID": 8,
      "NONE": 0
    }
  },
  "entries": [
    {
      "trans_key": "width",
      "trans_id": 1,
      "lv_symbol": "LV_STYLE_WIDTH",
      "lv_base": { "v8_2": 1, "v8_3": 1, "v9_0": 1 },
      "matches": { "v8_2": true, "v8_3": true, "v9_0": true },
      "best_match": "ALL",
      "bucket": "stable"
    },
    {
      "trans_key": "display",
      "trans_id": 10,
      "lv_symbol": "LV_STYLE_LAYOUT",
      "lv_base": { "v8_2": 105, "v8_3": 10, "v9_0": 22 },
      "matches": { "v8_2": false, "v8_3": true, "v9_0": false },
      "best_match": "8.3",
      "bucket": "v8_3_layout"
    }
  ]
}
```

| Field | Role |
|-------|------|
| `trans_key` / `trans_id` | From active `transitionProperty` in `trans.ts` |
| `lv_symbol` | Resolved via semantic alias table (manifest) |
| `lv_base` | Base id at each tag (`null` if symbol absent in that LVGL version) |
| `matches` | `trans_id === lv_base` for that tag |
| `best_match` | Automated classification (see table above) |
| `bucket` | Manifest bucket name for phase 3 (`stable`, `v8_3_layout`, `v8_3_misnamed`, `transform_hybrid`, ...) |

Do **not** commit one-off stdout dumps; the repo artifact is always **`scripts/transition_lvgl_compare.json`**. Human-readable tables in CI logs are printed by the script from the same struct before write.

### v9.0 expectations

v9.0 **renumbered** many slots (group sizes changed; new props like `LV_STYLE_LENGTH`, margins). Expect most `transitionProperty` ids to **not** match v9.0 except low stable keys (`width` may still be 1). Phase 1 documents which keys survive into 9.0 for future migration; do not treat v9.0 mismatch as `REAL_BUG` for legacy runtime on 8.3.

---

## Data extraction

Reuse `scripts/codegen_utils.py` where possible.

### StyleProps keys (layer A)

- **Input:** `src/render/react/core/style_type.ts`
- **Method:** Parse `*StyleType` object literal keys
- **Also:** map keys to pipe file via `style/pipe/*.ts`

### Pipe output keys (layer B')

- **Input:** `src/render/react/core/style/pipe/*.ts`
- **Method:** Handler maps, `result["..."]` assignments, multi-key expansions

### C++ StyleManager keys (layer B)

- **Input:** `src/render/native/core/style/style.cpp`
- **Method:** Regex on `{"key", &CompSet...}`; trace `CompSet*` -> `lv_style_set_*` -> `LV_STYLE_*`

### transitionProperty (layer C)

Implemented in **phase 1** ([Transition vs LVGL enum](#transition-vs-lvgl-enum)). Reused by later phases.

- **Input:** `src/render/react/core/style/pipe/trans.ts`
- **Method:** Parse active `const transitionProperty = { ... }` only (ignore commented flag block)

### lv_style_prop_t (layer D)

Implemented in **phase 1** for v8.2 / v8.3 / v9.0; extended in phase 2 for `lv_conf.ts` cross-check.

| Tag | Base id extraction |
|-----|-------------------|
| `v8.2.0` | First integer before `\|` |
| `v8.3.11` | Plain enum value |
| `v9.0.0` | Plain enum value |

Also parse working-tree `deps/lvgl/src/misc/lv_style.h` for submodule drift.

Semantic aliases (manifest, not inferred from enum names):

| trans / CSS key | LVGL enum |
|-----------------|-----------|
| `display` | `LV_STYLE_LAYOUT` |
| `border-radius` | `LV_STYLE_RADIUS` |
| `left` / `top` | `LV_STYLE_X` / `LV_STYLE_Y` |
| `shadow-ofs-x/y` | `LV_STYLE_SHADOW_OFS_X/Y` |
| `font-size` | `LV_STYLE_TEXT_FONT` |
| `line-height` | `LV_STYLE_TEXT_LINE_SPACE` |
| `transform-scale` / `transform-rotate` | `LV_STYLE_TRANSFORM_ZOOM` / `LV_STYLE_TRANSFORM_ANGLE` |

---

## Canonical manifest

`scripts/style_prop_manifest.json` - curated truth for irregular mappings:

```json
{
  "lvgl_refs": {
    "primary": "v8.3.11",
    "legacy_transform": "v8.2.0",
    "future": "v9.0.0"
  },
  "transition_buckets": {
    "stable": { "id_range": [[1, 9], [16, 21], [32, 52], [64, 84]] },
    "v8_3_layout": { "keys": ["display", "border-radius"] },
    "v8_3_misnamed": { "id_range": [[97, 103]] },
    "transform_hybrid": {
      "v82_offset": 94,
      "v82_base_range": [10, 15],
      "v83_pivot_offset": -1
    }
  }
}
```

Script generates a draft from parsers; hand-edited overrides preserved (same pattern as `lv_conf_manifest.json`).

---

## Relationship matrix and checks

One row per logical property:

| styleProp | pipeOut | cppKey | transitionKey | transitionId | lvStyle | bucket | status |

### Check rules

1. **StyleProps -> C++ coverage** - every StyleProps key maps (directly or via pipe) to `StyleManager::styles`, unless `virtual`.
2. **C++ orphans** - internal keys (`width_pct`, `font-size-1`, `translateX`) -> `INTERNAL`, not error.
3. **Transition vs LVGL (version-aware)** - phase 1 three-way compare (v8.2 / v8.3 / v9.0); per bucket rules; never compare flag-or'd enum values.
4. **lv_conf.ts vs LVGL** - exported `LV_STYLE_*` match primary ref (`v8.3.11`) base ids.
5. **Submodule drift** - working tree != pinned refs -> warn (informational unless `--strict-submodule`).
6. **v9.0 gap** - v9.0 mismatch on legacy map is informational unless `--strict-v9`.

### Status taxonomy

| Status | Meaning |
|--------|---------|
| `OK` | Aligned per bucket rules |
| `ALIAS` | Intentional rename (`shadow-offset-x` vs `shadow-ofs-x`) |
| `VIRTUAL` | CSS-only / expanded prop |
| `INTERNAL` | C++-only key |
| `LABEL_MISMATCH` | Transition id correct, CSS key name wrong (97-103) |
| `HYBRID` | Transform block legacy encoding (104-111) |
| `SUBMODULE_DRIFT` | `deps/lvgl` checkout != primary ref |
| `REAL_BUG` | Fails v8.3.11 baseline rules |

### Expected first-run baseline

| Category | Count | Notes |
|----------|-------|-------|
| OK / BOTH | 53 | Stable ids |
| OK / v8.3 layout | 16 | display, outline, text, opacity |
| LABEL_MISMATCH | 7 | ids 97-103 |
| HYBRID | 8 | ids 104-111 |

Not bugs when bucket rules apply: `display:10`, `border-radius:11`, `outline-width:53` vs v8.2/current submodule; base-only storage without flag bits.

---

## CLI and CI

Deliverables:

```text
scripts/
  transition_lvgl_compare.py       # phase 1 generator
  transition_lvgl_compare.json     # phase 1 committed snapshot
  style_prop_manifest.json
  style_relationship_collect.py
  style_relationship_check.py
```

```powershell
# Phase 1 - write or verify JSON snapshot
python scripts/transition_lvgl_compare.py
python scripts/transition_lvgl_compare.py --check

# Full relationship check (phases 2-5)
python scripts/style_relationship_collect.py
python scripts/style_relationship_check.py
python scripts/style_relationship_check.py --check
```

Wire into `scripts/codegen.py` (after `lv_conf_gen.py`):

```python
_run("transition_lvgl_compare.py", *check_flag)   # phase 1
_run("style_relationship_collect.py", *check_flag)
_run("style_relationship_check.py", *check_flag)
```

Optional alignment with existing stubs: `style_type_collect.py`, `style_type_gen.py`, `style_migration_check.py`.

### Implementation order

1. **`transition_lvgl_compare.py`** - parse `transitionProperty` + `lv_style.h` at `v8.2.0`, `v8.3.11`, `v9.0.0`; write **`scripts/transition_lvgl_compare.json`**
2. Draft `style_prop_manifest.json` buckets from `transition_lvgl_compare.json` `summary` + `entries[].bucket`
3. StyleProps vs pipe vs C++ coverage matrix
4. `lv_conf.ts` vs v8.3.11 cross-check
5. Full `style_relationship_check.py` + `--check` CI mode
6. *(Optional)* codegen `transitionProperty` from manifest

### Submodule alignment (optional, separate from script)

Analysis uses `git show <tag>:path` - no checkout required. For build/codegen consistency:

```powershell
git submodule update --init deps/lvgl
cd deps/lvgl
git checkout v8.3.11
```

Consider `lvgl_ref: "v8.3.11"` in `lv_conf_manifest.json` so `lv_conf_gen.py` and the checker share one config.

---

## Open decisions

| Issue | Options |
|-------|---------|
| v8.2 tag | Use `v8.2.0` (no `v8.2.2` upstream) or pin fork commit |
| v9.0 tag | Use `v9.0.0`; re-evaluate when 9.x minor tags needed |
| Transform hybrid 104-111 | Preserve as-is vs migrate to pure v8.3.11 (105-112) |
| Labels 97-103 | Rename in `trans.ts` vs document-only in manifest |
| CI strictness | Fail on `LABEL_MISMATCH` / `HYBRID` or only `REAL_BUG`; v9.0 off by default |
| Phase 1 `--check` | Fail if JSON missing/stale; fail if any entry has `best_match: "NONE"` (v9.0-only mismatch does not fail) |

---

## Checklist

- [ ] Phase 1 - `transition_lvgl_compare.py` + committed `scripts/transition_lvgl_compare.json`
- [ ] Phase 2 - StyleProps, pipe, cpp, `lv_conf.ts` collectors
- [ ] Phase 3 - `style_prop_manifest.json` draft + buckets from phase 1 matrix
- [ ] Phase 4 - full relationship checker + status taxonomy
- [ ] Phase 5 - `--check` wired in `codegen.py`
- [ ] Resolve open decisions above
- [ ] `python scripts/normalize_markdown.py --root doc/wiki --check` green
