#!/usr/bin/env python3
"""Merge style_relationship_report.json with transition_lvgl_compare.json.

Canonical style keys alias to legacy trans.ts names only when a relationship row
is REAL, has exactly one transition entry, and that entry differs from key.
Otherwise key stays equal to trans_key.

Writes scripts/transition_lvgl_map.json and doc/wiki/Transition-LVGL-Map.md.

CI: python doc/wiki/transition_lvgl_map.py --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

WIKI_DIR = Path(__file__).resolve().parent
_SCRIPTS = WIKI_DIR.parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from codegen_utils import ROOT, is_stale, write_if_changed

GEN_SCRIPT = "doc/wiki/transition_lvgl_map.py"
RELATIONSHIP_JSON = WIKI_DIR / "style_relationship_report.json"
COMPARE_JSON = WIKI_DIR / "transition_lvgl_compare.json"
OUTPUT_JSON = _SCRIPTS / "transition_lvgl_map.json"
OUTPUT_MD = WIKI_DIR / "Transition-LVGL-Map.md"

# trans.ts typos not covered by style_relationship aliases; remove when fixed upstream.
TRANS_KEY_TYPO_WORKAROUNDS: dict[str, str] = {
    "boder-post": "border-post",
}


def build_trans_to_key(relationship: dict[str, Any]) -> dict[str, str]:
    trans_to_key: dict[str, str] = {}
    for row in relationship["rows"]:
        transition = row.get("transition") or []
        if row.get("status") != "REAL":
            continue
        if len(transition) != 1:
            continue
        trans_key = transition[0]
        canonical = row["key"]
        if trans_key == canonical:
            continue
        if trans_key in trans_to_key and trans_to_key[trans_key] != canonical:
            raise RuntimeError(
                f"Conflicting alias for {trans_key!r}: "
                f"{trans_to_key[trans_key]!r} vs {canonical!r}"
            )
        trans_to_key[trans_key] = canonical
    return trans_to_key


def build_map() -> dict[str, Any]:
    relationship = json.loads(RELATIONSHIP_JSON.read_text(encoding="utf-8"))
    compare = json.loads(COMPARE_JSON.read_text(encoding="utf-8"))

    trans_to_key = build_trans_to_key(relationship)
    compare_entries = compare["entries"]

    entries: list[dict[str, Any]] = []
    aliased = 0
    identity = 0
    typo_workarounds = 0

    for source in compare_entries:
        trans_key = source["trans_key"]
        typo = trans_key in TRANS_KEY_TYPO_WORKAROUNDS
        if typo:
            key = TRANS_KEY_TYPO_WORKAROUNDS[trans_key]
            alias = False
            typo_workarounds += 1
        else:
            key = trans_to_key.get(trans_key, trans_key)
            alias = key != trans_key
            if alias:
                aliased += 1
            else:
                identity += 1

        entry: dict[str, Any] = {
            "key": key,
            "trans_key": trans_key,
            "trans_id": source["trans_id"],
            "lv_symbol": source["lv_symbol"],
            "lv_base": source["lv_base"],
            "match": source["match"],
            "alias": alias,
        }
        if typo:
            entry["typo_workaround"] = True
        entries.append(entry)

    relationship_trans = {
        name
        for row in relationship["rows"]
        for name in (row.get("transition") or [])
    }
    compare_trans = {entry["trans_key"] for entry in compare_entries}
    missing_in_compare = sorted(relationship_trans - compare_trans)

    return {
        "generated_by": GEN_SCRIPT,
        "sources": {
            "relationship": RELATIONSHIP_JSON.name,
            "compare": COMPARE_JSON.name,
        },
        "lvgl_ref": compare.get("lvgl_ref"),
        "summary": {
            "entry_count": len(entries),
            "aliased": aliased,
            "identity": identity,
            "typo_workarounds": typo_workarounds,
            "alias_rules": len(trans_to_key),
            "missing_in_compare": missing_in_compare,
        },
        "entries": entries,
    }


def render_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _fmt_symbol(value: str | None) -> str:
    return "-" if value is None else value


def build_trans_to_status(relationship: dict[str, Any]) -> dict[str, str]:
    trans_to_status: dict[str, str] = {}
    for row in relationship["rows"]:
        for name in row.get("transition") or []:
            trans_to_status[name] = row["status"]
    return trans_to_status


def alias_label(entry: dict[str, Any], trans_to_status: dict[str, str]) -> str:
    if entry.get("typo_workaround"):
        return "typo"
    if entry.get("alias"):
        return "yes"
    status = trans_to_status.get(entry["trans_key"])
    if entry["trans_key"] == entry["key"] and status == "REAL":
        return "equal"
    return "no"


def render_markdown(data: dict[str, Any]) -> str:
    summary = data["summary"]
    lines = [
        "# Transition property map (canonical key -> trans.ts -> LVGL)",
        "",
        f"Generated from `{GEN_SCRIPT}` and `scripts/transition_lvgl_map.json`.",
        "Regenerate with:",
        "",
        "```powershell",
        "python doc/wiki/transition_lvgl_map.py",
        "```",
        "",
        f"**Entries:** {summary['entry_count']} | "
        f"**LVGL ref:** `{data['lvgl_ref']}` | "
        f"**aliased:** {summary['aliased']} | "
        f"**identity:** {summary['identity']} | "
        f"**typo workarounds:** {summary['typo_workarounds']}",
        "",
        "**alias:** `equal` = REAL and same key/trans key; `yes` = REAL alias; "
        "`typo` = known `trans.ts` misspelling; `no` = otherwise.",
        "",
        "## Map table",
        "",
        "| # | key | trans key | trans id | lv symbol | alias |",
        "|--:|---|---|--:|---|:---:|",
    ]
    relationship = json.loads(RELATIONSHIP_JSON.read_text(encoding="utf-8"))
    trans_to_status = build_trans_to_status(relationship)
    for index, entry in enumerate(data["entries"], start=1):
        alias_col = alias_label(entry, trans_to_status)
        lines.append(
            "| {index} | `{key}` | `{trans}` | {tid} | `{sym}` | {alias} |".format(
                index=index,
                key=entry["key"],
                trans=entry["trans_key"],
                tid=entry["trans_id"],
                sym=_fmt_symbol(entry["lv_symbol"]),
                alias=alias_col,
            )
        )

    missing = summary.get("missing_in_compare") or []
    if missing:
        lines.extend(
            [
                "",
                "## Relationship transition names missing in compare",
                "",
                ", ".join(f"`{name}`" for name in missing),
                "",
            ]
        )
    return "\n".join(lines) + "\n"


def print_summary(data: dict[str, Any]) -> None:
    summary = data["summary"]
    print(
        f"transition_lvgl_map entries: {summary['entry_count']} "
        f"(aliased {summary['aliased']}, identity {summary['identity']}, "
        f"typo workarounds {summary['typo_workarounds']})"
    )
    missing = summary.get("missing_in_compare") or []
    if missing:
        print(f"  relationship transition names missing in compare: {len(missing)}")
        for name in missing:
            print(f"    {name}")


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

    compare = json.loads(COMPARE_JSON.read_text(encoding="utf-8"))
    if data["summary"]["entry_count"] != compare["summary"]["entry_count"]:
        print(
            "transition_lvgl_map entry_count does not match transition_lvgl_compare",
            file=sys.stderr,
        )
        return 1

    mismatched = [entry for entry in data["entries"] if not entry["match"]]
    if mismatched:
        print(
            f"transition_lvgl_map: {len(mismatched)} entries with match=false",
            file=sys.stderr,
        )
        return 1

    print("transition_lvgl_map outputs are up to date")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify outputs are up to date (no write)",
    )
    parser.add_argument(
        "--stdout-json",
        action="store_true",
        help="Print JSON to stdout only (debug)",
    )
    args = parser.parse_args()

    try:
        data = build_map()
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
    except (RuntimeError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
