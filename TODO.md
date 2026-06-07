# TODO

Work tracked here is **outside** the [Style System Refactor](Style-System-Refactor) plan unless explicitly pulled in.

Canonical path in the main repo: **`doc/wiki/TODO.md`** (this file; edit here and push from `doc/wiki/`).

## Transition timing functions (numeric wire)

**Status:** Not started

**Goal:** Single source of truth for easing names; pass a numeric index on transition wire slot 3 instead of a string.

**Steps:**

1. **Manifest** - add `transition_timing_functions` to `scripts/style_prop_manifest.json` (same seven names as today: `linear`, `ease-in`, `ease-out`, `ease-in-out`, `overshoot`, `bounce`, `step`).
2. **Codegen** - extend `scripts/style_prop_gen.py` to emit in `lv_style_prop.ts`:
   - `TRANSITION_TIMING_FUNCTIONS`
   - `TRANSITION_TIMING_FUNC` (or equivalent name -> index map)
   - `ResolveTransitionTimingFunction(name?)` (generated helper)
3. **TypeScript** - `trans.ts` imports generated resolver; drop local `timing_function` list; `result.transition` slot 3 becomes `number` (index).
4. **C++** - `comp.cpp` / `CompSetTransition`: read slot 3 with `JS_ToInt32`; bounds-checked static path table matching manifest order. During migration, optionally accept string or number until all callers emit indices.
5. **Follow-up (optional)** - align indices with `animate.cpp` / `EAnimateEasingFunc`.

**Today (interim):** `trans.ts` keeps string slot 3, local name list, `console.warn` + `linear` fallback.

**User-facing CSS:** stays string-based (`transition-timing-function: ease-in`); only the native wire format changes.

**Docs:** update `doc/style/transition.md` when slot 3 is numeric (wire format note only).

## Unknown style object keys (global registry)

**Status:** Not started

**Goal:** Dev hints when a top-level style object key is not in the manifest registry (typos, removed keys, e.g. `background-colr`, `widht`).

**Today:** Unknown keys are silently ignored by pipes. **`transition-property`** token typos/unknowns are handled in **`ResolveTransitionProperties`** (plan done). Top-level style keys have no dev feedback.

**Distinction from [Per-component style applicability](#per-component-style-applicability):** this checks the **global** registry; per-component checks whether a **valid** key is meaningless on a given widget type.

**Steps:**

1. **Manifest** - optional `style_input_keys` for pipe-only inputs not listed as `props[].css` (e.g. `grid-template-columns`, `grid-child`, `justify-self`, `align-self`, grid child position/span keys).
2. **Codegen** - emit **`STYLE_INPUT_KEYS`** (`Set`) from manifest `props[].css` + `style_input_keys`.
3. **Wire** - early scan in **`StyleSheet.transform`**; **`console.warn`** per unknown key (dev only).
4. **Follow-up** - unify hint formatting with per-component helpers when those land.

**Reference:** reverted prototype in main-repo commit `cf4f385` (reverted by `cfceebc`).

## Per-component style applicability

**Status:** Not started

**Goal:** Dev hints when a globally valid style or transition key is meaningless on a given widget type.

**Examples:** `arc-color` on `Button`, `flex-flow` on plain `Image`, `chart-zoom` on `Text`.

**Today:** The pipeline accepts all keys; LVGL may ignore them with no dev feedback. **`StyleSheet.transform(style, compName)`** already passes **`compName`** to pipes; hint helpers do not use it yet.

**Transition resolver (done in plan):** typo and unknown token hints inline in **`ResolveTransitionProperties`**. Removed wrong model: style-object presence / **`indirectStyleKey`** / **`HintTransitionPropNotInStyle`**.

**Steps:**

1. **Manifest** - per-component allowlists for applicable style and transition keys.
2. **Codegen** - **`COMPONENT_STYLE_KEYS`** / **`COMPONENT_TRANSITION_TOKENS`**.
3. **Helpers** - **`HintInapplicableStyleKey`**, **`HintInapplicableTransitionProp`** (return hint strings; callers print).
4. **Wire** - **`StyleSheet.transform`**; optional **`ResolveTransitionProperties(style, compName?)`** when transition hints need component context.
5. **Audit** - LVGL part usage, pipe routing, and [Bridge & Component Alignment Plan](Bridge-&-Component-Alignment-Plan).
6. **Rollout** - dev hints only until validated on real widgets.
