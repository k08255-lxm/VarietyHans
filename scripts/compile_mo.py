#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zero-dependency GNU gettext PO validator and MO compiler for Variety zh_CN.

Supports:
- msgctxt (encoded as msgctxt + '\\x04' + msgid in MO binary)
- Multiline strings and standard PO escape sequences
- Strict validation: placeholders, leading/trailing newlines, HTML/Pango tags & URLs,
  duplicates, fuzzy entries, and GNUTranslations round-trip loading check.
"""

import argparse
import array
import ast
import gettext
import io
import re
import struct
import sys
from pathlib import Path


def parse_po(po_path: Path):
    """Parse a PO file into a list of entry dicts."""
    text = po_path.read_text(encoding="utf-8")
    blocks = re.split(r"\r?\n\r?\n+", text.strip())
    entries = []

    for block_idx, block in enumerate(blocks, 1):
        lines = block.splitlines()
        flags = []
        refs = []
        ctx_lines = []
        id_lines = []
        str_lines = []
        mode = None
        obsolete = False

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#~"):
                obsolete = True
                continue
            if stripped.startswith("#,"):
                flags.extend(f.strip() for f in stripped[2:].split(",") if f.strip())
                continue
            if stripped.startswith("#:"):
                refs.append(stripped[2:].strip())
                continue
            if stripped.startswith("#"):
                continue

            if stripped.startswith("msgctxt "):
                mode = "ctx"
                ctx_lines.append(stripped[8:].strip())
            elif stripped.startswith("msgid "):
                mode = "id"
                id_lines.append(stripped[6:].strip())
            elif stripped.startswith("msgstr "):
                mode = "str"
                str_lines.append(stripped[7:].strip())
            elif stripped.startswith('"'):
                if mode == "ctx":
                    ctx_lines.append(stripped)
                elif mode == "id":
                    id_lines.append(stripped)
                elif mode == "str":
                    str_lines.append(stripped)
                else:
                    raise ValueError(f"Unexpected string literal in block {block_idx}: {stripped}")
            else:
                raise ValueError(f"Unsupported PO syntax in block {block_idx}: {stripped}")

        if obsolete or not id_lines:
            continue

        ctx = "".join(ast.literal_eval(x) for x in ctx_lines) if ctx_lines else None
        msgid = "".join(ast.literal_eval(x) for x in id_lines)
        msgstr = "".join(ast.literal_eval(x) for x in str_lines) if str_lines else ""

        entries.append(
            {
                "block": block_idx,
                "msgctxt": ctx,
                "msgid": msgid,
                "msgstr": msgstr,
                "flags": flags,
                "refs": refs,
            }
        )

    return entries


_PRINTF_RE = re.compile(r"%(?:prog|[sdifuxXoer%])")
_BRACE_RE = re.compile(r"\{[A-Za-z0-9_]*\}")
_TAG_RE = re.compile(r"</?(?:a\b[^>]*|b|i|small|span\b[^>]*)>")
_HREF_RE = re.compile(r"""href=(["'])(.*?)\1""")


def validate_entries(entries, allow_empty: bool = False):
    """Validate PO entries and return (errors, warnings)."""
    errors = []
    warnings = []
    seen = set()
    has_header = False

    for e in entries:
        ctx = e["msgctxt"]
        msgid = e["msgid"]
        msgstr = e["msgstr"]
        flags = e["flags"]
        key = (ctx, msgid)

        if key in seen:
            errors.append(f"Block {e['block']}: duplicate key {key!r}")
        seen.add(key)

        if "fuzzy" in flags:
            errors.append(f"Block {e['block']}: fuzzy entry not allowed ({msgid[:40]!r})")

        if msgid == "" and ctx is None:
            has_header = True
            if "charset=UTF-8" not in msgstr:
                errors.append("Header missing 'charset=UTF-8'")
            if "Language: zh_CN" not in msgstr:
                warnings.append("Header missing 'Language: zh_CN'")
            if "Plural-Forms:" not in msgstr:
                warnings.append("Header missing 'Plural-Forms:'")
            continue

        if not msgstr:
            if not allow_empty:
                errors.append(f"Block {e['block']}: untranslated msgid {msgid[:60]!r}")
            continue

        # Leading / trailing newline parity (same check as GNU msgfmt -c)
        if msgid.startswith("\n") != msgstr.startswith("\n"):
            errors.append(f"Block {e['block']}: leading newline mismatch for {msgid[:50]!r}")
        if msgid.endswith("\n") != msgstr.endswith("\n"):
            errors.append(f"Block {e['block']}: trailing newline mismatch for {msgid[:50]!r}")

        # Format placeholder parity
        src_pf = sorted(_PRINTF_RE.findall(msgid))
        dst_pf = sorted(_PRINTF_RE.findall(msgstr))
        if src_pf != dst_pf:
            errors.append(
                f"Block {e['block']}: printf placeholder mismatch {src_pf} vs {dst_pf} for {msgid[:50]!r}"
            )

        src_br = sorted(_BRACE_RE.findall(msgid))
        dst_br = sorted(_BRACE_RE.findall(msgstr))
        if src_br != dst_br:
            errors.append(
                f"Block {e['block']}: brace placeholder mismatch {src_br} vs {dst_br} for {msgid[:50]!r}"
            )

        # Pango / HTML markup & URL parity
        src_tags = sorted(_TAG_RE.findall(msgid))
        dst_tags = sorted(_TAG_RE.findall(msgstr))
        if src_tags != dst_tags:
            errors.append(
                f"Block {e['block']}: markup tag mismatch {src_tags} vs {dst_tags} for {msgid[:50]!r}"
            )

        src_urls = sorted(m.group(2) for m in _HREF_RE.finditer(msgid))
        dst_urls = sorted(m.group(2) for m in _HREF_RE.finditer(msgstr))
        if src_urls != dst_urls:
            errors.append(
                f"Block {e['block']}: href URL mismatch {src_urls} vs {dst_urls} for {msgid[:50]!r}"
            )

        # GTK mnemonic check
        if re.search(r"(?:^|[^A-Za-z])_[A-Za-z]", msgid) and "http" not in msgid and "_" not in msgstr:
            warnings.append(f"Block {e['block']}: mnemonic missing in msgstr for {msgid!r} -> {msgstr!r}")

    if not has_header:
        errors.append("Missing PO header block (msgid \"\")")

    return errors, warnings


def build_mo_bytes(entries) -> bytes:
    """Compile validated PO entries into standard GNU gettext MO binary bytes."""
    catalog = {}
    for e in entries:
        msgid = e["msgid"]
        msgstr = e["msgstr"]
        if not msgstr and msgid != "":
            continue
        if e["msgctxt"] is not None:
            raw_key = f"{e['msgctxt']}\x04{msgid}".encode("utf-8")
        else:
            raw_key = msgid.encode("utf-8")
        catalog[raw_key] = msgstr.encode("utf-8")

    keys = sorted(catalog.keys())
    offsets = []
    ids_buf = bytearray()
    strs_buf = bytearray()

    for k in keys:
        v = catalog[k]
        offsets.append((len(ids_buf), len(k), len(strs_buf), len(v)))
        ids_buf.extend(k)
        ids_buf.append(0)
        strs_buf.extend(v)
        strs_buf.append(0)

    n = len(keys)
    keystart = 7 * 4 + 16 * n
    valuestart = keystart + len(ids_buf)

    koffsets = []
    voffsets = []
    for o1, l1, o2, l2 in offsets:
        koffsets.extend((l1, o1 + keystart))
        voffsets.extend((l2, o2 + valuestart))

    header = struct.pack(
        "<Iiiiiii",
        0x950412DE,  # Magic number (little-endian)
        0,           # Format revision
        n,           # Number of strings
        7 * 4,       # Offset of table with original strings
        7 * 4 + n * 8,  # Offset of table with translation strings
        0,           # Size of hashing table
        0,           # Offset of hashing table
    )

    k_arr = array.array("i", koffsets)
    v_arr = array.array("i", voffsets)
    if sys.byteorder != "little":
        k_arr.byteswap()
        v_arr.byteswap()

    return header + k_arr.tobytes() + v_arr.tobytes() + bytes(ids_buf) + bytes(strs_buf)


def verify_mo_roundtrip(mo_bytes: bytes, entries):
    """Load compiled MO bytes with Python's gettext.GNUTranslations and verify every entry."""
    trans = gettext.GNUTranslations(io.BytesIO(mo_bytes))
    mismatches = []
    checked = 0
    for e in entries:
        msgid = e["msgid"]
        msgstr = e["msgstr"]
        if msgid == "" or not msgstr:
            continue
        ctx = e["msgctxt"]
        got = trans.pgettext(ctx, msgid) if ctx is not None else trans.gettext(msgid)
        if got != msgstr:
            mismatches.append((ctx, msgid, msgstr, got))
        checked += 1
    return checked, mismatches


def main():
    parser = argparse.ArgumentParser(description="Validate PO and compile GNU gettext MO file.")
    parser.add_argument("po_file", type=Path, help="Input .po file path")
    parser.add_argument("-o", "--output", type=Path, help="Output .mo file path")
    parser.add_argument("--check-only", action="store_true", help="Only validate without writing .mo")
    parser.add_argument("--allow-empty", action="store_true", help="Allow untranslated entries")
    args = parser.parse_args()

    entries = parse_po(args.po_file)
    errors, warnings = validate_entries(entries, allow_empty=args.allow_empty)

    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)
    if errors:
        for err in errors:
            print(f"[ERROR] {err}", file=sys.stderr)
        print(f"Validation FAILED: {len(errors)} error(s), {len(warnings)} warning(s).", file=sys.stderr)
        return 1

    non_header = [e for e in entries if e["msgid"] != ""]
    translated = [e for e in non_header if e["msgstr"]]
    print(f"[OK] {args.po_file}: {len(translated)}/{len(non_header)} entries translated, 0 errors, {len(warnings)} warning(s).")

    mo_bytes = build_mo_bytes(entries)
    checked, mismatches = verify_mo_roundtrip(mo_bytes, entries)
    if mismatches:
        print(f"[ERROR] GNUTranslations round-trip failed for {len(mismatches)} entries!", file=sys.stderr)
        for m in mismatches[:5]:
            print(f"  {m!r}", file=sys.stderr)
        return 1
    print(f"[OK] GNUTranslations round-trip verified {checked} entries ({len(mo_bytes)} bytes).")

    if not args.check_only and args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(mo_bytes)
        print(f"[OK] Wrote {args.output}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
