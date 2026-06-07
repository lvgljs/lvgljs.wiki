# Transition-property to schema property mapping plan

Branch: `develop/style_gen`

## Architecture (target)

**All configuration lives in the manifest:** `scripts/style-schema.json`.

Codegen scripts (`transition_property_bindings.py`, `style_transition_gen.py`, etc.) are **temporary** and will be removed. Do not add new hardcoded tables or alias lists in Python. Mapping batches below are **manifest edits only** (properties, `TransitionPropertyToken.oneOf`, `x-lv-style-prop`, `x-lv-style-prop-manual`, `x-transition-property-unmatched`).

**Manifest root keys** (in `style-schema.json`):

| Key | Purpose |
|---|---|
| `x-lvgl-style-compare-versions` | Extra LVGL refs for legacy trans.ts base-id review |
| `x-lv-style-symbol-aliases` | LVGL release rename map |
| `x-force-manual-property-keys` | Bootstrap: keys forced to `x-manual: true` |
| `x-schema-root-key-order` | Stable top-level key order when writing `style-schema.json` |
| `$defs.TransitionPropertyToken.oneOf` | Matched tokens, symbols, origins |
| `$defs.TransitionPropertyToken.x-transition-property-unmatched` | Legacy unmatched + descriptions |
| `properties.*.x-lv-style-prop-manual` | Extra symbols merged on regen |

Scripts read the manifest only (no `TRANSITION_PROPERTY_BINDINGS` or alias dicts in Python).

**Manifest-only manual symbols:** pre-existing properties that need extra LV symbols without changing `x-manual` declare **`x-lv-style-prop-manual`** (array). Regen merges those into `x-lv-style-prop`; bootstrap preserves the field. Do not flip `x-manual` for this.

---

Goal: refactor **transition-property token -> schema property** mapping to use **only list-based rules** on `x-lv-style-prop` arrays (no manual override alias tables). Add **manual schema properties** for unwired LVGL slots. Clear all **`origin: "none"`** tokens except intentional legacy unmatched entries.

Related code:

| File | Role |
|---|---|
| `scripts/style-schema.json` | **Manifest** - properties, tokens, origins, manual symbol lists |
| `scripts/transition_property_bindings.py` | Origin logic, cpp scan (**to be removed**; no new config here) |
| `scripts/style_schema_json.py` | Bootstrap merge; reads `x-force-manual-property-keys` from manifest |
| `scripts/style-catalog.json` | Key catalog (must stay in sync) |
| `src/render/react/core/style/transition-property.ts` | Generated token -> lv_conf map |
| `src/render/react/core/style/pipe/trans.ts` | Legacy transition id map (runtime) |
| `src/render/native/core/style/style.cpp` | StyleManager; `CompSetTransition` for `transition` wire only |

Regen after schema edits:

```powershell
python scripts/style_transition_gen.py --update-schema
yarn run gen:all:check
```

See also: [Transition property tokens with `origin: none`](Transition-Property-Origin-None.md) (stale vocabulary - see inconsistencies below), [Style System Refactor](Style-System-Refactor.md).

---

## Origin rules

For each `TransitionPropertyToken` with symbol `S`, collect schema **property keys** whose `x-lv-style-prop` list contains `S`, pick **alias** (`token` if among those keys, else first sorted key), then:

| Condition | Origin |
|---|---|
| no matching property key | `none` |
| matched property `(x-lv-style-prop + x-lv-style-prop-manual).length > 1` | `component` |
| alias = token | `direct` |
| alias != token | `fallback` |

**Removed:** `TRANSITION_PROPERTY_COMPONENT_ALIASES`, `TRANSITION_PROPERTY_STYLE_AUTO_ALIASES`, `TRANSITION_PROPERTY_STYLE_POSSIBLE_ALIASES`, `TRANSITION_PROPERTY_CUSTOM_ALIASES`.

**Codegen behavior (interim, until scripts removed):**

- `apply_style_property_lv_style_props()` merges **`x-lv-style-prop-manual`** into **`x-lv-style-prop`** when present; does not change **`x-manual`**.
- `x-manual: true` properties: regen skips overwriting hand-written **`x-lv-style-prop`** (manifest-only keys: `align`, `transition`, etc.).
- Style scanner includes `src/render/native/core/style/**/*.cpp` (e.g. `font/font.cpp`) so `font-size` -> `LV_STYLE_TEXT_FONT` works.

---

## Virtual author keys (like `align`)

Some transition tokens map to **virtual** lvgljs surfaces: not a flat StyleManager key with the same name as the token.

| Author key | Author API | Transition bridge | Mechanism |
|---|---|---|---|
| `align` | React prop `align` -> `lv_obj_align` | token `align` | manifest: repeat `LV_STYLE_ALIGN` |
| `transition` | `trans.ts` tuple -> `setTransition` | token `transition` | manifest: repeat `LV_STYLE_TRANSITION` |
| `transform` | CSS string -> batch keys in `trans.ts` | tokens `translate-x`, `transform-scale`, ... | **manual multi-slot** on `transform` (Batch 4) |
| `transform-origin` | Image only -> `img-origin` / pivot | (no lv_style token) | pivot tokens stay unmatched |

Catalog entry (`style-catalog.json`): `transform` uses `internalWire: "batch transform props"`.

**Do not** add six token-named properties (`translate-x`, etc.) as **direct** keys unless you also expose them as top-level setStyle keys. Wire keys in `style.cpp` are `translateX`, `scale`, `transform-width`, not LVGL token spellings.

---

## Mechanism legend

| Mechanism | Meaning |
|---|---|
| **auto** | Wired (`style.cpp` + pipe); scanner fills `x-lv-style-prop` |
| **manual-direct** | New `x-manual` property, same name as token, one symbol |
| **manual-multi-slot** | Property **`x-lv-style-prop`** length > 1 (via **`x-lv-style-prop-manual`** on pipe keys, or hand-written list on `x-manual` keys) |
| **manifest-repeat** | Repeat symbol in `x-lv-style-prop` so length > 1 (virtual comp keys: `align`, `transition`) |
| **keep-none** | Unmatched legacy / non-`lv_style_prop_t` |

**Important:** On auto-scanned pipe keys, add extra symbols via **`x-lv-style-prop-manual`**, not by toggling **`x-manual`**. Manifest-only keys (`align`, `transition`, `background-grad`, ?) keep **`x-manual: true`** and hand-written **`x-lv-style-prop`**.

---

## Already done

| Token | Origin | Alias | Mechanism |
|---|---|---|---|
| `width` ... `top` | direct | same | auto |
| `border-radius`, paddings, borders, outlines, shadows, lines, arc-* (wired), text-* (wired) | direct / fallback | (see schema) | auto |
| `padding-row` | fallback | `row-spacing` | auto |
| `padding-column` | fallback | `column-spacing` | auto |
| `background-grad-dir` | fallback | `background-grad-color-dir` | auto |
| `shadow-ofs-x` | fallback | `shadow-offset-x` | auto |
| `shadow-ofs-y` | fallback | `shadow-offset-y` | auto |
| `img-recolor` | fallback | `recolor` | auto |
| `img-recolor-opacity` | fallback | `recolor-opacity` | auto |
| `animate-time` | fallback | `style-transition-time` | auto |
| `align` | component | `align` | manifest-repeat |
| `transition` | component | `transition` | manifest-repeat |
| `background-opacity` | component | `background-opacity` | manual multi-slot (`BG_OPA` + `BG_IMG_OPA`) - **pending manifest** (`x-lv-style-prop-manual`) |
| `background-image-opacity` | component | `background-opacity` | same multi-slot key - **pending** |
| `opacity` | component | `opacity` | auto multi-slot today (`OPA` + `IMG_OPA`) |
| `img-opacity` | component | `opacity` | same (not fallback - fix older docs) |
| `background-main-stop` | direct | `background-main-stop` | manual-direct |
| `background-grad-stop` | direct | `background-grad-stop` | manual-direct |
| `background-grad` | direct | `background-grad` | manual-direct |
| `background-image-recolor` | fallback | `background-recolor` | manual single-slot |
| `background-image-recolor-opacity` | fallback | `background-recolor-opacity` | manual single-slot |
| `boder-post` | fallback | `border-post` | manual (LVGL token typo != author key) |
| `font-size` | direct | `font-size` | auto via font.cpp scan + pipe |

`x-force-manual-property-keys`: `align`, `background-grad`, `background-grad-stop`, `background-main-stop`, `background-recolor`, `background-recolor-opacity`, `border-post`, `transition`.

---

## Planned changes

Clear all **matched** `origin: "none"` tokens (**19** in schema today). After completion, only **4 unmatched legacy** tokens remain `none`.

### Batch 1 - manual-multi-slot (opacity family) - partial

| Token | Origin | Alias | Status | Schema change |
|---|---|---|---|---|
| `background-image-opacity` | component | `background-opacity` | **done** | (see above) |
| `background-opacity` | component | `background-opacity` | **done** | |
| `line-opacity` | component | `opacity` | pending | extend `opacity` via **`x-lv-style-prop-manual`**: + `LV_STYLE_LINE_OPA` |
| `text-opacity` | component | `opacity` | pending | + `LV_STYLE_TEXT_OPA` |
| `color-filter-opacity` | component | `opacity` | pending | + `LV_STYLE_COLOR_FILTER_OPA` |

Target `opacity.x-lv-style-prop`: `OPA`, `IMG_OPA`, `LINE_OPA`, `TEXT_OPA`, `COLOR_FILTER_OPA` (5 symbols).

### Batch 2 - background image family (virtual / multi-slot)

| Token | Origin | Alias | Schema change |
|---|---|---|---|
| `background-image` | direct | `background-image` | Manual **`x-lv-style-prop-manual`**: `BG_IMG_SRC` only (post.ts; not style.cpp scan) |
| `background-image-tiled` | direct | `background-image-tiled` | **manual-direct** boolean (`LV_STYLE_BG_IMG_TILED`); not grouped on `background-image` |
| `arc-image` | component | `arc-image` | Manual list on `arc-image`; second symbol TBD if only `ARC_IMG_SRC` exists today |

**Note:** `background-image-tiled` is a bool slot - separate property, not a component of `background-image`.

### Batch 3 - manual-direct (schema-only, no pipe)

One symbol, token name = property name, `x-manual: true`, catalog + manifest list if needed.

| Token | Property key | LVGL symbol |
|---|---|---|
| `base-dir` | `base-dir` | `LV_STYLE_BASE_DIR` |
| `clip-corner` | `clip-corner` | `LV_STYLE_CLIP_CORNER` |
| `background-dither-mode` | `background-dither-mode` | `LV_STYLE_BG_DITHER_MODE` |
| `line-dash-width` | `line-dash-width` | `LV_STYLE_LINE_DASH_WIDTH` |
| `line-dash-gap` | `line-dash-gap` | `LV_STYLE_LINE_DASH_GAP` |
| `color-filter-dsc` | `color-filter-dsc` | `LV_STYLE_COLOR_FILTER_DSC` |
| `animate-speed` | `animate-speed` | `LV_STYLE_ANIM_SPEED` |
| `blend-mode` | `blend-mode` | `LV_STYLE_BLEND_MODE` |

**Alternative (not in plan):** `line-dash-*` as **component** of `line-width` via multi-slot (line family). Not wired in `style.cpp` or `line.ts` either way.

All become **`direct`** unless moved to a multi-slot parent.

### Batch 4 - virtual `transform` multi-slot (not per-token direct)

Extend existing **`transform`** property (CSS shorthand, `x-internalWire: "batch transform props"`):

```json
"transform": {
  "x-manual": false,
  "x-lv-style-prop-manual": [
    "LV_STYLE_TRANSFORM_WIDTH",
    "LV_STYLE_TRANSFORM_HEIGHT",
    "LV_STYLE_TRANSLATE_X",
    "LV_STYLE_TRANSLATE_Y",
    "LV_STYLE_TRANSFORM_ZOOM",
    "LV_STYLE_TRANSFORM_ANGLE"
  ]
}
```

Bootstrap preserves **`x-lv-style-prop-manual`** on pipe keys; do not set **`x-manual: true`** for transform.

| Transition token | Origin | Alias | style.cpp batch key (author path) |
|---|---|---|---|
| `transform-width` | component | `transform` | `transform-width` |
| `transform-height` | component | `transform` | `transform-height` |
| `translate-x` | component | `transform` | `translateX` |
| `translate-y` | component | `transform` | `translateY` |
| `transform-scale` | component | `transform` | `scale` / `img-scale` (Image) |
| `transform-rotate` | component | `transform` | `rotate` / `img-rotate` (Image) |

**Note:** Image scale/rotate use **object APIs** at runtime; transition tokens still name **style slots** (`TRANSFORM_ZOOM` / `ANGLE`). Document in schema description.

**Do not** add token-named direct properties for Batch 4.

---

## Stay `none` forever (4 unmatched legacy)

| Token | Why |
|---|---|
| `display` | Not animatable `lv_style_prop_t`; legacy trans.ts id wrong |
| `animate` | Not a transition slot; use `animate-time` / `animate-speed` |
| `transform-pivot-x` | Not `lv_style_prop_t`; use `transform-origin` -> `img-origin` |
| `transform-pivot-y` | Same as pivot-x |

---

## Expected end state

| Origin | Matched `none` before | After |
|---|---|---|
| `none` (matched) | 19 | **0** |
| `none` (unmatched legacy) | 4 | **4** |
| `direct` | ~55 | +8 Batch 3 (if `background-image-tiled` moves to Batch 2) |
| `fallback` | ~12 | single-slot renames only |
| `component` | 4 today | +opacity extend, +bg image family, +transform virtual, +arc-image |

---

## Implementation order

1. Batch 1 (finish `opacity` extend) - partial done
2. Batch 4 (`transform` virtual multi-slot)
3. Batch 2 (`background-image` + `arc-image` multi-slot; fold in `background-image-tiled`)
4. Batch 3 (remaining manual-direct)
5. Regen + verify only **4** unmatched `none` remain

After each batch: `style_transition_gen.py --update-schema` + `yarn run gen:all:check`.

---

## Plan inconsistencies and open decisions

Audit of this document vs schema/code (fix or decide):

| Issue | Detail | Action |
|---|---|---|
| **Stale sibling wiki** | [Transition-Property-Origin-None.md](Transition-Property-Origin-None.md) uses old origins (`detected`, `custom`, `possible_alias`) | Update or deprecate that page |
| **`img-opacity` origin** | Was documented as fallback; `opacity` already has 2 symbols -> **component** in live schema | Fixed in "Already done" above |
| **Batch 1 checklist wording** | Said "fallbacks"; Batch 1 is **component** | Fixed in checklist |
| **Matched `none` count** | Plan said ~20; schema has **19** matched + 4 unmatched | Fixed counts |
| **`background-image-tiled` duplication** | Listed in Batch 3 and logically belongs with `background-image` | Move to Batch 2; drop from Batch 3 |
| **Batch 2 second symbol** | `background-image` property has **no** `x-lv-style-prop` today | Must hand-write manual list; pick symbols explicitly |
| **`arc-image` second symbol** | Only `LV_STYLE_ARC_IMG_SRC` obvious | Repeat symbol in manifest or add a second related symbol |
| **Line dash tokens** | Batch 3 direct vs `line-width` multi-slot | Decide before implement; not wired in cpp either way |
| **Recolor tokens** | Separate manual keys -> **fallback**, not grouped on `background-opacity` | Intentional (author keys `background-recolor*`) |
| **Transform Image fork** | `transform-scale` token = style slot; Image runtime may use `img-scale` | Document in `transform` property description only |
| **`transform-origin`** | Author key exists; no transition token | Out of scope for token mapping |
| **Origin rule order** | Four conditions: none, then `(x-lv-style-prop + x-lv-style-prop-manual).length > 1`, then alias = token, else fallback | Matches `transition_property_bindings.py` |

---

## Pitfalls

- **`direct` requires token name = property key**; `boder-post` -> `border-post` is **fallback**.
- Component = matched property **`(x-lv-style-prop + x-lv-style-prop-manual).length > 1`** (condition 2).
- Manual multi-slot on pipe keys: use **`x-lv-style-prop-manual`** in manifest; do not change **`x-manual`**.
- Virtual keys (`transform`, `align`) still need transition symbols listed for token mapping; shorthand alone is not enough.

---

## Optional future work

- Wire Batch 3 keys in pipe/cpp for runtime setStyle.
- Switch `trans.ts` to generated `transition-property.ts`.
- Normalize batch keys (`translateX` vs `translate-x`).
- Update [Transition-Property-Origin-None.md](Transition-Property-Origin-None.md).

---

## Checklist

- [ ] Batch 1 partial - `background-opacity` / `background-image-opacity` (manifest `x-lv-style-prop-manual`)
- [ ] Batch 1 - extend `opacity` (line/text/color-filter opa)
- [ ] Batch 4 - virtual `transform` multi-slot (+ manifest manual list)
- [ ] Batch 2 - `background-image` (+ `background-image-tiled`), `arc-image`
- [ ] Batch 3 - 8 manual-direct properties (after Batch 2 fold)
- [ ] Regen + `gen:all:check` green
- [ ] Confirm exactly 4 unmatched `origin: "none"` tokens remain
- [ ] Reconcile [Transition-Property-Origin-None.md](Transition-Property-Origin-None.md)
