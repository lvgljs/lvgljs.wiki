# Transition property map (canonical key -> trans.ts -> LVGL)

Generated from `doc/wiki/transition_lvgl_map.py` and `doc/wiki/transition_lvgl_map.json`.
Regenerate with:

```powershell
python doc/wiki/transition_lvgl_map.py
```

**Entries:** 84 | **LVGL ref:** `v8.3.0` | **aliased:** 10 | **identity:** 73 | **typo workarounds:** 1

Alias when relationship row is REAL, `transition` has one entry, and it differs from `key`. Typo workarounds map known `trans.ts` misspellings until fixed upstream. Otherwise `key` equals `trans_key`.

## Map table

| # | key | trans key | trans id | lv symbol | alias |
|--:|---|---|--:|---|:---:|
| 1 | `width` | `width` | 1 | `LV_STYLE_WIDTH` | no |
| 2 | `min-width` | `min-width` | 2 | `LV_STYLE_MIN_WIDTH` | no |
| 3 | `max-width` | `max-width` | 3 | `LV_STYLE_MAX_WIDTH` | no |
| 4 | `height` | `height` | 4 | `LV_STYLE_HEIGHT` | no |
| 5 | `min-height` | `min-height` | 5 | `LV_STYLE_MIN_HEIGHT` | no |
| 6 | `max-height` | `max-height` | 6 | `LV_STYLE_MAX_HEIGHT` | no |
| 7 | `left` | `left` | 7 | `LV_STYLE_X` | no |
| 8 | `top` | `top` | 8 | `LV_STYLE_Y` | no |
| 9 | `align` | `align` | 9 | `LV_STYLE_ALIGN` | no |
| 10 | `display` | `display` | 10 | `LV_STYLE_LAYOUT` | no |
| 11 | `border-radius` | `border-radius` | 11 | `LV_STYLE_RADIUS` | no |
| 12 | `padding-top` | `padding-top` | 16 | `LV_STYLE_PAD_TOP` | no |
| 13 | `padding-bottom` | `padding-bottom` | 17 | `LV_STYLE_PAD_BOTTOM` | no |
| 14 | `padding-left` | `padding-left` | 18 | `LV_STYLE_PAD_LEFT` | no |
| 15 | `padding-right` | `padding-right` | 19 | `LV_STYLE_PAD_RIGHT` | no |
| 16 | `row-spacing` | `padding-row` | 20 | `LV_STYLE_PAD_ROW` | yes |
| 17 | `column-spacing` | `padding-column` | 21 | `LV_STYLE_PAD_COLUMN` | yes |
| 18 | `base-dir` | `base-dir` | 22 | `LV_STYLE_BASE_DIR` | no |
| 19 | `clip-corner` | `clip-corner` | 23 | `LV_STYLE_CLIP_CORNER` | no |
| 20 | `background-color` | `background-color` | 32 | `LV_STYLE_BG_COLOR` | no |
| 21 | `background-opacity` | `background-opacity` | 33 | `LV_STYLE_BG_OPA` | no |
| 22 | `background-grad-color` | `background-grad-color` | 34 | `LV_STYLE_BG_GRAD_COLOR` | no |
| 23 | `background-grad-color-dir` | `background-grad-dir` | 35 | `LV_STYLE_BG_GRAD_DIR` | yes |
| 24 | `background-main-stop` | `background-main-stop` | 36 | `LV_STYLE_BG_MAIN_STOP` | no |
| 25 | `background-grad-stop` | `background-grad-stop` | 37 | `LV_STYLE_BG_GRAD_STOP` | no |
| 26 | `background-grad` | `background-grad` | 38 | `LV_STYLE_BG_GRAD` | no |
| 27 | `background-dither-mode` | `background-dither-mode` | 39 | `LV_STYLE_BG_DITHER_MODE` | no |
| 28 | `background-image` | `background-image` | 40 | `LV_STYLE_BG_IMG_SRC` | no |
| 29 | `background-image-opacity` | `background-image-opacity` | 41 | `LV_STYLE_BG_IMG_OPA` | no |
| 30 | `background-image-recolor` | `background-image-recolor` | 42 | `LV_STYLE_BG_IMG_RECOLOR` | no |
| 31 | `background-image-recolor-opacity` | `background-image-recolor-opacity` | 43 | `LV_STYLE_BG_IMG_RECOLOR_OPA` | no |
| 32 | `background-image-tiled` | `background-image-tiled` | 44 | `LV_STYLE_BG_IMG_TILED` | no |
| 33 | `border-color` | `border-color` | 48 | `LV_STYLE_BORDER_COLOR` | no |
| 34 | `border-opacity` | `border-opacity` | 49 | `LV_STYLE_BORDER_OPA` | no |
| 35 | `border-width` | `border-width` | 50 | `LV_STYLE_BORDER_WIDTH` | no |
| 36 | `border-side` | `border-side` | 51 | `LV_STYLE_BORDER_SIDE` | no |
| 37 | `border-post` | `boder-post` | 52 | `LV_STYLE_BORDER_POST` | typo |
| 38 | `outline-width` | `outline-width` | 53 | `LV_STYLE_OUTLINE_WIDTH` | no |
| 39 | `outline-color` | `outline-color` | 54 | `LV_STYLE_OUTLINE_COLOR` | no |
| 40 | `outline-opacity` | `outline-opacity` | 55 | `LV_STYLE_OUTLINE_OPA` | no |
| 41 | `outline-padding` | `outline-padding` | 56 | `LV_STYLE_OUTLINE_PAD` | no |
| 42 | `shadow-width` | `shadow-width` | 64 | `LV_STYLE_SHADOW_WIDTH` | no |
| 43 | `shadow-offset-x` | `shadow-ofs-x` | 65 | `LV_STYLE_SHADOW_OFS_X` | yes |
| 44 | `shadow-offset-y` | `shadow-ofs-y` | 66 | `LV_STYLE_SHADOW_OFS_Y` | yes |
| 45 | `shadow-spread` | `shadow-spread` | 67 | `LV_STYLE_SHADOW_SPREAD` | no |
| 46 | `shadow-color` | `shadow-color` | 68 | `LV_STYLE_SHADOW_COLOR` | no |
| 47 | `shadow-opacity` | `shadow-opacity` | 69 | `LV_STYLE_SHADOW_OPA` | no |
| 48 | `img-opacity` | `img-opacity` | 70 | `LV_STYLE_IMG_OPA` | no |
| 49 | `recolor` | `img-recolor` | 71 | `LV_STYLE_IMG_RECOLOR` | yes |
| 50 | `recolor-opacity` | `img-recolor-opacity` | 72 | `LV_STYLE_IMG_RECOLOR_OPA` | yes |
| 51 | `line-width` | `line-width` | 73 | `LV_STYLE_LINE_WIDTH` | no |
| 52 | `line-dash-width` | `line-dash-width` | 74 | `LV_STYLE_LINE_DASH_WIDTH` | no |
| 53 | `line-dash-gap` | `line-dash-gap` | 75 | `LV_STYLE_LINE_DASH_GAP` | no |
| 54 | `line-rounded` | `line-rounded` | 76 | `LV_STYLE_LINE_ROUNDED` | no |
| 55 | `line-color` | `line-color` | 77 | `LV_STYLE_LINE_COLOR` | no |
| 56 | `line-opacity` | `line-opacity` | 78 | `LV_STYLE_LINE_OPA` | no |
| 57 | `arc-width` | `arc-width` | 80 | `LV_STYLE_ARC_WIDTH` | no |
| 58 | `arc-rounded` | `arc-rounded` | 81 | `LV_STYLE_ARC_ROUNDED` | no |
| 59 | `arc-color` | `arc-color` | 82 | `LV_STYLE_ARC_COLOR` | no |
| 60 | `arc-opacity` | `arc-opacity` | 83 | `LV_STYLE_ARC_OPA` | no |
| 61 | `arc-image` | `arc-image` | 84 | `LV_STYLE_ARC_IMG_SRC` | no |
| 62 | `text-color` | `text-color` | 85 | `LV_STYLE_TEXT_COLOR` | no |
| 63 | `text-opacity` | `text-opacity` | 86 | `LV_STYLE_TEXT_OPA` | no |
| 64 | `font-size` | `font-size` | 87 | `LV_STYLE_TEXT_FONT` | no |
| 65 | `letter-spacing` | `letter-spacing` | 88 | `LV_STYLE_TEXT_LETTER_SPACE` | no |
| 66 | `line-spacing` | `line-height` | 89 | `LV_STYLE_TEXT_LINE_SPACE` | yes |
| 67 | `text-decoration` | `text-decor` | 90 | `LV_STYLE_TEXT_DECOR` | yes |
| 68 | `text-align` | `text-align` | 91 | `LV_STYLE_TEXT_ALIGN` | no |
| 69 | `opacity` | `opacity` | 96 | `LV_STYLE_OPA` | no |
| 70 | `color-filter-dsc` | `color-filter-dsc` | 97 | `LV_STYLE_COLOR_FILTER_DSC` | no |
| 71 | `color-filter-opacity` | `color-filter-opacity` | 98 | `LV_STYLE_COLOR_FILTER_OPA` | no |
| 72 | `animate` | `animate` | 99 | `LV_STYLE_ANIM` | no |
| 73 | `style-transition-time` | `animate-time` | 100 | `LV_STYLE_ANIM_TIME` | yes |
| 74 | `animate-speed` | `animate-speed` | 101 | `LV_STYLE_ANIM_SPEED` | no |
| 75 | `transition` | `transition` | 102 | `LV_STYLE_TRANSITION` | no |
| 76 | `blend-mode` | `blend-mode` | 103 | `LV_STYLE_BLEND_MODE` | no |
| 77 | `transform-width` | `transform-width` | 104 | `LV_STYLE_TRANSFORM_WIDTH` | no |
| 78 | `transform-height` | `transform-height` | 105 | `LV_STYLE_TRANSFORM_HEIGHT` | no |
| 79 | `translate-x` | `translate-x` | 106 | `LV_STYLE_TRANSLATE_X` | no |
| 80 | `translate-y` | `translate-y` | 107 | `LV_STYLE_TRANSLATE_Y` | no |
| 81 | `transform-scale` | `transform-scale` | 108 | `LV_STYLE_TRANSFORM_ZOOM` | no |
| 82 | `transform-rotate` | `transform-rotate` | 109 | `LV_STYLE_TRANSFORM_ANGLE` | no |
| 83 | `transform-pivot-x` | `transform-pivot-x` | 110 | `LV_STYLE_TRANSFORM_PIVOT_X` | no |
| 84 | `transform-pivot-y` | `transform-pivot-y` | 111 | `LV_STYLE_TRANSFORM_PIVOT_Y` | no |

## Relationship transition names missing in compare

`transition-delay`, `transition-duration`, `transition-property`, `transition-timing-function`
