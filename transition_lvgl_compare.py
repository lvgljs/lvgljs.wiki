#!/usr/bin/env python3
"""Compare legacy transitionProperty base ids in trans.ts to lv_style_prop_t (v8.3.0).

Writes doc/wiki/transition_lvgl_compare.json (phase 1 of Style Relationship Check Plan).

CI: python doc/wiki/transition_lvgl_compare.py --check
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

WIKI_DIR = Path(__file__).resolve().parent
_SCRIPTS = WIKI_DIR.parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from codegen_utils import ROOT, enum_body, is_stale, write_if_changed

GEN_SCRIPT = "doc/wiki/transition_lvgl_compare.py"
TRANS_TS = ROOT / "src/render/react/core/style/pipe/trans.ts"
LVGL_DIR = ROOT / "deps/lvgl"
LVGL_REF = "v8.3.0"
OUTPUT_JSON = WIKI_DIR / "transition_lvgl_compare.json"
OUTPUT_MD = WIKI_DIR / "Transition-LVGL-Compare-Table.md"
LVGL_HEADER = "src/misc/lv_style.h"


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return re.sub(r"//.*?$", "", text, flags=re.MULTILINE)


def parse_transition_property(text: str) -> list[tuple[str, int]]:
    marker = "const transitionProperty = {"
    start = text.find(marker)
    if start < 0:
        raise RuntimeError(f"Active {marker!r} not found in {TRANS_TS}")

    open_brace = text.find("{", start)
    depth = 0
    end = -1
    for i in range(open_brace, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end < 0:
        raise RuntimeError("Unbalanced braces in active transitionProperty block")

    body = text[open_brace + 1 : end]
    entries: list[tuple[str, int]] = []
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("/*"):
            continue
        m = re.match(r"^(['\"])([^'\"]+)\1\s*:\s*(\d+)\s*,?\s*$", line)
        if not m:
            m = re.match(r"^([A-Za-z][A-Za-z0-9_-]*)\s*:\s*(\d+)\s*,?\s*$", line)
            if m:
                entries.append((m.group(1), int(m.group(2))))
            continue
        entries.append((m.group(2), int(m.group(3))))
    if not entries:
        raise RuntimeError("No transitionProperty entries parsed")
    return entries


def lvgl_header_at_tag(tag: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(LVGL_DIR), "show", f"{tag}:{LVGL_HEADER}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"git show {tag}:{LVGL_HEADER} failed: {result.stderr.strip()}"
        )
    return result.stdout


def parse_lv_style_props(text: str) -> dict[str, int]:
    cleaned = strip_comments(text)
    body = enum_body(cleaned, "lv_style_prop_t")
    props: dict[str, int] = {}
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"(LV_STYLE_[A-Z0-9_]+)\s*=\s*(\d+)(?:,|$)", line)
        if not m:
            continue
        name = m.group(1)
        if name.startswith("LV_STYLE_PROP_") and name != "LV_STYLE_PROP_INV":
            continue
        props[name] = int(m.group(2))
    return props


def invert_props(props: dict[str, int]) -> dict[int, str]:
    by_id: dict[int, str] = {}
    for name, base in props.items():
        by_id.setdefault(base, name)
    return by_id


def build_compare() -> dict[str, Any]:
    trans_text = TRANS_TS.read_text(encoding="utf-8")
    trans_entries = parse_transition_property(trans_text)

    header = lvgl_header_at_tag(LVGL_REF)
    props = parse_lv_style_props(header)
    by_id = invert_props(props)

    entries: list[dict[str, Any]] = []
    matched_count = 0
    for trans_key, trans_id in trans_entries:
        lv_symbol = by_id.get(trans_id)
        lv_base = props.get(lv_symbol) if lv_symbol else None
        match = lv_base is not None and trans_id == lv_base
        if match:
            matched_count += 1

        entries.append(
            {
                "trans_key": trans_key,
                "trans_id": trans_id,
                "lv_symbol": lv_symbol,
                "lv_base": lv_base,
                "match": match,
            }
        )

    return {
        "generated_by": GEN_SCRIPT,
        "source": {
            "transition_property": str(TRANS_TS.relative_to(ROOT)).replace("\\", "/"),
            "lvgl_header": LVGL_HEADER,
        },
        "lvgl_ref": LVGL_REF,
        "summary": {
            "entry_count": len(entries),
            "matched": matched_count,
            "mismatched": len(entries) - matched_count,
        },
        "entries": entries,
    }


def render_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _fmt_base(value: int | None) -> str:
    return "-" if value is None else str(value)


def _fmt_symbol(value: str | None) -> str:
    return "-" if value is None else value


def render_markdown(data: dict[str, Any]) -> str:
    summary = data["summary"]
    lines = [
        "# Transition property vs LVGL enum",
        "",
        f"Generated from `{GEN_SCRIPT}` and `doc/wiki/transition_lvgl_compare.json`.",
        "Regenerate with:",
        "",
        "```powershell",
        "python doc/wiki/transition_lvgl_compare.py",
        "```",
        "",
        f"**Entries:** {summary['entry_count']} | "
        f"**LVGL ref:** `{data['lvgl_ref']}` | "
        f"**matched:** {summary['matched']} | "
        f"**mismatched:** {summary['mismatched']}",
        "",
        "**trans id** from `trans.ts`; **lv base** parsed from `lv_style.h` for **lv symbol** at that id. "
        "**match** = `trans_id` equals `lv_base`.",
        "",
        "## Compare table",
        "",
        "| # | trans key | trans id | lv symbol | lv base | match |",
        "|--:|---|--:|---|--:|:---:|",
    ]
    for index, entry in enumerate(data["entries"], start=1):
        lines.append(
            "| {index} | `{key}` | {tid} | `{sym}` | {base} | {match} |".format(
                index=index,
                key=entry["trans_key"],
                tid=entry["trans_id"],
                sym=_fmt_symbol(entry["lv_symbol"]),
                base=_fmt_base(entry["lv_base"]),
                match="yes" if entry["match"] else "no",
            )
        )
    return "\n".join(lines) + "\n"


def print_summary(data: dict[str, Any]) -> None:
    summary = data["summary"]
    print(f"transitionProperty entries: {summary['entry_count']}")
    print(f"  matched ({data['lvgl_ref']}): {summary['matched']}")
    print(f"  mismatched: {summary['mismatched']}")

    if summary["mismatched"]:
        print("\nMismatched rows:")
        for entry in data["entries"]:
            if entry["match"]:
                continue
            print(
                f"  {entry['trans_key']:24} id={entry['trans_id']:3} "
                f"{_fmt_symbol(entry['lv_symbol']):32} lv_base={entry['lv_base']!s:4}"
            )


def run_check(json_content: str, md_content: str, data: dict[str, Any]) -> int:
    stale_paths: list[Path] = []
    if is_stale(OUTPUT_JSON, json_content):
        stale_paths.append(OUTPUT_JSON)
    if is_stale(OUTPUT_MD, md_content):
        stale_paths.append(OUTPUT_MD)
    if stale_paths:
        rel = ", ".join(str(p.relative_to(ROOT)) for p in stale_paths)
        print(
            f"{rel} missing or stale; run: python {GEN_SCRIPT}",
            file=sys.stderr,
        )
        return 1

    if data["summary"]["mismatched"]:
        print(
            f"transition_lvgl_compare: {data['summary']['mismatched']} mismatched entries",
            file=sys.stderr,
        )
        return 1

    print("transition_lvgl_compare outputs are up to date")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify outputs are up to date; fail on mismatched entries (no write)",
    )
    parser.add_argument(
        "--stdout-json",
        action="store_true",
        help="Print JSON to stdout only (debug)",
    )
    args = parser.parse_args()

    try:
        data = build_compare()
        json_content = render_json(data)
        md_content = render_markdown(data)
        print_summary(data)

        if args.stdout_json:
            print(json_content, end="")
            return 0

        if args.check:
            return run_check(json_content, md_content, data)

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
    except (RuntimeError, subprocess.SubprocessError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
