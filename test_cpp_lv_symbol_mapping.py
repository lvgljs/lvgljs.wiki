#!/usr/bin/env python3
"""Fixture tests for cpp_lv_symbol_mapping.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

_WIKI_DIR = Path(__file__).resolve().parent
_SCRIPTS = _WIKI_DIR.parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
if str(_WIKI_DIR) not in sys.path:
    sys.path.insert(0, str(_WIKI_DIR))

from cpp_lv_symbol_mapping import (
    RawRow,
    Slot,
    annotate_slot_kinds,
    build_css_obj_dispatch,
    build_groups,
    build_report,
    classify_slots,
    cpp_key_to_css_symbol,
    infer_lv_symbol,
    merge_key,
    scan_lvgl_value_kinds,
)


class CppLvSymbolMappingFixtures(unittest.TestCase):
    def test_classify_real_vs_virtual(self) -> None:
        real = classify_slots([Slot("LV_STYLE_TEXT_FONT")])
        self.assertEqual(real, "REAL")
        extended = classify_slots([Slot("LV_STYLE_FLEX_FLOW")])
        self.assertEqual(extended, "REAL")
        css = classify_slots([Slot("LV_STYLE_CSS_DISPLAY")])
        self.assertEqual(css, "VIRTUAL")
        empty = classify_slots([])
        self.assertEqual(empty, "VIRTUAL")
        multi = classify_slots(
            [Slot("LV_STYLE_GRID_COLUMN_DSC_ARRAY"), Slot("LV_STYLE_GRID_ROW_DSC_ARRAY")]
        )
        self.assertEqual(multi, "VIRTUAL")

    def test_merge_width_variants(self) -> None:
        lvgl_kinds = {"LV_STYLE_WIDTH": "Num"}
        raw = [
            RawRow(
                "width",
                "CompSetWidth",
                1,
                annotate_slot_kinds([Slot("LV_STYLE_WIDTH")], lvgl_kinds),
                status="REAL",
                value_kind="Num",
                cpp_lv_symbol="LV_STYLE_WIDTH",
            ),
            RawRow(
                "width_pct",
                "CompSetWidthPch",
                1,
                annotate_slot_kinds([Slot("LV_STYLE_WIDTH")], lvgl_kinds),
                status="REAL",
                value_kind="Num",
                cpp_lv_symbol="LV_STYLE_WIDTH",
            ),
        ]
        groups = build_groups(raw, lvgl_kinds)
        width_group = next(g for g in groups if "width" in g.cpp_keys)
        self.assertEqual(width_group.status, "REAL")
        self.assertEqual(width_group.cpp_keys, ["width", "width_pct"])
        self.assertEqual(merge_key(width_group.slots), "LV_STYLE_WIDTH")
        self.assertEqual(width_group.slots[0].value_kind, "Num")

    def test_scan_lvgl_value_kinds(self) -> None:
        kinds = scan_lvgl_value_kinds()
        self.assertEqual(kinds["LV_STYLE_WIDTH"], "Num")
        self.assertEqual(kinds["LV_STYLE_BG_COLOR"], "Color")
        self.assertEqual(kinds["LV_STYLE_TEXT_FONT"], "Ptr")
        self.assertEqual(kinds["LV_STYLE_FLEX_FLOW"], "Num")

    def test_cpp_key_to_css_symbol_inference(self) -> None:
        self.assertEqual(cpp_key_to_css_symbol("display"), "LV_STYLE_CSS_DISPLAY")
        self.assertEqual(cpp_key_to_css_symbol("overflow"), "LV_STYLE_CSS_OVERFLOW")
        self.assertEqual(
            cpp_key_to_css_symbol("overflow-scrolling"),
            "LV_STYLE_CSS_OVERFLOW_SCROLLING",
        )
        self.assertEqual(
            cpp_key_to_css_symbol("chart-scaleX"), "LV_STYLE_CSS_CHART_SCALE_X"
        )

    def test_infer_lv_symbol_by_status(self) -> None:
        self.assertEqual(
            infer_lv_symbol("width", [Slot("LV_STYLE_WIDTH")], "REAL"),
            "LV_STYLE_WIDTH",
        )
        self.assertEqual(
            infer_lv_symbol("flex-flow", [Slot("LV_STYLE_FLEX_FLOW")], "REAL"),
            "LV_STYLE_FLEX_FLOW",
        )
        self.assertEqual(
            infer_lv_symbol("overflow-scrolling", [], "VIRTUAL"),
            "LV_STYLE_CSS_OVERFLOW_SCROLLING",
        )

    def test_css_obj_dispatch_only_empty_slot_rows(self) -> None:
        raw = [
            RawRow(
                "overflow-scrolling",
                "CompSetOverFlowScrolling",
                0,
                [],
                status="VIRTUAL",
                value_kind="CSS",
                cpp_lv_symbol="LV_STYLE_CSS_OVERFLOW_SCROLLING",
            ),
            RawRow(
                "grid-template",
                "CompGridTemplate",
                2,
                [Slot("LV_STYLE_GRID_COLUMN_DSC_ARRAY")],
                status="VIRTUAL",
                value_kind="CSS",
                cpp_lv_symbol="LV_STYLE_CSS_GRID_TEMPLATE",
            ),
            RawRow(
                "width",
                "CompSetWidth",
                1,
                [Slot("LV_STYLE_WIDTH")],
                status="REAL",
                value_kind="Num",
                cpp_lv_symbol="LV_STYLE_WIDTH",
            ),
        ]
        dispatch = build_css_obj_dispatch(raw)
        self.assertEqual(
            dispatch,
            {"overflow-scrolling": "LV_STYLE_CSS_OVERFLOW_SCROLLING"},
        )

    def test_build_report_examples(self) -> None:
        data = build_report()
        groups = {tuple(g["cpp_keys"]): g for g in data["groups"]}

        self.assertIn("lvgl_value_kind", data)
        self.assertIn("prop_value_kind", data)
        self.assertIn("css_obj_dispatch", data)
        self.assertIn("css_extend_symbols", data)
        self.assertIn("display", data["css_obj_dispatch"])
        self.assertIn("LV_STYLE_CSS_DISPLAY", data["css_extend_symbols"])
        self.assertIn("LV_STYLE_CSS_OVERFLOW", data["css_extend_symbols"])
        self.assertNotIn("LV_STYLE_CSS_TRANSITION", data["css_extend_symbols"])
        self.assertEqual(data["prop_value_kind"]["LV_STYLE_FLEX_FLOW"], "Num")
        self.assertEqual(data["prop_value_kind"]["LV_STYLE_FLEX_CROSS_PLACE"], "Num")
        self.assertEqual(data["prop_value_kind"]["LV_STYLE_CSS_DISPLAY"], "CSS")

        font = groups[("font-size", "font-size-1")]
        self.assertEqual(font["status"], "REAL")
        self.assertEqual(font["slots"][0]["value_kind"], "Ptr")
        self.assertEqual(font["cpp_lv_symbol"], "LV_STYLE_TEXT_FONT")

        display = groups[("display",)]
        self.assertEqual(display["status"], "VIRTUAL")
        self.assertEqual(display["slots"], [])
        self.assertEqual(display["cpp_lv_symbol"], "LV_STYLE_CSS_DISPLAY")
        self.assertEqual(data["css_obj_dispatch"]["display"], "LV_STYLE_CSS_DISPLAY")

        flex_align = groups[("flex-align",)]
        self.assertEqual(flex_align["slots"], [])
        self.assertEqual(flex_align["cpp_lv_symbol"], "LV_STYLE_CSS_FLEX_ALIGN")

        grid_align = groups[("grid-align",)]
        self.assertEqual(grid_align["status"], "VIRTUAL")
        self.assertEqual(grid_align["slots"], [])
        self.assertEqual(grid_align["cpp_lv_symbol"], "LV_STYLE_CSS_GRID_ALIGN")
        self.assertEqual(
            data["css_obj_dispatch"]["grid-align"], "LV_STYLE_CSS_GRID_ALIGN"
        )

        grid_template = groups[("grid-template",)]
        self.assertEqual(grid_template["status"], "VIRTUAL")
        self.assertEqual(grid_template["slots"], [])
        self.assertEqual(grid_template["cpp_lv_symbol"], "LV_STYLE_CSS_GRID_TEMPLATE")
        self.assertEqual(
            data["css_obj_dispatch"]["grid-template"], "LV_STYLE_CSS_GRID_TEMPLATE"
        )
        self.assertIn("LV_STYLE_CSS_GRID_TEMPLATE", data["css_extend_symbols"])

        flex_flow = groups[("flex-flow",)]
        self.assertEqual(flex_flow["status"], "REAL")
        self.assertEqual(flex_flow["slots"][0]["lv_symbol"], "LV_STYLE_FLEX_FLOW")
        self.assertEqual(flex_flow["slots"][0]["value_kind"], "Num")

        align_items = groups[("align-items",)]
        self.assertEqual(align_items["status"], "REAL")
        self.assertEqual(align_items["slots"][0]["lv_symbol"], "LV_STYLE_FLEX_CROSS_PLACE")
        self.assertEqual(align_items["slots"][0]["value_kind"], "Num")

        column = groups[("column-spacing",)]
        self.assertEqual(column["slots"][0]["lv_symbol"], "LV_STYLE_PAD_COLUMN")
        self.assertEqual(column["slots"][0]["value_kind"], "Num")


if __name__ == "__main__":
    unittest.main()
