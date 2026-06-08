# Transition property vs LVGL enum

Generated from `scripts/transition_lvgl_compare.py` and `scripts/transition_lvgl_compare.json`.
Regenerate with:

```powershell
python scripts/transition_lvgl_compare.py
```

**Entries:** 84 | **LVGL refs:** v8.2 `v8.2.0`, v8.3 `v8.3.0`

**matched** = LVGL versions where `trans_id` equals canonical `lv_base` for the CSS key. **lv symbol** = enum name at `trans_id` (per-version object when names differ).

## Compare table

| # | trans key | trans id | lv symbol | v8.2 base | v8.3 base | matched |
|--:|---|--:|---|--:|--:|---|
| 1 | `width` | 1 | `LV_STYLE_WIDTH` | 1 | 1 | 8.2, 8.3 |
| 2 | `min-width` | 2 | `LV_STYLE_MIN_WIDTH` | 2 | 2 | 8.2, 8.3 |
| 3 | `max-width` | 3 | `LV_STYLE_MAX_WIDTH` | 3 | 3 | 8.2, 8.3 |
| 4 | `height` | 4 | `LV_STYLE_HEIGHT` | 4 | 4 | 8.2, 8.3 |
| 5 | `min-height` | 5 | `LV_STYLE_MIN_HEIGHT` | 5 | 5 | 8.2, 8.3 |
| 6 | `max-height` | 6 | `LV_STYLE_MAX_HEIGHT` | 6 | 6 | 8.2, 8.3 |
| 7 | `left` | 7 | `LV_STYLE_X` | 7 | 7 | 8.2, 8.3 |
| 8 | `top` | 8 | `LV_STYLE_Y` | 8 | 8 | 8.2, 8.3 |
| 9 | `align` | 9 | `LV_STYLE_ALIGN` | 9 | 9 | 8.2, 8.3 |
| 10 | `display` | 10 | `8.2:LV_STYLE_TRANSFORM_WIDTH / 8.3:LV_STYLE_LAYOUT` | 105 | 10 | 8.3 |
| 11 | `border-radius` | 11 | `8.2:LV_STYLE_TRANSFORM_HEIGHT / 8.3:LV_STYLE_RADIUS` | 96 | 11 | 8.3 |
| 12 | `padding-top` | 16 | `LV_STYLE_PAD_TOP` | 16 | 16 | 8.2, 8.3 |
| 13 | `padding-bottom` | 17 | `LV_STYLE_PAD_BOTTOM` | 17 | 17 | 8.2, 8.3 |
| 14 | `padding-left` | 18 | `LV_STYLE_PAD_LEFT` | 18 | 18 | 8.2, 8.3 |
| 15 | `padding-right` | 19 | `LV_STYLE_PAD_RIGHT` | 19 | 19 | 8.2, 8.3 |
| 16 | `padding-row` | 20 | `LV_STYLE_PAD_ROW` | 20 | 20 | 8.2, 8.3 |
| 17 | `padding-column` | 21 | `LV_STYLE_PAD_COLUMN` | 21 | 21 | 8.2, 8.3 |
| 18 | `base-dir` | 22 | `LV_STYLE_BASE_DIR` | 106 | 22 | 8.3 |
| 19 | `clip-corner` | 23 | `LV_STYLE_CLIP_CORNER` | 97 | 23 | 8.3 |
| 20 | `background-color` | 32 | `LV_STYLE_BG_COLOR` | 32 | 32 | 8.2, 8.3 |
| 21 | `background-opacity` | 33 | `LV_STYLE_BG_OPA` | 33 | 33 | 8.2, 8.3 |
| 22 | `background-grad-color` | 34 | `LV_STYLE_BG_GRAD_COLOR` | 34 | 34 | 8.2, 8.3 |
| 23 | `background-grad-dir` | 35 | `LV_STYLE_BG_GRAD_DIR` | 35 | 35 | 8.2, 8.3 |
| 24 | `background-main-stop` | 36 | `LV_STYLE_BG_MAIN_STOP` | 36 | 36 | 8.2, 8.3 |
| 25 | `background-grad-stop` | 37 | `LV_STYLE_BG_GRAD_STOP` | 37 | 37 | 8.2, 8.3 |
| 26 | `background-grad` | 38 | `LV_STYLE_BG_GRAD` | 38 | 38 | 8.2, 8.3 |
| 27 | `background-dither-mode` | 39 | `LV_STYLE_BG_DITHER_MODE` | 39 | 39 | 8.2, 8.3 |
| 28 | `background-image` | 40 | `LV_STYLE_BG_IMG_SRC` | 40 | 40 | 8.2, 8.3 |
| 29 | `background-image-opacity` | 41 | `LV_STYLE_BG_IMG_OPA` | 41 | 41 | 8.2, 8.3 |
| 30 | `background-image-recolor` | 42 | `LV_STYLE_BG_IMG_RECOLOR` | 42 | 42 | 8.2, 8.3 |
| 31 | `background-image-recolor-opacity` | 43 | `LV_STYLE_BG_IMG_RECOLOR_OPA` | 43 | 43 | 8.2, 8.3 |
| 32 | `background-image-tiled` | 44 | `LV_STYLE_BG_IMG_TILED` | 44 | 44 | 8.2, 8.3 |
| 33 | `border-color` | 48 | `LV_STYLE_BORDER_COLOR` | 48 | 48 | 8.2, 8.3 |
| 34 | `border-opacity` | 49 | `LV_STYLE_BORDER_OPA` | 49 | 49 | 8.2, 8.3 |
| 35 | `border-width` | 50 | `LV_STYLE_BORDER_WIDTH` | 50 | 50 | 8.2, 8.3 |
| 36 | `border-side` | 51 | `LV_STYLE_BORDER_SIDE` | 51 | 51 | 8.2, 8.3 |
| 37 | `boder-post` | 52 | `LV_STYLE_BORDER_POST` | 52 | 52 | 8.2, 8.3 |
| 38 | `outline-width` | 53 | `LV_STYLE_OUTLINE_WIDTH` | 58 | 53 | 8.3 |
| 39 | `outline-color` | 54 | `LV_STYLE_OUTLINE_COLOR` | 59 | 54 | 8.3 |
| 40 | `outline-opacity` | 55 | `LV_STYLE_OUTLINE_OPA` | 60 | 55 | 8.3 |
| 41 | `outline-padding` | 56 | `LV_STYLE_OUTLINE_PAD` | 61 | 56 | 8.3 |
| 42 | `shadow-width` | 64 | `LV_STYLE_SHADOW_WIDTH` | 64 | 64 | 8.2, 8.3 |
| 43 | `shadow-ofs-x` | 65 | `LV_STYLE_SHADOW_OFS_X` | 65 | 65 | 8.2, 8.3 |
| 44 | `shadow-ofs-y` | 66 | `LV_STYLE_SHADOW_OFS_Y` | 66 | 66 | 8.2, 8.3 |
| 45 | `shadow-spread` | 67 | `LV_STYLE_SHADOW_SPREAD` | 67 | 67 | 8.2, 8.3 |
| 46 | `shadow-color` | 68 | `LV_STYLE_SHADOW_COLOR` | 68 | 68 | 8.2, 8.3 |
| 47 | `shadow-opacity` | 69 | `LV_STYLE_SHADOW_OPA` | 69 | 69 | 8.2, 8.3 |
| 48 | `img-opacity` | 70 | `LV_STYLE_IMG_OPA` | 70 | 70 | 8.2, 8.3 |
| 49 | `img-recolor` | 71 | `LV_STYLE_IMG_RECOLOR` | 71 | 71 | 8.2, 8.3 |
| 50 | `img-recolor-opacity` | 72 | `LV_STYLE_IMG_RECOLOR_OPA` | 72 | 72 | 8.2, 8.3 |
| 51 | `line-width` | 73 | `LV_STYLE_LINE_WIDTH` | 73 | 73 | 8.2, 8.3 |
| 52 | `line-dash-width` | 74 | `LV_STYLE_LINE_DASH_WIDTH` | 74 | 74 | 8.2, 8.3 |
| 53 | `line-dash-gap` | 75 | `LV_STYLE_LINE_DASH_GAP` | 75 | 75 | 8.2, 8.3 |
| 54 | `line-rounded` | 76 | `LV_STYLE_LINE_ROUNDED` | 76 | 76 | 8.2, 8.3 |
| 55 | `line-color` | 77 | `LV_STYLE_LINE_COLOR` | 77 | 77 | 8.2, 8.3 |
| 56 | `line-opacity` | 78 | `LV_STYLE_LINE_OPA` | 78 | 78 | 8.2, 8.3 |
| 57 | `arc-width` | 80 | `LV_STYLE_ARC_WIDTH` | 80 | 80 | 8.2, 8.3 |
| 58 | `arc-rounded` | 81 | `LV_STYLE_ARC_ROUNDED` | 81 | 81 | 8.2, 8.3 |
| 59 | `arc-color` | 82 | `LV_STYLE_ARC_COLOR` | 82 | 82 | 8.2, 8.3 |
| 60 | `arc-opacity` | 83 | `LV_STYLE_ARC_OPA` | 83 | 83 | 8.2, 8.3 |
| 61 | `arc-image` | 84 | `LV_STYLE_ARC_IMG_SRC` | 84 | 84 | 8.2, 8.3 |
| 62 | `text-color` | 85 | `LV_STYLE_TEXT_COLOR` | 87 | 85 | 8.3 |
| 63 | `text-opacity` | 86 | `LV_STYLE_TEXT_OPA` | 88 | 86 | 8.3 |
| 64 | `font-size` | 87 | `8.2:LV_STYLE_TEXT_COLOR / 8.3:LV_STYLE_TEXT_FONT` | 89 | 87 | 8.3 |
| 65 | `letter-spacing` | 88 | `8.2:LV_STYLE_TEXT_OPA / 8.3:LV_STYLE_TEXT_LETTER_SPACE` | 90 | 88 | 8.3 |
| 66 | `line-height` | 89 | `8.2:LV_STYLE_TEXT_FONT / 8.3:LV_STYLE_TEXT_LINE_SPACE` | 91 | 89 | 8.3 |
| 67 | `text-decor` | 90 | `8.2:LV_STYLE_TEXT_LETTER_SPACE / 8.3:LV_STYLE_TEXT_DECOR` | 92 | 90 | 8.3 |
| 68 | `text-align` | 91 | `8.2:LV_STYLE_TEXT_LINE_SPACE / 8.3:LV_STYLE_TEXT_ALIGN` | 93 | 91 | 8.3 |
| 69 | `opacity` | 96 | `8.2:LV_STYLE_RADIUS / 8.3:LV_STYLE_OPA` | 98 | 96 | 8.3 |
| 70 | `color-filter-dsc` | 97 | `8.2:LV_STYLE_CLIP_CORNER / 8.3:LV_STYLE_COLOR_FILTER_DSC` | 99 | 97 | 8.3 |
| 71 | `color-filter-opacity` | 98 | `8.2:LV_STYLE_OPA / 8.3:LV_STYLE_COLOR_FILTER_OPA` | 100 | 98 | 8.3 |
| 72 | `animate` | 99 | `8.2:LV_STYLE_COLOR_FILTER_DSC / 8.3:LV_STYLE_ANIM` | - | 99 | 8.3 |
| 73 | `animate-time` | 100 | `8.2:LV_STYLE_COLOR_FILTER_OPA / 8.3:LV_STYLE_ANIM_TIME` | 101 | 100 | 8.3 |
| 74 | `animate-speed` | 101 | `8.2:LV_STYLE_ANIM_TIME / 8.3:LV_STYLE_ANIM_SPEED` | 102 | 101 | 8.3 |
| 75 | `transition` | 102 | `8.2:LV_STYLE_ANIM_SPEED / 8.3:LV_STYLE_TRANSITION` | 103 | 102 | 8.3 |
| 76 | `blend-mode` | 103 | `8.2:LV_STYLE_TRANSITION / 8.3:LV_STYLE_BLEND_MODE` | 104 | 103 | 8.3 |
| 77 | `transform-width` | 104 | `8.2:LV_STYLE_BLEND_MODE / 8.3:LV_STYLE_TRANSFORM_WIDTH` | 10 | 104 | 8.3 |
| 78 | `transform-height` | 105 | `8.2:LV_STYLE_LAYOUT / 8.3:LV_STYLE_TRANSFORM_HEIGHT` | 11 | 105 | 8.3 |
| 79 | `translate-x` | 106 | `8.2:LV_STYLE_BASE_DIR / 8.3:LV_STYLE_TRANSLATE_X` | 12 | 106 | 8.3 |
| 80 | `translate-y` | 107 | `LV_STYLE_TRANSLATE_Y` | 13 | 107 | 8.3 |
| 81 | `transform-scale` | 108 | `LV_STYLE_TRANSFORM_ZOOM` | 14 | 108 | 8.3 |
| 82 | `transform-rotate` | 109 | `LV_STYLE_TRANSFORM_ANGLE` | 15 | 109 | 8.3 |
| 83 | `transform-pivot-x` | 110 | `LV_STYLE_TRANSFORM_PIVOT_X` | - | 110 | 8.3 |
| 84 | `transform-pivot-y` | 111 | `LV_STYLE_TRANSFORM_PIVOT_Y` | - | 111 | 8.3 |
