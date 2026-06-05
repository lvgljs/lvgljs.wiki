# Bridge & Component Alignment Plan

Audit of `src/render/react/core/bridge.ts` against TypeScript React wrappers and C++ `*_wrap.cpp` native bindings.

**Goal:** keep the TS type hierarchy, React component wrappers, and C++ JS bindings in sync so props and reconciler calls never hit missing native methods.

**Scope:** all 21 native components declared in `Registry`; 19 are registered in `component.cpp` and built via `CMakeLists.txt`.

Editing rules: [Home - Plan conventions](Home#plan-conventions) (no Changes section; no ghost references to removed items).

## Milestones

`#` is display order only. **ID** is the stable slug; **Title** is the section heading and link text. Use `[Title](#id)` for links. Renumber rows when milestones are inserted or removed.

| # | ID | Title | Focus | Priority | Status |
|---|-----|-------|-------|----------|--------|
| 1 | `bridge-chart-fixes` | [Chart runtime fixes](#chart-runtime-fixes) | Chart runtime fixes (axis data, style diff) | P0 | Not started |
| 2 | `bridge-mask-reconciler` | [Mask reconciler and prop safety](#mask-reconciler-and-prop-safety) | Mask reconciler and prop safety | P1 | Not started |
| 3 | `bridge-window-component` | [Window component stack](#window-component-stack) | Window component stack | P2 | Not started |
| 4 | `bridge-list-component` | [List component wiring](#list-component-wiring) | List component wiring | P2 | Not started |
| 5 | `bridge-cleanup-docs` | [Cleanup and documentation](#cleanup-and-documentation) | Cleanup and documentation | P3 | Not started |

- [Chart runtime fixes](#chart-runtime-fixes)
- [Mask reconciler and prop safety](#mask-reconciler-and-prop-safety)
- [Window component stack](#window-component-stack)
- [List component wiring](#list-component-wiring)
- [Cleanup and documentation](#cleanup-and-documentation)

---

## Current status

| Layer | State |
|-------|-------|
| `bridge.ts` hierarchy | Mostly correct for built components |
| C++ `*_wrap.cpp` | 19 components registered in `NativeComponentInit` |
| React `comp.ts` wrappers | Several gaps (Chart, Mask, Window) |
| Build | `window_wrap.cpp` commented out; `list/` not in CMake |

### Component matrix

| Component | bridge.ts | C++ wrap | TS comp | Status |
|-----------|-----------|----------|---------|--------|
| View, Button, TabView | OK | OK | OK | **OK** |
| Mask | OK | OK | gaps | **Minor fixes** |
| Arc, Switch, Slider, Checkbox, ProgressBar | OK | OK | OK | **OK** |
| Text, Image, Line, Roller, Calendar, GIF | OK | OK | OK | **OK** |
| Textarea, Keyboard, Dropdownlist | OK | OK | OK | **OK** |
| Chart | partial | missing 2 methods | calls missing methods | **Fix required** |
| Window | types only | not compiled | calls `setTitle` | **Not functional** |
| List | types only | not compiled | no React wrapper | **Not functional** |

### What is already correct

The layered types in `bridge.ts` match native exports for built components:

| Base type | Native methods | Components |
|-----------|----------------|------------|
| `LvgljsChildContainerComponent` | child tree only; no align/scroll | Mask, Window (types only) |
| `LvgljsScrollableComponent` | align + z-order | Text, Image, Line, Roller, ... |
| `LvgljsBackgroundScrollableComponent` | + `setBackgroundImage` | Arc, Switch, Slider, Chart, ... |
| `LvgljsBackgroundWidgetComponent` | + full child tree | View, Button, TabView |

Mask is correctly typed as `LvgljsChildContainerComponent`. Empty `moveToFront` / `moveToBackground` / `scrollIntoView` stubs in `Mask/comp.ts` are appropriate.

---


## Chart runtime fixes
**Priority:** P0 - throws if props are used.

### Chart axis data methods missing in native

**Problem:** `Chart/comp.ts` calls `comp.setBottomAxisData()` and `comp.setTopAxisData()`, but:

- Handlers are commented out in `chart_wrap.cpp`
- Implementations are commented out in `chart.cpp`
- Methods are not declared on `LvgljsChartComponent` in `bridge.ts`

**Choose one path:**

**Option A - Enable the feature**

1. Uncomment / finish `Chart::setTopAxisData` and `Chart::setBottomAxisData` in `chart.cpp`
2. Uncomment `NativeCompSetTopAxisData`, `NativeCompSetBottomAxisData`, and their `TJS_CFUNC_DEF` entries in `chart_wrap.cpp`
3. Add to `LvgljsChartComponent` in `bridge.ts`:

   ```typescript
   setBottomAxisData(data: unknown[]): void;
   setTopAxisData(data: unknown[]): void;
   ```

**Option B - Disable in TS until C++ is ready**

1. Remove `bottomAxisData` / `topAxisData` from `ChartProps`
2. Remove the corresponding setters in `Chart/comp.ts`

### Chart style diff bug

**Problem:** Wrong `oldStyleSheet` references in `Chart/comp.ts`:

| Setter | Current (wrong) | Should be |
|--------|-----------------|-----------|
| `indicatorStyle` | `oldProps.pointStyle` | `oldProps.indicatorStyle` |
| `itemStyle` | `oldProps.pointStyle` | `oldProps.itemStyle` |

**Fix:** One-line change per setter.

---


## Mask reconciler and prop safety
**Priority:** P1 - silent bugs on child reorder / invalid align props.

### Wire `insertBefore` on Mask

**Problem:** Reconciler calls `parent.insertBefore(child, beforeChild)` (`reconciler/index.js`). Mask native exposes `insertChildBefore`, but `Mask/comp.ts` has an empty stub.

**Fix** (match `View/comp.ts`):

```typescript
insertBefore(child, beforeChild) {
  super.insertChildBefore(child, beforeChild);
}
```

**Note:** C++ `insertChildBefore` currently ignores `beforeChild`; it only reparents. Full index-based reorder is a separate native enhancement.

### Mask `align` / `alignTo` safety

**Problem:** Mask uses `CommonComponentApi`, which calls `comp.align()` / `comp.alignTo()`, but Mask native has no those methods.

**Fix (pick one):**

- Custom Mask setter without `align` / `alignTo` from `CommonComponentApi`, or
- No-op overrides on `MaskComp`, or
- Document that Mask must not receive `align` / `alignTo` props

### Same `insertBefore` gap on Button (and Window when enabled)

Button native has `insertChildBefore`; `Button/comp.ts` stub is empty. Apply the same `super.insertChildBefore` wiring if child reorder under Button is supported.

---


## Window component stack
**Priority:** P2 - only if Window is needed; export is already commented out in `index.ts`.

**Problem:**

| Item | State |
|------|-------|
| `window.hpp` | `Window` class commented out |
| `CMakeLists.txt` | `window_wrap.cpp` commented out |
| `component.cpp` | no `NativeComponentWindowInit` |
| `Window/comp.ts` | calls `comp.setTitle()` - not in native or `bridge.ts` |
| `index.ts` | Window export commented out |

**Fix - complete the stack:**

1. Implement `class Window : public BasicComponent` in `window.hpp` / `window.cpp`
2. Add `setTitle` to C++, `window_wrap.cpp`, and `LvgljsWindowComponent` in `bridge.ts`
3. Uncomment `window_wrap.cpp` in `CMakeLists.txt`
4. Add `NativeComponentWindowInit(ctx, component_obj)` to `component.cpp` and declare in `component.hpp`
5. Wire `insertBefore` -> `super.insertChildBefore` in `Window/comp.ts`
6. Uncomment export in `index.ts`

**Alternative:** Remove `Window` from `Registry` in `bridge.ts` until implementation is ready.

---


## List component wiring
**Priority:** P2 - only if List is needed.

**Problem:** `Registry.List` exists in `bridge.ts`, but:

- `list.cpp` / `list_wrap.cpp` are not in `CMakeLists.txt`
- `NativeComponentListInit` is never called
- No React `List` component exists

**Fix - wire native:**

1. Add to `CMakeLists.txt`:

   ```
   src/render/native/components/list/list.cpp
   src/render/native/components/list/list_wrap.cpp
   ```

2. Add to `component.hpp`:

   ```cpp
   void NativeComponentListInit (JSContext* ctx, JSValue ns);
   ```

3. Add to `component.cpp`:

   ```cpp
   NativeComponentListInit(ctx, component_obj);
   ```

4. Add React wrapper (`List/comp.ts`, config, register in `index.ts`) if needed

**Alternative:** Remove `List` from `Registry` until implementation is ready.

---


## Cleanup and documentation
**Priority:** P3

### Document `insertChildBefore` limitation

`bridge.ts` declares optional `beforeChild`, but C++ `WRAPPED_INSERT_CHILD` ignores it. Either:

- Update TS types to match reality (`insertChildBefore(child)` only), or
- Extend C++ to pass `beforeChild` and use `lv_obj_move_to_index`

### Optional: tighten `CommonComponentApi` typing

`comp` is typed as `any` in `common/index.ts`, so TS cannot catch align calls on Mask. Consider component-specific setter factories or stricter generics.

---

## Verification checklist

After each milestone:

- [ ] Build succeeds (`CMakeLists.txt` sources match registered inits)
- [ ] Every method on `Lvgljs*Component` in `bridge.ts` exists in corresponding `*_wrap.cpp`
- [ ] Every `comp.setX()` in `*/comp.ts` exists on the native prototype
- [ ] Container components wire `appendChild`, `removeChild`, `insertBefore` where native supports them
- [ ] Components without native align (`Mask`, `Window`) cannot reach `comp.align()` at runtime

---

## Recommended execution order

1. [Chart runtime fixes](#chart-runtime-fixes) - Chart (axis data decision + style oldStyleSheet)
2. [Mask reconciler and prop safety](#mask-reconciler-and-prop-safety) - Mask `insertBefore` + align safety; Button `insertBefore`
3. [Window component stack](#window-component-stack) or [List component wiring](#list-component-wiring) - implement or remove from Registry
4. [Cleanup and documentation](#cleanup-and-documentation) - `insertChildBefore` docs, typing cleanup
