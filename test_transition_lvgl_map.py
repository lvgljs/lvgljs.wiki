#!/usr/bin/env python3
"""Fixture tests for transition_lvgl_map.py alias rules."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

_WIKI_DIR = Path(__file__).resolve().parent
_SCRIPTS = _WIKI_DIR.parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
if str(_WIKI_DIR) not in sys.path:
    sys.path.insert(0, str(_WIKI_DIR))

from transition_lvgl_map import alias_label, build_map, build_trans_to_key, build_trans_to_status

RELATIONSHIP_JSON = _WIKI_DIR / "style_relationship_report.json"


def entry_by_trans_key(data: dict, trans_key: str) -> dict:
    for entry in data["entries"]:
        if entry["trans_key"] == trans_key:
            return entry
    raise KeyError(trans_key)


class TransitionLvglMapFixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        relationship = json.loads(RELATIONSHIP_JSON.read_text(encoding="utf-8"))
        cls.trans_to_key = build_trans_to_key(relationship)
        cls.data = build_map()

    def test_real_single_mismatch_aliases(self) -> None:
        self.assertEqual(self.trans_to_key["padding-column"], "column-spacing")
        self.assertEqual(self.trans_to_key["img-recolor"], "recolor")
        self.assertEqual(self.trans_to_key["shadow-ofs-x"], "shadow-offset-x")
        self.assertEqual(self.trans_to_key["line-height"], "line-spacing")
        self.assertEqual(self.trans_to_key["animate-time"], "style-transition-time")

    def test_virtual_multi_transition_not_aliased(self) -> None:
        self.assertNotIn("img-opacity", self.trans_to_key)
        self.assertNotIn("opacity", self.trans_to_key)
        self.assertNotIn("transform-rotate", self.trans_to_key)

    def test_identity_width(self) -> None:
        entry = entry_by_trans_key(self.data, "width")
        self.assertEqual(entry["key"], "width")
        self.assertFalse(entry["alias"])

    def test_alias_column_spacing(self) -> None:
        entry = entry_by_trans_key(self.data, "padding-column")
        self.assertEqual(entry["key"], "column-spacing")
        self.assertTrue(entry["alias"])
        self.assertEqual(entry["trans_id"], 21)

    def test_entry_count_matches_compare(self) -> None:
        compare = json.loads((_WIKI_DIR / "transition_lvgl_compare.json").read_text())
        self.assertEqual(
            self.data["summary"]["entry_count"],
            compare["summary"]["entry_count"],
        )

    def test_summary_alias_count(self) -> None:
        self.assertEqual(self.data["summary"]["aliased"], 10)
        self.assertEqual(self.data["summary"]["identity"], 73)
        self.assertEqual(self.data["summary"]["typo_workarounds"], 1)

    def test_boder_post_typo_workaround(self) -> None:
        entry = entry_by_trans_key(self.data, "boder-post")
        self.assertEqual(entry["key"], "border-post")
        self.assertEqual(entry["trans_key"], "boder-post")
        self.assertFalse(entry["alias"])
        self.assertTrue(entry["typo_workaround"])

    def test_alias_label_real_equal_and_virtual_no(self) -> None:
        relationship = json.loads(RELATIONSHIP_JSON.read_text(encoding="utf-8"))
        trans_to_status = build_trans_to_status(relationship)
        self.assertEqual(
            alias_label(entry_by_trans_key(self.data, "width"), trans_to_status),
            "equal",
        )
        self.assertEqual(
            alias_label(entry_by_trans_key(self.data, "display"), trans_to_status),
            "no",
        )
        self.assertEqual(
            alias_label(entry_by_trans_key(self.data, "padding-column"), trans_to_status),
            "yes",
        )
        self.assertEqual(
            alias_label(entry_by_trans_key(self.data, "boder-post"), trans_to_status),
            "typo",
        )


if __name__ == "__main__":
    raise SystemExit(unittest.main())
