# Transition property vs LVGL enum

Generated from `doc/wiki/transition_lvgl_compare.py` and `doc/wiki/transition_lvgl_compare.json`.
Regenerate with:

```powershell
python doc/wiki/transition_lvgl_compare.py
```

**Entries:** 84 | **trans.ts ref:** `22819e608442143e8521bbd8e13b594bb59c2d86` | **LVGL ref:** `v8.3.0` | **matched:** 84 | **mismatched:** 0

**trans id** from `src/render/react/core/style/pipe/trans.ts` at git ref above; **lv base** parsed from `lv_style.h` for **lv symbol** at that id. **match** = `trans_id` equals `lv_base`.

## Compare table

| # | trans key | trans id | lv symbol | lv base | match |
|--:|---|--:|---|--:|:---:|
| 1 | `width` | 1 | `LV_STYLE_WIDTH` | 1 | yes |
| 2 | `min-width` | 2 | `LV_STYLE_MIN_WIDTH` | 2 | yes |
| 3 | `max-width` | 3 | `LV_STYLE_MAX_WIDTH` | 3 | yes |
| 4 | `height` | 4 | `LV_STYLE_HEIGHT` | 4 | yes |
| 5 | `min-height` | 5 | `LV_STYLE_MIN_HEIGHT` | 5 | yes |
| 6 | `max-height` | 6 | `LV_STYLE_MAX_HEIGHT` | 6 | yes |
| 7 | `left` | 7 | `LV_STYLE_X` | 7 | yes |
| 8 | `top` | 8 | `LV_STYLE_Y` | 8 | yes |
| 9 | `align` | 9 | `LV_STYLE_ALIGN` | 9 | yes |
| 10 | `display` | 10 | `LV_STYLE_LAYOUT` | 10 | yes |
| 11 | `border-radius` | 11 | `LV_STYLE_RADIUS` | 11 | yes |
| 12 | `padding-top` | 16 | `LV_STYLE_PAD_TOP` | 16 | yes |
| 13 | `padding-bottom` | 17 | `LV_STYLE_PAD_BOTTOM` | 17 | yes |
| 14 | `padding-left` | 18 | `LV_STYLE_PAD_LEFT` | 18 | yes |
| 15 | `padding-right` | 19 | `LV_STYLE_PAD_RIGHT` | 19 | yes |
| 16 | `padding-row` | 20 | `LV_STYLE_PAD_ROW` | 20 | yes |
| 17 | `padding-column` | 21 | `LV_STYLE_PAD_COLUMN` | 21 | yes |
| 18 | `base-dir` | 22 | `LV_STYLE_BASE_DIR` | 22 | yes |
| 19 | `clip-corner` | 23 | `LV_STYLE_CLIP_CORNER` | 23 | yes |
| 20 | `background-color` | 32 | `LV_STYLE_BG_COLOR` | 32 | yes |
| 21 | `background-opacity` | 33 | `LV_STYLE_BG_OPA` | 33 | yes |
| 22 | `background-grad-color` | 34 | `LV_STYLE_BG_GRAD_COLOR` | 34 | yes |
| 23 | `background-grad-dir` | 35 | `LV_STYLE_BG_GRAD_DIR` | 35 | yes |
| 24 | `background-main-stop` | 36 | `LV_STYLE_BG_MAIN_STOP` | 36 | yes |
| 25 | `background-grad-stop` | 37 | `LV_STYLE_BG_GRAD_STOP` | 37 | yes |
| 26 | `background-grad` | 38 | `LV_STYLE_BG_GRAD` | 38 | yes |
| 27 | `background-dither-mode` | 39 | `LV_STYLE_BG_DITHER_MODE` | 39 | yes |
| 28 | `background-image` | 40 | `LV_STYLE_BG_IMG_SRC` | 40 | yes |
| 29 | `background-image-opacity` | 41 | `LV_STYLE_BG_IMG_OPA` | 41 | yes |
| 30 | `background-image-recolor` | 42 | `LV_STYLE_BG_IMG_RECOLOR` | 42 | yes |
| 31 | `background-image-recolor-opacity` | 43 | `LV_STYLE_BG_IMG_RECOLOR_OPA` | 43 | yes |
| 32 | `background-image-tiled` | 44 | `LV_STYLE_BG_IMG_TILED` | 44 | yes |
| 33 | `border-color` | 48 | `LV_STYLE_BORDER_COLOR` | 48 | yes |
| 34 | `border-opacity` | 49 | `LV_STYLE_BORDER_OPA` | 49 | yes |
| 35 | `border-width` | 50 | `LV_STYLE_BORDER_WIDTH` | 50 | yes |
| 36 | `border-side` | 51 | `LV_STYLE_BORDER_SIDE` | 51 | yes |
| 37 | `boder-post` | 52 | `LV_STYLE_BORDER_POST` | 52 | yes |
| 38 | `outline-width` | 53 | `LV_STYLE_OUTLINE_WIDTH` | 53 | yes |
| 39 | `outline-color` | 54 | `LV_STYLE_OUTLINE_COLOR` | 54 | yes |
| 40 | `outline-opacity` | 55 | `LV_STYLE_OUTLINE_OPA` | 55 | yes |
| 41 | `outline-padding` | 56 | `LV_STYLE_OUTLINE_PAD` | 56 | yes |
| 42 | `shadow-width` | 64 | `LV_STYLE_SHADOW_WIDTH` | 64 | yes |
| 43 | `shadow-ofs-x` | 65 | `LV_STYLE_SHADOW_OFS_X` | 65 | yes |
| 44 | `shadow-ofs-y` | 66 | `LV_STYLE_SHADOW_OFS_Y` | 66 | yes |
| 45 | `shadow-spread` | 67 | `LV_STYLE_SHADOW_SPREAD` | 67 | yes |
| 46 | `shadow-color` | 68 | `LV_STYLE_SHADOW_COLOR` | 68 | yes |
| 47 | `shadow-opacity` | 69 | `LV_STYLE_SHADOW_OPA` | 69 | yes |
| 48 | `img-opacity` | 70 | `LV_STYLE_IMG_OPA` | 70 | yes |
| 49 | `img-recolor` | 71 | `LV_STYLE_IMG_RECOLOR` | 71 | yes |
| 50 | `img-recolor-opacity` | 72 | `LV_STYLE_IMG_RECOLOR_OPA` | 72 | yes |
| 51 | `line-width` | 73 | `LV_STYLE_LINE_WIDTH` | 73 | yes |
| 52 | `line-dash-width` | 74 | `LV_STYLE_LINE_DASH_WIDTH` | 74 | yes |
| 53 | `line-dash-gap` | 75 | `LV_STYLE_LINE_DASH_GAP` | 75 | yes |
| 54 | `line-rounded` | 76 | `LV_STYLE_LINE_ROUNDED` | 76 | yes |
| 55 | `line-color` | 77 | `LV_STYLE_LINE_COLOR` | 77 | yes |
| 56 | `line-opacity` | 78 | `LV_STYLE_LINE_OPA` | 78 | yes |
| 57 | `arc-width` | 80 | `LV_STYLE_ARC_WIDTH` | 80 | yes |
| 58 | `arc-rounded` | 81 | `LV_STYLE_ARC_ROUNDED` | 81 | yes |
| 59 | `arc-color` | 82 | `LV_STYLE_ARC_COLOR` | 82 | yes |
| 60 | `arc-opacity` | 83 | `LV_STYLE_ARC_OPA` | 83 | yes |
| 61 | `arc-image` | 84 | `LV_STYLE_ARC_IMG_SRC` | 84 | yes |
| 62 | `text-color` | 85 | `LV_STYLE_TEXT_COLOR` | 85 | yes |
| 63 | `text-opacity` | 86 | `LV_STYLE_TEXT_OPA` | 86 | yes |
| 64 | `font-size` | 87 | `LV_STYLE_TEXT_FONT` | 87 | yes |
| 65 | `letter-spacing` | 88 | `LV_STYLE_TEXT_LETTER_SPACE` | 88 | yes |
| 66 | `line-height` | 89 | `LV_STYLE_TEXT_LINE_SPACE` | 89 | yes |
| 67 | `text-decor` | 90 | `LV_STYLE_TEXT_DECOR` | 90 | yes |
| 68 | `text-align` | 91 | `LV_STYLE_TEXT_ALIGN` | 91 | yes |
| 69 | `opacity` | 96 | `LV_STYLE_OPA` | 96 | yes |
| 70 | `color-filter-dsc` | 97 | `LV_STYLE_COLOR_FILTER_DSC` | 97 | yes |
| 71 | `color-filter-opacity` | 98 | `LV_STYLE_COLOR_FILTER_OPA` | 98 | yes |
| 72 | `animate` | 99 | `LV_STYLE_ANIM` | 99 | yes |
| 73 | `animate-time` | 100 | `LV_STYLE_ANIM_TIME` | 100 | yes |
| 74 | `animate-speed` | 101 | `LV_STYLE_ANIM_SPEED` | 101 | yes |
| 75 | `transition` | 102 | `LV_STYLE_TRANSITION` | 102 | yes |
| 76 | `blend-mode` | 103 | `LV_STYLE_BLEND_MODE` | 103 | yes |
| 77 | `transform-width` | 104 | `LV_STYLE_TRANSFORM_WIDTH` | 104 | yes |
| 78 | `transform-height` | 105 | `LV_STYLE_TRANSFORM_HEIGHT` | 105 | yes |
| 79 | `translate-x` | 106 | `LV_STYLE_TRANSLATE_X` | 106 | yes |
| 80 | `translate-y` | 107 | `LV_STYLE_TRANSLATE_Y` | 107 | yes |
| 81 | `transform-scale` | 108 | `LV_STYLE_TRANSFORM_ZOOM` | 108 | yes |
| 82 | `transform-rotate` | 109 | `LV_STYLE_TRANSFORM_ANGLE` | 109 | yes |
| 83 | `transform-pivot-x` | 110 | `LV_STYLE_TRANSFORM_PIVOT_X` | 110 | yes |
| 84 | `transform-pivot-y` | 111 | `LV_STYLE_TRANSFORM_PIVOT_Y` | 111 | yes |
