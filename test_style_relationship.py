#!/usr/bin/env python3
"""Fixture tests for style_relationship.py classifier."""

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

from style_relationship import (
    build_report,
    row_by_key,
    unused_row,
)


class StyleRelationshipFixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rows, cls.payload = build_report()

    def test_width_real(self) -> None:
        row = row_by_key(self.rows, "width")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "REAL")
        self.assertIn("width", row.cpp_keys)
        self.assertIn("width_pct", row.cpp_keys)
        self.assertEqual(row.lv, "LV_STYLE_WIDTH")
        self.assertEqual(row.transition_keys, ["width"])

    def test_font_size_real(self) -> None:
        row = row_by_key(self.rows, "font-size")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "REAL")
        self.assertIn("font-size-1", row.cpp_keys)
        self.assertEqual(row.lv, "LV_STYLE_TEXT_FONT")

    def test_padding_top_real(self) -> None:
        row = row_by_key(self.rows, "padding-top")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "REAL")
        self.assertEqual(row.lv, "LV_STYLE_PAD_TOP")

    def test_padding_shorthand_virtual(self) -> None:
        row = row_by_key(self.rows, "padding")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "VIRTUAL")
        self.assertEqual(len(row.cpp_keys), 4)

    def test_transform_shorthand_virtual(self) -> None:
        row = row_by_key(self.rows, "transform")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "VIRTUAL")
        self.assertIn("translateX", row.cpp_keys)
        self.assertIn("img-scale", row.cpp_keys)

    def test_flex_direction_virtual(self) -> None:
        row = row_by_key(self.rows, "flex-direction")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "VIRTUAL")
        self.assertEqual(row.cpp_keys, ["flex-flow"])

    def test_scroll_dir_error(self) -> None:
        row = row_by_key(self.rows, "scroll-dir")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "ERROR")
        self.assertEqual(row.cpp_keys, ["scroll-dir"])

    def test_transition_delay_virtual(self) -> None:
        row = row_by_key(self.rows, "transition-delay")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "VIRTUAL")
        self.assertEqual(row.cpp_keys, ["transition"])
        self.assertEqual(row.lv, "LV_STYLE_TRANSITION")
        self.assertEqual(
            row.transition_keys,
            [
                "transition-delay",
                "transition-duration",
                "transition-property",
                "transition-timing-function",
            ],
        )
        self.assertEqual(
            row.transition,
            "transition-delay / transition-duration / transition-property / transition-timing-function",
        )

    def test_flex_align_unused(self) -> None:
        row = unused_row(self.rows, "flex-align")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "UNUSED")
        self.assertEqual(row.key, "-")

    def test_opacity_virtual_mixed_lv(self) -> None:
        row = row_by_key(self.rows, "opacity")
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row.status, "VIRTUAL")
        self.assertIn("opacity", row.cpp_keys)
        self.assertIn("img-opacity", row.cpp_keys)
        self.assertEqual(row.transition_keys, ["img-opacity", "opacity"])

    def test_summary_counts(self) -> None:
        s = self.payload["summary"]
        self.assertGreater(s["REAL"], 0)
        self.assertGreater(s["VIRTUAL"], 0)
        self.assertEqual(s["ERROR"], 1)
        self.assertGreaterEqual(s["UNUSED"], 1)
        self.assertEqual(s["transition_mismatched"], 0)


if __name__ == "__main__":
    unittest.main()
