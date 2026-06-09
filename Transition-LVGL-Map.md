# Transition property map (canonical key -> trans.ts -> LVGL)

Generated from `doc/wiki/transition_lvgl_map.py` and `scripts/transition_lvgl_map.json`.
Regenerate with:

```powershell
python doc/wiki/transition_lvgl_map.py
```

**Entries:** 84 | **LVGL ref:** `v8.3.0` | **aliased:** 10 | **identity:** 73 | **typo workarounds:** 1

**alias:** `equal` = REAL and same key/trans key; `yes` = REAL alias; `typo` = known `trans.ts` misspelling; `no` = otherwise.

## Map table

| # | key | trans key | trans id | lv symbol | alias |
|--:|---|---|--:|---|:---:|
| 1 | `width` | `width` | 1 | `LV_STYLE_WIDTH` | equal |
| 2 | `min-width` | `min-width` | 2 | `LV_STYLE_MIN_WIDTH` | equal |
| 3 | `max-width` | `max-width` | 3 | `LV_STYLE_MAX_WIDTH` | equal |
| 4 | `height` | `height` | 4 | `LV_STYLE_HEIGHT` | equal |
| 5 | `min-height` | `min-height` | 5 | `LV_STYLE_MIN_HEIGHT` | equal |
| 6 | `max-height` | `max-height` | 6 | `LV_STYLE_MAX_HEIGHT` | equal |
| 7 | `left` | `left` | 7 | `LV_STYLE_X` | equal |
| 8 | `top` | `top` | 8 | `LV_STYLE_Y` | equal |
| 9 | `align` | `align` | 9 | `LV_STYLE_ALIGN` | no |
| 10 | `display` | `display` | 10 | `LV_STYLE_LAYOUT` | no |
| 11 | `border-radius` | `border-radius` | 11 | `LV_STYLE_RADIUS` | equal |
| 12 | `padding-top` | `padding-top` | 16 | `LV_STYLE_PAD_TOP` | no |
| 13 | `padding-bottom` | `padding-bottom` | 17 | `LV_STYLE_PAD_BOTTOM` | no |
| 14 | `padding-left` | `padding-left` | 18 | `LV_STYLE_PAD_LEFT` | no |
| 15 | `padding-right` | `padding-right` | 19 | `LV_STYLE_PAD_RIGHT` | no |
| 16 | `row-spacing` | `padding-row` | 20 | `LV_STYLE_PAD_ROW` | yes |
| 17 | `column-spacing` | `padding-column` | 21 | `LV_STYLE_PAD_COLUMN` | yes |
| 18 | `base-dir` | `base-dir` | 22 | `LV_STYLE_BASE_DIR` | no |
| 19 | `clip-corner` | `clip-corner` | 23 | `LV_STYLE_CLIP_CORNER` | no |
| 20 | `background-color` | `background-color` | 32 | `LV_STYLE_BG_COLOR` | equal |
| 21 | `background-opacity` | `background-opacity` | 33 | `LV_STYLE_BG_OPA` | equal |
| 22 | `background-grad-color` | `background-grad-color` | 34 | `LV_STYLE_BG_GRAD_COLOR` | equal |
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
| 33 | `border-color` | `border-color` | 48 | `LV_STYLE_BORDER_COLOR` | equal |
| 34 | `border-opacity` | `border-opacity` | 49 | `LV_STYLE_BORDER_OPA` | equal |
| 35 | `border-width` | `border-width` | 50 | `LV_STYLE_BORDER_WIDTH` | equal |
| 36 | `border-side` | `border-side` | 51 | `LV_STYLE_BORDER_SIDE` | equal |
| 37 | `border-post` | `boder-post` | 52 | `LV_STYLE_BORDER_POST` | typo |
| 38 | `outline-width` | `outline-width` | 53 | `LV_STYLE_OUTLINE_WIDTH` | equal |
| 39 | `outline-color` | `outline-color` | 54 | `LV_STYLE_OUTLINE_COLOR` | equal |
| 40 | `outline-opacity` | `outline-opacity` | 55 | `LV_STYLE_OUTLINE_OPA` | equal |
| 41 | `outline-padding` | `outline-padding` | 56 | `LV_STYLE_OUTLINE_PAD` | equal |
| 42 | `shadow-width` | `shadow-width` | 64 | `LV_STYLE_SHADOW_WIDTH` | equal |
| 43 | `shadow-offset-x` | `shadow-ofs-x` | 65 | `LV_STYLE_SHADOW_OFS_X` | yes |
| 44 | `shadow-offset-y` | `shadow-ofs-y` | 66 | `LV_STYLE_SHADOW_OFS_Y` | yes |
| 45 | `shadow-spread` | `shadow-spread` | 67 | `LV_STYLE_SHADOW_SPREAD` | equal |
| 46 | `shadow-color` | `shadow-color` | 68 | `LV_STYLE_SHADOW_COLOR` | equal |
| 47 | `shadow-opacity` | `shadow-opacity` | 69 | `LV_STYLE_SHADOW_OPA` | equal |
| 48 | `img-opacity` | `img-opacity` | 70 | `LV_STYLE_IMG_OPA` | no |
| 49 | `recolor` | `img-recolor` | 71 | `LV_STYLE_IMG_RECOLOR` | yes |
| 50 | `recolor-opacity` | `img-recolor-opacity` | 72 | `LV_STYLE_IMG_RECOLOR_OPA` | yes |
| 51 | `line-width` | `line-width` | 73 | `LV_STYLE_LINE_WIDTH` | equal |
| 52 | `line-dash-width` | `line-dash-width` | 74 | `LV_STYLE_LINE_DASH_WIDTH` | no |
| 53 | `line-dash-gap` | `line-dash-gap` | 75 | `LV_STYLE_LINE_DASH_GAP` | no |
| 54 | `line-rounded` | `line-rounded` | 76 | `LV_STYLE_LINE_ROUNDED` | equal |
| 55 | `line-color` | `line-color` | 77 | `LV_STYLE_LINE_COLOR` | equal |
| 56 | `line-opacity` | `line-opacity` | 78 | `LV_STYLE_LINE_OPA` | no |
| 57 | `arc-width` | `arc-width` | 80 | `LV_STYLE_ARC_WIDTH` | equal |
| 58 | `arc-rounded` | `arc-rounded` | 81 | `LV_STYLE_ARC_ROUNDED` | equal |
| 59 | `arc-color` | `arc-color` | 82 | `LV_STYLE_ARC_COLOR` | equal |
| 60 | `arc-opacity` | `arc-opacity` | 83 | `LV_STYLE_ARC_OPA` | equal |
| 61 | `arc-image` | `arc-image` | 84 | `LV_STYLE_ARC_IMG_SRC` | no |
| 62 | `text-color` | `text-color` | 85 | `LV_STYLE_TEXT_COLOR` | equal |
| 63 | `text-opacity` | `text-opacity` | 86 | `LV_STYLE_TEXT_OPA` | no |
| 64 | `font-size` | `font-size` | 87 | `LV_STYLE_TEXT_FONT` | equal |
| 65 | `letter-spacing` | `letter-spacing` | 88 | `LV_STYLE_TEXT_LETTER_SPACE` | equal |
| 66 | `line-spacing` | `line-height` | 89 | `LV_STYLE_TEXT_LINE_SPACE` | yes |
| 67 | `text-decoration` | `text-decor` | 90 | `LV_STYLE_TEXT_DECOR` | yes |
| 68 | `text-align` | `text-align` | 91 | `LV_STYLE_TEXT_ALIGN` | equal |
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
