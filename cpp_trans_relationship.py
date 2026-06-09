#!/usr/bin/env python3
"""Cpp handler keys to transition keys via lv_style_set_* and compare JSON.

Writes doc/wiki/cpp_trans_relationship.json and Cpp-Trans-Relationship-Report.md.

CI: python doc/wiki/cpp_trans_relationship.py --check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

WIKI_DIR = Path(__file__).resolve().parent
_SCRIPTS = WIKI_DIR.parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from codegen_utils import ROOT, is_stale, write_if_changed

GEN_SCRIPT = "doc/wiki/cpp_trans_relationship.py"
STYLE_CPP = ROOT / "src/render/native/core/style/style.cpp"
STYLE_GLOB = ROOT / "src/render/native/core/style"
COMPARE_JSON = WIKI_DIR / "transition_lvgl_compare.json"
OUTPUT_JSON = WIKI_DIR / "cpp_trans_relationship.json"
OUTPUT_MD = WIKI_DIR / "Cpp-Trans-Relationship-Report.md"

MAP_ENTRY_RE = re.compile(r'\{"([^"]+)",\s*&(\w+)\}')
SETTER_RE = re.compile(r"lv_style_set_([a-z0-9_]+)\s*\(")

STATUS_ORDER = {"REAL": 0, "VIRTUAL": 1}


@dataclass(frozen=True)
class Slot:
    lv_symbol: str
    trans_key: str

    def as_dict(self) -> dict[str, str]:
        return {"lv_symbol": self.lv_symbol, "trans_key": self.trans_key}


@dataclass
class RawRow:
    cpp_key: str
    handler: str
    setter_count: int
    slots: list[Slot]


@dataclass
class GroupRow:
    cpp_keys: list[str]
    slots: list[Slot]
    status: str


def setter_suffix_to_lv_symbol(suffix: str) -> str:
    return "LV_STYLE_" + "_".join(part.upper() for part in suffix.split("_"))


def extract_function_body(name: str, text: str) -> str:
    match = re.search(rf"(?:static\s+)?void\s+{re.escape(name)}\s*\([^{{]*\{{", text)
    if not match:
        return ""
    start = match.end() - 1
    depth = 0
    for index, char in enumerate(text[start:], start=start):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return ""


def parse_style_manager_entries(style_cpp: str) -> list[tuple[str, str]]:
    block = re.search(r"StyleManager::styles\s*\{(.*?)\};", style_cpp, re.S)
    if not block:
        raise RuntimeError(f"StyleManager::styles not found in {STYLE_CPP}")
    return MAP_ENTRY_RE.findall(block.group(1))


def load_style_sources() -> str:
    parts: list[str] = []
    for path in sorted(STYLE_GLOB.rglob("*.cpp")):
        parts.append(path.read_text(encoding="utf-8"))
    return "\n".join(parts)


def load_baseline(compare: dict[str, Any]) -> tuple[list[dict[str, str]], dict[str, str], dict[str, bool]]:
    baseline: list[dict[str, str]] = []
    lv_to_trans: dict[str, str] = {}
    lv_match: dict[str, bool] = {}
    for entry in compare["entries"]:
        trans_key = entry["trans_key"]
        lv_symbol = entry["lv_symbol"]
        if not lv_symbol:
            continue
        baseline.append({"trans_key": trans_key, "lv_symbol": lv_symbol})
        if entry.get("match"):
            if lv_symbol in lv_to_trans and lv_to_trans[lv_symbol] != trans_key:
                raise RuntimeError(
                    f"compare JSON: multiple trans_key for {lv_symbol!r}"
                )
            lv_to_trans[lv_symbol] = trans_key
        lv_match[lv_symbol] = bool(entry.get("match"))
    return baseline, lv_to_trans, lv_match


def slot_for_lv_symbol(
    lv_symbol: str,
    lv_to_trans: dict[str, str],
    lv_match: dict[str, bool],
) -> Slot:
    if lv_symbol in lv_to_trans and lv_match.get(lv_symbol):
        return Slot(lv_symbol=lv_symbol, trans_key=lv_to_trans[lv_symbol])
    return Slot(lv_symbol=lv_symbol, trans_key="")


def parse_handler_slots(
    body: str,
    lv_to_trans: dict[str, str],
    lv_match: dict[str, bool],
) -> list[Slot]:
    suffixes = SETTER_RE.findall(body)
    symbols = [setter_suffix_to_lv_symbol(suffix) for suffix in suffixes]
    unique = list(dict.fromkeys(symbols))
    return [
        slot_for_lv_symbol(symbol, lv_to_trans, lv_match)
        for symbol in unique
    ]


def classify_slots(slots: list[Slot], lv_match: dict[str, bool]) -> str:
    if len(slots) != 1:
        return "VIRTUAL"
    slot = slots[0]
    if not slot.trans_key:
        return "VIRTUAL"
    if not lv_match.get(slot.lv_symbol):
        return "VIRTUAL"
    return "REAL"


def merge_key(slots: list[Slot]) -> tuple[str, str] | None:
    if len(slots) != 1:
        return None
    slot = slots[0]
    return (slot.lv_symbol, slot.trans_key)


def build_raw_rows(
    entries: list[tuple[str, str]],
    combined_cpp: str,
    lv_to_trans: dict[str, str],
    lv_match: dict[str, bool],
) -> list[RawRow]:
    rows: list[RawRow] = []
    for cpp_key, handler in entries:
        body = extract_function_body(handler, combined_cpp)
        if not body:
            raise RuntimeError(f"handler {handler!r} for cpp_key {cpp_key!r} not found")
        suffixes = SETTER_RE.findall(body)
        slots = parse_handler_slots(body, lv_to_trans, lv_match)
        rows.append(
            RawRow(
                cpp_key=cpp_key,
                handler=handler,
                setter_count=len(suffixes),
                slots=slots,
            )
        )
    return rows


def build_groups(raw: list[RawRow], lv_match: dict[str, bool]) -> list[GroupRow]:
    merge_buckets: dict[tuple[str, str], list[str]] = {}
    singles: list[RawRow] = []

    for row in raw:
        key = merge_key(row.slots)
        if key is None or row.setter_count != 1:
            singles.append(row)
            continue
        merge_buckets.setdefault(key, []).append(row.cpp_key)

    groups: list[GroupRow] = []
    for key in sorted(merge_buckets):
        cpp_keys = sorted(merge_buckets[key])
        lv_symbol, trans_key = key
        slots = [Slot(lv_symbol=lv_symbol, trans_key=trans_key)]
        groups.append(
            GroupRow(
                cpp_keys=cpp_keys,
                slots=slots,
                status=classify_slots(slots, lv_match),
            )
        )

    for row in singles:
        groups.append(
            GroupRow(
                cpp_keys=[row.cpp_key],
                slots=list(row.slots),
                status=classify_slots(row.slots, lv_match),
            )
        )

    groups.sort(
        key=lambda group: (
            STATUS_ORDER.get(group.status, 9),
            group.cpp_keys[0],
        )
    )
    return groups


def build_report() -> dict[str, Any]:
    compare = json.loads(COMPARE_JSON.read_text(encoding="utf-8"))
    mismatched = compare.get("summary", {}).get("mismatched", 0)
    if mismatched:
        raise RuntimeError(
            f"{COMPARE_JSON.name}: summary.mismatched={mismatched} (fix compare first)"
        )

    baseline, lv_to_trans, lv_match = load_baseline(compare)
    style_cpp = STYLE_CPP.read_text(encoding="utf-8")
    entries = parse_style_manager_entries(style_cpp)
    combined_cpp = load_style_sources()
    raw = build_raw_rows(entries, combined_cpp, lv_to_trans, lv_match)
    groups = build_groups(raw, lv_match)

    real_count = sum(1 for group in groups if group.status == "REAL")
    virtual_count = sum(1 for group in groups if group.status == "VIRTUAL")

    return {
        "generated_by": GEN_SCRIPT,
        "sources": {
            "style_cpp": str(STYLE_CPP.relative_to(ROOT)).replace("\\", "/"),
            "compare_json": str(COMPARE_JSON.relative_to(ROOT)).replace("\\", "/"),
        },
        "summary": {
            "cpp_key_count": len(raw),
            "group_count": len(groups),
            "real": real_count,
            "virtual": virtual_count,
            "baseline_count": len(baseline),
        },
        "keys": {
            "cpp_keys": sorted(row.cpp_key for row in raw),
            "baseline": baseline,
        },
        "raw": [
            {
                "cpp_key": row.cpp_key,
                "handler": row.handler,
                "setter_count": row.setter_count,
                "slots": [slot.as_dict() for slot in row.slots],
            }
            for row in raw
        ],
        "groups": [
            {
                "cpp_keys": group.cpp_keys,
                "slots": [slot.as_dict() for slot in group.slots],
                "status": group.status,
            }
            for group in groups
        ],
    }


def format_slots_cell(slots: list[dict[str, str]]) -> str:
    if not slots:
        return "-"
    parts: list[str] = []
    for slot in slots:
        lv_symbol = slot["lv_symbol"]
        trans_key = slot["trans_key"]
        if trans_key:
            parts.append(f"{lv_symbol} -> {trans_key}")
        else:
            parts.append(f"{lv_symbol} (extended)")
    return " / ".join(parts)


def render_markdown(data: dict[str, Any]) -> str:
    summary = data["summary"]
    lines = [
        "# C++ to transition relationship "
        f"({summary['cpp_key_count']} cpp_keys, {summary['group_count']} groups)",
        "",
        f"Generated by `{GEN_SCRIPT}`. Do not edit by hand.",
        "",
        f"Machine-readable output: [cpp_trans_relationship.json](cpp_trans_relationship.json).",
        "",
        f"**Summary:** REAL {summary['real']}, VIRTUAL {summary['virtual']} | "
        f"baseline {summary['baseline_count']}",
        "",
        "| cpp_keys | lv_symbol / trans_key | status |",
        "|----------|------------------------|--------|",
    ]
    for group in data["groups"]:
        cpp_cell = ", ".join(f"`{key}`" for key in group["cpp_keys"])
        lines.append(
            f"| {cpp_cell} | {format_slots_cell(group['slots'])} | {group['status']} |"
        )
    return "\n".join(lines) + "\n"


def render_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def run_check(json_content: str, md_content: str) -> int:
    stale: list[Path] = []
    if is_stale(OUTPUT_JSON, json_content):
        stale.append(OUTPUT_JSON)
    if is_stale(OUTPUT_MD, md_content):
        stale.append(OUTPUT_MD)
    if stale:
        rel = ", ".join(str(path.relative_to(ROOT)) for path in stale)
        print(f"{rel} missing or stale; run: python {GEN_SCRIPT}", file=sys.stderr)
        return 1
    print("cpp_trans_relationship outputs are up to date")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify outputs are up to date (no write)",
    )
    args = parser.parse_args()

    try:
        data = build_report()
        json_content = render_json(data)
        md_content = render_markdown(data)
        summary = data["summary"]
        print(
            f"cpp_keys: {summary['cpp_key_count']} | groups: {summary['group_count']} | "
            f"REAL: {summary['real']} | VIRTUAL: {summary['virtual']}"
        )

        if args.check:
            return run_check(json_content, md_content)

        if write_if_changed(OUTPUT_JSON, json_content):
            print(f"Wrote {OUTPUT_JSON.relative_to(ROOT)}")
        else:
            print(f"{OUTPUT_JSON.relative_to(ROOT)} is up to date")
        if write_if_changed(OUTPUT_MD, md_content):
            print(f"Wrote {OUTPUT_MD.relative_to(ROOT)}")
        else:
            print(f"{OUTPUT_MD.relative_to(ROOT)} is up to date")
        return 0
    except (RuntimeError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
