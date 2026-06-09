#!/usr/bin/env python3
"""Fixture tests for cpp_trans_relationship.py."""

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

from cpp_trans_relationship import (
    RawRow,
    Slot,
    build_groups,
    build_report,
    classify_slots,
    merge_key,
    slot_for_lv_symbol,
)


class CppTransRelationshipFixtures(unittest.TestCase):
    def test_slot_baseline_vs_extended(self) -> None:
        lv_to_trans = {"LV_STYLE_WIDTH": "width", "LV_STYLE_FLEX_FLOW": "display"}
        lv_match = {"LV_STYLE_WIDTH": True, "LV_STYLE_FLEX_FLOW": True}
        baseline = slot_for_lv_symbol("LV_STYLE_WIDTH", lv_to_trans, lv_match)
        self.assertEqual(baseline.trans_key, "width")
        extended = slot_for_lv_symbol("LV_STYLE_FLEX_FLOW", {}, lv_match)
        self.assertEqual(extended.trans_key, "")

    def test_classify_real_and_extended(self) -> None:
        lv_match = {"LV_STYLE_TEXT_FONT": True, "LV_STYLE_FLEX_FLOW": True}
        real = classify_slots(
            [Slot("LV_STYLE_TEXT_FONT", "font-size")],
            lv_match,
        )
        self.assertEqual(real, "REAL")
        extended = classify_slots(
            [Slot("LV_STYLE_FLEX_FLOW", "")],
            lv_match,
        )
        self.assertEqual(extended, "VIRTUAL")
        empty = classify_slots([], lv_match)
        self.assertEqual(empty, "VIRTUAL")

    def test_merge_width_variants(self) -> None:
        lv_match = {"LV_STYLE_WIDTH": True}
        raw = [
            RawRow("width", "CompSetWidth", 1, [Slot("LV_STYLE_WIDTH", "width")]),
            RawRow("width_pct", "CompSetWidthPch", 1, [Slot("LV_STYLE_WIDTH", "width")]),
        ]
        groups = build_groups(raw, lv_match)
        width_group = next(g for g in groups if "width" in g.cpp_keys)
        self.assertEqual(width_group.status, "REAL")
        self.assertEqual(width_group.cpp_keys, ["width", "width_pct"])
        self.assertEqual(merge_key(width_group.slots), ("LV_STYLE_WIDTH", "width"))

    def test_build_report_examples(self) -> None:
        data = build_report()
        groups = {tuple(g["cpp_keys"]): g for g in data["groups"]}

        font = groups[("font-size", "font-size-1")]
        self.assertEqual(font["status"], "REAL")
        self.assertEqual(font["slots"][0]["trans_key"], "font-size")

        display = groups[("display",)]
        self.assertEqual(display["status"], "VIRTUAL")
        self.assertEqual(display["slots"], [])

        flex_flow = groups[("flex-flow",)]
        self.assertEqual(flex_flow["status"], "VIRTUAL")
        self.assertEqual(flex_flow["slots"][0]["trans_key"], "")

        column = groups[("column-spacing",)]
        self.assertEqual(column["slots"][0]["trans_key"], "padding-column")


if __name__ == "__main__":
    unittest.main()
