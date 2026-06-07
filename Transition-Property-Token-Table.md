# Transition property token table

Generated from `scripts/style-schema.json` (`$defs.TransitionPropertyToken.oneOf`).
Regenerate with:

```powershell
python scripts/transition_property_token_table.py
yarn run gen:all
```

## Column legend

| Column | Meaning |
|---|---|
| Token | CSS `transition-property` token (LVGL legacy spelling where applicable) |
| LV symbol | Bound `LV_STYLE_*` constant (short name) |
| Origin | `x-style-property.origin` (`none`, `direct`, `fallback`, `component`) |
| Alias | Author `LvgljsStyleProps` key |
| Manual | `properties[alias].x-manual` (`yes` = schema-only / virtual comp key) |
| Source | `properties[alias].x-lv-style-prop-source` (`style.cpp`, `post.ts`, `trans.ts`, `manual`) |
| Slots (n) | `len(x-lv-style-prop + x-lv-style-prop-manual)` on alias |
| Slot symbols | Combined manifest symbol lists on alias |

**Matched tokens:** 80 | **Origins:** direct 52, component 15, fallback 13 | **Manual alias yes:** 17

## Matched tokens

| # | Token | LV symbol | Origin | Alias | Manual | Source | Slots (n) | Slot symbols |
|---:|---|---|---|---|---|---|---:|---|
| 1 | `width` | `WIDTH` | direct | `width` | no | style.cpp | 1 | WIDTH |
| 2 | `min-width` | `MIN_WIDTH` | direct | `min-width` | no | style.cpp | 1 | MIN_WIDTH |
| 3 | `max-width` | `MAX_WIDTH` | direct | `max-width` | no | style.cpp | 1 | MAX_WIDTH |
| 4 | `height` | `HEIGHT` | direct | `height` | no | style.cpp | 1 | HEIGHT |
| 5 | `min-height` | `MIN_HEIGHT` | direct | `min-height` | no | style.cpp | 1 | MIN_HEIGHT |
| 6 | `max-height` | `MAX_HEIGHT` | direct | `max-height` | no | style.cpp | 1 | MAX_HEIGHT |
| 7 | `left` | `X` | direct | `left` | no | style.cpp | 1 | X |
| 8 | `top` | `Y` | direct | `top` | no | style.cpp | 1 | Y |
| 9 | `align` | `ALIGN` | component | `align` | yes | manual | 2 | ALIGN, ALIGN |
| 10 | `border-radius` | `RADIUS` | direct | `border-radius` | no | style.cpp | 1 | RADIUS |
| 11 | `padding-top` | `PAD_TOP` | direct | `padding-top` | no | style.cpp | 1 | PAD_TOP |
| 12 | `padding-bottom` | `PAD_BOTTOM` | direct | `padding-bottom` | no | style.cpp | 1 | PAD_BOTTOM |
| 13 | `padding-left` | `PAD_LEFT` | direct | `padding-left` | no | style.cpp | 1 | PAD_LEFT |
| 14 | `padding-right` | `PAD_RIGHT` | direct | `padding-right` | no | style.cpp | 1 | PAD_RIGHT |
| 15 | `padding-row` | `PAD_ROW` | fallback | `row-spacing` | no | style.cpp | 1 | PAD_ROW |
| 16 | `padding-column` | `PAD_COLUMN` | fallback | `column-spacing` | no | style.cpp | 1 | PAD_COLUMN |
| 17 | `base-dir` | `BASE_DIR` | direct | `base-dir` | yes | manual | 1 | BASE_DIR |
| 18 | `clip-corner` | `CLIP_CORNER` | direct | `clip-corner` | yes | manual | 1 | CLIP_CORNER |
| 19 | `background-color` | `BG_COLOR` | direct | `background-color` | no | style.cpp | 1 | BG_COLOR |
| 20 | `background-opacity` | `BG_OPA` | component | `background-opacity` | no | style.cpp | 2 | BG_OPA, BG_IMG_OPA |
| 21 | `background-grad-color` | `BG_GRAD_COLOR` | direct | `background-grad-color` | no | style.cpp | 1 | BG_GRAD_COLOR |
| 22 | `background-grad-dir` | `BG_GRAD_DIR` | fallback | `background-grad-color-dir` | no | style.cpp | 1 | BG_GRAD_DIR |
| 23 | `background-main-stop` | `BG_MAIN_STOP` | direct | `background-main-stop` | yes | manual | 1 | BG_MAIN_STOP |
| 24 | `background-grad-stop` | `BG_GRAD_STOP` | direct | `background-grad-stop` | yes | manual | 1 | BG_GRAD_STOP |
| 25 | `background-grad` | `BG_GRAD` | direct | `background-grad` | yes | manual | 1 | BG_GRAD |
| 26 | `background-dither-mode` | `BG_DITHER_MODE` | direct | `background-dither-mode` | yes | manual | 1 | BG_DITHER_MODE |
| 27 | `background-image` | `BG_IMG_SRC` | direct | `background-image` | no | post.ts | 1 | BG_IMG_SRC |
| 28 | `background-image-opacity` | `BG_IMG_OPA` | component | `background-opacity` | no | style.cpp | 2 | BG_OPA, BG_IMG_OPA |
| 29 | `background-image-recolor` | `BG_IMG_RECOLOR` | fallback | `background-recolor` | yes | manual | 1 | BG_IMG_RECOLOR |
| 30 | `background-image-recolor-opacity` | `BG_IMG_RECOLOR_OPA` | fallback | `background-recolor-opacity` | yes | manual | 1 | BG_IMG_RECOLOR_OPA |
| 31 | `background-image-tiled` | `BG_IMG_TILED` | direct | `background-image-tiled` | yes | manual | 1 | BG_IMG_TILED |
| 32 | `border-color` | `BORDER_COLOR` | direct | `border-color` | no | style.cpp | 1 | BORDER_COLOR |
| 33 | `border-opacity` | `BORDER_OPA` | direct | `border-opacity` | no | style.cpp | 1 | BORDER_OPA |
| 34 | `border-width` | `BORDER_WIDTH` | direct | `border-width` | no | style.cpp | 1 | BORDER_WIDTH |
| 35 | `border-side` | `BORDER_SIDE` | direct | `border-side` | no | style.cpp | 1 | BORDER_SIDE |
| 36 | `boder-post` | `BORDER_POST` | fallback | `border-post` | yes | manual | 1 | BORDER_POST |
| 37 | `outline-width` | `OUTLINE_WIDTH` | direct | `outline-width` | no | style.cpp | 1 | OUTLINE_WIDTH |
| 38 | `outline-color` | `OUTLINE_COLOR` | direct | `outline-color` | no | style.cpp | 1 | OUTLINE_COLOR |
| 39 | `outline-opacity` | `OUTLINE_OPA` | direct | `outline-opacity` | no | style.cpp | 1 | OUTLINE_OPA |
| 40 | `outline-padding` | `OUTLINE_PAD` | direct | `outline-padding` | no | style.cpp | 1 | OUTLINE_PAD |
| 41 | `shadow-width` | `SHADOW_WIDTH` | direct | `shadow-width` | no | style.cpp | 1 | SHADOW_WIDTH |
| 42 | `shadow-ofs-x` | `SHADOW_OFS_X` | fallback | `shadow-offset-x` | no | style.cpp | 1 | SHADOW_OFS_X |
| 43 | `shadow-ofs-y` | `SHADOW_OFS_Y` | fallback | `shadow-offset-y` | no | style.cpp | 1 | SHADOW_OFS_Y |
| 44 | `shadow-spread` | `SHADOW_SPREAD` | direct | `shadow-spread` | no | style.cpp | 1 | SHADOW_SPREAD |
| 45 | `shadow-color` | `SHADOW_COLOR` | direct | `shadow-color` | no | style.cpp | 1 | SHADOW_COLOR |
| 46 | `shadow-opacity` | `SHADOW_OPA` | direct | `shadow-opacity` | no | style.cpp | 1 | SHADOW_OPA |
| 47 | `img-opacity` | `IMG_OPA` | component | `opacity` | no | style.cpp | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA |
| 48 | `img-recolor` | `IMG_RECOLOR` | fallback | `recolor` | no | style.cpp | 1 | IMG_RECOLOR |
| 49 | `img-recolor-opacity` | `IMG_RECOLOR_OPA` | fallback | `recolor-opacity` | no | style.cpp | 1 | IMG_RECOLOR_OPA |
| 50 | `line-width` | `LINE_WIDTH` | direct | `line-width` | no | style.cpp | 1 | LINE_WIDTH |
| 51 | `line-dash-width` | `LINE_DASH_WIDTH` | direct | `line-dash-width` | yes | manual | 1 | LINE_DASH_WIDTH |
| 52 | `line-dash-gap` | `LINE_DASH_GAP` | direct | `line-dash-gap` | yes | manual | 1 | LINE_DASH_GAP |
| 53 | `line-rounded` | `LINE_ROUNDED` | direct | `line-rounded` | no | style.cpp | 1 | LINE_ROUNDED |
| 54 | `line-color` | `LINE_COLOR` | direct | `line-color` | no | style.cpp | 1 | LINE_COLOR |
| 55 | `line-opacity` | `LINE_OPA` | component | `opacity` | no | style.cpp | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA |
| 56 | `arc-width` | `ARC_WIDTH` | direct | `arc-width` | no | style.cpp | 1 | ARC_WIDTH |
| 57 | `arc-rounded` | `ARC_ROUNDED` | direct | `arc-rounded` | no | style.cpp | 1 | ARC_ROUNDED |
| 58 | `arc-color` | `ARC_COLOR` | direct | `arc-color` | no | style.cpp | 1 | ARC_COLOR |
| 59 | `arc-opacity` | `ARC_OPA` | direct | `arc-opacity` | no | style.cpp | 1 | ARC_OPA |
| 60 | `arc-image` | `ARC_IMG_SRC` | direct | `arc-image` | no | post.ts | 1 | ARC_IMG_SRC |
| 61 | `text-color` | `TEXT_COLOR` | direct | `text-color` | no | style.cpp | 1 | TEXT_COLOR |
| 62 | `text-opacity` | `TEXT_OPA` | component | `opacity` | no | style.cpp | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA |
| 63 | `font-size` | `TEXT_FONT` | direct | `font-size` | no | style.cpp | 1 | TEXT_FONT |
| 64 | `letter-spacing` | `TEXT_LETTER_SPACE` | direct | `letter-spacing` | no | style.cpp | 1 | TEXT_LETTER_SPACE |
| 65 | `line-height` | `TEXT_LINE_SPACE` | fallback | `line-spacing` | no | style.cpp | 1 | TEXT_LINE_SPACE |
| 66 | `text-decor` | `TEXT_DECOR` | fallback | `text-decoration` | no | style.cpp | 1 | TEXT_DECOR |
| 67 | `text-align` | `TEXT_ALIGN` | direct | `text-align` | no | style.cpp | 1 | TEXT_ALIGN |
| 68 | `opacity` | `OPA` | component | `opacity` | no | style.cpp | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA |
| 69 | `color-filter-dsc` | `COLOR_FILTER_DSC` | direct | `color-filter-dsc` | yes | manual | 1 | COLOR_FILTER_DSC |
| 70 | `color-filter-opacity` | `COLOR_FILTER_OPA` | component | `opacity` | no | style.cpp | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA |
| 71 | `animate-time` | `ANIM_TIME` | fallback | `style-transition-time` | no | style.cpp | 1 | ANIM_TIME |
| 72 | `animate-speed` | `ANIM_SPEED` | direct | `animate-speed` | yes | manual | 1 | ANIM_SPEED |
| 73 | `transition` | `TRANSITION` | component | `transition` | yes | manual | 2 | TRANSITION, TRANSITION |
| 74 | `blend-mode` | `BLEND_MODE` | direct | `blend-mode` | yes | manual | 1 | BLEND_MODE |
| 75 | `transform-width` | `TRANSFORM_WIDTH` | component | `transform` | no | trans.ts | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) |
| 76 | `transform-height` | `TRANSFORM_HEIGHT` | component | `transform` | no | trans.ts | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) |
| 77 | `translate-x` | `TRANSLATE_X` | component | `transform` | no | trans.ts | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) |
| 78 | `translate-y` | `TRANSLATE_Y` | component | `transform` | no | trans.ts | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) |
| 79 | `transform-scale` | `TRANSFORM_ZOOM` | component | `transform` | no | trans.ts | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) |
| 80 | `transform-rotate` | `TRANSFORM_ANGLE` | component | `transform` | no | trans.ts | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) |

## Unmatched legacy tokens (intentional `none`)

| Token | Notes |
|---|---|
| `display` | Not animatable `lv_style_prop_t` |
| `animate` | Not a style slot; use `animate-time` / `animate-speed` |
| `transform-pivot-x` | Not `lv_style_prop_t`; use `transform-origin` |
| `transform-pivot-y` | Same as pivot-x |

## Notes

- **Manual yes** on a **component** row: virtual comp keys (`align`, `transition`) with hand-written `x-lv-style-prop`.
- **Manual no** on **component** rows: multi-slot keys with `x-lv-style-prop-manual` extras (`opacity`, `background-opacity`) or auto-scanned virtual keys (`transform`).
- **Manual no** on **direct** rows with `x-lv-style-prop-source: post.ts`: `background-image`, `arc-image` (post.ts -> comp.setXxx -> lv_style_set_*).
- **Manual yes** on **direct** rows: Batch 3 schema-only keys (not wired in pipe/cpp yet).

See also: [Transition-Property-Mapping-Plan.md](Transition-Property-Mapping-Plan.md).
