#!/usr/bin/env python3
"""Style relationship report: style_type key -> cppKey -> lv -> transition.

Writes doc/wiki/Style-Relationship-Report.md and doc/wiki/style_relationship_report.json.

CI: python doc/wiki/style_relationship.py --check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

WIKI_DIR = Path(__file__).resolve().parent
_SCRIPTS = WIKI_DIR.parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from codegen_utils import ROOT, is_stale, load_manifest, write_if_changed

GEN_SCRIPT = "doc/wiki/style_relationship.py"
STYLE_TYPE_TS = ROOT / "src/render/react/core/style_type.ts"
STYLE_PIPE_DIR = ROOT / "src/render/react/core/style/pipe"
STYLE_CPP_GLOB = ROOT / "src/render/native/core/style"
PIPE_MAP_PATH = WIKI_DIR / "style_pipe_map.json"
COMPARE_JSON = WIKI_DIR / "transition_lvgl_compare.json"
OUTPUT_MD = WIKI_DIR / "Style-Relationship-Report.md"
OUTPUT_JSON = WIKI_DIR / "style_relationship_report.json"
LV_STYLE_GEN_H = ROOT / "deps/lvgl/src/misc/lv_style_gen.h"

SETTER_RE = re.compile(r"lv_style_set_([a-z0-9_]+)\s*\(")
MAP_ENTRY_RE = re.compile(r'\{"([^"]+)",\s*&(\w+)\}')
HANDLER_START_RE = re.compile(r"(?:static\s+)?void\s+(Comp\w+)\s*\([^)]*\)\s*\{")
STYLE_TYPE_BLOCK_RE = re.compile(
    r"export type (\w+(?:StyleType|StyleProp)) = \{",
)
STYLE_TYPE_QUOTED_KEY_RE = re.compile(r'"([a-zA-Z0-9-]+)"\s*\?:')
STYLE_TYPE_IDENT_KEY_RE = re.compile(
    r"(?:^|\n)\s+([a-zA-Z][a-zA-Z0-9_-]*)\s*\?:",
)
SKIP_IDENT_KEYS = frozenset({"export", "import", "type", "number", "string", "boolean"})
PIPE_RESULT_WRITE_RE = re.compile(r"""result\[["']([^"']+)["']\]""")
PIPE_OBJ_KEY_RE = re.compile(
    r'^\s+(?:"([a-zA-Z0-9-]+)"|([a-zA-Z][a-zA-Z0-9_]*))\s*:\s*(?:Process|\w)',
    re.MULTILINE,
)

STATUS_ORDER = {"ERROR": 0, "REAL": 1, "VIRTUAL": 2, "UNUSED": 3}


@dataclass
class HandlerInfo:
    cpp_key: str
    handler: str
    setters: list[str] = field(default_factory=list)
    lv_symbols: list[str] = field(default_factory=list)


@dataclass
class ExtractedRow:
    key: str
    cpp_keys: list[str] = field(default_factory=list)
    primary: bool = True


@dataclass
class ReportRow:
    key: str
    cpp_keys: list[str]
    lv: str
    status: str
    primary: bool = True
    lv_symbols: list[str] = field(default_factory=list)
    transition_keys: list[str] = field(default_factory=list)

    @property
    def transition(self) -> str:
        return format_join_column(self.transition_keys)


def brace_block_end(text: str, open_brace: int) -> int:
    depth = 0
    for i in range(open_brace, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    raise RuntimeError("Unbalanced braces")


def build_setter_to_lv() -> dict[str, str]:
    text = LV_STYLE_GEN_H.read_text(encoding="utf-8")
    mapping: dict[str, str] = {}
    for m in re.finditer(r"void\s+lv_style_set_([a-z0-9_]+)\s*\(", text):
        suffix = m.group(1)
        mapping[f"lv_style_set_{suffix}"] = f"LV_STYLE_{suffix.upper()}"
    return mapping


def parse_style_manager_map(style_cpp: str) -> dict[str, str]:
    start = style_cpp.find("StyleManager::styles {")
    if start < 0:
        raise RuntimeError("StyleManager::styles map not found")
    open_brace = style_cpp.find("{", start)
    end = brace_block_end(style_cpp, open_brace)
    body = style_cpp[open_brace + 1 : end]
    return {m.group(1): m.group(2) for m in MAP_ENTRY_RE.finditer(body)}


def parse_handler_setters(cpp_text: str) -> dict[str, list[str]]:
    handlers: dict[str, list[str]] = {}
    for m in HANDLER_START_RE.finditer(cpp_text):
        name = m.group(1)
        open_brace = m.end() - 1
        end = brace_block_end(cpp_text, open_brace)
        body = cpp_text[open_brace + 1 : end]
        setters = SETTER_RE.findall(body)
        handlers[name] = [f"lv_style_set_{s}" for s in setters]
    return handlers


def parse_cpp_handlers() -> dict[str, HandlerInfo]:
    setter_to_lv = build_setter_to_lv()
    cpp_files = sorted(STYLE_CPP_GLOB.rglob("*.cpp"))
    all_handler_setters: dict[str, list[str]] = {}
    for path in cpp_files:
        text = path.read_text(encoding="utf-8")
        all_handler_setters.update(parse_handler_setters(text))

    style_cpp = ROOT / "src/render/native/core/style/style.cpp"
    key_to_handler = parse_style_manager_map(style_cpp.read_text(encoding="utf-8"))

    handlers: dict[str, HandlerInfo] = {}
    for cpp_key, handler_name in key_to_handler.items():
        setters = all_handler_setters.get(handler_name, [])
        lv_symbols = [setter_to_lv[s] for s in setters if s in setter_to_lv]
        handlers[cpp_key] = HandlerInfo(
            cpp_key=cpp_key,
            handler=handler_name,
            setters=setters,
            lv_symbols=lv_symbols,
        )
    return handlers


def apply_special_cpp_keys(
    handlers: dict[str, HandlerInfo],
    pipe_map: dict[str, Any],
) -> None:
    setter_to_lv = build_setter_to_lv()
    for cpp_key, spec in pipe_map.get("special_cpp_keys", {}).items():
        setters = list(spec.get("setters", []))
        via = spec.get("via", "special")
        lv_symbols = [setter_to_lv[s] for s in setters if s in setter_to_lv]
        handlers[cpp_key] = HandlerInfo(
            cpp_key=cpp_key,
            handler=via,
            setters=setters,
            lv_symbols=lv_symbols,
        )


def parse_style_type_keys() -> list[str]:
    text = STYLE_TYPE_TS.read_text(encoding="utf-8")
    keys: list[str] = []
    for m in STYLE_TYPE_BLOCK_RE.finditer(text):
        open_brace = text.find("{", m.end() - 1)
        end = brace_block_end(text, open_brace)
        block = text[open_brace + 1 : end]
        for km in STYLE_TYPE_QUOTED_KEY_RE.finditer(block):
            keys.append(km.group(1))
        for km in STYLE_TYPE_IDENT_KEY_RE.finditer(block):
            ident = km.group(1)
            if ident not in SKIP_IDENT_KEYS:
                keys.append(ident)
    return list(dict.fromkeys(keys))


def parse_pipe_written_keys() -> set[str]:
    written: set[str] = set()
    for path in sorted(STYLE_PIPE_DIR.glob("*.ts")):
        text = path.read_text(encoding="utf-8")
        written.update(PIPE_RESULT_WRITE_RE.findall(text))
        written.update(k for k, _ in PIPE_OBJ_KEY_RE.findall(text) if k)
    return written


def cpp_keys_for_style_key(
    style_key: str,
    pipe_map: dict[str, Any],
    cpp_keys: set[str],
    pipe_written: set[str],
) -> list[str]:
    found: set[str] = set()

    if style_key in cpp_keys:
        found.add(style_key)

    for dest in pipe_map.get("routes", {}).get(style_key, []):
        found.add(dest)

    if not found and style_key in pipe_written:
        found.add(style_key)

    return sorted(found)


def extract(pipe_map: dict[str, Any]) -> tuple[list[ExtractedRow], set[str]]:
    style_keys = parse_style_type_keys()
    handlers = parse_cpp_handlers()
    cpp_key_set = set(handlers)
    pipe_written = parse_pipe_written_keys()

    rows: list[ExtractedRow] = []
    claimed: set[str] = set()

    for key in style_keys:
        cpp_keys = cpp_keys_for_style_key(key, pipe_map, cpp_key_set, pipe_written)
        rows.append(ExtractedRow(key=key, cpp_keys=cpp_keys, primary=True))
        claimed.update(cpp_keys)

    orphans = sorted(cpp_key_set - claimed)
    for cpp_key in orphans:
        rows.append(ExtractedRow(key="-", cpp_keys=[cpp_key], primary=False))

    return rows, claimed


def build_cpp_key_sources(pipe_map: dict[str, Any]) -> dict[str, list[str]]:
    sources: dict[str, list[str]] = {}
    for style_key, targets in pipe_map.get("routes", {}).items():
        for target in targets:
            sources.setdefault(target, []).append(style_key)
    return {target: sorted(keys) for target, keys in sources.items()}


def load_compare_indexes() -> tuple[dict[str, dict], dict[str, dict], set[str]]:
    data = json.loads(COMPARE_JSON.read_text(encoding="utf-8"))
    by_lv: dict[str, dict] = {}
    by_trans: dict[str, dict] = {}
    baseline: set[str] = set()
    for entry in data["entries"]:
        by_lv[entry["lv_symbol"]] = entry
        by_trans[entry["trans_key"]] = entry
        if entry.get("match"):
            baseline.add(entry["lv_symbol"])
    return by_lv, by_trans, baseline


def resolve_transition_keys(
    key: str,
    cpp_keys: list[str],
    lv_symbols: list[str],
    by_lv: dict[str, dict],
    by_trans: dict[str, dict],
    special_cpp_keys: frozenset[str],
    cpp_key_sources: dict[str, list[str]],
    handler_lv_by_cpp_key: dict[str, list[str]],
) -> list[str]:
    found: list[str] = []
    for ck in cpp_keys:
        if ck in special_cpp_keys and ck in cpp_key_sources:
            found.extend(cpp_key_sources[ck])
            continue
        if ck in by_trans:
            found.append(by_trans[ck]["trans_key"])
            continue
        for lv in handler_lv_by_cpp_key.get(ck, []):
            if lv in by_lv:
                found.append(by_lv[lv]["trans_key"])

    if not found and key in by_trans:
        found.append(key)

    if not found:
        for lv in lv_symbols:
            if lv in by_lv:
                found.append(by_lv[lv]["trans_key"])

    return list(dict.fromkeys(found))


def format_join_column(values: list[str]) -> str:
    unique = list(dict.fromkeys(v for v in values if v))
    if not unique:
        return "-"
    if len(unique) == 1:
        return unique[0]
    return " / ".join(unique)


def format_lv_column(lv_symbols: list[str]) -> str:
    return format_join_column(lv_symbols)


def classify_row(
    row: ExtractedRow,
    handlers: dict[str, HandlerInfo],
    by_lv: dict[str, dict],
    by_trans: dict[str, dict],
    baseline: set[str],
    special_cpp_keys: frozenset[str],
    cpp_key_sources: dict[str, list[str]],
) -> ReportRow:
    if not row.primary:
        cpp_key = row.cpp_keys[0]
        info = handlers.get(cpp_key)
        lv_symbols = info.lv_symbols if info else []
        lv = format_lv_column(lv_symbols)
        handler_lv = {cpp_key: lv_symbols}
        transition_keys = resolve_transition_keys(
            "-",
            [cpp_key],
            lv_symbols,
            by_lv,
            by_trans,
            special_cpp_keys,
            cpp_key_sources,
            handler_lv,
        )
        return ReportRow(
            key="-",
            cpp_keys=[cpp_key],
            lv=lv,
            status="UNUSED",
            primary=False,
            lv_symbols=lv_symbols,
            transition_keys=transition_keys,
        )

    cpp_keys = row.cpp_keys
    if not cpp_keys:
        return ReportRow(
            key=row.key,
            cpp_keys=[],
            lv="-",
            status="ERROR",
            lv_symbols=[],
            transition_keys=resolve_transition_keys(
                row.key, [], [], by_lv, by_trans, special_cpp_keys, cpp_key_sources, {}
            ),
        )

    missing = [k for k in cpp_keys if k not in handlers]
    if missing:
        return ReportRow(
            key=row.key,
            cpp_keys=cpp_keys,
            lv="-",
            status="ERROR",
            lv_symbols=[],
            transition_keys=resolve_transition_keys(
                row.key,
                cpp_keys,
                [],
                by_lv,
                by_trans,
                special_cpp_keys,
                cpp_key_sources,
                {},
            ),
        )

    per_handler_lv: list[str | None] = []
    setter_counts: list[int] = []
    all_lv_symbols: list[str] = []
    handler_lv_by_cpp_key: dict[str, list[str]] = {}

    for ck in cpp_keys:
        info = handlers[ck]
        handler_lv_by_cpp_key[ck] = list(info.lv_symbols)
        count = len(info.setters)
        setter_counts.append(count)
        if count == 1:
            per_handler_lv.append(info.lv_symbols[0] if info.lv_symbols else None)
            if info.lv_symbols:
                all_lv_symbols.append(info.lv_symbols[0])
        elif count == 0:
            per_handler_lv.append(None)
        else:
            per_handler_lv.append("MIXED")
            all_lv_symbols.extend(info.lv_symbols)

    lv_display = format_lv_column(all_lv_symbols)
    transition_keys = resolve_transition_keys(
        row.key,
        cpp_keys,
        all_lv_symbols,
        by_lv,
        by_trans,
        special_cpp_keys,
        cpp_key_sources,
        handler_lv_by_cpp_key,
    )

    def make_row(status: str, lv_out: str) -> ReportRow:
        return ReportRow(
            key=row.key,
            cpp_keys=cpp_keys,
            lv=lv_out,
            status=status,
            lv_symbols=all_lv_symbols,
            transition_keys=transition_keys,
        )

    if any(ck in special_cpp_keys for ck in cpp_keys):
        return make_row("VIRTUAL", lv_display)

    if any(c != 1 for c in setter_counts):
        return make_row("VIRTUAL", lv_display)

    unique_lvs = {lv for lv in per_handler_lv if lv and lv != "MIXED"}
    if len(unique_lvs) != 1:
        return make_row("VIRTUAL", lv_display)

    lv = unique_lvs.pop()
    if lv not in baseline:
        return make_row("VIRTUAL", lv_display)

    entry = by_lv.get(lv)
    if not entry or not entry.get("match"):
        return make_row("VIRTUAL", lv_display)

    return make_row("REAL", lv)


def build_report() -> tuple[list[ReportRow], dict[str, Any]]:
    pipe_map = load_manifest(PIPE_MAP_PATH)
    handlers = parse_cpp_handlers()
    apply_special_cpp_keys(handlers, pipe_map)
    extracted, claimed = extract(pipe_map)
    by_lv, by_trans, baseline = load_compare_indexes()

    special_cpp_keys = frozenset(pipe_map.get("special_cpp_keys", {}))
    cpp_key_sources = build_cpp_key_sources(pipe_map)
    rows = [
        classify_row(
            row,
            handlers,
            by_lv,
            by_trans,
            baseline,
            special_cpp_keys,
            cpp_key_sources,
        )
        for row in extracted
    ]

    primary = [r for r in rows if r.primary]
    unused = [r for r in rows if not r.primary]
    primary.sort(key=lambda r: (STATUS_ORDER.get(r.status, 9), r.key))
    unused.sort(key=lambda r: r.cpp_keys[0])
    rows = primary + unused

    compare_data = json.loads(COMPARE_JSON.read_text(encoding="utf-8"))
    summary = {
        "REAL": sum(1 for r in primary if r.status == "REAL"),
        "VIRTUAL": sum(1 for r in primary if r.status == "VIRTUAL"),
        "ERROR": sum(1 for r in primary if r.status == "ERROR"),
        "UNUSED": len(unused),
        "transition_matched": compare_data["summary"]["matched"],
        "transition_total": compare_data["summary"]["entry_count"],
        "transition_mismatched": compare_data["summary"]["mismatched"],
    }

    payload = {
        "generated_by": GEN_SCRIPT,
        "summary": summary,
        "rows": [
            {
                "key": r.key,
                "cppKeys": r.cpp_keys,
                "lv": r.lv_symbols if r.lv_symbols else [],
                "transition": r.transition_keys if r.transition_keys else [],
                "status": r.status,
                "primary": r.primary,
            }
            for r in rows
        ],
    }
    return rows, payload


def render_markdown(rows: list[ReportRow], summary: dict[str, Any]) -> str:
    lines = [
        "# Style relationship report",
        "",
        "Generated by `doc/wiki/style_relationship.py`. Do not edit by hand.",
        "",
        "Machine-readable output: [style_relationship_report.json](style_relationship_report.json).",
        "",
        f"**Summary:** REAL {summary['REAL']}, VIRTUAL {summary['VIRTUAL']}, "
        f"ERROR {summary['ERROR']}, UNUSED {summary['UNUSED']} | "
        f"transition {summary['transition_matched']}/{summary['transition_total']} matched",
        "",
        "| key | cppKeys | lv | transition | status |",
        "|-----|---------|----|------------|--------|",
    ]
    for row in rows:
        cpp_col = ", ".join(f"`{k}`" for k in row.cpp_keys) if row.cpp_keys else "-"
        key_col = f"`{row.key}`" if row.key != "-" else "-"
        lv_col = f"`{row.lv}`" if row.lv != "-" else "-"
        trans_col = f"`{row.transition}`" if row.transition != "-" else "-"
        lines.append(
            f"| {key_col} | {cpp_col} | {lv_col} | {trans_col} | {row.status} |"
        )
    lines.append("")
    return "\n".join(lines)


def render_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def run_check(json_content: str, md_content: str, payload: dict[str, Any]) -> int:
    stale: list[Path] = []
    if is_stale(OUTPUT_JSON, json_content):
        stale.append(OUTPUT_JSON)
    if is_stale(OUTPUT_MD, md_content):
        stale.append(OUTPUT_MD)
    if stale:
        rel = ", ".join(str(p.relative_to(ROOT)) for p in stale)
        print(f"{rel} missing or stale; run: python {GEN_SCRIPT}", file=sys.stderr)
        return 1

    if payload["summary"]["transition_mismatched"]:
        print(
            "transition_lvgl_compare.json has mismatched entries",
            file=sys.stderr,
        )
        return 1

    errors = [r for r in payload["rows"] if r["status"] == "ERROR" and r["primary"]]
    if errors:
        print(f"style_relationship: {len(errors)} ERROR row(s)", file=sys.stderr)
        for row in errors:
            cpp = ", ".join(row["cppKeys"]) or "-"
            print(f"  {row['key']}: cppKeys={cpp}", file=sys.stderr)
        return 1

    print("style_relationship outputs are up to date")
    return 0


def print_summary(payload: dict[str, Any]) -> None:
    s = payload["summary"]
    print(
        f"REAL {s['REAL']}, VIRTUAL {s['VIRTUAL']}, ERROR {s['ERROR']}, "
        f"UNUSED {s['UNUSED']} | transition {s['transition_matched']}/{s['transition_total']} matched"
    )


def row_by_key(rows: list[ReportRow], key: str) -> ReportRow | None:
    for row in rows:
        if row.primary and row.key == key:
            return row
    return None


def unused_row(rows: list[ReportRow], cpp_key: str) -> ReportRow | None:
    for row in rows:
        if not row.primary and row.cpp_keys == [cpp_key]:
            return row
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify outputs are up to date; fail on ERROR rows (no write)",
    )
    args = parser.parse_args()

    try:
        rows, payload = build_report()
        json_content = render_json(payload)
        md_content = render_markdown(rows, payload["summary"])
        print_summary(payload)

        if args.check:
            return run_check(json_content, md_content, payload)

        wrote_json = write_if_changed(OUTPUT_JSON, json_content)
        wrote_md = write_if_changed(OUTPUT_MD, md_content)
        if wrote_json:
            print(f"Wrote {OUTPUT_JSON.relative_to(ROOT)}")
        else:
            print(f"{OUTPUT_JSON.relative_to(ROOT)} is up to date")
        if wrote_md:
            print(f"Wrote {OUTPUT_MD.relative_to(ROOT)}")
        else:
            print(f"{OUTPUT_MD.relative_to(ROOT)} is up to date")
        return 0
    except (RuntimeError, ValueError, KeyError) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
