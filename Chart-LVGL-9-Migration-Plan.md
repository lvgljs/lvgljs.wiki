# Chart LVGL 9 Migration Plan

Migrate Chart native bindings from LVGL 8.2 to 9.5, following upstream patterns in `deps/lvgl/examples/widgets/chart/lv_example_chart_2.c` and `deps/lvgl/src/widgets/chart/lv_chart.h`.

**Goal:** restore Chart on LVGL 9.5 while keeping the existing React/JS prop surface (`leftAxisOption`, `leftAxisData`, `bottomAxisLabels`, etc.) unchanged.

**User API contract (frozen):** app authors keep using the same `<Chart />` props documented in `doc/component/Chart.md`. No prop renames, no new required props, no signature changes to `onPressed` event fields. Migration changes **implementation only** (native LVGL 9 + internal `comp.ts` logic).

Editing rules: [plan-conventions](rules/plan-conventions).

## Core rule

**All code changes stay minimal** - on both TS and C++ sides - so each land-order row is easy to review and track.

| Do | Do not |
|----|--------|
| Touch only files listed for the current phase ID | Drive-by refactors, new modules, or cross-component API changes |
| Mechanical renames and local fixes first | Big-bang rewrites or "while we're here" cleanups |
| One primary concern per land-order row (see [Phase land order](#phase-land-order)) | Bundle unrelated native + TS changes in one diff |
| Extend existing `Chart::*` / `comp.ts` setters | Add `chartAxis.ts`, helpers, or specs unless the user explicitly reopens that scope |
| Prefer **native** changes when they avoid new TS surface | Duplicate logic across TS and C++ |
| Keep `chart_wrap.cpp` frozen; keep commented top/bottom data **unchanged** | Uncomment bridge methods or widen scope without approval |

**Review bar:** a reviewer should be able to map each hunk to one phase ID and one smoke-test expectation. If a change does not unblock that phase's exit criteria, defer it to [Future work](#future-work).

**Scope:** native chart stack plus dependent consumers listed in [Affected files](#affected-files). Related but separate: [Upgrade lv_conf*.h task](lv_conf-upgrade-task) (already enables `LV_USE_CHART` and `LV_USE_SCALE`). Cross-plan TS fixes: [Bridge & Component Alignment Plan - Chart runtime fixes](Bridge-&-Component-Alignment-Plan#chart-runtime-fixes).

**Strategy:** follow [Core rule](#core-rule) - smallest reviewable diffs on TS and C++ per land-order row. Land **native** work first ([Style target plumbing](#style-target-plumbing) through [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)). Defer [Minimal comp.ts fixes](#minimal-comp-ts-fixes) (`chart-js-prep`) until that native work lands when possible; it is **required before** [Bridge layer and verification](#bridge-layer-and-verification) smoke. Axis tick logic stays **native** in `chart-scale-axes`.

**Baseline (main repo):** `chart-js-prep` (`comp.ts`) work was **reverted**. Current tree is pre-`chart-js-prep` `comp.ts` only. Known bugs below still apply until `chart-js-prep` lands.

## Phases

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `chart-api-rename` | [Compile and rename](#compile-and-rename) | Minimal mechanical compile fix; **green `ninja`**; runtime may be wrong | Not started |
| 2 | `chart-style-target` | [Style target plumbing](#style-target-plumbing) | `BasicComponent::styleTarget` only; **LVGL 8.2-compatible**; zero behavior change | Not started |
| 3 | `chart-wrapper-layout` | [Wrapper and style routing](#wrapper-and-style-routing) | Flex wrapper + `chart_obj`; `Chart::styleTarget` override | Not started |
| 4 | `chart-wrapper-events` | [Zoom and event consumers](#zoom-and-event-consumers) | Scroll zoom; `click.cpp` / `select.cpp` on `chart_obj` | Not started |
| 5 | `chart-series-data` | [Series data writes](#series-data-writes) | Correct series API usage + refresh + bounds | Not started |
| 6 | `chart-scale-axes` | [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) | Category vs numeric scale paths; `lv_scale` (bottom scale, then left/right) | Not started |
| 7 | `chart-js-prep` | [Minimal comp.ts fixes](#minimal-comp-ts-fixes) | Runtime guards + style diff bugs only; **late**; **no** `chartAxis.ts` | Not started |
| 8 | `chart-bridge-verify` | [Bridge layer and verification](#bridge-layer-and-verification) | Docs; smoke `test/chart/*` | Not started |

Use **phase ID** (`chart-api-rename`, etc.) in dependencies, exit checks, and agent rules. The `#` column is display order only (see [plan-conventions](rules/plan-conventions)).

- [Core rule](#core-rule)
- [Known bugs to fix during migration](#known-bugs-to-fix-during-migration)
- [Pre-coding decisions](#pre-coding-decisions)
- [API layers (call chain)](#api-layers-call-chain)
- [Target architecture](#target-architecture)
- [Compile and rename](#compile-and-rename)
- [Style target plumbing](#style-target-plumbing)
- [Wrapper and style routing](#wrapper-and-style-routing)
- [Zoom and event consumers](#zoom-and-event-consumers)
- [Series data writes](#series-data-writes)
- [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)
- [Minimal comp.ts fixes](#minimal-comp-ts-fixes)
- [Bridge layer and verification](#bridge-layer-and-verification)
- [Method mapping cheat sheet](#method-mapping-cheat-sheet)
- [Risks and decisions](#risks-and-decisions)
- [Residual implementation risks](#residual-implementation-risks)
- [Phase land order](#phase-land-order)
- [Future work](#future-work)

---

## Affected files

| File | Why |
|------|-----|
| `src/render/native/components/chart/chart.hpp` | `chart-wrapper-layout`: `chart_obj`, `styleTarget()` override; `chart-scale-axes`: scales, label pointer storage, `#include widgets/scale/lv_scale.h` |
| `src/render/native/components/chart/chart.cpp` | `chart-wrapper-layout`: wrapper + **`Chart::styleTarget()` override**; `chart-series-data`+: series/scale |
| `src/render/native/core/basic/comp.hpp` | `chart-style-target`: virtual `styleTarget(int32_t type)` defaulting to `instance` |
| `src/render/native/core/basic/comp.cpp` | `chart-style-target`: `setStyle` uses `styleTarget(type)` instead of hard-coded `instance` |
| `src/render/native/core/event/click/click.cpp` | `chart-wrapper-events`: Chart APIs must use `chart_obj`, not wrapper |
| `src/render/native/core/event/select/select.cpp` | `chart-wrapper-events`: same as click |
| `src/render/native/core/style/style.cpp` | `chart-api-rename`: no-op `CompSetChartScaleX/Y` stubs; `chart-wrapper-events`: scroll-width zoom |
| `src/render/react/components/Chart/comp.ts` | `chart-js-prep`: style diff bugs, `topAxisData` / `bottomAxisData` no-op guards only |
| `src/render/react/core/style/pipe/trans.spec.ts` | `chart-bridge-verify` smoke; edit only if chart-scale handler output changes (unlikely) |
| `src/render/native/components/chart/chart_wrap.cpp` | **Frozen** bridge surface; keep top/bottom data bindings commented |
| `doc/component/Chart.md` | Optional doc update for Scale-based ticks |

---

## API delta

Current `chart.cpp` uses LVGL 8.2 patterns that no longer exist or changed in 9.5.

| Current (8.2) | LVGL 9.5 | Notes |
|---------------|----------|-------|
| `lv_chart_set_range()` | `lv_chart_set_axis_range()` | Same axis enums |
| `lv_chart_set_axis_tick(...)` | `lv_scale_*` | Removed from chart widget |
| `lv_chart_set_zoom_x/y()` | scroll + wider chart (example 2) | Removed; see [Chart zoom](#chart-zoom) |
| `series->y_points[i] = ...` | `lv_chart_get_series_y_array()` + write + `lv_chart_refresh` | Line/bar; `chart-series-data` |
| `series->x_points[i] = ...` (scatter) | `lv_chart_get_series_x_array` / `y_array` + loop + `lv_chart_refresh` | `chart-series-data` locked pattern; flat `[x0,y0,...]` buffer from `comp.ts` |
| `LV_EVENT_DRAW_PART_BEGIN` + `LV_CHART_DRAW_PART_TICK_LABEL` | `lv_scale_set_text_src()` | Custom labels live on Scale |
| (none) | `lv_chart_refresh()` after bulk/direct writes | Required per `lv_example_chart_1.c` |

Unchanged (keep as-is):

- `lv_chart_create`, `lv_chart_set_type`, `lv_chart_set_point_count`, `lv_chart_set_div_line_count`
- `lv_chart_add_series` / `lv_chart_remove_series`
- `lv_chart_get_pressed_point`, `lv_chart_get_point_pos_by_id`

LVGL 9.5 adds `LV_CHART_TYPE_CURVE` and `LV_CHART_TYPE_STACKED` (constants in `lv_conf`). **Out of migration scope** - see [Future work](#future-work).

---

## Known bugs to fix during migration

| Issue | Location | Fix |
|-------|----------|-----|
| `setPointNum` casts to `uint16_t` | `chart.cpp` ~141 | `chart-series-data`: use `uint32_t` per LVGL 9 |
| Theme color on right axis uses PRIMARY_Y | `chart.cpp` ~106 | `chart-series-data`: use `LV_CHART_AXIS_SECONDARY_Y` |
| `setScatterData` clears `left_axis` | `chart.cpp` ~197 | `chart-series-data`: separate `scatter_series` vector (see [Pre-coding decisions](#pre-coding-decisions)) |
| `indicatorStyle` wrong `oldProps` | `comp.ts` ~74 | `chart-js-prep`: use `oldProps.indicatorStyle` |
| `itemStyle` wrong `oldProps` | `comp.ts` ~83 | `chart-js-prep`: use `oldProps.itemStyle` |
| `bottomAxisData` / `topAxisData` TS calls missing native | `comp.ts` | `chart-js-prep`: guard setters (no-op); aligns with Bridge plan Option B |

### Smoke demos vs chart-js-prep comp.ts bugs

None of `test/chart/*` pass `topAxisData` or `bottomAxisData` (props exist in `Chart.md` only; external apps may throw until `chart-js-prep`). Style diff bugs affect manual runs as follows:

| Demo | Prop affected | Wrong until `chart-js-prep` | `chart-bridge-verify` smoke impact |
|------|---------------|-------------------------------|-------------------------------------|
| `test/chart/4` | `indicatorStyle` | Pressed-point indicator styling may not update on prop change | Smoke row requires **`chart-js-prep`** landed; verify scroll + series after `chart-wrapper-events` |
| `test/chart/5` | `itemStyle` | Scatter point styling may not diff correctly | Smoke row requires **`chart-js-prep`** landed; verify ticks + points after `chart-scale-axes` |
| `test/chart/1`-`3` | (none of the three bugs) | - | Unaffected by `chart-js-prep` deferral |

---

## Pre-coding decisions

**Agent rule:** before starting **`chart-wrapper-layout` through `chart-bridge-verify`**, read [Resolved (locked in)](#resolved-locked-in) defaults below. **Use locked defaults** unless the user explicitly chooses an override in [Optional upgrades](#optional-upgrades). `chart-style-target` and `chart-js-prep` have no upgrade rows; do **not** reintroduce the reverted `chartAxis.ts` / `CHART_PROP_ORDER` approach without explicit user approval.

### Resolved (locked in)

| Topic | Choice | Phase ID |
|-------|--------|----------|
| User + bridge API | Frozen - no prop or `chart_wrap.cpp` method changes | All |
| `topAxisData` / `bottomAxisData` | Option B - accept props, no-op in `comp.ts`, native stays commented; **not used in `test/chart/*`** | `chart-js-prep` |
| `chart-js-prep` timing | **Defer** until `chart-wrapper-layout` through `chart-scale-axes` land when possible; **required before** `chart-bridge-verify` smoke | `chart-js-prep` |
| Chart zoom | Scroll on wrapper + wider `chart_obj` (not generic wrapper transform) | `chart-wrapper-events` |
| Style target plumbing | Virtual **`BasicComponent::styleTarget(type)`** in `comp.hpp/cpp` only; default returns `instance` - **no Chart changes**; safe on LVGL 8.2 | `chart-style-target` |
| Chart style routing | **`Chart::styleTarget` override** only (after wrapper); `chart_wrap.cpp` unchanged | `chart-wrapper-layout` |
| Press / hit-testing layout | Click flags on `chart_obj`, bubble to wrapper | `chart-wrapper-layout` |
| `chart_obj` from event code | **`Chart*` cast in `click.cpp` / `select.cpp`** (not `comp.hpp` virtual) | `chart-wrapper-events` |
| Press event timing | **(A) default:** use existing press/bubble path first; add `LV_EVENT_VALUE_CHANGED` only if press path fails in `test/chart/3` | `chart-wrapper-events` |
| Scatter vs line series storage | **Separate `scatter_series` vector** in native; `setScatterData` must not reuse `left_axis` | `chart-series-data` |
| Scatter write API | **`lv_chart_get_series_x_array` / `y_array` + loop + `lv_chart_refresh`** (same pattern as line/bar); do not use bulk helpers unless a setter needs id-based sparse updates | `chart-series-data` |
| Category vs numeric axis ticks | **Native** in `chart-scale-axes` from stored `*AxisLabels` / ranges; no `chartAxis.ts` | `chart-scale-axes` |
| Top axis scale | **(A) default:** no `scale_top` widget; store `topAxisOption` / `topAxisLabels` only (**no `test/chart/*` uses top axis**) | `chart-scale-axes` |
| Wrapper sizing | **(A) default:** fixed outer `width`/`height` on wrapper; scales consume `drawSize` inside ([Wrapper sizing](#wrapper-sizing)) | `chart-wrapper-layout` |
| Overlay smoke (`test/chart/3`) | **(C) default:** pass when `onPressed` fires; overlay box offset not a fail | `chart-bridge-verify` |
| `chart-api-rename` exit | Green `ninja`; runtime may be wrong | `chart-api-rename` |
| `chart-bridge-verify` smoke | **Manual** `lvgljs.exe run test/chart/*/index.js` only (no chart demo in CI today) | `chart-bridge-verify` |

### Optional upgrades (ask user before override)

| Topic | Override | Ask before phase ID |
|-------|----------|---------------------|
| Pressed-point event timing | **(B)** add `LV_EVENT_VALUE_CHANGED` listener up front (skip verify-first) | `chart-wrapper-events` |
| Overlay coords (`test/chart/3`) | **(A)** fix demo math; **(B)** enrich event payload with wrapper-relative coords | `chart-scale-axes` or `chart-bridge-verify` |
| Top axis scale | **(B)** implement `scale_top` like other axes | `chart-scale-axes` |
| Wrapper sizing | **(B)** auto-grow wrapper to match old 8.2 outer size when scales added | `chart-wrapper-layout` or `chart-scale-axes` |

Non-migration enhancements belong in [Future work](#future-work), not this table.

---

## API layers (call chain)

Yes - `ChartComp` calls the **bridge API**. The stack has three layers; only the bottom native implementation changes.

```text
User JSX                    React props (FROZEN)
  <Chart leftAxisData={...} leftAxisOption={{...}} />
        |
        v
comp.ts                     ChartProps + setChartProps (internal only may change)
  comp.setLeftAxisData(mapped)
  comp.setLeftAxisOption({ majorLen, minorLen, majorNum, minorNum, drawSize })  // one options object
        |
        v
chart_wrap.cpp              TJS methods on NativeComponents.Chart (FROZEN)
  Unpacks option object fields -> Chart::setLeftAxisOption(major_len, ...)
  setLeftAxisData, setType, ...
        |
        v
chart.cpp                   C++ Chart::* implementation (MIGRATION TARGET)
  lv_chart_*, lv_scale_*, wrapper layout
```

| Layer | Location | Migration rule |
|-------|----------|----------------|
| **User API** | `ChartProps`, `doc/component/Chart.md`, `test/chart/*` JSX | **No changes** - same prop names, shapes, and event payloads |
| **Bridge API** | `chart_wrap.cpp` `ComponentProtoFuncs` | **No changes** - same JS method names; `set*AxisOption` still accepts one **options object** at the JS boundary (bridge unpacks to C++ scalars) |
| **React adapter** | `comp.ts` | Internal only - minimal runtime guards and style diff fixes; passes the same option objects to bridge methods |
| **Native impl** | `chart.cpp`, later `click.cpp` / `style.cpp` | LVGL 9 rewrite |

`ChartComp` extends `bridge.NativeRender.NativeComponents.Chart` (see `comp.ts`). Every data/axis call is `this.setLeftAxisData(...)`, `this.setBottomAxisOption(...)`, etc. - the QuickJS bindings exported from `chart_wrap.cpp`. **`chart-js-prep` does not** add bridge methods, change user props, or add axis normalization modules.

---

## Target architecture

LVGL 9 separates chart drawing from axis ticks/labels. Example 2 uses a flex wrapper containing the chart and a bottom `lv_scale`.

```text
Chart.instance (wrapper, flex; scrollable when zoomed)
  optional row flex
    scale_left (VERTICAL_LEFT)
    column flex (flex-grow)
      chart_obj (lv_chart)
      scale_bottom (HORIZONTAL_BOTTOM)
    scale_right (VERTICAL_RIGHT)
```

**Design:** `BasicComponent::instance` is the outer wrapper (align, bounds, scroll). Internal members:

- `lv_obj_t* chart_obj` - actual LVGL chart
- `lv_obj_t* scale_left / scale_right / scale_top / scale_bottom` - nullable
- `std::vector<const char*> *_label_ptrs` per axis - stable storage for `lv_scale_set_text_src`
- `Chart::getChartObj()` for event/style consumers outside `chart.cpp`

### Wrapper sizing

JS `width` / `height` apply to the **outer wrapper** (`instance`). Scales consume `drawSize` **inside** that box; `chart_obj` gets the remaining flex space (plot area shrinks when scales are present). This replaces 8.2 behavior where `drawSize` added internal chart padding.

Example: `test/chart/2` sets `200x150` with left/right `drawSize: 50` and bottom `drawSize: 40` - verify plot + scales fit within 150px height after migration.

Wrapper setup (match example 2):

```c
lv_obj_remove_style_all(wrapper);
lv_obj_set_flex_flow(wrapper, LV_FLEX_FLOW_COLUMN);
lv_obj_set_width(chart_obj, lv_pct(100));
lv_obj_set_flex_grow(chart_obj, 1);
```

Scales are **siblings** of `chart_obj` inside the column/row flex, not children of the chart.

Layout mapping for existing props:

| Prop | Scale mode | Size axis |
|------|------------|-----------|
| `leftAxisOption` | `LV_SCALE_MODE_VERTICAL_LEFT` | width = `drawSize` |
| `rightAxisOption` | `LV_SCALE_MODE_VERTICAL_RIGHT` | width = `drawSize` |
| `bottomAxisOption` | `LV_SCALE_MODE_HORIZONTAL_BOTTOM` | height = `drawSize` |
| `topAxisOption` | `LV_SCALE_MODE_HORIZONTAL_TOP` | height = `drawSize` |

For horizontal scales aligned to bar/line point centers:

```c
lv_obj_set_style_pad_hor(scale, lv_chart_get_first_point_center_offset(chart_obj), 0);
```

Layout and zoom defaults: [Pre-coding decisions](#pre-coding-decisions) (locked defaults + optional upgrades).

---

## Compile and rename

Smallest diff that restores a **green `ninja`** build against LVGL 9.5 (`chart-api-rename`). **Runtime correctness is explicitly out of scope** - charts may render without ticks, wrong colors, broken zoom, or stale data until [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) and later rows land.

**Files:** `chart.hpp`, `chart.cpp`, and a **minimal** touch to `style.cpp` (see item 6 below). Do not touch `click.cpp`, wrapper layout, or scales during [Compile and rename](#compile-and-rename).

### In scope (mechanical)

1. Rename `lv_chart_set_range` to `lv_chart_set_axis_range` (four range setters).
2. Delete `draw_event_cb` entirely: registration, definition, and declaration in `chart.hpp`. **Keep** `*AxisLabels` string storage and setters - still needed for [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) (`lv_scale_set_text_src`).
3. Replace `lv_chart_set_axis_tick(...)` bodies with **empty stubs** that silence unused parameters (e.g. `(void)major_len;`). Do not create `lv_scale` widgets yet.
4. Replace direct `series->y_points` / `series->x_points` with the minimal LVGL 9 accessor so the TU compiles, e.g. `lv_chart_get_series_y_array(instance, ser)[j] = ...`. Use **`instance`** as the chart target during [Compile and rename](#compile-and-rename) only ([Wrapper and style routing](#wrapper-and-style-routing) retargets all `lv_chart_*` calls to **`chart_obj`**). Skip `lv_chart_refresh`, bounds checks, and `uint32_t` cleanup - those belong in [Series data writes](#series-data-writes).
5. Confirm `LV_USE_CHART` and `LV_USE_SCALE` remain enabled in `deps/lv_conf_sim.h` and `deps/lv_conf_device.h` (no code change expected).
6. **`style.cpp` compile stub:** replace `lv_chart_set_zoom_x/y` in `CompSetChartScaleX` / `CompSetChartScaleY` with no-ops (silence `comp`, `x`). Keeps the style pipe and manifest unchanged; real scroll-width zoom lands in [Zoom and event consumers](#zoom-and-event-consumers).

### Out of scope (defer)

| Item | Deferred to |
|------|-------------|
| Wrapper + `chart_obj` | [Wrapper and style routing](#wrapper-and-style-routing) |
| Working chart zoom (`transform: scaleX/Y`) | [Zoom and event consumers](#zoom-and-event-consumers) (replaces `chart-api-rename` no-op stubs) |
| `Chart::setStyle` override / base `styleTarget` hook | [Style target plumbing](#style-target-plumbing) |
| `Chart::styleTarget` override | [Wrapper and style routing](#wrapper-and-style-routing) |
| `getChartTarget()` / click / select fixes | [Zoom and event consumers](#zoom-and-event-consumers) (`Chart::getChartObj()` + `Chart*` cast) |
| `lv_scale` widgets and label pointers | [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) |
| Right-axis theme color bug (`PRIMARY_Y` vs `SECONDARY_Y`) | [Series data writes](#series-data-writes) |
| Scatter `left_axis` vector conflict | [Series data writes](#series-data-writes) - **fix:** separate `scatter_series` |
| `lv_chart_refresh`, point-count ordering, data bounds | [Series data writes](#series-data-writes) |
| JS / bridge changes | [Minimal comp.ts fixes](#minimal-comp-ts-fixes) (`comp.ts` only; **not** `chart_wrap.cpp`) |
| Smoke tests | [Bridge layer and verification](#bridge-layer-and-verification) |

### Allowed shortcuts

- Axis option setters may ignore all arguments; tick/label behavior is intentionally broken until [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels).
- Data setters may compile but need not display correctly (no refresh, no series-count fix).
- Chart scale CSS handlers are no-ops until `chart-wrapper-events` zoom ([Zoom and event consumers](#zoom-and-event-consumers); `test/chart/2` / `test/chart/4` scroll zoom will not work yet).
- Keep commented `setTopAxisData` / `setBottomAxisData` **unchanged**.
- Keep `instance` as the chart object (no wrapper yet).
- Do **not** remove unused `bottom_axis` / `top_axis` vectors from `chart.hpp` yet ([Future work](#future-work)).

**Exit:** `ninja` succeeds from `build/x64-pc-windows-msvc`. No chart smoke tests required. Verify with:

```powershell
& "${env:ProgramFiles}\Microsoft Visual Studio\2022\Community\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -SkipAutomaticLocation
cd build/x64-pc-windows-msvc
ninja
```

---

## Style target plumbing

**After** [Compile and rename](#compile-and-rename) (`chart-style-target`). **Separate commit** - land before wrapper work so the diff stays small and reviewable.

**Intent:** add the style routing **hook** only. No Chart changes, no wrapper, no LVGL 9 chart behavior change. Default `styleTarget(type)` returns `this->instance` for every component - **identical to today**, including on LVGL 8.2 (this commit could cherry-pick to an 8.2 branch without functional change).

**Files:** `comp.hpp`, `comp.cpp` only. Do **not** touch `chart.cpp`, `chart.hpp`, or `chart_wrap.cpp`.

### In scope

1. Declare `virtual lv_obj_t* styleTarget(int32_t type) { return this->instance; }` on `BasicComponent`.
2. In `BasicComponent::setStyle`, replace three uses of `this->instance` with `styleTarget(type)`:
   - `apply_style_props_batch(ctx, styleTarget(type), ...)`
   - `lv_obj_add_style(styleTarget(type), style, type)` (when `is_new`)
   - `lv_obj_refresh_style(styleTarget(type), ...)`

### Out of scope

| Item | Deferred to |
|------|-------------|
| `Chart::styleTarget` override | [Wrapper and style routing](#wrapper-and-style-routing) (needs `chart_obj`) |
| Wrapper / `chart_obj` | Same |
| TS / bridge changes | None |

**Exit:** green `ninja`. Chart still uses `instance` as the lv_chart object - styles behave exactly as before. No chart-specific smoke required.

---

## Wrapper and style routing

Use locked wrapper sizing **(A)** from [Pre-coding decisions](#pre-coding-decisions) unless the user requests override **(B)** (`chart-wrapper-layout`).

**Prerequisite:** [Style target plumbing](#style-target-plumbing) already landed (`BasicComponent::styleTarget` in `setStyle`).

**Files:** `chart.hpp`, `chart.cpp`

### Wrapper and chart_obj

1. Constructor creates wrapper `instance` on parent; create `chart_obj` inside wrapper immediately (avoid a second pass over `this->instance` later).
2. **Retarget all `lv_chart_*` calls in `chart.cpp`** from `this->instance` to `this->chart_obj` (type, range, series, point count, div lines, etc.). After [Wrapper and style routing](#wrapper-and-style-routing), `instance` is the wrapper only.
3. Override **`Chart::styleTarget(int32_t type)`** only (see [Chart styleTarget override](#chart-styletarget-override)); base hook already in `comp.cpp` from `chart-style-target`.
4. Wire flex layout (column first; add row when left/right scales appear in [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)).
5. `lv_obj_set_user_data(instance, this)` and **group membership stay on wrapper** (`instance`), not on `chart_obj`.
6. Click flags on **`chart_obj`** with **`LV_OBJ_FLAG_EVENT_BUBBLE`** so input events bubble to the wrapper/group target.

### Group vs bubble

Accepted risk until `chart-wrapper-events` lands.
`chart-wrapper-layout` wires flags and membership; `chart-wrapper-events` exit confirms `test/chart/3` `onPressed` fires with wrapper group + bubbled `chart_obj` events. If press fails, try default press path **(A)** first; move group target to `chart_obj` only as a last resort (document in commit notes).

**Known gap after `chart-wrapper-layout`:** `click.cpp` / `select.cpp` still call chart APIs on `comp->instance` (wrapper) until `chart-wrapper-events`. Press/select and scroll zoom are expected broken between those two phases - do not smoke `test/chart/3` for press until `chart-wrapper-events` lands.

### Chart styleTarget override

**Problem:** after the wrapper split, `itemStyle` / `indicatorStyle` / `onPressedStyle` must land on **`chart_obj`**; MAIN stays on the **wrapper**. [Style target plumbing](#style-target-plumbing) already routes through `styleTarget(type)` - [Wrapper and style routing](#wrapper-and-style-routing) only changes Chart's answer.

**TS and bridge unchanged:** `comp.ts` already calls `nativeSetStyle` with the correct part types. No new bridge methods.

Override `styleTarget` in `chart.hpp` / `chart.cpp`:

| `type` (from existing `comp.ts` / bridge) | Target |
|-------------------------------------------|--------|
| `LV_PART_MAIN` (component `style`, width, height, padding, background) | `instance` (wrapper) |
| `LV_PART_ITEMS`, `LV_PART_INDICATOR`, pressed state (`onPressedStyle`) | `chart_obj` |
| `chart-scaleX` / `chart-scaleY` CSS handlers | Not via `styleTarget` - see [Zoom and event consumers](#zoom-and-event-consumers) |

Do **not** override full `setStyle` on Chart or add Chart branches in `comp.cpp`.

**Exit:** empty chart renders; MAIN style on wrapper; `itemStyle` / `indicatorStyle` / `onPressedStyle` land on `chart_obj`. Scroll zoom and press/select consumers still broken until `chart-wrapper-events`.

---

## Zoom and event consumers

Use locked press timing **(A)** from [Pre-coding decisions](#pre-coding-decisions) unless the user requests override **(B)** (`chart-wrapper-events`).

**Prerequisite:** [Wrapper and style routing](#wrapper-and-style-routing) landed (`chart_obj`, `Chart::styleTarget` override).

**Files:** `click.cpp`, `select.cpp`, `style.cpp` (and `chart.hpp` / `chart.cpp` only if `getChartObj()` helper is added)

### Chart zoom

`chart-api-rename` leaves `CompSetChartScaleX/Y` as **no-ops** so `ninja` passes. [Zoom and event consumers](#zoom-and-event-consumers) replaces those stubs with LVGL 9 scrollable zoom (example 2):

- In `CompSetChartScaleX/Y`: obtain `Chart*` from wrapper **`user_data`** (`lv_obj_get_user_data(instance)`)
- Style pipe passes **256 = 1.0** scale values (`scaleX(3)` -> `768`); use `factor = value / 256.0` before sizing
- **`scaleX`:** enable horizontal scroll on **`instance`** (wrapper) when `factor > 1`; set **`chart_obj`** width to `lv_pct(factor * 100)` (height unchanged / flex-grow)
- **`scaleY`:** enable vertical scroll on wrapper when `factor > 1`; set **`chart_obj`** height to `lv_pct(factor * 100)` (width unchanged / 100%)
- When **`value <= 256`** (`factor <= 1.0`): reset scroll flags and restore `chart_obj` width/height to default (`lv_pct(100)` / flex-grow) so zoom-out returns to 1:1
- `test/chart/2` uses `transform: scaleX(3)`; `test/chart/4` uses `scaleY`

Chart-scale handlers in `style.cpp` resolve `Chart*` from wrapper `user_data` and touch both wrapper (scroll) and `chart_obj` (size). Do **not** route zoom through `styleTarget`.

### Event consumers

Update **every** `COMP_TYPE_CHART` branch in `click.cpp` and `select.cpp` (not only the grep-listed chart APIs):

- `click.cpp`: `lv_chart_get_pressed_point`, `lv_chart_get_series_next`, `lv_chart_get_point_pos_by_id` -> chart target (`chart_obj`)
- `select.cpp`: `lv_chart_get_pressed_point` -> chart target

Expose chart target via `Chart::getChartObj()` and **`Chart*` cast** in `click.cpp` / `select.cpp` (locked in [Pre-coding decisions](#pre-coding-decisions); no `comp.hpp` virtual).

**Coordinate space (`test/chart/3`):** `lv_chart_get_point_pos_by_id` returns coords relative to `chart_obj`. Demo overlay uses wrapper `style` origin (`chartLeft` / `chartTop`) - may misalign after wrapper split. Smoke default **(C)**: do not block `chart-wrapper-events` exit; `chart-bridge-verify` passes when press events fire ([Pre-coding decisions](#pre-coding-decisions)).

**Exit:** press events reach `onPressed`; scroll zoom works for `test/chart/2` / `test/chart/4` transform props (**scroll only** - month labels and axis ticks still [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)). If CI runs `yarn run test:unit` when landing [Zoom and event consumers](#zoom-and-event-consumers), update `trans.spec.ts` chart-scale cases when zoom semantics change (otherwise defer to [Bridge layer and verification](#bridge-layer-and-verification)).

---

## Series data writes

**Files:** `chart.hpp`, `chart.cpp` (`chart-series-data`).

**Builds on [Compile and rename](#compile-and-rename):** that row only swapped accessors for compile; [Series data writes](#series-data-writes) makes data paths **correct**.

Replace remaining naive array writes in `setLeftAxisData`, `setRightAxisData`, and `setScatterData`.

**Scatter storage (locked):** add `scatter_series` (or equivalent) member; `setScatterData` removes/writes only that vector. Do not clear or reuse `left_axis` / `right_axis`.

**Leave commented as-is:** `setTopAxisData` / `setBottomAxisData` in `chart.cpp` and matching bindings in `chart_wrap.cpp`. Do not uncomment, delete, or migrate.

Preferred pattern (matches `lv_example_chart_1.c`):

```cpp
int32_t* y = lv_chart_get_series_y_array(chart_obj, ser);
for (j = 0; j < n; ++j) y[j] = item.data[j];
lv_chart_refresh(chart_obj);
```

For scatter (**locked**): `comp.ts` sends a flat `[x0, y0, x1, y1, ...]` buffer per series; native unpacks into separate x/y arrays via `lv_chart_get_series_x_array` / `lv_chart_get_series_y_array`, then `lv_chart_refresh(chart_obj)`. Use `lv_chart_set_series_value_by_id2` only if a future sparse update needs it.

**Ordering:** ensure point count is set before writing series data (React prop order is not guaranteed). Call `lv_chart_set_point_count` inside data setters when `item.data.size()` differs from current count.

**Bounds:** clamp or assert `item.data.size() <= lv_chart_get_point_count(chart_obj)` before writing y/x arrays.

**Also in [Series data writes](#series-data-writes):** fix `setPointNum` (`uint32_t`); fix right-axis theme axis enum in `setRightAxisData`.

**Exit:** `test/chart/1` and `test/chart/4` show series data; `test/chart/5` shows scatter points (axis ticks still missing until `chart-scale-axes`). **`test/chart/4` `indicatorStyle` and `test/chart/5` `itemStyle` may look wrong until `chart-js-prep`** (see [Smoke demos vs chart-js-prep comp.ts bugs](#smoke-demos-vs-chart-js-prep-comp-ts-bugs)).

---

## Scale widgets for ticks and labels

Use locked top-axis **(A)** from [Pre-coding decisions](#pre-coding-decisions) unless the user requests override **(B)** (`chart-scale-axes`).

**Files:** `chart.hpp`, `chart.cpp`

Add `#include` `widgets/scale/lv_scale.h` when scale widgets are first created (if not already present from earlier land-order rows).

Implement scale create/update **inside existing** `set*AxisOption` / `set*AxisLabels` / `set*AxisRange` bodies where possible. Only add private helpers in `chart.cpp` (not new files) if shared logic exceeds ~30 lines.

Implement in this order within [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) (one commit by default):

1. **Bottom scale:** custom labels (`test/chart/2`) - matches example 2
2. **Left/right scales:** numeric Y + scatter axes (`test/chart/2`, `test/chart/5`) - row+column flex

### Three scale configuration paths

Classification uses **native** state: non-empty `*_axis_labels` vectors (from `set*AxisLabels`) and range setters. `comp.ts` passes props unchanged. Native applies the mapping below to `lv_scale`.

Do **not** use one tick formula for all axes.

| Axis type | Props | Tick count | Range / labels |
|-----------|-------|------------|----------------|
| Category (any axis with non-empty `*AxisLabels` stored natively) | `*AxisOption`, `*AxisLabels` | `total = label_count` (or `lv_chart_get_point_count` when labels empty but X category); `major_tick_every = 1`; ignore numeric `minorNum` for tick count | `lv_scale_set_text_src` |
| Numeric vertical (left, right) | `leftAxisOption` / `rightAxisOption`, `*AxisRange` | `total = (majorNum - 1) * (minorNum + 1) + 1`; `major_tick_every = minorNum + 1` | `lv_scale_set_range(scale, min, max)` |
| Numeric horizontal (scatter X) | `bottomAxisOption`, `bottomAxisRange` (no labels) | same numeric formula | `lv_scale_set_range` from `bottomAxisRange`; chart X range via `lv_chart_set_axis_range(PRIMARY_X, ...)` |

Using the numeric formula for `test/chart/2` bottom axis (`majorNum=12`, `minorNum=3`) would produce 45 ticks for 12 month labels - wrong. Native category path must use label count, not the numeric formula. `test/chart/5` uses numeric bottom axis (`bottomAxisRange={[0, 200]}`, no labels) - use the third row, not category.

### Dynamic layout

`ensureScale` may run after mount when axis props arrive late. Re-parent / re-flow wrapper children (column to row+column when left/right scales first appear). Call `lv_obj_update_layout(instance)` after structural changes.

### Map `*AxisOption` props to Scale API

| Old prop | Scale API |
|----------|-----------|
| `majorLen` | `lv_obj_set_style_length(scale, majorLen, LV_PART_INDICATOR)` |
| `minorLen` | `lv_obj_set_style_length(scale, minorLen, LV_PART_ITEMS)` |
| `majorNum`, `minorNum` | numeric path only; see table above |
| `drawSize` | scale width (vertical) or height (horizontal) |

### Map `*AxisLabels` props

- Keep `std::vector<std::string>` per axis.
- Keep member `std::vector<const char*>` (plus trailing `nullptr`) rebuilt on every label update.
- Pointer buffers must outlive the scale until the next update or destroy.
- When the scale widget **already exists**, call `lv_scale_set_text_src` and **`lv_obj_invalidate(scale)`** (or `lv_scale_refresh`) after rebuilding the pointer buffer so label text updates without recreating the scale.

### Map `*AxisRange` props

- Chart plot ranges: `lv_chart_set_axis_range(chart_obj, ...)` on PRIMARY/SECONDARY Y (and X for scatter).
- Scale numeric labels: `lv_scale_set_range(scale, min, max)` on left/right and scatter bottom scales; skip when custom text is supplied on that axis.

### Setter order (React prop order not guaranteed)

Apply updates in an order that keeps chart and scale in sync:

1. **Range** on chart (`lv_chart_set_axis_range`) before numeric scale range when both change in the same tick.
2. **Labels** (rebuild pointer buffer + `lv_scale_set_text_src`) before or with **option** updates that affect tick count on category axes.
3. **Option** (`set*AxisOption`) last when it creates the scale or changes tick geometry; call `lv_obj_update_layout(instance)` after structural changes.
4. If only labels change and the scale exists, skip scale recreate - refresh text only (see above).

### Cleanup

- Keep commented `setTopAxisData` / `setBottomAxisData` unchanged.

**Exit:** `test/chart/2` bar chart with month labels and dual Y series; `test/chart/5` scatter axis ticks. No top scale widget (default **(A)**).

### Wrapper sizing acceptance

Default **(A)** from [Pre-coding decisions](#pre-coding-decisions). Ties to [Wrapper sizing](#wrapper-sizing). In `test/chart/2`, outer wrapper remains **200x150**; left/right `drawSize: 50`, bottom `drawSize: 40`. Plot area plus all scale widgets must fit inside that box without clipping month labels or dual Y ticks. [Scale widgets for ticks and labels exit](#scale-widgets-for-ticks-and-labels-exit) re-checks this row.

### Scale widgets failure modes

| Risk | Symptom | Mitigation |
|------|---------|------------|
| Category axis treated as numeric | `test/chart/2` shows ~45 bottom ticks instead of 12 month labels | Use [Three scale configuration paths](#three-scale-configuration-paths) category row when `*AxisLabels` is non-empty; never apply numeric `majorNum`/`minorNum` tick formula |
| Scatter bottom treated as category | `test/chart/5` missing or wrong X ticks | Use numeric horizontal row when labels empty and `bottomAxisRange` set |
| Layout overflow after scales | Scales clip or push plot outside 200x150 | Default wrapper sizing **(A)**; `drawSize` consumed inside wrapper; call `lv_obj_update_layout(instance)` after structural changes ([Dynamic layout](#dynamic-layout)) |
| Late axis props | Empty ticks until second render | `ensureScale` on setter entry; refresh label pointers without recreating scale when possible |
| Bottom scale lands but left/right blocked | Month labels OK, Y ticks missing | Accept partial progress within [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels); do not close [Bridge layer and verification](#bridge-layer-and-verification) until dual Y and scatter ticks pass |

---

## Minimal comp.ts fixes

Defer until [Wrapper and style routing](#wrapper-and-style-routing) through [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) land **when possible**; land **before** [Bridge layer and verification](#bridge-layer-and-verification) smoke (`chart-js-prep`). [Compile and rename](#compile-and-rename) must already produce a **green `ninja`**. Intentionally **small** - prior work that added `chartAxis.ts`, `CHART_PROP_ORDER`, and unit specs was reverted and is **out of scope** unless the user reopens it.

**Principle:** fix only runtime-throw and style-diff bugs in `comp.ts`. Pass axis props through unchanged; category vs numeric tick logic lands in `chart-scale-axes` ([Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)).

### In scope (`comp.ts` only)

| Fix | Current bug | Change |
|-----|-------------|--------|
| `indicatorStyle` diff | `oldStyleSheet: oldProps.pointStyle` (~line 74) | Use `oldProps.indicatorStyle` |
| `itemStyle` diff | `oldStyleSheet: oldProps.pointStyle` (~line 83) | Use `oldProps.itemStyle` |
| `topAxisData` / `bottomAxisData` | Calls `comp.setTopAxisData` / `setBottomAxisData` but native + bridge are commented | Empty setter bodies (Option B); props still accepted |

### Out of scope (deferred)

| Item | Where |
|------|-------|
| `chartAxis.ts` or axis normalization helpers | Reverted; `chart-scale-axes` |
| `CHART_PROP_ORDER` / prop apply reorder | Not required for compile path |
| Scatter vs line exclusivity guards | Optional; not blocking |
| New unit spec files | Not in [Minimal comp.ts fixes](#minimal-comp-ts-fixes) |
| `trans.ts` / `trans.spec.ts` chart-scale changes | `chart-wrapper-events` native scroll zoom |

### Native owns (unchanged from prior plan)

- Wrapper / `chart_obj` layout, `lv_scale` widgets, series arrays, press coords, scroll zoom

**Exit:** `yarn run gen:all` passes from repo root (codegen then typecheck; no native rebuild). No new files under `Chart/`.

Verify:

```powershell
yarn run gen:all
```

---

## Bridge layer and verification

[Minimal comp.ts fixes](#minimal-comp-ts-fixes) should land first when possible (`chart-bridge-verify`). Re-read smoke matrix below; overlay uses default **(C)** unless user chose upgrade A/B.

**Files:** `chart_wrap.cpp`, `doc/component/Chart.md` (optional)

`chart-js-prep` delivers `comp.ts` fixes. **`chart-bridge-verify` depends on `chart-js-prep`** for smoke matrix rows that check `indicatorStyle` / `itemStyle` (`test/chart/4`, `test/chart/5`). [Bridge layer and verification](#bridge-layer-and-verification) is docs and **manual** smoke only - there is no automated `test/chart/*` job in CI today ([Future work](#future-work)).

**Exit:** all smoke matrix rows pass via manual runs; `yarn run gen:all:check` green from repo root.

- **`chart_wrap.cpp` unchanged** - bridge method table stays as-is.
- Update `doc/component/Chart.md` for Scale-based ticks (behavior note only; prop list unchanged).

### Smoke matrix

Apply [Pre-coding decisions](#pre-coding-decisions) locked defaults (overlay **(C)**, styling after `chart-js-prep`). Record pass/fail per row before closing `chart-bridge-verify`.

| Test | Validates | Expected |
|------|-----------|----------|
| `test/chart/1` | Live line updates, dual series, theme color (default LINE type) | Two lines animate without crash |
| `test/chart/2` | Bar, dual Y, bottom labels, axis options, `scaleX(3)` | Scrollable wide bar chart with month labels; scales fit inside 200x150 wrapper |
| `test/chart/3` | `onPressed` / `pressedPointPos` | Press events fire (**required**). Overlay alignment: default **(C)** - offset acceptable unless user chose A/B ([Pre-coding decisions](#pre-coding-decisions)) |
| `test/chart/4` | Large dataset, negative range, `scaleY`, indicator style | Long line plot scrolls vertically; **indicator styling requires `chart-js-prep`** ([Smoke demos vs chart-js-prep comp.ts bugs](#smoke-demos-vs-chart-js-prep-comp-ts-bugs)) |
| `test/chart/5` | Scatter, numeric bottom X + left Y scales | Scatter points with axis ticks; **point `itemStyle` requires `chart-js-prep`** (same section) |

### Verification commands

**Manual smoke required** - run every command below locally before closing `chart-bridge-verify`. Record pass/fail per smoke matrix row.

From repo root:

```powershell
# native
& "${env:ProgramFiles}\Microsoft Visual Studio\2022\Community\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -SkipAutomaticLocation
cd build/x64-pc-windows-msvc
ninja
cd ../..

# JS bundles (required for smoke)
yarn run build

# codegen + typecheck (CI gate; run after `chart-js-prep` `comp.ts` or any manifest/pipe touch)
yarn run gen:all
yarn run gen:all:check

# smoke (run all five)
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\1\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\2\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\3\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\4\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\5\index.js
```

If chart-scale zoom semantics change: `gen:all:check` already runs `yarn run test:unit` (includes `trans.spec.ts` chart-scale cases).

**`chart-js-prep` only:** `yarn run gen:all` is sufficient (no `gen:all:check` required unless preparing for `chart-bridge-verify` merge).

---

## Method mapping cheat sheet

End-state reference (after [Wrapper and style routing](#wrapper-and-style-routing) through [Minimal comp.ts fixes](#minimal-comp-ts-fixes)). During [Compile and rename](#compile-and-rename) and [Style target plumbing](#style-target-plumbing), follow those sections; `instance` may still be the chart until the wrapper lands.

| C++ method | 9.5 implementation |
|------------|---------------------|
| `setType` | unchanged on `chart_obj` |
| `setDivLineCount` | unchanged on `chart_obj` |
| `setPointNum` | `lv_chart_set_point_count(chart_obj, uint32_t)` |
| `setLeftAxisRange` etc. | `lv_chart_set_axis_range(chart_obj, ...)` |
| `setLeftAxisOption` etc. | create/update matching `lv_scale` + styles |
| `setLeftAxisLabels` etc. | `lv_scale_set_text_src` on matching scale |
| `setLeftAxisData` / `setRightAxisData` | `lv_chart_get_series_y_array` + `lv_chart_refresh` |
| `setTopAxisData` / `setBottomAxisData` | unchanged (stay commented; out of scope) |
| `setScatterData` | separate `scatter_series` vector + x/y array loop + `lv_chart_refresh` |
| `draw_event_cb` | delete |
| `nativeSetStyle` / `comp.ts` styles | Unchanged bridge; `BasicComponent::styleTarget(type)` routes MAIN to wrapper, chart parts to `chart_obj` |

---

## Risks and decisions

### Residual implementation risks

Accepted risks during migration - detail lives in the linked subsections (not duplicated here).

| Risk | Where documented |
|------|------------------|
| Category vs numeric scale misconfiguration | [Three scale configuration paths](#three-scale-configuration-paths), [Scale widgets failure modes](#scale-widgets-failure-modes) |
| Wrapper sizing / 200x150 clip vs LVGL 8.2 | [Wrapper sizing](#wrapper-sizing), [Wrapper sizing acceptance](#wrapper-sizing-acceptance) |
| Group target vs bubble / press gap between layout and events | [Group vs bubble](#group-vs-bubble) |
| `comp.ts` style diff bugs while native rows land early | [Smoke demos vs chart-js-prep comp.ts bugs](#smoke-demos-vs-chart-js-prep-comp-ts-bugs) |
| Scatter series reusing `left_axis` | [Known bugs to fix during migration](#known-bugs-to-fix-during-migration), [Pre-coding decisions](#pre-coding-decisions) |
| Manual smoke only (no CI chart job) | [Bridge layer and verification](#bridge-layer-and-verification), item 11 below, [Future work](#future-work) |
| `trans.spec.ts` vs native scroll zoom semantics | [Zoom and event consumers](#zoom-and-event-consumers) exit, [Bridge layer and verification](#bridge-layer-and-verification) verification commands |

### Decisions and mitigations

1. **Layout complexity** - Left + bottom + right scales need row+column flex; top axis uses default **(A)** (no widget) unless user picks **(B)** in [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels). **Mitigation:** [Scale widgets failure modes](#scale-widgets-failure-modes).
2. **Backward compatibility** - User `<Chart />` props and bridge method names stay frozen. `comp.ts` may change internally in `chart-js-prep`; `topAxisData` / `bottomAxisData` remain accepted props with no-op adapter (Option B).
3. **`LV_CHART_POINT_NONE`** - now `INT32_MAX`; macro checks in `click.cpp` remain correct.
4. **Bridge plan alignment** - [Chart runtime fixes](Bridge-&-Component-Alignment-Plan#chart-runtime-fixes) Option A (enable top/bottom data) is **not** in scope; use Option B guards in TS (`chart-js-prep`). Option A is [Future work](#future-work).
5. **Press event timing** - default **(A)** verify-first; override **(B)** only on user request ([Optional upgrades](#optional-upgrades)).
6. **Overlay vs wrapper origin** - default smoke **(C)**; upgrades A/B only on user request.
7. **Decision gate** - use [Resolved (locked in)](#resolved-locked-in) defaults; ask user only for [Optional upgrades](#optional-upgrades). Do not reintroduce reverted `chart-js-prep` extras (`chartAxis.ts`) without approval.
8. **Scope boundary** - enhancements that do not block `test/chart/*` on LVGL 9.5 belong in [Future work](#future-work), not migration land-order rows.
9. **Commit size** - default one phase ID per commit ([Phase land order](#phase-land-order)); bundled rows need explicit user OK.
10. **`comp.ts` timing** - [Wrapper and style routing](#wrapper-and-style-routing) through [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) may run with known `comp.ts` bugs; see [Smoke demos vs chart-js-prep comp.ts bugs](#smoke-demos-vs-chart-js-prep-comp-ts-bugs). Do not pull [Minimal comp.ts fixes](#minimal-comp-ts-fixes) forward unless smoke or a native row truly requires it. **Mitigation:** `chart-js-prep` before [Bridge layer and verification](#bridge-layer-and-verification); smoke matrix rows 4-5 document the dependency.
11. **Manual smoke** - [Bridge layer and verification](#bridge-layer-and-verification) success requires local `lvgljs.exe run test/chart/*/index.js`; not gated by CI until a chart job is added ([Future work](#future-work)).
12. **Wrapper sizing regression** - scales may steal space from plot area vs LVGL 8.2. **Mitigation:** locked default **(A)**; [Wrapper sizing acceptance](#wrapper-sizing-acceptance) on `test/chart/2` 200x150 + `drawSize` at [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) exit.
13. **Group vs bubble** - wrong group target breaks `test/chart/3`. **Mitigation:** [Wrapper and style routing](#wrapper-and-style-routing) wiring + [Zoom and event consumers](#zoom-and-event-consumers) verification ([Group vs bubble](#group-vs-bubble)); press path **(A)** before group-target hacks.
14. **Wrapper-layout / events press gap** - chart event code targets wrapper until [Zoom and event consumers](#zoom-and-event-consumers). **Mitigation:** documented under [Group vs bubble](#group-vs-bubble); do not expect `test/chart/3` press until that row lands.

---

## Phase land order

Land **in order** (each row is one default commit). Refer to work by **Title** link (e.g. [Compile and rename](#compile-and-rename)) or **`ID`** slug from the [Phases](#phases) table - not ordinal numbers. Suggested titles work as branch names or commit subjects.

| Order | Phase ID | Suggested title | Repo scope | Delivers |
|-------|----------|-----------------|------------|----------|
| 1 | `chart-api-rename` | `chart: native compile (LVGL 9 rename)` | `chart.hpp`, `chart.cpp`, `style.cpp` stubs | Green `ninja`; runtime still broken |
| 2 | `chart-style-target` | `style: BasicComponent styleTarget hook` | `comp.hpp`, `comp.cpp` only | Behavior-neutral; LVGL 8.2-safe plumbing |
| 3 | `chart-wrapper-layout` | `chart: wrapper and Chart styleTarget` | `chart.hpp`, `chart.cpp` | Wrapper + `chart_obj`; Chart `styleTarget` override |
| 4 | `chart-wrapper-events` | `chart: scroll zoom and event consumers` | `click.cpp`, `select.cpp`, `style.cpp` | Scroll zoom; press/select on `chart_obj` |
| 5 | `chart-series-data` | `chart: series data and refresh` | `chart.hpp`, `chart.cpp` | Line/bar/scatter data; bug fixes in known-bugs table |
| 6 | `chart-scale-axes` | `chart: scale widgets and axis labels` | `chart.hpp`, `chart.cpp` | `test/chart/2` labels + dual Y; `test/chart/5` ticks |
| 7 | `chart-js-prep` | `chart: minimal comp.ts runtime fixes` | `comp.ts` only (~10 lines) | Style diff fixes; top/bottom data no-ops |
| 8 | `chart-bridge-verify` | `chart: smoke tests and docs` | docs + smoke | Full `test/chart/*`; optional `Chart.md` |

**Bundled alternative (larger diffs):** merge `chart-wrapper-layout` + `chart-wrapper-events`, or land `chart-js-prep` with `chart-bridge-verify` - only if the user explicitly prefers fewer commits.

**Dependencies:** each row after `chart-api-rename` requires the previous row landed. [Minimal comp.ts fixes](#minimal-comp-ts-fixes) deferred late - after [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) when possible, **required before** [Bridge layer and verification](#bridge-layer-and-verification) smoke.

### Compile and rename exit

| Check | Expected |
|-------|----------|
| `ninja` | Green from `build/x64-pc-windows-msvc` |
| Chart smoke | Not required |

### Style target plumbing exit

| Check | Expected |
|-------|----------|
| `ninja` | Green |
| Chart runtime | Unchanged (`instance` still lv_chart) |
| Diff size | `comp.hpp` + `comp.cpp` only |

### Wrapper and style routing exit

| Test | Expected |
|------|----------|
| Empty chart | Renders; MAIN on wrapper; item/indicator styles on `chart_obj` |
| `test/chart/2`, `4` | Scroll zoom **not** yet (`chart-wrapper-events`) |
| `test/chart/3` | Press/select **broken** until `chart-wrapper-events` ([Group vs bubble](#group-vs-bubble)) |
| All | Series/ticks may still be wrong until `chart-series-data` / `chart-scale-axes`; `indicatorStyle` on `test/chart/4` wrong until `chart-js-prep` ([Smoke demos vs chart-js-prep comp.ts bugs](#smoke-demos-vs-chart-js-prep-comp-ts-bugs)) |

### Zoom and event consumers exit

| Test | Expected |
|------|----------|
| `test/chart/2`, `4` | Scroll zoom works (`scaleX` / `scaleY`) |
| `test/chart/3` | **`onPressed` fires** (required); group on wrapper, click flags + bubble on `chart_obj` |
| `test/chart/3` overlay | Offset acceptable per smoke default **(C)** - not a fail for [Zoom and event consumers](#zoom-and-event-consumers) |
| All | Series/ticks may still be wrong until `chart-series-data` / `chart-scale-axes`; style diff bugs until `chart-js-prep` ([Smoke demos vs chart-js-prep comp.ts bugs](#smoke-demos-vs-chart-js-prep-comp-ts-bugs)) |

### Series data writes exit

| Test | Expected |
|------|----------|
| `test/chart/1`, `4` | Series data visible (`test/chart/4` indicator styling may still be wrong until `chart-js-prep`) |
| `test/chart/5` | Scatter points visible (ticks `chart-scale-axes`; `itemStyle` `chart-js-prep`) |
| `test/chart/2` | Bars render; labels/ticks still `chart-scale-axes` |

### Scale widgets for ticks and labels exit

| Test | Expected |
|------|----------|
| `test/chart/2` | Month labels + dual Y ticks; **200x150** wrapper with `drawSize` 50/50/40 - no clip ([Wrapper sizing acceptance](#wrapper-sizing-acceptance)) |
| `test/chart/5` | Scatter axis ticks (point `itemStyle` still `chart-js-prep`) |
| Category vs numeric | Bottom month labels use category path; scatter X uses numeric path ([Scale widgets failure modes](#scale-widgets-failure-modes)) |

### Minimal comp.ts fixes exit

| Check | Expected |
|-------|----------|
| `yarn run gen:all` | Passes (codegen + typecheck) |
| Diff size | `comp.ts` only (~10 lines) |
| Native | No rebuild required |

### Bridge layer and verification exit

| Check | Expected |
|-------|----------|
| [Minimal comp.ts fixes](#minimal-comp-ts-fixes) landed | Required before final smoke (`indicatorStyle` / `itemStyle` rows) |
| `ninja` | Green (native from prior rows) |
| `yarn run build` | Bundles for all five demos |
| `yarn run gen:all:check` | Green |
| `lvgljs.exe run test/chart/1` through `5` | All [smoke matrix](#smoke-matrix) rows pass (manual; no CI gate) |
| `chart_wrap.cpp` | Unchanged |
| `Chart.md` | Optional Scale-behavior note only |

**Wiki:** plan edits in `doc/wiki/` are separate commits from the main repo land-order commits above.

---

## Future work

**Not part of migration.** Do not implement during land-order rows unless the user opens a separate task. Migration success = existing `<Chart />` props + `test/chart/*` on LVGL 9.5.

| Item | Notes |
|------|-------|
| `curve` / `stacked` chart types | LVGL 9.5 `LV_CHART_TYPE_CURVE`, `LV_CHART_TYPE_STACKED`; map in `comp.ts` + docs/demo when needed |
| Scale tick styling | Dedicated props; `indicatorStyle` / `itemStyle` do not cover scale ticks |
| Series diffing on `setLeftAxisData` | Performance: avoid recreating all series every update |
| `topAxisData` / `bottomAxisData` native | Bridge plan Option A: uncomment native setters and wire series |
| Unused `bottom_axis` / `top_axis` members in `chart.hpp` | Remove or wire when Option A is implemented |
| `comp.refresh()` / native `refresh()` bridge | Re-expose chart refresh to JS if apps need it |
| Generic wrapper transform for chart zoom | Alternative to scroll + wider `chart_obj` (rejected for migration) |
| Chart demo CI | Add `lvgljs.exe run test/chart/*/index.js` (or screenshot job) after migration closes; [Bridge layer and verification](#bridge-layer-and-verification) stays manual until then |

---

## References

| Resource | Path |
|----------|------|
| LVGL 9 chart header | `deps/lvgl/src/widgets/chart/lv_chart.h` |
| LVGL 9 scale header | `deps/lvgl/src/widgets/scale/lv_scale.h` |
| Example: scrollable bar + bottom scale | `deps/lvgl/examples/widgets/chart/lv_example_chart_2.c` |
| Example: direct y array + refresh | `deps/lvgl/examples/widgets/chart/lv_example_chart_1.c` |
| Example: scatter ranges | `deps/lvgl/examples/widgets/chart/lv_example_chart_7.c` |
| Example: pressed point | `deps/lvgl/examples/widgets/chart/lv_example_chart_6.c` |
| Chart zoom handlers | `src/render/native/core/style/style.cpp` |
| Native bridge | `src/render/native/components/chart/chart_wrap.cpp` |
| React wrapper | `src/render/react/components/Chart/comp.ts` |
| Pressed-point events | `src/render/native/core/event/click/click.cpp` |
| Bridge alignment plan | [Bridge & Component Alignment Plan](Bridge-&-Component-Alignment-Plan) |
