# Chart LVGL 9 Migration Plan

Migrate `src/render/native/components/chart/chart.cpp` from LVGL 8.2 APIs to LVGL 9.5, following upstream patterns in `deps/lvgl/examples/widgets/chart/lv_example_chart_2.c` and `deps/lvgl/src/widgets/chart/lv_chart.h`.

**Goal:** restore Chart native bindings on LVGL 9.5 while keeping the existing React/JS prop surface (`leftAxisOption`, `leftAxisData`, `bottomAxisLabels`, etc.) unchanged.

**Scope:** `chart.hpp`, `chart.cpp`, and minimal bridge/doc touch-ups. Related but out of scope here: [Upgrade lv_conf*.h task](lv_conf-upgrade-task) (already enables `LV_USE_CHART` and `LV_USE_SCALE`).

Editing rules: [Home - Plan conventions](Home#plan-conventions).

## Phases

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `chart-api-rename` | [Compile and rename](#compile-and-rename) | Drop 8.x-only symbols; rename range API | Not started |
| 2 | `chart-wrapper-layout` | [Wrapper and internal chart object](#wrapper-and-internal-chart-object) | Flex wrapper + `chart_obj`; preserve JS-facing `instance` | Not started |
| 3 | `chart-series-data` | [Series data writes](#series-data-writes) | Replace direct `y_points` / `x_points` access | Not started |
| 4 | `chart-scale-axes` | [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) | Map `*AxisOption` / `*AxisLabels` to `lv_scale` | Not started |
| 5 | `chart-bridge-verify` | [Bridge layer and verification](#bridge-layer-and-verification) | Optional TS/doc updates; smoke `test/chart/*` | Not started |

- [Compile and rename](#compile-and-rename)
- [Wrapper and internal chart object](#wrapper-and-internal-chart-object)
- [Series data writes](#series-data-writes)
- [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)
- [Bridge layer and verification](#bridge-layer-and-verification)

---

## API delta

Current `chart.cpp` uses LVGL 8.2 patterns that no longer exist or changed in 9.5.

| Current (8.2) | LVGL 9.5 | Notes |
|---------------|----------|-------|
| `lv_chart_set_range()` | `lv_chart_set_axis_range()` | Same axis enums |
| `lv_chart_set_axis_tick(...)` | `lv_scale_*` | Removed from chart widget |
| `series->y_points[i] = ...` | `lv_chart_get_series_y_array()` + write, or `lv_chart_set_series_values()` / `lv_chart_set_series_value_by_id()` | Arrays are `int32_t*` |
| `series->x_points[i] = ...` (scatter) | `lv_chart_get_series_x_array()` or `lv_chart_set_series_value_by_id2()` | Scatter only |
| `LV_EVENT_DRAW_PART_BEGIN` + `LV_CHART_DRAW_PART_TICK_LABEL` | `lv_scale_set_text_src()` | Custom labels live on Scale |
| (none) | `lv_chart_refresh()` after bulk/direct writes | Required per `lv_example_chart_1.c` |

Unchanged (keep as-is):

- `lv_chart_create`, `lv_chart_set_type`, `lv_chart_set_point_count`, `lv_chart_set_div_line_count`
- `lv_chart_add_series` / `lv_chart_remove_series`
- `lv_chart_get_pressed_point`, `lv_chart_get_point_pos_by_id` (used in `src/render/native/core/event/click/click.cpp`)

New chart types available in 9.5 (optional follow-up): `LV_CHART_TYPE_CURVE`, `LV_CHART_TYPE_STACKED` (constants already exposed in `lv_conf`).

---

## Target architecture

LVGL 9 separates chart drawing from axis ticks/labels. Example 2 uses a flex wrapper containing the chart and a bottom `lv_scale`.

```text
Chart.instance (wrapper, flex)
  optional row flex
    scale_left (VERTICAL_LEFT)
    column flex (flex-grow)
      chart_obj (lv_chart)
      scale_bottom (HORIZONTAL_BOTTOM)
    scale_right (VERTICAL_RIGHT)
```

**Design:** `BasicComponent::instance` remains the outer wrapper (style, align, events, `getBoundingClientRect` from JS). Internal members:

- `lv_obj_t* chart_obj` - actual LVGL chart
- `lv_obj_t* scale_left / scale_right / scale_top / scale_bottom` - nullable, created when matching `*AxisOption` or `*AxisLabels` props are set

Layout mapping for existing props:

| Prop | Scale mode | Size axis |
|------|------------|-----------|
| `leftAxisOption` | `LV_SCALE_MODE_VERTICAL_LEFT` | width = `drawSize` |
| `rightAxisOption` | `LV_SCALE_MODE_VERTICAL_RIGHT` | width = `drawSize` |
| `bottomAxisOption` | `LV_SCALE_MODE_HORIZONTAL_BOTTOM` | height = `drawSize` |
| `topAxisOption` | `LV_SCALE_MODE_HORIZONTAL_TOP` | height = `drawSize` |

For horizontal scales aligned to bar/line point centers (example 2):

```c
lv_obj_set_style_pad_hor(scale, lv_chart_get_first_point_center_offset(chart_obj), 0);
```

---

## Compile and rename

**Files:** `chart.hpp`, `chart.cpp`

1. Rename all `lv_chart_set_range` calls to `lv_chart_set_axis_range`.
2. Remove code referencing `lv_chart_set_axis_tick`, `LV_CHART_DRAW_PART_*`, `lv_obj_draw_part_dsc_t`.
3. Remove `draw_event_cb` registration from the constructor (delete callback in [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)).
4. Confirm `LV_USE_CHART` and `LV_USE_SCALE` are enabled in `deps/lv_conf_sim.h` and `deps/lv_conf_device.h`.
5. Build native target; fix any remaining 8.x-only symbols.

**Exit:** compiles with axis tick / draw callback code stubbed or removed.

---

## Wrapper and internal chart object

**Files:** `chart.hpp`, `chart.cpp`

1. Constructor creates wrapper `instance` on parent instead of bare `lv_chart_create`.
2. Create `chart_obj` inside wrapper; wire flex layout (column first; add row when left/right scales appear).
3. Keep event flags, `lv_obj_set_user_data`, and group membership on `instance` (verify press hit-testing with `test/chart/3`).
4. Grep `COMP_TYPE_CHART` and `comp->instance` in event/style paths; update any code that assumes `instance` is the chart widget.

**Exit:** empty chart renders inside wrapper; JS style width/height still apply.

---

## Series data writes

Replace all direct struct field access in `setLeftAxisData`, `setRightAxisData`, and `setScatterData`.

**Leave commented as-is:** `setTopAxisData` / `setBottomAxisData` in `chart.cpp`, plus the matching commented bindings in `chart_wrap.cpp`. Do not uncomment, delete, or migrate them in this work.

Preferred pattern (matches `lv_example_chart_1.c`):

```cpp
int32_t* y = lv_chart_get_series_y_array(chart_obj, ser);
for (j = 0; j < n; ++j) y[j] = item.data[j];
lv_chart_refresh(chart_obj);
```

For scatter, prefer `lv_chart_set_series_value_by_id2()` or `lv_chart_set_series_values2()` for bulk updates.

**Bug fix:** `setRightAxisData` theme-color branch uses `LV_CHART_AXIS_PRIMARY_Y` instead of `LV_CHART_AXIS_SECONDARY_Y` (line 106 in current file).

**Exit:** `test/chart/1`, `test/chart/4`, `test/chart/5` show data (axis ticks may still be missing until [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)).

---

## Scale widgets for ticks and labels

**Files:** `chart.hpp`, `chart.cpp`

Add helpers such as `ensureScale(AxisSide)` and `updateScale(AxisSide)`.

### Map `*AxisOption` props to Scale API

| Old prop | Scale API |
|----------|-----------|
| `majorLen` | `lv_obj_set_style_length(scale, majorLen, LV_PART_INDICATOR)` |
| `minorLen` | `lv_obj_set_style_length(scale, minorLen, LV_PART_ITEMS)` |
| `majorNum`, `minorNum` | `total = (majorNum - 1) * (minorNum + 1) + 1`; `lv_scale_set_total_tick_count`; `lv_scale_set_major_tick_every(minorNum + 1)` |
| `drawSize` | scale width (vertical axes) or height (horizontal axes) |

### Map `*AxisLabels` props

- Keep `std::vector<std::string>` storage per axis.
- Build parallel `std::vector<const char*>` with trailing `nullptr` for `lv_scale_set_text_src`.
- Rebuild pointer table whenever labels change (string buffers must outlive the scale).

### Map `*AxisRange` props

- Y (and scatter X) ranges: `lv_chart_set_axis_range(chart_obj, ...)` on PRIMARY/SECONDARY axes.
- Scale numeric labels: `lv_scale_set_range(scale, min, max)` when labels are numeric; skip when custom text is supplied.

### Cleanup (only `draw_event_cb`)

- Delete `draw_event_cb` entirely.
- Keep commented `setTopAxisData` / `setBottomAxisData` unchanged in `chart.cpp` and `chart_wrap.cpp` (same commented state as today; not in scope for 9.5 migration).

**Exit:** `test/chart/2` matches example 2 (bar, 12 points, month labels, dual Y series).

---

## Bridge layer and verification

**Files:** `chart_wrap.cpp`, `src/render/react/components/Chart/comp.ts`, `doc/component/Chart.md` (optional)

- No JS API rename required if C++ keeps existing method names (`setLeftAxisOption`, `setBottomAxisLabels`, etc.).
- Optional: expose `curve` / `stacked` chart types in `comp.ts` (constants already in `lv_conf`).
- Re-evaluate disabled `comp.refresh()` call in `comp.ts` after bulk data updates.
- Update `doc/component/Chart.md` to reference Scale-based ticks (LVGL master chart docs).

### Smoke matrix

| Test | Validates |
|------|-----------|
| `test/chart/1` | Live line updates, dual series, theme color |
| `test/chart/2` | Bar, dual Y, bottom labels, axis options, horizontal zoom (`scaleX`) |
| `test/chart/3` | `onPressed` / `pressedPointPos` via `click.cpp` |
| `test/chart/4` | Large dataset, negative range, indicator style |
| `test/chart/5` | Scatter + X/Y ranges + axis options |

### Verification commands

From repo root:

```powershell
# native (C++ changes)
& "${env:ProgramFiles}\Microsoft Visual Studio\2022\Community\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -SkipAutomaticLocation
cd build/x64-pc-windows-msvc
ninja
cd ../..

# JS bundles (if TS/doc touched)
yarn run build

# smoke
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\2\index.js
```

If manifest/pipe touched: `yarn run gen:all` and `yarn run gen:all:check`.

---

## Method mapping cheat sheet

| C++ method | 9.5 implementation |
|------------|---------------------|
| `setType` | unchanged |
| `setDivLineCount` | unchanged |
| `setPointNum` | unchanged; call before (re)allocating series |
| `setLeftAxisRange` etc. | `lv_chart_set_axis_range(chart_obj, ...)` |
| `setLeftAxisOption` etc. | create/update matching `lv_scale` + styles |
| `setLeftAxisLabels` etc. | `lv_scale_set_text_src` on matching scale |
| `setLeftAxisData` / `setRightAxisData` | `lv_chart_get_series_y_array` + `lv_chart_refresh` |
| `setTopAxisData` / `setBottomAxisData` | unchanged (stay commented; out of scope) |
| `setScatterData` | `lv_chart_set_series_value_by_id2` or x/y arrays |
| `draw_event_cb` | delete |

---

## Risks and decisions

1. **Layout complexity** - Left + bottom + right scales (`test/chart/2`) need row+column flex; defer top axis unless a test requires it.
2. **Style target** - `indicatorStyle` / `itemStyle` apply to chart parts; scale tick styling may need separate props later.
3. **Performance** - Recreating all series on every `setLeftAxisData` call is existing behavior; diffing series count is a follow-up optimization.
4. **Backward compatibility** - Keep JS prop names; only native implementation changes. `topAxisData` / `bottomAxisData` React props may remain wired but native handlers stay commented until a separate task.
5. **`LV_CHART_POINT_NONE`** - now `INT32_MAX`; macro-based checks in `click.cpp` should remain correct.

---

## Suggested PR split

| PR | Phases | Delivers |
|----|--------|----------|
| A | [Compile and rename](#compile-and-rename), [Wrapper and internal chart object](#wrapper-and-internal-chart-object), [Series data writes](#series-data-writes) | Compiles; line/bar/scatter data renders |
| B | [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) | Axis ticks and custom labels (`test/chart/2`, `test/chart/5`) |
| C | [Bridge layer and verification](#bridge-layer-and-verification) | Docs, optional new chart types, full smoke pass |

---

## References

| Resource | Path |
|----------|------|
| LVGL 9 chart header | `deps/lvgl/src/widgets/chart/lv_chart.h` |
| LVGL 9 scale header | `deps/lvgl/src/widgets/scale/lv_scale.h` |
| Example: scrollable bar + bottom scale | `deps/lvgl/examples/widgets/chart/lv_example_chart_2.c` |
| Example: direct y array + refresh | `deps/lvgl/examples/widgets/chart/lv_example_chart_1.c` |
| Example: scatter ranges | `deps/lvgl/examples/widgets/chart/lv_example_chart_7.c` |
| Native bridge | `src/render/native/components/chart/chart_wrap.cpp` |
| React wrapper | `src/render/react/components/Chart/comp.ts` |
| Pressed-point events | `src/render/native/core/event/click/click.cpp` |
