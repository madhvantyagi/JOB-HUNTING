#!/usr/bin/env python3
"""Extract plain text + Markdown hyperlinks from a Word resume (.docx)."""

from __future__ import annotations

import argparse
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def load_rels(z: zipfile.ZipFile) -> dict[str, str]:
    rels: dict[str, str] = {}
    data = z.read("word/_rels/document.xml.rels")
    root = ET.fromstring(data)
    for rel in root:
        rid = rel.get("Id")
        target = rel.get("Target")
        if rid and target:
            rels[rid] = target
    return rels


def text_in_element(el: ET.Element) -> str:
    out: list[str] = []
    for t in el.iter(f"{{{W_NS}}}t"):
        if t.text:
            out.append(t.text)
        if t.tail:
            out.append(t.tail)
    return "".join(out)


def paragraph_to_markdown(p: ET.Element, rels: dict[str, str]) -> str:
    parts: list[str] = []
    for child in p:
        tag = child.tag.split("}")[-1]
        if tag == "r":
            for sub in child:
                st = sub.tag.split("}")[-1]
                if st == "tab":
                    parts.append("\t")
            parts.append(text_in_element(child))
        elif tag == "hyperlink":
            rid = child.get(f"{{{REL_NS}}}id")
            inner = text_in_element(child).strip()
            url = rels.get(rid, "#")
            if inner:
                parts.append(f"[{inner}]({url})")
        elif tag in ("bookmarkStart", "bookmarkEnd", "proofErr", "lastRenderedPageBreak"):
            continue
        elif tag == "pPr":
            continue
        else:
            t = text_in_element(child)
            if t:
                parts.append(t)
    return "".join(parts).strip()


def extract_docx(path: Path) -> list[str]:
    lines: list[str] = []
    with zipfile.ZipFile(path) as z:
        rels = load_rels(z)
        root = ET.fromstring(z.read("word/document.xml"))
        body = root.find(f".//{{{W_NS}}}body")
        if body is None:
            return lines
        for p in body.findall(f"{{{W_NS}}}p"):
            line = paragraph_to_markdown(p, rels)
            lines.append(line)
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path, help="Path to .docx file")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Write output to this file instead of stdout",
    )
    args = parser.parse_args()
    if not args.docx.is_file():
        print(f"Not found: {args.docx}", file=sys.stderr)
        sys.exit(1)
    lines = extract_docx(args.docx)
    text = "\n".join(lines)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
