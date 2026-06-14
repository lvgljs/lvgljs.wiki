# Style batch pipeline + core strict TypeScript plan

**Note:** Commit `ed44539` is **reference only** (illustrates direct batch construction in `StyleSheet.transform`). Do **not** cherry-pick it, merge it, or copy its code (`STYLE_PROP`, `CompactStylePropBatch`, etc.). Implement fresh on the current branch using `NATIVE_STYLE_PROP_INTM` and existing codegen outputs.

Editing rules: [plan-conventions](rules/plan-conventions).

---

## Goals (two tracks, same folder)

### 1. Style batch pipeline

Remove `BuildNativeStyleBatch` and the string-key -> batch post-pass. Pipes append packed prop keys during `StyleSheet.transform`. Batch `keys` is a `Uint32Array` from the start (resizable backing buffer). Pass batch to native directly - no TS compaction (C++ overwrites on apply).

### 2. Strict `tsconfig` for `src/render/react/core`

Make `yarn run typecheck:react` (`tsc -p src/render/react/core --noEmit`) pass with strict checking on **all** files under `core/`, not only codegen outputs.

**Current state**

| Item | Today |
|------|--------|
| `core/tsconfig.json` | `noImplicitAny: true` only (root `strict: false`) |
| `typecheck:react` | Fails on `style/**` (implicit `any`, loose `result` typing) |
| `gen:all` | Typechecks `tsconfig.codegen.json` subset only |

**Target state**

| Item | Target |
|------|--------|
| `core/tsconfig.json` | `"strict": true` (or equivalent: `strictNullChecks`, `strictFunctionTypes`, ...) |
| `typecheck:react` | Clean for entire `core/**/*.ts` |
| `gen:all` | Runs full `typecheck:react` after `lv_conf_gen.py` |

**Strict fix scope (besides `style/`)**

- `style/index.ts`, `style/util.ts`, `style/color.ts`, `style/post.ts`
- `style/pipe/*.ts` (largest surface - fixed by batch migration + typed `StyleTransformResult`)
- `utils/helpers.ts`, `animate/`, other `core/**/*.ts` included by tsconfig

**Approach**

- Type pipe functions explicitly: `(style, result: StyleTransformResult, compName?: string)`.
- Type `StyleSheet.create` proxy and `setStyle` params (replace bare `any` where easy).
- Use `style_type.ts` (or consolidated unions) for `StyleProps` instead of untyped `Record`.
- Enable `strict: true` in `core/tsconfig.json` once errors are cleared; fix remaining issues file-by-file.
- Keep `tsconfig.codegen.json` as a fast subset during migration; remove narrow-only typecheck from `gen:all` when full core passes.

---

## Target data flow (batch)

```
CSS style
  -> StyleSheet.transform(nativeStyle, style, compName)
  -> each pipe appends to nativeStyle.batch (packed Uint32 keys + values)
  -> comp.nativeSetStyle({ batch, transition })
```

No `BuildNativeStyleBatch`. No intermediate `Record<cpp_key, value>` for native dispatch.

---

## Prop registry (no duplicate `STYLE_PROP` map)

Use the generated registry from `style_prop.ts` only:

```typescript
import {
  LvStylePropKindMap,
  NATIVE_STYLE_PROP_INTM as NATIVE_STYLE,
  type NativeStylePropIntmKey,
} from "../style_prop";
import { StylePropKeyPack } from "../style_prop_utils";
```

- `NATIVE_STYLE` - short import alias for `NATIVE_STYLE_PROP_INTM`.
- Pipes use `NATIVE_STYLE["background-color"]`, etc.
- Kinds from `LvStylePropKindMap[NATIVE_STYLE[...]]`.

Codegen (`lv_conf_gen.py` + `cpp_lv_symbol_mapping.json`) remains the single source for cpp-key -> `LvStyleProp` mapping.

---

## `style/prop.ts` (new)

| Piece | Role |
|--------|------|
| `StylePropBatchBuilder` | Mutable batch: resizable `Uint32Array` keys + `values[]` + count |
| `createStyleBatch()` | `ArrayBuffer(0, { maxByteLength: 512 * 4 })` + empty `Uint32Array` |
| `StyleTransformResult` | `{ batch: StylePropBatchBuilder; transition?: NativeStylePropTransition }` |
| `appendProp(batch, propId, value)` | `StylePropKeyPack(propId, LvStylePropKindMap[propId])` + push value |
| `Process*Prop` helpers | `ProcessPxProp`, `ProcessColorProp`, `ProcessCssProp`, ... (`LvStylePropId`) |
| `toNativeStyleBatch(batch)` | `{ keys: batch.keys.slice(0, count), values }` - slice only, no dedupe |

---

## `style/index.ts`

```typescript
const nativeStyle: StyleTransformResult = {
  batch: createStyleBatch(),
  transition: undefined,
};
StyleSheet.transform(nativeStyle, mergedStyle, compName);
comp.nativeSetStyle(
  {
    batch: toNativeStyleBatch(nativeStyle.batch),
    transition: nativeStyle.transition,
  },
  styleType,
  isInit,
);
```

Fixed `StylePipelineList` inside `StyleSheet.transform` (same pipe order as today).

---

## `style/pipe/*.ts`

```typescript
import { NATIVE_STYLE_PROP_INTM as NATIVE_STYLE } from "../../style_prop";
import { ProcessColorProp } from "../prop";

export function BackgroundStyle(style: BackgroundStyleType, result: StyleTransformResult) {
  ProcessColorProp(result.batch, NATIVE_STYLE["background-color"], style["background-color"]);
}
```

`transition` stays on `StyleTransformResult`, not in batch keys.

---

## Cleanup

| Remove | Reason |
|--------|--------|
| `BuildNativeStyleBatch` in `style_prop_utils.ts` | Batch built during transform |
| `style/batch.ts` | Already removed |
| TS-side batch compact/dedupe | C++ overwrites on apply |
| String-key `result` for native props | Pipes write batch directly |

| Keep | Reason |
|------|--------|
| `NATIVE_STYLE_PROP_INTM` | Codegen registry; import as `NATIVE_STYLE` |
| `StylePropKeyPack` in `style_prop_utils.ts` | Packing at append time |
| `LvStylePropKindMap` | Kind for `StylePropKeyPack` |

---

## `gen:all`

1. `python scripts/lv_conf_gen.py` (or `--check`)
2. `tsc -p src/render/react/core --noEmit` (full strict core - not `tsconfig.codegen.json` only)
3. `normalize_markdown.py`

Update `scripts/codegen.py` when core strict passes.

---

## Suggested PR order

1. **`core/tsconfig.json`** - set `strict: true`; fix non-`style` core files (`helpers.ts`, etc.) so baseline is green or documented exclusions are minimal.
2. **`prop.ts` + `index.ts`** - batch builder, transform rewrite, remove `BuildNativeStyleBatch`.
3. **Pipes** - migrate to `NATIVE_STYLE` + `Process*Prop`; each pipe PR should reduce `tsc` errors.
4. **`style_type.ts` + `post.ts`** - tighten `StyleProps` for remaining strict errors.
5. **`gen:all`** - switch typecheck step to full `typecheck:react`; drop codegen-only tsconfig from CI path.

---

## Risks

- **Duplicate props in batch:** harmless - C++ applies in order; last `lv_style_set_prop` wins.
- **Strict + large pipe rewrite:** combine in same PR series to avoid typing `result` twice (old Record path then batch path).
- **Unregistered props** (e.g. `LV_STYLE_FLEX_GROW`): ids from runtime `lv_conf`; fake literal types in `LvStyleProp` are TS-only.
- **Scope:** migrate pipes incrementally; keep `setStyle` working after each step.
