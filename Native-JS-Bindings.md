# Native JS bindings (QuickJS / TJS)

## `TJS_CFUNC_DEF(name, length, func)`

Defined in `deps/txiki/src/utils.h`. The second parameter is **declared arity** (`Function.length` in JS), **not** the runtime `argc` passed to the C callback.

### lvgljs convention: always use `length = 0`

All `TJS_CFUNC_DEF` entries under `src/` use **`0`** for the length argument. Actual argument counts are enforced inside each handler with `argc` / `argv` checks (see `WRAPPED_*` macros in `components/component.hpp`).

Rationale:

- JS callers pass varying numbers of arguments (e.g. `nativeSetStyle` gets 4, `addEventListener` gets 1, getters get 0).
- QuickJS still supplies the real `argc` at call time regardless of declared `length`.
- A single convention avoids mismatches between declared `length` and handler `argc` checks.

### Runtime `argc` (examples)

| JS API | Typical `argc` | Handler check |
|--------|----------------|---------------|
| `comp.nativeSetStyle(obj, batch, type, isInit)` | 4 | `argc >= 4` in `WRAPPED_JS_SETSTYLE` |
| `comp.addEventListener(type)` | 1 | `argc >= 1` in `WRAPPED_JS_AddEventListener` |
| `comp.align(type, [x, y])` | 2 | `argc >= 2` in `WRAPPED_JS_Align` |
| `comp.alignTo(type, [x, y], ref)` | 3 | `argc >= 3` in `WRAPPED_JS_Align_To` |
| `comp.close()` | 0 | no args required |
| `nativeTheme.setTheme({ ... })` | 1 | `argc >= 1 && JS_IsObject(argv[0])` in `theme.cpp` |

React side: `src/render/react/core/style/index.ts` calls `nativeSetStyle` with four arguments (`result`, `StylePropBatch`, `styleType`, `isInit`). Transition data remains on `result` via the `STYLE_PROP_TRANSITION` symbol side channel.

### Registration checklist

When adding a native method:

1. Implement `static JSValue ...(JSContext*, JSValueConst this_val, int argc, JSValueConst* argv)`.
2. Register with `TJS_CFUNC_DEF("methodName", 0, Handler)`.
3. Validate inputs with `argc` and `JS_Is*` checks; do not rely on declared `length` for enforcement.

### Exceptions

Do **not** change `deps/txiki` bindings; upstream modules use non-zero `length` where their APIs have fixed arity.
