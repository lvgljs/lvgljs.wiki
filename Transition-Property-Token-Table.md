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
| Slots (n) | `len(x-lv-style-prop + x-lv-style-prop-manual)` on alias |
| Slot symbols | Combined manifest symbol lists on alias |
| Source | `properties[alias].x-lv-style-prop-source` (`style.cpp`, `post.ts`, `trans.ts`, `manual`) |

**Matched tokens:** 80 | **Auto alias:** 63 | **Manual alias:** 17 | **Origins:** direct 51, component 15, fallback 14

## Matched tokens (all)

| # | Token | LV symbol | Origin | Alias | Manual | Slots (n) | Slot symbols | Source |
|---:|---|---|---|---|---|---:|---|---|
| 1 | `width` | `WIDTH` | direct | `width` | no | 1 | WIDTH | style.cpp |
| 2 | `min-width` | `MIN_WIDTH` | direct | `min-width` | no | 1 | MIN_WIDTH | style.cpp |
| 3 | `max-width` | `MAX_WIDTH` | direct | `max-width` | no | 1 | MAX_WIDTH | style.cpp |
| 4 | `height` | `HEIGHT` | direct | `height` | no | 1 | HEIGHT | style.cpp |
| 5 | `min-height` | `MIN_HEIGHT` | direct | `min-height` | no | 1 | MIN_HEIGHT | style.cpp |
| 6 | `max-height` | `MAX_HEIGHT` | direct | `max-height` | no | 1 | MAX_HEIGHT | style.cpp |
| 7 | `left` | `X` | direct | `left` | no | 1 | X | style.cpp |
| 8 | `top` | `Y` | direct | `top` | no | 1 | Y | style.cpp |
| 9 | `align` | `ALIGN` | component | `align` | yes | 2 | ALIGN, ALIGN | manual |
| 10 | `border-radius` | `RADIUS` | direct | `border-radius` | no | 1 | RADIUS | style.cpp |
| 11 | `padding-top` | `PAD_TOP` | direct | `padding-top` | no | 1 | PAD_TOP | style.cpp |
| 12 | `padding-bottom` | `PAD_BOTTOM` | direct | `padding-bottom` | no | 1 | PAD_BOTTOM | style.cpp |
| 13 | `padding-left` | `PAD_LEFT` | direct | `padding-left` | no | 1 | PAD_LEFT | style.cpp |
| 14 | `padding-right` | `PAD_RIGHT` | direct | `padding-right` | no | 1 | PAD_RIGHT | style.cpp |
| 15 | `padding-row` | `PAD_ROW` | fallback | `row-spacing` | no | 1 | PAD_ROW | style.cpp |
| 16 | `padding-column` | `PAD_COLUMN` | fallback | `column-spacing` | no | 1 | PAD_COLUMN | style.cpp |
| 17 | `base-dir` | `BASE_DIR` | direct | `base-dir` | yes | 1 | BASE_DIR | manual |
| 18 | `clip-corner` | `CLIP_CORNER` | direct | `clip-corner` | yes | 1 | CLIP_CORNER | manual |
| 19 | `background-color` | `BG_COLOR` | direct | `background-color` | no | 1 | BG_COLOR | style.cpp |
| 20 | `background-opacity` | `BG_OPA` | component | `background-opacity` | no | 2 | BG_OPA, BG_IMG_OPA | style.cpp |
| 21 | `background-grad-color` | `BG_GRAD_COLOR` | direct | `background-grad-color` | no | 1 | BG_GRAD_COLOR | style.cpp |
| 22 | `background-grad-dir` | `BG_GRAD_DIR` | fallback | `background-grad-color-dir` | no | 1 | BG_GRAD_DIR | style.cpp |
| 23 | `background-main-stop` | `BG_MAIN_STOP` | direct | `background-main-stop` | yes | 1 | BG_MAIN_STOP | manual |
| 24 | `background-grad-stop` | `BG_GRAD_STOP` | direct | `background-grad-stop` | yes | 1 | BG_GRAD_STOP | manual |
| 25 | `background-grad` | `BG_GRAD` | direct | `background-grad` | yes | 1 | BG_GRAD | manual |
| 26 | `background-dither-mode` | `BG_DITHER_MODE` | direct | `background-dither-mode` | yes | 1 | BG_DITHER_MODE | manual |
| 27 | `background-image` | `BG_IMG_SRC` | direct | `background-image` | no | 1 | BG_IMG_SRC | post.ts |
| 28 | `background-image-opacity` | `BG_IMG_OPA` | component | `background-opacity` | no | 2 | BG_OPA, BG_IMG_OPA | style.cpp |
| 29 | `background-image-recolor` | `BG_IMG_RECOLOR` | fallback | `background-recolor` | yes | 1 | BG_IMG_RECOLOR | manual |
| 30 | `background-image-recolor-opacity` | `BG_IMG_RECOLOR_OPA` | fallback | `background-recolor-opacity` | yes | 1 | BG_IMG_RECOLOR_OPA | manual |
| 31 | `background-image-tiled` | `BG_IMG_TILED` | fallback | `background-tiled` | yes | 1 | BG_IMG_TILED | manual |
| 32 | `border-color` | `BORDER_COLOR` | direct | `border-color` | no | 1 | BORDER_COLOR | style.cpp |
| 33 | `border-opacity` | `BORDER_OPA` | direct | `border-opacity` | no | 1 | BORDER_OPA | style.cpp |
| 34 | `border-width` | `BORDER_WIDTH` | direct | `border-width` | no | 1 | BORDER_WIDTH | style.cpp |
| 35 | `border-side` | `BORDER_SIDE` | direct | `border-side` | no | 1 | BORDER_SIDE | style.cpp |
| 36 | `boder-post` | `BORDER_POST` | fallback | `border-post` | yes | 1 | BORDER_POST | manual |
| 37 | `outline-width` | `OUTLINE_WIDTH` | direct | `outline-width` | no | 1 | OUTLINE_WIDTH | style.cpp |
| 38 | `outline-color` | `OUTLINE_COLOR` | direct | `outline-color` | no | 1 | OUTLINE_COLOR | style.cpp |
| 39 | `outline-opacity` | `OUTLINE_OPA` | direct | `outline-opacity` | no | 1 | OUTLINE_OPA | style.cpp |
| 40 | `outline-padding` | `OUTLINE_PAD` | direct | `outline-padding` | no | 1 | OUTLINE_PAD | style.cpp |
| 41 | `shadow-width` | `SHADOW_WIDTH` | direct | `shadow-width` | no | 1 | SHADOW_WIDTH | style.cpp |
| 42 | `shadow-ofs-x` | `SHADOW_OFS_X` | fallback | `shadow-offset-x` | no | 1 | SHADOW_OFS_X | style.cpp |
| 43 | `shadow-ofs-y` | `SHADOW_OFS_Y` | fallback | `shadow-offset-y` | no | 1 | SHADOW_OFS_Y | style.cpp |
| 44 | `shadow-spread` | `SHADOW_SPREAD` | direct | `shadow-spread` | no | 1 | SHADOW_SPREAD | style.cpp |
| 45 | `shadow-color` | `SHADOW_COLOR` | direct | `shadow-color` | no | 1 | SHADOW_COLOR | style.cpp |
| 46 | `shadow-opacity` | `SHADOW_OPA` | direct | `shadow-opacity` | no | 1 | SHADOW_OPA | style.cpp |
| 47 | `img-opacity` | `IMG_OPA` | component | `opacity` | no | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA | style.cpp |
| 48 | `img-recolor` | `IMG_RECOLOR` | fallback | `recolor` | no | 1 | IMG_RECOLOR | style.cpp |
| 49 | `img-recolor-opacity` | `IMG_RECOLOR_OPA` | fallback | `recolor-opacity` | no | 1 | IMG_RECOLOR_OPA | style.cpp |
| 50 | `line-width` | `LINE_WIDTH` | direct | `line-width` | no | 1 | LINE_WIDTH | style.cpp |
| 51 | `line-dash-width` | `LINE_DASH_WIDTH` | direct | `line-dash-width` | yes | 1 | LINE_DASH_WIDTH | manual |
| 52 | `line-dash-gap` | `LINE_DASH_GAP` | direct | `line-dash-gap` | yes | 1 | LINE_DASH_GAP | manual |
| 53 | `line-rounded` | `LINE_ROUNDED` | direct | `line-rounded` | no | 1 | LINE_ROUNDED | style.cpp |
| 54 | `line-color` | `LINE_COLOR` | direct | `line-color` | no | 1 | LINE_COLOR | style.cpp |
| 55 | `line-opacity` | `LINE_OPA` | component | `opacity` | no | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA | style.cpp |
| 56 | `arc-width` | `ARC_WIDTH` | direct | `arc-width` | no | 1 | ARC_WIDTH | style.cpp |
| 57 | `arc-rounded` | `ARC_ROUNDED` | direct | `arc-rounded` | no | 1 | ARC_ROUNDED | style.cpp |
| 58 | `arc-color` | `ARC_COLOR` | direct | `arc-color` | no | 1 | ARC_COLOR | style.cpp |
| 59 | `arc-opacity` | `ARC_OPA` | direct | `arc-opacity` | no | 1 | ARC_OPA | style.cpp |
| 60 | `arc-image` | `ARC_IMG_SRC` | direct | `arc-image` | no | 1 | ARC_IMG_SRC | post.ts |
| 61 | `text-color` | `TEXT_COLOR` | direct | `text-color` | no | 1 | TEXT_COLOR | style.cpp |
| 62 | `text-opacity` | `TEXT_OPA` | component | `opacity` | no | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA | style.cpp |
| 63 | `font-size` | `TEXT_FONT` | direct | `font-size` | no | 1 | TEXT_FONT | style.cpp |
| 64 | `letter-spacing` | `TEXT_LETTER_SPACE` | direct | `letter-spacing` | no | 1 | TEXT_LETTER_SPACE | style.cpp |
| 65 | `line-height` | `TEXT_LINE_SPACE` | fallback | `line-spacing` | no | 1 | TEXT_LINE_SPACE | style.cpp |
| 66 | `text-decor` | `TEXT_DECOR` | fallback | `text-decoration` | no | 1 | TEXT_DECOR | style.cpp |
| 67 | `text-align` | `TEXT_ALIGN` | direct | `text-align` | no | 1 | TEXT_ALIGN | style.cpp |
| 68 | `opacity` | `OPA` | component | `opacity` | no | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA | style.cpp |
| 69 | `color-filter-dsc` | `COLOR_FILTER_DSC` | direct | `color-filter-dsc` | yes | 1 | COLOR_FILTER_DSC | manual |
| 70 | `color-filter-opacity` | `COLOR_FILTER_OPA` | component | `opacity` | no | 5 | OPA, IMG_OPA, LINE_OPA, TEXT_OPA, COLOR_FILTER_OPA | style.cpp |
| 71 | `animate-time` | `ANIM_TIME` | fallback | `style-transition-time` | no | 1 | ANIM_TIME | style.cpp |
| 72 | `animate-speed` | `ANIM_SPEED` | direct | `animate-speed` | yes | 1 | ANIM_SPEED | manual |
| 73 | `transition` | `TRANSITION` | component | `transition` | yes | 2 | TRANSITION, TRANSITION | manual |
| 74 | `blend-mode` | `BLEND_MODE` | direct | `blend-mode` | yes | 1 | BLEND_MODE | manual |
| 75 | `transform-width` | `TRANSFORM_WIDTH` | component | `transform` | no | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) | trans.ts |
| 76 | `transform-height` | `TRANSFORM_HEIGHT` | component | `transform` | no | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) | trans.ts |
| 77 | `translate-x` | `TRANSLATE_X` | component | `transform` | no | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) | trans.ts |
| 78 | `translate-y` | `TRANSLATE_Y` | component | `transform` | no | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) | trans.ts |
| 79 | `transform-scale` | `TRANSFORM_ZOOM` | component | `transform` | no | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) | trans.ts |
| 80 | `transform-rotate` | `TRANSFORM_ANGLE` | component | `transform` | no | 6 | TRANSLATE_X, TRANSLATE_Y, TRANSFORM_ZOOM, TRANSFORM_ANGLE, TRANSFORM_WIDTH, ... (+1) | trans.ts |

## Manual alias tokens (`x-manual: yes`, duplicated from matched table)

| # | Token | LV symbol | Origin | Alias | Manual | Slots (n) | Slot symbols | Source |
|---:|---|---|---|---|---|---:|---|---|
| 1 | `align` | `ALIGN` | component | `align` | yes | 2 | ALIGN, ALIGN | manual |
| 2 | `base-dir` | `BASE_DIR` | direct | `base-dir` | yes | 1 | BASE_DIR | manual |
| 3 | `clip-corner` | `CLIP_CORNER` | direct | `clip-corner` | yes | 1 | CLIP_CORNER | manual |
| 4 | `background-main-stop` | `BG_MAIN_STOP` | direct | `background-main-stop` | yes | 1 | BG_MAIN_STOP | manual |
| 5 | `background-grad-stop` | `BG_GRAD_STOP` | direct | `background-grad-stop` | yes | 1 | BG_GRAD_STOP | manual |
| 6 | `background-grad` | `BG_GRAD` | direct | `background-grad` | yes | 1 | BG_GRAD | manual |
| 7 | `background-dither-mode` | `BG_DITHER_MODE` | direct | `background-dither-mode` | yes | 1 | BG_DITHER_MODE | manual |
| 8 | `background-image-recolor` | `BG_IMG_RECOLOR` | fallback | `background-recolor` | yes | 1 | BG_IMG_RECOLOR | manual |
| 9 | `background-image-recolor-opacity` | `BG_IMG_RECOLOR_OPA` | fallback | `background-recolor-opacity` | yes | 1 | BG_IMG_RECOLOR_OPA | manual |
| 10 | `background-image-tiled` | `BG_IMG_TILED` | fallback | `background-tiled` | yes | 1 | BG_IMG_TILED | manual |
| 11 | `boder-post` | `BORDER_POST` | fallback | `border-post` | yes | 1 | BORDER_POST | manual |
| 12 | `line-dash-width` | `LINE_DASH_WIDTH` | direct | `line-dash-width` | yes | 1 | LINE_DASH_WIDTH | manual |
| 13 | `line-dash-gap` | `LINE_DASH_GAP` | direct | `line-dash-gap` | yes | 1 | LINE_DASH_GAP | manual |
| 14 | `color-filter-dsc` | `COLOR_FILTER_DSC` | direct | `color-filter-dsc` | yes | 1 | COLOR_FILTER_DSC | manual |
| 15 | `animate-speed` | `ANIM_SPEED` | direct | `animate-speed` | yes | 1 | ANIM_SPEED | manual |
| 16 | `transition` | `TRANSITION` | component | `transition` | yes | 2 | TRANSITION, TRANSITION | manual |
| 17 | `blend-mode` | `BLEND_MODE` | direct | `blend-mode` | yes | 1 | BLEND_MODE | manual |

## Manual property audit (scanner with `x-manual` disabled)

Compares manifest slots on `x-manual: yes` properties vs what the pipe/cpp/post/trans scanner finds when `x-manual` is ignored.

| # | Property | Manifest slots | Scanner slots | Verdict |
|---:|---|---|---|---|
| 1 | `align` | ALIGN, ALIGN | - | ok-schema-only |
| 2 | `animate-speed` | ANIM_SPEED | - | ok-schema-only |
| 3 | `background-dither-mode` | BG_DITHER_MODE | - | ok-schema-only |
| 4 | `background-grad` | BG_GRAD | - | ok-schema-only |
| 5 | `background-grad-stop` | BG_GRAD_STOP | - | ok-schema-only |
| 6 | `background-main-stop` | BG_MAIN_STOP | - | ok-schema-only |
| 7 | `background-recolor` | BG_IMG_RECOLOR | - | ok-schema-only |
| 8 | `background-recolor-opacity` | BG_IMG_RECOLOR_OPA | - | ok-schema-only |
| 9 | `background-tiled` | BG_IMG_TILED | - | ok-schema-only |
| 10 | `base-dir` | BASE_DIR | - | ok-schema-only |
| 11 | `blend-mode` | BLEND_MODE | - | ok-schema-only |
| 12 | `border-post` | BORDER_POST | - | ok-schema-only |
| 13 | `clip-corner` | CLIP_CORNER | - | ok-schema-only |
| 14 | `color-filter-dsc` | COLOR_FILTER_DSC | - | ok-schema-only |
| 15 | `line-dash-gap` | LINE_DASH_GAP | - | ok-schema-only |
| 16 | `line-dash-width` | LINE_DASH_WIDTH | - | ok-schema-only |
| 17 | `transition` | TRANSITION, TRANSITION | - | ok-schema-only |

**Verdict key:**
- `ok-schema-only`: Scanner finds nothing; `x-manual` correct (not wired in pipe/cpp).
- `review-unset-x-manual`: Scanner matches manifest; consider `x-manual: false`.
- `ok-manual-extra`: Manifest has extra slots vs scanner (virtual/repeat symbols).
- `review-scanner-extra`: Scanner finds slots missing from manifest; fix manifest or wiring.
- `mismatch`: Manifest and scanner disagree; review both.


## Unmatched legacy tokens (intentional `none`)

| Token | Notes |
|---|---|
| `display` | Not animatable `lv_style_prop_t` |
| `animate` | Not a style slot; use `animate-time` / `animate-speed` |
| `transform-pivot-x` | Not `lv_style_prop_t`; use `transform-origin` |
| `transform-pivot-y` | Same as pivot-x |

## Notes

- **Fallback recolor pairs** (LVGL `*-image-*` token, short author key): `img-recolor` -> `recolor`, `img-recolor-opacity` -> `recolor-opacity`; background mirror: `background-image-recolor` -> `background-recolor`, `background-image-recolor-opacity` -> `background-recolor-opacity`. Same pattern: `background-image-tiled` -> `background-tiled`.
- **Manual alias tokens** table duplicates rows where `properties[alias].x-manual` is `yes` (schema-only / virtual keys).
- **Manual yes** on a **component** row: virtual comp keys (`align`, `transition`) with hand-written `x-lv-style-prop`.
- **Manual no** on **component** rows: multi-slot keys with `x-lv-style-prop-manual` extras (`opacity`, `background-opacity`) or auto-scanned virtual keys (`transform`).
- **Manual no** on **direct** rows with `x-lv-style-prop-source: post.ts`: `background-image`, `arc-image` (post.ts -> comp.setXxx -> lv_style_set_*).
- **Manual yes** on **direct** rows: Batch 3 schema-only keys (not wired in pipe/cpp yet).

See also: [Transition Property Mapping Plan](Transition-Property-Mapping-Plan), [Style Relationship Check Plan](Style-Relationship-Check-Plan).
