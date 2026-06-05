# Bridge & Component Alignment Plan

Audit of `src/render/react/core/bridge.ts` against TypeScript React wrappers and C++ `*_wrap.cpp` native bindings.

**Goal:** keep the TS type hierarchy, React component wrappers, and C++ JS bindings in sync so props and reconciler calls never hit missing native methods.

**Scope:** all 21 native components declared in `Registry`; 19 are registered in `component.cpp` and built via `CMakeLists.txt`.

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

## Phase 1 - Critical runtime fixes (Chart)

**Priority:** P0 - throws if props are used.

### 1.1 Chart axis data methods missing in native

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

### 1.2 Chart style diff bug

**Problem:** Wrong `oldStyleSheet` references in `Chart/comp.ts`:

| Setter | Current (wrong) | Should be |
|--------|-----------------|-----------|
| `indicatorStyle` | `oldProps.pointStyle` | `oldProps.indicatorStyle` |
| `itemStyle` | `oldProps.pointStyle` | `oldProps.itemStyle` |

**Fix:** One-line change per setter.

---

## Phase 2 - Mask reconciler & prop safety

**Priority:** P1 - silent bugs on child reorder / invalid align props.

### 2.1 Wire `insertBefore` on Mask

**Problem:** Reconciler calls `parent.insertBefore(child, beforeChild)` (`reconciler/index.js`). Mask native exposes `insertChildBefore`, but `Mask/comp.ts` has an empty stub.

**Fix** (match `View/comp.ts`):

```typescript
insertBefore(child, beforeChild) {
  super.insertChildBefore(child, beforeChild);
}
```

**Note:** C++ `insertChildBefore` currently ignores `beforeChild`; it only reparents. Full index-based reorder is a separate native enhancement.

### 2.2 Mask `align` / `alignTo` safety

**Problem:** Mask uses `CommonComponentApi`, which calls `comp.align()` / `comp.alignTo()`, but Mask native has no those methods.

**Fix (pick one):**

- Custom Mask setter without `align` / `alignTo` from `CommonComponentApi`, or
- No-op overrides on `MaskComp`, or
- Document that Mask must not receive `align` / `alignTo` props

### 2.3 Same `insertBefore` gap on Button (and Window when enabled)

Button native has `insertChildBefore`; `Button/comp.ts` stub is empty. Apply the same `super.insertChildBefore` wiring if child reorder under Button is supported.

---

## Phase 3 - Window component (currently broken)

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

## Phase 4 - List component (not wired)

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

## Phase 5 - Cleanup & documentation

**Priority:** P3

### 5.1 Fix typo in `bridge.ts` - done

Corrupted comment bytes on line 86 were normalized by `scripts/markdown_normalize.py` (comment-only pass on `src/**/*.ts`). Current text:

```typescript
/** Leaf widgets with setBackgroundImage but no child tree (Arc, Switch, ...). */
```

### 5.2 Document `insertChildBefore` limitation

`bridge.ts` declares optional `beforeChild`, but C++ `WRAPPED_INSERT_CHILD` ignores it. Either:

- Update TS types to match reality (`insertChildBefore(child)` only), or
- Extend C++ to pass `beforeChild` and use `lv_obj_move_to_index`

### 5.3 Optional: tighten `CommonComponentApi` typing

`comp` is typed as `any` in `common/index.ts`, so TS cannot catch align calls on Mask. Consider component-specific setter factories or stricter generics.

---

## Verification checklist

After each phase:

- [ ] Build succeeds (`CMakeLists.txt` sources match registered inits)
- [ ] Every method on `Lvgljs*Component` in `bridge.ts` exists in corresponding `*_wrap.cpp`
- [ ] Every `comp.setX()` in `*/comp.ts` exists on the native prototype
- [ ] Container components wire `appendChild`, `removeChild`, `insertBefore` where native supports them
- [ ] Components without native align (`Mask`, `Window`) cannot reach `comp.align()` at runtime

---

## Recommended execution order

1. **Phase 1** - Chart (axis data decision + style oldStyleSheet)
2. **Phase 2** - Mask `insertBefore` + align safety; Button `insertBefore`
3. **Phase 3 or 4** - Window / List: implement or remove from Registry
4. **Phase 5** - ~~comment typo~~ (done via `markdown_normalize.py`), `insertChildBefore` docs, typing cleanup
