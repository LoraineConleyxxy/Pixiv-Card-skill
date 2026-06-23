#!/usr/bin/env python3
"""Verify a SillyTavern Pixiv-style PNG character card.

This script intentionally avoids Pillow so it can run in a plain Python env.
It reads PNG tEXt chunks, decodes `chara`/`ccv3`, and checks the fragile
fields used by the multi-opening panel workflow.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Any


BAD_TERM_RE = re.compile(
    r"成年|成人|20岁|二十岁|高中|高二|未成年|幼女|十二|12岁|十六岁|16岁|十八岁|18岁|外表不过|外貌十八|学生妹|萝莉|JK|jk|小小年纪"
)
ENTITY_RE = re.compile(r"&(amp|lt|gt|quot);")


def read_png_text(path: Path) -> dict[str, str]:
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AssertionError("not a PNG file")
    pos = 8
    result: dict[str, str] = {}
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"tEXt" and b"\x00" in chunk:
            key, value = chunk.split(b"\x00", 1)
            result[key.decode("latin-1")] = value.decode("latin-1")
        if ctype == b"IEND":
            break
    return result


def decode_card(path: Path) -> dict[str, Any]:
    chunks = read_png_text(path)
    if "chara" not in chunks:
        raise AssertionError("missing chara text chunk")
    card = json.loads(base64.b64decode(chunks["chara"]).decode("utf-8"))
    if "ccv3" in chunks:
        ccv3 = json.loads(base64.b64decode(chunks["ccv3"]).decode("utf-8"))
        if ccv3 != card:
            raise AssertionError("chara and ccv3 chunks differ")
    return card


def extract_script(html: str) -> str | None:
    match = re.search(r"<script>(.*?)</script>", html, re.S)
    return match.group(1) if match else None


def node_check(label: str, script: str) -> None:
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / f"{label}.js"
        path.write_text(script, encoding="utf-8")
        subprocess.run(["node", "--check", str(path)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("png", type=Path)
    parser.add_argument("--version", help="Expected data.character_version")
    parser.add_argument("--expect-statusbar", action="store_true")
    parser.add_argument("--expect-two-buttons", action="store_true")
    parser.add_argument("--skip-node", action="store_true")
    args = parser.parse_args()

    card = decode_card(args.png)
    if card.get("spec") not in {"chara_card_v2", "chara_card_v3"}:
        raise AssertionError(f"unexpected spec: {card.get('spec')}")

    data = card["data"]
    version = str(data.get("character_version", ""))
    if args.version and version != args.version:
        raise AssertionError(f"version mismatch: expected {args.version}, got {version}")
    if version:
        if f"v{version}" not in str(data.get("name", "")):
            raise AssertionError("character import/display name missing version")
        if f"v{version}" not in str(data.get("character_book", {}).get("name", "")):
            raise AssertionError("world book import/display name missing version")
        if f"v{version}" not in json.dumps(data.get("tags", []), ensure_ascii=False):
            raise AssertionError("version tag missing")
        if f"v{version}" not in str(data.get("creator_notes", "")):
            raise AssertionError("creator_notes version missing")

    scripts = data.get("extensions", {}).get("regex_scripts", [])
    if not scripts:
        raise AssertionError("missing regex_scripts")
    if args.expect_statusbar and len(scripts) != 3:
        raise AssertionError(f"expected 3 regex scripts, got {len(scripts)}")
    if not args.expect_statusbar and len(scripts) not in {2, 3}:
        raise AssertionError(f"unexpected regex script count: {len(scripts)}")
    for script in scripts:
        bad_keys = [k for k in script if "_" in k]
        if bad_keys:
            raise AssertionError(f"regex script has snake_case keys: {bad_keys}")
        if 2 not in script.get("placement", []):
            raise AssertionError(f"regex script missing placement 2: {script.get('scriptName')}")

    first_mes = str(data.get("first_mes", ""))
    if "```html" in first_mes:
        raise AssertionError("first_mes contains fenced html")
    if len(first_mes) > 120:
        raise AssertionError(f"first_mes too long: {len(first_mes)} chars")

    panel = scripts[0].get("replaceString", "")
    if "<body>" not in panel or "OPENINGS" not in panel or "setChatMessages" not in panel:
        raise AssertionError("panel render script does not look like the multi-opening panel")
    if "<user>" in panel or ENTITY_RE.search(panel):
        raise AssertionError("panel contains literal <user> or HTML entity")
    panel_script = extract_script(panel)
    if not panel_script:
        raise AssertionError("panel missing script block")
    if not args.skip_node:
        node_check("panel", panel_script)

    status = scripts[2].get("replaceString", "") if len(scripts) >= 3 else ""
    if args.expect_statusbar:
        if "nextBtn" not in status and "advanceBtn" not in status:
            raise AssertionError("statusbar missing next/advance button")
        if "_STAGE:" not in status:
            raise AssertionError("statusbar prompt does not contain a target stage key")
        if args.expect_two_buttons and ("nextBtn" not in status or "advanceBtn" not in status):
            raise AssertionError("statusbar missing nextBtn/advanceBtn")
        if re.search(r"\[[A-Z0-9_]+_STATUS\]|\[/[A-Z0-9_]+_STATUS\]", status):
            raise AssertionError("statusbar source contains complete literal status tags")
        status_script = extract_script(status)
        if not status_script:
            raise AssertionError("statusbar missing script block")
        if not args.skip_node:
            node_check("status", status_script)

    book = data.get("character_book", {})
    if book.get("token_budget", 0) < 2500:
        raise AssertionError("character_book token_budget < 2500")
    entries = book.get("entries", [])
    if any(not e.get("comment") for e in entries):
        raise AssertionError("worldbook entry missing comment")

    card_hits = sorted(set(BAD_TERM_RE.findall(json.dumps(card, ensure_ascii=False))))
    if card_hits:
        raise AssertionError(f"bad age-coded terms in card: {card_hits}")

    print(json.dumps({
        "png": str(args.png),
        "spec": card.get("spec"),
        "version": version,
        "regex": len(scripts),
        "worldbook_entries": len(entries),
        "statusbar": bool(status),
        "two_buttons": bool("nextBtn" in status and "advanceBtn" in status),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
