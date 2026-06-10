#!/usr/bin/env python3
"""Cpp handler keys to LVGL style symbols via lv_style_set_* scans.

Self-contained: inputs are the lvgljs style sources and the LVGL value-kind scan,
both read at fixed git refs (the same refs as transition_lvgl_compare.py) so the
audit is stable regardless of the working tree. The transition (animation) linkage
is recovered downstream by joining lv_symbol with transition_lvgl_compare.json.

REAL  = handler writes exactly one real LVGL style prop.
VIRTUAL = obj-dispatch (no slots) or multi-slot handler.

Writes doc/wiki/cpp_lv_symbol_mapping.json and Cpp-Lv-Symbol-Mapping-Report.md.

CI: python doc/wiki/cpp_lv_symbol_mapping.py --check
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

from codegen_utils import (
    ROOT,
    is_stale,
    list_git_files_at_ref,
    read_git_file_at_ref,
    write_if_changed,
)

GEN_SCRIPT = "doc/wiki/cpp_lv_symbol_mapping.py"
STYLE_CPP_RELPATH = "src/render/native/core/style/style.cpp"
STYLE_DIR_RELPATH = "src/render/native/core/style"
OUTPUT_JSON = _SCRIPTS / "cpp_lv_symbol_mapping.json"
OUTPUT_MD = WIKI_DIR / "Cpp-Lv-Symbol-Mapping-Report.md"

# lvgljs style sources are pinned to a fixed git ref (the same ref as
# transition_lvgl_compare.py's trans.ts baseline) so the audit is stable when the
# working tree diverges. Read via `git show <ref>:<relpath>` from the repo root.
LVGLJS_REF = "22819e608442143e8521bbd8e13b594bb59c2d86"

# LVGL value-kind scan is pinned to a fixed git ref (same ref as the compare
# baseline) so the audit is stable when the deps/lvgl submodule is checked out
# at a different version. Read via `git show <ref>:<relpath>` from deps/lvgl.
LVGL_DIR = ROOT / "deps/lvgl"
LVGL_REF = "v8.3.0"
LVGL_SCAN_RELPATHS = [
    "src/core/lv_obj_style_gen.c",
    "src/extra/layouts/flex/lv_flex.c",
    "src/extra/layouts/grid/lv_grid.c",
]

MAP_ENTRY_RE = re.compile(r'\{"([^"]+)",\s*&(\w+)\}')
SETTER_RE = re.compile(r"lv_style_set_([a-z0-9_]+)\s*\(")
SETTER_FN_RE = re.compile(r"void\s+(lv_(?:obj_set_style|style_set)_[a-z0-9_]+)\s*\(")
VALUE_KIND_RE = re.compile(
    r"lv_style_value_t\s+v\s*=\s*\{[^}]*\.(num|color|ptr)\s*=",
    re.S,
)
STYLE_PROP_RE = re.compile(
    r"lv_(?:obj_set_local_style_prop|style_set_prop)\s*\(\s*[^,]+,\s*(LV_STYLE_[A-Z0-9_]+)",
)

OBJ_DISPATCH_CALL_RE = re.compile(
    r"\blv_(?:obj|chart|img|label)_[a-z0-9_]+\s*\(",
)

STATUS_ORDER = {"REAL": 0, "VIRTUAL": 1}
VALUE_KIND_MAP = {"num": "Num", "color": "Color", "ptr": "Ptr"}


@dataclass(frozen=True)
class Slot:
    lv_symbol: str
    value_kind: str = ""

    def as_dict(self) -> dict[str, str]:
        out = {"lv_symbol": self.lv_symbol}
        if self.value_kind:
            out["value_kind"] = self.value_kind
        return out

    @classmethod
    def from_dict(cls, item: dict[str, str]) -> Slot:
        return cls(
            lv_symbol=item["lv_symbol"],
            value_kind=item.get("value_kind", ""),
        )


@dataclass
class RawRow:
    cpp_key: str
    handler: str
    setter_count: int
    slots: list[Slot]
    status: str = ""
    value_kind: str = ""
    cpp_lv_symbol: str = ""
    order_index: int = 0


@dataclass
class GroupRow:
    cpp_keys: list[str]
    slots: list[Slot]
    status: str
    cpp_lv_symbol: str = ""
    order_index: int = 0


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
        raise RuntimeError(f"StyleManager::styles not found in {STYLE_CPP_RELPATH}")
    return MAP_ENTRY_RE.findall(block.group(1))


def load_style_sources() -> str:
    """All *.cpp under the style dir, read at the pinned lvgljs ref.

    Files missing at the ref are skipped (discarded) per the audit being pinned to
    a fixed version rather than the working tree.
    """
    parts: list[str] = []
    for relpath in sorted(list_git_files_at_ref(ROOT, LVGLJS_REF, STYLE_DIR_RELPATH)):
        if not relpath.endswith(".cpp"):
            continue
        try:
            parts.append(read_git_file_at_ref(ROOT, LVGLJS_REF, relpath))
        except RuntimeError:
            continue
    return "\n".join(parts)


def is_obj_dispatch_handler(body: str, setter_count: int) -> bool:
    return setter_count == 0 and bool(OBJ_DISPATCH_CALL_RE.search(body))


def _upper_snake_token(token: str) -> str:
    """scaleX -> SCALE_X, overflow -> OVERFLOW."""
    chars: list[str] = []
    for index, char in enumerate(token):
        if char.isupper() and index > 0 and token[index - 1].islower():
            chars.append("_")
        chars.append(char.upper())
    return "".join(chars)


def cpp_key_to_css_symbol(cpp_key: str) -> str:
    tokens: list[str] = []
    for hyphen_part in cpp_key.split("-"):
        for piece in hyphen_part.split("_"):
            if piece:
                tokens.append(_upper_snake_token(piece))
    return "LV_STYLE_CSS_" + "_".join(tokens)


def infer_lv_symbol(cpp_key: str, slots: list[Slot], status: str) -> str:
    """REAL -> slots[0].lv_symbol; otherwise inferred from cpp_key."""
    if status == "REAL" and slots:
        return slots[0].lv_symbol
    return cpp_key_to_css_symbol(cpp_key)


def build_css_obj_dispatch(raw: list[RawRow]) -> dict[str, str]:
    dispatch: dict[str, str] = {}
    for row in raw:
        if not row.slots:
            dispatch[row.cpp_key] = row.cpp_lv_symbol
    return dict(sorted(dispatch.items()))


def build_css_extend_symbols(raw: list[RawRow]) -> list[str]:
    return sorted({row.cpp_lv_symbol for row in raw if not row.slots})


def scan_lvgl_value_kinds(lvgl_ref: str = LVGL_REF) -> dict[str, str]:
    kinds: dict[str, str] = {}
    conflicts: list[str] = []

    for relpath in LVGL_SCAN_RELPATHS:
        text = read_git_file_at_ref(LVGL_DIR, lvgl_ref, relpath)
        for match in SETTER_FN_RE.finditer(text):
            fn_name = match.group(1)
            body = extract_function_body(fn_name, text)
            if not body:
                continue
            kind_match = VALUE_KIND_RE.search(body)
            prop_match = STYLE_PROP_RE.search(body)
            if not kind_match or not prop_match:
                continue
            kind = VALUE_KIND_MAP[kind_match.group(1)]
            symbol = prop_match.group(1)
            if symbol in kinds and kinds[symbol] != kind:
                conflicts.append(
                    f"{symbol}: {kinds[symbol]} vs {kind} in {relpath}"
                )
            else:
                kinds[symbol] = kind

    if conflicts:
        raise RuntimeError(
            "lvgl_value_kind scan conflicts:\n" + "\n".join(conflicts)
        )
    return dict(sorted(kinds.items()))


def parse_handler_slots(body: str) -> list[Slot]:
    suffixes = SETTER_RE.findall(body)
    symbols = [setter_suffix_to_lv_symbol(suffix) for suffix in suffixes]
    unique = list(dict.fromkeys(symbols))
    return [Slot(lv_symbol=symbol) for symbol in unique]


def is_css_extend_symbol(lv_symbol: str) -> bool:
    return lv_symbol.startswith("LV_STYLE_CSS_")


def classify_slots(slots: list[Slot]) -> str:
    """REAL = exactly one real LVGL style prop; otherwise VIRTUAL."""
    if len(slots) != 1:
        return "VIRTUAL"
    slot = slots[0]
    if not slot.lv_symbol or is_css_extend_symbol(slot.lv_symbol):
        return "VIRTUAL"
    return "REAL"


def merge_key(slots: list[Slot]) -> str | None:
    if len(slots) != 1:
        return None
    return slots[0].lv_symbol


def slot_value_kind(slot: Slot, lvgl_kinds: dict[str, str]) -> str:
    if not slot.lv_symbol or is_css_extend_symbol(slot.lv_symbol):
        return "CSS"
    if slot.lv_symbol not in lvgl_kinds:
        raise RuntimeError(f"lv_symbol {slot.lv_symbol!r} missing from LVGL value kind scan")
    return lvgl_kinds[slot.lv_symbol]


def row_value_kind(slots: list[Slot], lvgl_kinds: dict[str, str]) -> str:
    if len(slots) == 1:
        return slot_value_kind(slots[0], lvgl_kinds)
    return "CSS"


def annotate_slot_kinds(
    slots: list[Slot],
    lvgl_kinds: dict[str, str],
) -> list[Slot]:
    return [
        Slot(
            lv_symbol=slot.lv_symbol,
            value_kind=slot_value_kind(slot, lvgl_kinds),
        )
        for slot in slots
    ]


def build_raw_rows(
    entries: list[tuple[str, str]],
    combined_cpp: str,
    lvgl_kinds: dict[str, str],
) -> list[RawRow]:
    rows: list[RawRow] = []
    for order_index, (cpp_key, handler) in enumerate(entries):
        body = extract_function_body(handler, combined_cpp)
        if not body:
            raise RuntimeError(f"handler {handler!r} for cpp_key {cpp_key!r} not found")
        suffixes = SETTER_RE.findall(body)
        slots = parse_handler_slots(body)
        status = classify_slots(slots)
        if not slots and not is_obj_dispatch_handler(body, len(suffixes)):
            raise RuntimeError(
                f"{cpp_key}: empty-slot handler is not obj-dispatch "
                "(expected lv_obj_/lv_chart_/lv_img_/lv_label_ call)"
            )
        slots = annotate_slot_kinds(slots, lvgl_kinds)
        rows.append(
            RawRow(
                cpp_key=cpp_key,
                handler=handler,
                setter_count=len(suffixes),
                slots=slots,
                status=status,
                value_kind=row_value_kind(slots, lvgl_kinds),
                cpp_lv_symbol=infer_lv_symbol(cpp_key, slots, status),
                order_index=order_index,
            )
        )
    return rows


def build_groups(raw: list[RawRow], lvgl_kinds: dict[str, str]) -> list[GroupRow]:
    key_order: dict[str, int] = {row.cpp_key: row.order_index for row in raw}
    merge_buckets: dict[str, list[str]] = {}
    singles: list[RawRow] = []

    for row in raw:
        key = merge_key(row.slots)
        if key is None or row.setter_count != 1:
            singles.append(row)
            continue
        merge_buckets.setdefault(key, []).append(row.cpp_key)

    def keys_in_style_order(cpp_keys: list[str]) -> list[str]:
        return sorted(cpp_keys, key=lambda key: key_order[key])

    def group_order_index(cpp_keys: list[str]) -> int:
        return min(key_order[key] for key in cpp_keys)

    groups: list[GroupRow] = []
    for lv_symbol, cpp_keys in merge_buckets.items():
        ordered_keys = keys_in_style_order(cpp_keys)
        slots = annotate_slot_kinds([Slot(lv_symbol=lv_symbol)], lvgl_kinds)
        status = classify_slots(slots)
        groups.append(
            GroupRow(
                cpp_keys=ordered_keys,
                slots=slots,
                status=status,
                cpp_lv_symbol=infer_lv_symbol(ordered_keys[0], slots, status),
                order_index=group_order_index(ordered_keys),
            )
        )

    for row in singles:
        groups.append(
            GroupRow(
                cpp_keys=[row.cpp_key],
                slots=list(row.slots),
                status=row.status,
                cpp_lv_symbol=row.cpp_lv_symbol,
                order_index=row.order_index,
            )
        )

    groups.sort(
        key=lambda group: (
            STATUS_ORDER.get(group.status, 9),
            group.order_index,
        )
    )
    return groups


def validate_audit_kinds(
    groups: list[GroupRow],
    lvgl_kinds: dict[str, str],
) -> None:
    scanned_symbols: set[str] = set()
    css_symbols: set[str] = set()
    missing_scan: set[str] = set()

    for group in groups:
        for slot in group.slots:
            if not slot.lv_symbol:
                continue
            if is_css_extend_symbol(slot.lv_symbol):
                css_symbols.add(slot.lv_symbol)
            else:
                if slot.lv_symbol not in lvgl_kinds:
                    missing_scan.add(slot.lv_symbol)
                scanned_symbols.add(slot.lv_symbol)

    overlap = scanned_symbols & css_symbols
    if overlap:
        raise RuntimeError(
            "lv_symbol tagged both LVGL-scanned and CSS-virtual: "
            + ", ".join(sorted(overlap))
        )
    if missing_scan:
        raise RuntimeError(
            "REAL symbols missing from LVGL scan: "
            + ", ".join(sorted(missing_scan))
        )


def build_prop_value_kind(
    groups: list[GroupRow],
    lvgl_kinds: dict[str, str],
    css_symbols: list[str],
) -> dict[str, str]:
    result: dict[str, str] = {}
    for group in groups:
        for slot in group.slots:
            symbol = slot.lv_symbol
            if not symbol:
                continue
            if is_css_extend_symbol(symbol):
                result[symbol] = "CSS"
            else:
                result[symbol] = lvgl_kinds[symbol]
    for symbol in css_symbols:
        result[symbol] = "CSS"
    return dict(sorted(result.items()))


def build_report() -> dict[str, Any]:
    lvgl_kinds = scan_lvgl_value_kinds(LVGL_REF)
    style_cpp = read_git_file_at_ref(ROOT, LVGLJS_REF, STYLE_CPP_RELPATH)
    entries = parse_style_manager_entries(style_cpp)
    combined_cpp = load_style_sources()
    raw = build_raw_rows(entries, combined_cpp, lvgl_kinds)
    css_obj_dispatch = build_css_obj_dispatch(raw)
    css_extend_symbols = build_css_extend_symbols(raw)
    groups = build_groups(raw, lvgl_kinds)
    validate_audit_kinds(groups, lvgl_kinds)
    prop_value_kind = build_prop_value_kind(groups, lvgl_kinds, css_extend_symbols)

    real_count = sum(1 for group in groups if group.status == "REAL")
    virtual_count = sum(1 for group in groups if group.status == "VIRTUAL")

    return {
        "generated_by": GEN_SCRIPT,
        "sources": {
            "style_cpp": STYLE_CPP_RELPATH,
            "style_cpp_ref": LVGLJS_REF,
            "lvgl_ref": LVGL_REF,
        },
        "summary": {
            "cpp_key_count": len(raw),
            "group_count": len(groups),
            "real": real_count,
            "virtual": virtual_count,
            "lvgl_value_kind_count": len(lvgl_kinds),
            "prop_value_kind_count": len(prop_value_kind),
            "css_obj_dispatch_count": len(css_obj_dispatch),
            "css_extend_symbols_count": len(css_extend_symbols),
        },
        "css_obj_dispatch": css_obj_dispatch,
        "css_extend_symbols": css_extend_symbols,
        "keys": {
            "cpp_keys": sorted(row.cpp_key for row in raw),
        },
        "lvgl_value_kind": lvgl_kinds,
        "prop_value_kind": prop_value_kind,
        "raw": [
            {
                "cpp_key": row.cpp_key,
                "handler": row.handler,
                "setter_count": row.setter_count,
                "slots": [slot.as_dict() for slot in row.slots],
                "status": row.status,
                "value_kind": row.value_kind,
                "cpp_lv_symbol": row.cpp_lv_symbol,
            }
            for row in raw
        ],
        "groups": [
            {
                "cpp_keys": group.cpp_keys,
                "slots": [slot.as_dict() for slot in group.slots],
                "status": group.status,
                "cpp_lv_symbol": group.cpp_lv_symbol,
            }
            for group in groups
        ],
    }


def format_slots_cell(slots: list[dict[str, str]], cpp_lv_symbol: str = "") -> str:
    if not slots:
        return f"{cpp_lv_symbol} (obj-dispatch)" if cpp_lv_symbol else "-"
    parts: list[str] = []
    for slot in slots:
        lv_symbol = slot["lv_symbol"]
        kind = slot.get("value_kind", "")
        label = f"{lv_symbol} [{kind}]" if kind else lv_symbol
        parts.append(label)
    return " / ".join(parts)


def render_markdown(data: dict[str, Any]) -> str:
    summary = data["summary"]
    lines = [
        "# C++ to LVGL symbol mapping "
        f"({summary['cpp_key_count']} cpp_keys, {summary['group_count']} groups)",
        "",
        f"Generated by `{GEN_SCRIPT}`. Do not edit by hand.",
        "",
        f"Machine-readable output: [cpp_lv_symbol_mapping.json](cpp_lv_symbol_mapping.json).",
        "",
        f"**Summary:** REAL {summary['real']}, "
        f"VIRTUAL {summary['virtual']} | "
        f"lvgl_value_kind {summary['lvgl_value_kind_count']} | "
        f"prop_value_kind {summary['prop_value_kind_count']}",
        "",
        "| cpp_keys | lv_symbol | status |",
        "|----------|-----------|--------|",
    ]
    for group in data["groups"]:
        cpp_cell = ", ".join(f"`{key}`" for key in group["cpp_keys"])
        slots_cell = format_slots_cell(group["slots"], group.get("cpp_lv_symbol", ""))
        lines.append(
            f"| {cpp_cell} | {slots_cell} | {group['status']} |"
        )
    return "\n".join(lines) + "\n"


def render_json(data: dict[str, Any]) -> str:
    raw = data["raw"]
    status_counts: dict[str, int] = {}
    for row in raw:
        status_counts[row["status"]] = status_counts.get(row["status"], 0) + 1
    payload = {
        "generated_by": data["generated_by"],
        "sources": data["sources"],
        "summary": {
            "cpp_key_count": len(raw),
            "real": status_counts.get("REAL", 0),
            "virtual": status_counts.get("VIRTUAL", 0),
        },
        "raw": raw,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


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
    print("cpp_lv_symbol_mapping outputs are up to date")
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
            f"REAL: {summary['real']} | "
            f"VIRTUAL: {summary['virtual']} | "
            f"prop_value_kind: {summary['prop_value_kind_count']}"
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
