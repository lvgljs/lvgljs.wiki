# Chart LVGL 9 Migration Plan

Migrate Chart native bindings from LVGL 8.2 to 9.5, following upstream patterns in `deps/lvgl/examples/widgets/chart/lv_example_chart_2.c` and `deps/lvgl/src/widgets/chart/lv_chart.h`.

**Goal:** restore Chart on LVGL 9.5 while keeping the existing React/JS prop surface (`leftAxisOption`, `leftAxisData`, `bottomAxisLabels`, etc.) unchanged.

**Scope:** native chart stack plus dependent consumers listed in [Affected files](#affected-files). Related but separate: [Upgrade lv_conf*.h task](lv_conf-upgrade-task) (already enables `LV_USE_CHART` and `LV_USE_SCALE`). Cross-plan TS fixes: [Bridge & Component Alignment Plan - Chart runtime fixes](Bridge-&-Component-Alignment-Plan#chart-runtime-fixes).

Editing rules: [Home - Plan conventions](Home#plan-conventions).

## Phases

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `chart-api-rename` | [Compile and rename](#compile-and-rename) | Drop 8.x-only symbols; rename range API | Not started |
| 2 | `chart-wrapper-layout` | [Wrapper, style routing, and events](#wrapper-style-routing-and-events) | Flex wrapper + `chart_obj`; style/event/zoom consumers | Not started |
| 3 | `chart-series-data` | [Series data writes](#series-data-writes) | Replace direct `y_points` / `x_points` access | Not started |
| 4 | `chart-scale-axes` | [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) | Category vs numeric scale paths; `lv_scale` | Not started |
| 5 | `chart-bridge-verify` | [Bridge layer and verification](#bridge-layer-and-verification) | TS/doc fixes; smoke `test/chart/*` | Not started |

- [Compile and rename](#compile-and-rename)
- [Wrapper, style routing, and events](#wrapper-style-routing-and-events)
- [Series data writes](#series-data-writes)
- [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)
- [Bridge layer and verification](#bridge-layer-and-verification)

---

## Affected files

| File | Why |
|------|-----|
| `src/render/native/components/chart/chart.hpp` | `chart_obj`, scales, label pointer storage; `#include` `widgets/chart/lv_chart.h`, `widgets/scale/lv_scale.h` |
| `src/render/native/components/chart/chart.cpp` | Core migration; **`Chart::setStyle` override** (required) |
| `src/render/native/core/basic/comp.hpp` | Optional virtual `getChartTarget()` defaulting to `instance` (alternative to casting in event code) |
| `src/render/native/core/event/click/click.cpp` | Chart APIs must use `chart_obj`, not wrapper |
| `src/render/native/core/event/select/select.cpp` | Same as click |
| `src/render/native/core/style/style.cpp` | `lv_chart_set_zoom_x/y` removed; chart-scale scroll-width zoom |
| `src/render/react/components/Chart/comp.ts` | Style diff bug; guard dead `bottomAxisData` / `topAxisData` setters |
| `src/render/react/core/style/pipe/trans.spec.ts` | Update if chart-scale handler semantics change |
| `src/render/native/components/chart/chart_wrap.cpp` | Unchanged except keep top/bottom data bindings commented |
| `doc/component/Chart.md` | Optional doc update for Scale-based ticks |

---

## API delta

Current `chart.cpp` uses LVGL 8.2 patterns that no longer exist or changed in 9.5.

| Current (8.2) | LVGL 9.5 | Notes |
|---------------|----------|-------|
| `lv_chart_set_range()` | `lv_chart_set_axis_range()` | Same axis enums |
| `lv_chart_set_axis_tick(...)` | `lv_scale_*` | Removed from chart widget |
| `lv_chart_set_zoom_x/y()` | scroll + wider chart (example 2) | Removed; see [Chart zoom](#chart-zoom) |
| `series->y_points[i] = ...` | `lv_chart_get_series_y_array()` + write, or `lv_chart_set_series_values()` / `lv_chart_set_series_value_by_id()` | Arrays are `int32_t*` |
| `series->x_points[i] = ...` (scatter) | `lv_chart_get_series_x_array()` or `lv_chart_set_series_value_by_id2()` | Scatter only |
| `LV_EVENT_DRAW_PART_BEGIN` + `LV_CHART_DRAW_PART_TICK_LABEL` | `lv_scale_set_text_src()` | Custom labels live on Scale |
| (none) | `lv_chart_refresh()` after bulk/direct writes | Required per `lv_example_chart_1.c` |

Unchanged (keep as-is):

- `lv_chart_create`, `lv_chart_set_type`, `lv_chart_set_point_count`, `lv_chart_set_div_line_count`
- `lv_chart_add_series` / `lv_chart_remove_series`
- `lv_chart_get_pressed_point`, `lv_chart_get_point_pos_by_id`

New chart types in 9.5 (optional follow-up): `LV_CHART_TYPE_CURVE`, `LV_CHART_TYPE_STACKED` (constants already in `lv_conf`).

---

## Known bugs to fix during migration

| Issue | Location | Fix |
|-------|----------|-----|
| Theme color on right axis uses PRIMARY_Y | `chart.cpp` ~106 | Use `LV_CHART_AXIS_SECONDARY_Y` |
| `setScatterData` clears `left_axis` | `chart.cpp` ~197 | Document mutual exclusivity with `leftAxisData`, or use separate `scatter_series` vector |
| `indicatorStyle` wrong `oldProps` | `comp.ts` ~74 | Use `oldProps.indicatorStyle` |
| `itemStyle` wrong `oldProps` | `comp.ts` ~83 | Use `oldProps.itemStyle` |
| `setPointNum` casts to `uint16_t` | `chart.cpp` ~141 | LVGL 9 takes `uint32_t`; drop cast |
| `bottomAxisData` / `topAxisData` TS calls missing native | `comp.ts` | Guard setters (no-op) while native stays commented; aligns with Bridge plan Option B |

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

### Open decisions (resolve before coding)

| Decision | Options | Chosen |
|----------|---------|--------|
| Chart zoom (`transform: scaleX`) | (A) scroll + wider `chart_obj`; (B) generic transform on wrapper | **(A)** - `chart-scaleX/Y` from transform pipe use 256 = 1.0; enable wrapper scroll and set `chart_obj` to `lv_pct(factor * 100)` |
| Press / hit-testing | (A) click flags on `chart_obj`, bubble to wrapper; (B) flags on wrapper | **(A)** - verify `onPressed` still sees valid `pressedPoint`; LVGL 9 docs tie point index to `LV_EVENT_VALUE_CHANGED` - add listener if `LV_EVENT_PRESSED` is too early |
| Style parts routing | Override `Chart::setStyle` vs fork WRAPPED macros | **Required:** `Chart::setStyle` override - `WRAPPED_JS_SETSTYLE` calls `BasicComponent::setStyle`, which always targets `this->instance` |
| `chart_obj` from event code | Cast to `Chart*` in click/select vs virtual on `BasicComponent` | Prefer virtual `getChartTarget()` on base (default `instance`); `Chart` returns `chart_obj` |
| Top axis scale | Implement vs defer | **Defer** unless a test requires it |

---

## Compile and rename

**Files:** `chart.hpp`, `chart.cpp`

1. Rename all `lv_chart_set_range` calls to `lv_chart_set_axis_range`.
2. Remove code referencing `lv_chart_set_axis_tick`, `LV_CHART_DRAW_PART_*`, `lv_obj_draw_part_dsc_t`.
3. Remove `draw_event_cb` registration from the constructor (delete callback in [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)).
4. Confirm `LV_USE_CHART` and `LV_USE_SCALE` in `deps/lv_conf_sim.h` and `deps/lv_conf_device.h`.
5. Fix remaining 8.x-only symbols in chart files.

**Exit:** chart `.cpp` / `.hpp` compile with axis tick / draw callback code removed. Full `ninja` may still fail until [Wrapper, style routing, and events](#wrapper-style-routing-and-events) stubs or replaces `lv_chart_set_zoom_x/y` in `style.cpp` - first green native build is end of that phase.

---

## Wrapper, style routing, and events

**Files:** `chart.hpp`, `chart.cpp`, `click.cpp`, `select.cpp`, `style.cpp`

### Wrapper and chart_obj

1. Constructor creates wrapper `instance` on parent; create `chart_obj` inside wrapper immediately (avoid a second pass over `this->instance` later).
2. Wire flex layout (column first; add row when left/right scales appear in [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels)).
3. `lv_obj_set_user_data(instance, this)` and group membership stay on wrapper.
4. Click flags on `chart_obj` with `LV_OBJ_FLAG_EVENT_BUBBLE` so wrapper receives bubbled events.

### Style routing (required `Chart::setStyle` override)

`BasicComponent::setStyle` always passes `this->instance` to `apply_style_props_batch` and `lv_obj_add_style`. Override on `Chart`:

| Style part / handler | Target |
|----------------------|--------|
| `LV_PART_MAIN` (width, height, padding, background) | `instance` (wrapper) |
| `LV_PART_ITEMS`, `LV_PART_INDICATOR` (`itemStyle`, `indicatorStyle`) | `chart_obj` |
| `chart-scaleX` / `chart-scaleY` CSS handlers | `chart_obj` - pass chart target into `apply_style_props_batch`, not wrapper |

Override must map part -> LV object before `lv_obj_add_style` and before CSS handler dispatch.

### Chart zoom

`style.cpp` calls removed `lv_chart_set_zoom_x/y`. LVGL 9 scrollable zoom (example 2):

- Enable scroll on wrapper when scale factor > 1
- Set `chart_obj` width/height to `lv_pct(factor * 100)` instead of chart zoom APIs
- `test/chart/2` uses `transform: scaleX(3)`; `test/chart/4` uses `scaleY`

### Event consumers

Update hard dependencies (not optional grep):

- `click.cpp`: `lv_chart_get_pressed_point`, `lv_chart_get_series_next`, `lv_chart_get_point_pos_by_id` -> `chart_obj`
- `select.cpp`: `lv_chart_get_pressed_point` -> `chart_obj`

Expose `chart_obj` via `Chart::getChartObj()` and/or virtual `BasicComponent::getChartTarget()` used from `click.cpp` / `select.cpp`.

**Coordinate space (`test/chart/3`):** `lv_chart_get_point_pos_by_id` returns coords relative to `chart_obj`. `getBoundingClientRect` / style getters use wrapper origin. After scales are added, overlay math (`chartLeft + p.x`) must still align - verify in scale phase, not only wrapper phase.

**Exit:** empty chart renders; MAIN style on wrapper; `test/chart/3` overlay tracks pressed point through scale phase.

---

## Series data writes

**Files:** `chart.cpp`

Replace direct struct field access in `setLeftAxisData`, `setRightAxisData`, and `setScatterData`.

**Leave commented as-is:** `setTopAxisData` / `setBottomAxisData` in `chart.cpp` and matching bindings in `chart_wrap.cpp`. Do not uncomment, delete, or migrate.

Preferred pattern (matches `lv_example_chart_1.c`):

```cpp
int32_t* y = lv_chart_get_series_y_array(chart_obj, ser);
for (j = 0; j < n; ++j) y[j] = item.data[j];
lv_chart_refresh(chart_obj);
```

For scatter, prefer `lv_chart_set_series_value_by_id2()` or `lv_chart_set_series_values2()`.

**Ordering:** ensure point count is set before writing series data (React prop order is not guaranteed). Call `lv_chart_set_point_count` inside data setters when `item.data.size()` differs from current count.

**Bounds:** clamp or assert `item.data.size() <= lv_chart_get_point_count(chart_obj)` before writing y/x arrays.

**Exit:** `test/chart/1` (default `LV_CHART_TYPE_LINE`), `test/chart/4`, `test/chart/5` show data (ticks still missing until scale phase).

---

## Scale widgets for ticks and labels

**Files:** `chart.hpp`, `chart.cpp`

Add helpers such as `ensureScale(AxisSide)` and `updateScale(AxisSide)`.

Deliver in two sub-steps:

1. Bottom scale + custom labels (`test/chart/2`) - matches example 2
2. Left/right numeric scales (`test/chart/2`, `test/chart/5`) - row+column flex

### Three scale configuration paths

Do **not** use one tick formula for all axes.

| Axis type | Props | Tick count | Range / labels |
|-----------|-------|------------|----------------|
| Category (bottom, top) | `*AxisOption`, `*AxisLabels` (labels non-empty) | `pointNum` or `labels.size()`; `major_tick_every = 1` | `lv_scale_set_text_src` |
| Numeric vertical (left, right) | `leftAxisOption` / `rightAxisOption`, `*AxisRange` | `total = (majorNum - 1) * (minorNum + 1) + 1`; `major_tick_every = minorNum + 1` | `lv_scale_set_range(scale, min, max)` |
| Numeric horizontal (scatter X) | `bottomAxisOption`, `bottomAxisRange` (no labels) | same numeric formula | `lv_scale_set_range` from `bottomAxisRange`; chart X range via `lv_chart_set_axis_range(PRIMARY_X, ...)` |

Using the numeric formula for `test/chart/2` bottom axis (`majorNum=12`, `minorNum=3`) would produce 45 ticks for 12 month labels - wrong. `test/chart/5` uses numeric bottom axis (`bottomAxisRange={[0, 200]}`, no labels) - use the third row, not category.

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

### Map `*AxisRange` props

- Chart plot ranges: `lv_chart_set_axis_range(chart_obj, ...)` on PRIMARY/SECONDARY Y (and X for scatter).
- Scale numeric labels: `lv_scale_set_range(scale, min, max)` on left/right and scatter bottom scales; skip when custom text is supplied on that axis.

### Cleanup

- Delete `draw_event_cb` and its declaration in `chart.hpp`.
- Keep commented `setTopAxisData` / `setBottomAxisData` unchanged.

**Exit:** `test/chart/2` bar chart with month labels and dual Y series; `test/chart/5` scatter axis ticks.

---

## Bridge layer and verification

**Files:** `chart_wrap.cpp`, `src/render/react/components/Chart/comp.ts`, `doc/component/Chart.md` (optional)

- No JS API rename if C++ keeps existing method names.
- Fix `indicatorStyle` / `itemStyle` oldProps references (see [Known bugs](#known-bugs-to-fix-during-migration)).
- Guard `bottomAxisData` / `topAxisData` setters in `comp.ts` (no-op while native commented).
- Optional: expose `curve` / `stacked` in `comp.ts`.
- Add native `refresh()` wrapper calling `lv_chart_refresh(chart_obj)` if re-enabling `comp.refresh()` in TS.
- Update `doc/component/Chart.md` for Scale-based ticks.

### Smoke matrix

| Test | Validates | Expected |
|------|-----------|----------|
| `test/chart/1` | Live line updates, dual series, theme color (default LINE type) | Two lines animate without crash |
| `test/chart/2` | Bar, dual Y, bottom labels, axis options, `scaleX(3)` | Scrollable wide bar chart with month labels; scales fit inside 200x150 wrapper |
| `test/chart/3` | `onPressed` / `pressedPointPos` | Overlay aligns with pressed point after scales present |
| `test/chart/4` | Large dataset, negative range, `scaleY`, indicator style | Long line plot scrolls vertically |
| `test/chart/5` | Scatter, numeric bottom X + left Y scales | Scatter points with axis ticks (no category labels) |

### Verification commands

From repo root:

```powershell
# native
& "${env:ProgramFiles}\Microsoft Visual Studio\2022\Community\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -SkipAutomaticLocation
cd build/x64-pc-windows-msvc
ninja
cd ../..

# JS bundles (if TS/doc touched)
yarn run build

# smoke (run all five)
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\1\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\2\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\3\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\4\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run .\test\chart\5\index.js
```

If manifest/pipe touched: `yarn run gen:all` and `yarn run gen:all:check`.

If chart-scale zoom semantics change: run `yarn run test` (includes `trans.spec.ts` chart-scale cases).

---

## Method mapping cheat sheet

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
| `setScatterData` | `lv_chart_set_series_value_by_id2` or x/y arrays; separate from `left_axis` |
| `draw_event_cb` | delete |

---

## Risks and decisions

1. **Layout complexity** - Left + bottom + right scales need row+column flex; top axis scale deferred unless a test requires it.
2. **Style target** - Scale tick styling is not covered by `indicatorStyle` / `itemStyle`; separate props are a follow-up.
3. **Performance** - Recreating all series on every `setLeftAxisData` is existing behavior; diffing series count is a follow-up.
4. **Backward compatibility** - Keep JS prop names. Guard dead `topAxisData` / `bottomAxisData` TS setters while native stays commented.
5. **`LV_CHART_POINT_NONE`** - now `INT32_MAX`; macro checks in `click.cpp` remain correct.
6. **Bridge plan alignment** - [Chart runtime fixes](Bridge-&-Component-Alignment-Plan#chart-runtime-fixes) Option A (enable top/bottom data) is **not** in scope; use Option B guards in TS.
7. **Press event timing** - LVGL 9 may update pressed point on `LV_EVENT_VALUE_CHANGED`; confirm `onPressed` path or add chart-specific listener.
8. **Overlay vs wrapper origin** - `test/chart/3` combines wrapper bounds with chart-relative point coords; may drift once scales consume flex space.

---

## Suggested PR split

| PR | Phases | Delivers |
|----|--------|----------|
| A | [Compile and rename](#compile-and-rename), [Wrapper, style routing, and events](#wrapper-style-routing-and-events), [Series data writes](#series-data-writes), plus early `comp.ts` bug fixes | First green `ninja`; line/bar/scatter data; press events; chart zoom via scroll; indicator/item style diff fixed |
| B | [Scale widgets for ticks and labels](#scale-widgets-for-ticks-and-labels) | Axis ticks and labels (`test/chart/2`, `test/chart/5`); overlay alignment check for test 3 |
| C | [Bridge layer and verification](#bridge-layer-and-verification) | Docs, optional chart types, full smoke pass, `trans.spec.ts` if needed |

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
