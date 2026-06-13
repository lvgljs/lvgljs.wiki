# Component Memory Leak Fix Plan

Fix native binding and reconciler leaks when React host components unmount (Mask + Calendar open/close in [demo/widgets/components/profile](../../demo/widgets/components/profile/index.jsx) is the reference scenario).

**Goal:** after any mount/unmount cycle, `comp_map` returns to baseline, JS shells are collectable, and event/style native resources are freed.

**Trigger:** runtime probe `test/runtime/calendar-leak` fails on iteration 1 with `comp_map 3, expected 1` after one widgets-style Mask + Calendar toggle.

Editing rules: [Home - Plan conventions](Home#plan-conventions).

Related: [Bridge & Component Alignment Plan](Bridge-&-Component-Alignment-Plan) ([Mask reconciler and prop safety](Bridge-&-Component-Alignment-Plan#mask-reconciler-and-prop-safety) overlaps reconciler work here).

## Phases

`#` is display order only. **ID** is the stable slug. Link phases as `[Title](#title-slug)`.

| # | ID | Title | Focus | Priority | Status |
|---|-----|-------|-------|----------|--------|
| 1 | `leak-reconciler-unmount` | [Reconciler unmount cleanup](#reconciler-unmount-cleanup) | `removeChild` must mirror container teardown | P0 | Not started |
| 2 | `leak-instance-map-events` | [Instance map and event teardown](#instance-map-and-event-teardown) | `instanceMap`, `unRegistEvent`, style proxy GC | P0 | Not started |
| 3 | `leak-native-destroy-path` | [Native destroy path audit](#native-destroy-path-audit) | `close()`, finalizers, styles, LVGL event cb | P1 | Partial |
| 4 | `leak-probe-harness` | [Leak probe harness](#leak-probe-harness) | TS runtime tests + `getCompMapSize` gate | P1 | In progress |
| 5 | `leak-widgets-smoke` | [Widgets calendar smoke](#widgets-calendar-smoke) | Repeat open/close in real demo | P2 | Not started |

- [Reconciler unmount cleanup](#reconciler-unmount-cleanup)
- [Instance map and event teardown](#instance-map-and-event-teardown)
- [Native destroy path audit](#native-destroy-path-audit)
- [Leak probe harness](#leak-probe-harness)
- [Widgets calendar smoke](#widgets-calendar-smoke)

---

## Symptom

Opening then closing the birthday calendar overlay (conditional `{showCalendar && <Mask><Calendar/></Mask>}`) leaves three live C++ components in `comp_map` instead of one (root `View` only).

Observed log sequence on close:

1. `Mask` + `Calendar` created and appended under root `View`
2. `NativeCompRemoveChild: View remove child Mask` runs
3. `comp_map` still contains Mask, Calendar, and root View (Calendar was child of Mask; neither was destroyed)

Probe command (after `yarn run build` and native rebuild):

```powershell
.\build\x64-pc-windows-msvc\lvgljs.exe run scripts\cli-test-runner.js test\runtime\calendar-leak\index.js
```

Expected exit: `TEST_EXIT_OK` (95). Current: `FAIL: iteration 1/1000: comp_map 3, expected 1`.

---

## Root cause

| Layer | What happens today | What should happen |
|-------|-------------------|-------------------|
| `HostConfig.removeChild` | `parent?.removeChild(child)` only | Detach from parent **and** destroy child native binding |
| `HostConfig.removeChildFromContainer` | `container.delete(child)` + `child.close()` | Same teardown helper as `removeChild` |
| Native `removeChild` | LVGL reparent / tree detach only | Does not run `CompRefDestroyComp` or `~BasicComponent` |
| `HostConfig.detachDeletedInstance` | Clears `instanceMap`, events, style proxy | Implemented but **not called** by `react-reconciler@0.25.1` on this code path |
| JS `*Comp` wrappers | `close()` calls `super.close()` -> native `close` | Never invoked on React unmount for nested hosts |

`close()` on the native side (`WRAPPED_JS_CLOSE_COMPONENT` -> `CompRefDestroyComp`) deletes the C++ `BasicComponent`, erases `comp_map`, removes LVGL object, and resets styles. Without `close()`, only the QuickJS finalizer would free the shell later; C++ and `comp_map` entries leak until then.

The style `Proxy` on each `*Comp` (`this.style = new Proxy(this, ...)`) can also prevent GC of the JS wrapper if `instanceMap` or parent refs keep the instance alive ([lv_binding_js#23](https://github.com/lvgl/lv_binding_js/issues/23)).

---

## Reconciler unmount cleanup

**File:** `src/render/react/core/reconciler/index.js`

Add a shared helper (name suggestion: `detachInstance`):

```js
function detachInstance(instance) {
  if (!instance) return;
  unRegistEvent(instance.uid);
  instanceMap.delete(instance.uid);
  instance.style = null; // drop Proxy root so GC can collect shell
  if (typeof instance.close === "function") {
    instance.close();
  }
}
```

Wire it in three places:

| HostConfig hook | Current | Target |
|-----------------|---------|--------|
| `removeChild(parent, child)` | `parent?.removeChild(child)` | `parent?.removeChild(child)` then `detachInstance(child)` |
| `removeChildFromContainer(container, child)` | `delete` + `close` | `delete` + `detachInstance(child)` |
| `detachDeletedInstance(instance)` | partial cleanup | delegate to `detachInstance(instance)` |

**Ordering:** call native `parent.removeChild(child)` first (LVGL tree detach), then `child.close()` (C++ destroy). Matches container teardown today.

**Subtree:** React reconciler calls `removeChild` per deleted node (deepest first for a subtree). Do not recursively `close()` children inside `removeChild`; the reconciler already visits each unmounted instance.

**Risk:** double-`close` if both `removeChild` and `detachDeletedInstance` fire on a future reconciler upgrade. Guard `close()` with a no-op when `CompRefDestroyComp` already cleared `comp_` (native side already nulls `comp_` after destroy).

---

## Instance map and event teardown

**Files:**

- `src/render/react/core/reconciler/index.js` - `instanceMap`, `commitMount`
- `src/render/react/core/event/index.js` - `unRegistEvent`, `getInstance`

Checklist:

- [ ] Every unmounted host instance is removed from `instanceMap`
- [ ] `unRegistEvent(uid)` runs before native `close` so no stale callbacks target freed uids
- [ ] `instance.style = null` so the Proxy does not pin the wrapper ([PR #33](https://github.com/lvgl/lv_binding_js/pull/33) reconciler fix)
- [ ] `getInstance(uid)` returns `undefined` after unmount (not a dangling wrapper)

---

## Native destroy path audit

Cherry-picked PR #33 commits on `develop/v9.5` already cover part of this stack. Verify each path still holds after `COMP_REF` refactor (`dff28e3`).

| Area | File(s) | Check |
|------|---------|-------|
| `close()` | `component.hpp` `WRAPPED_JS_CLOSE_COMPONENT`, `CompRefDestroyComp` | Idempotent when `comp_` is null |
| Finalizer | `COMP_FINALIZER` / `CompRefFinalizer` | No double-delete; `uid_` copied with `js_strdup` |
| `comp_map` | `comp.cpp` ctor / dtor | `erase(uid)` in `~BasicComponent` |
| LVGL events | `comp.cpp` `removeEventListener`, dtor | `lv_obj_remove_event_cb` on delete |
| Styles | `comp.cpp` dtor, PR #33 style free | `lv_style_reset` + pooled styles |
| Mask / Calendar wraps | `mask_wrap.cpp`, `calendar_wrap.cpp` | `close` on proto; finalizer registered |

Gaps to re-check if leak persists after reconciler fix:

- `removeChild` native macro does not call `close` on child (by design once reconciler calls JS `close`)
- Components with `removeChild(child) {}` no-op in TS (`CalendarComp`) still OK if reconciler destroys each instance directly

---

## Leak probe harness

Runtime CLI tests (no GUI timer; exit via `tjs.exit(TEST_EXIT_OK)`):

| Test | Entry | What it exercises |
|------|-------|-------------------|
| Calendar toggle | `test/runtime/calendar-leak/index.tsx` | Widgets-style Mask + Calendar x1000 via `updateTestTree` |
| Native binding | `test/runtime/binding-leak/index.tsx` | Direct `NativeComponents.View` create / close / GC |

Shared helpers: `test/runtime/lib/probe.ts` (`getCompMapSize`, `runGc`, asserts).

Native probe API: `NativeRender.RenderUtil.getCompMapSize()` in `src/render/native/core/refresh/refresh.cpp`.

Reconciler test driver: `updateTestTree()` exported from `src/render/react/index.ts` (reuses one container; avoids duplicate reconciler module instances in esbuild bundles).

**Build and run** (from repo root; see [build-and-test](rules/build-and-test)):

```powershell
yarn run build
# native rebuild when refresh.cpp or native bridge changes:
# Launch-VsDevShell; cd build/x64-pc-windows-msvc; ninja

.\build\x64-pc-windows-msvc\lvgljs.exe run scripts\cli-test-runner.js test\runtime\calendar-leak\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run scripts\cli-test-runner.js test\runtime\binding-leak\index.js
.\build\x64-pc-windows-msvc\lvgljs.exe run scripts\run-tests.js calendar-leak
```

Harness notes:

- Use `yarn run build`, not `yarn run bundle` alone (`lvgljs-ui` must be react-bundled and reinstalled).
- Watch stderr for `CompRefFinalizer: <Component> <uid> release` lines (valid uid strings, not garbled).
- On Windows, `react-bundle` may need root `node_modules\.bin\esbuild` on `PATH` when `cd src/render/react`.

---

## Widgets calendar smoke

After probes pass:

1. Run `demo/widgets` profile tab; open birthday field, open calendar, close via mask click or date pick.
2. Repeat 20+ times; confirm mem monitor (if enabled) does not climb without bound.
3. Optional: extend `test/probe-birthday-coord` or GUI harness with timed calendar toggles.

---

## Verification matrix

| Check | Pass criterion |
|-------|----------------|
| `calendar-leak` x1000 | `comp_map` stays at baseline every iteration |
| `binding-leak` | native create/close/GC paths empty `comp_map` |
| `widgets` profile calendar | manual: no crash, no runaway mem overlay |
| Finalizer logs | matching create/release counts per uid |
| `getInstance(uid)` after unmount | `undefined` |

---

## Execution order

1. [Reconciler unmount cleanup](#reconciler-unmount-cleanup) - smallest fix; should make `calendar-leak` pass
2. [Instance map and event teardown](#instance-map-and-event-teardown) - same PR as reconciler
3. Re-run [Leak probe harness](#leak-probe-harness)
4. [Native destroy path audit](#native-destroy-path-audit) - only if probes still fail or finalizer double-free appears
5. [Widgets calendar smoke](#widgets-calendar-smoke)

---

## Key paths (repo)

| Symbol / file | Role |
|---------------|------|
| `src/render/react/core/reconciler/index.js` | HostConfig; leak fix lands here |
| `src/render/native/core/refresh/refresh.cpp` | `getCompMapSize` probe |
| `src/render/native/components/component.hpp` | `CompRefDestroyComp`, finalizers |
| `src/render/native/core/basic/comp.cpp` | `comp_map`, dtor, events, styles |
| `test/runtime/calendar-leak/scenario.tsx` | Mask + Calendar scenario |
| `demo/widgets/components/profile/index.jsx` | Production UI reference |
