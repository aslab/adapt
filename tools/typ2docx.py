#!/usr/bin/env python3
"""Convert a Typst document to an editable Word (.docx) file with pandoc.

Usage:
    python3 doc/typ2docx.py doc/AIRSHIP_D7.2.typ [-o output.docx] [--reference-doc template.docx]

The Typst compiler cannot write .docx, so this script uses pandoc's Typst reader.
Pandoc (3.1.x) only understands part of current Typst, so the source is first
adapted in a temporary copy (the original files are never modified):

* `#title[...]` is removed and passed to pandoc as the document title.
* `//` line comments are removed (they confuse pandoc's list parsing).
* `@key` references to bibliography entries become `#cite("key")`.
* The Hayagriva YAML bibliography named in `#bibliography("...")` is converted
  to CSL JSON, the format pandoc's citeproc reads.

Headings are numbered, citations are rendered by citeproc, and the reference
list is placed under a "Bibliography" heading. Page styling is pandoc's default
unless a Word template is given with --reference-doc.

Requires: pandoc, python3 with PyYAML.
"""

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

# Hayagriva entry types -> CSL types. Unknown types fall back to "document".
TYPE_MAP = {
    "article": "article-journal",
    "book": "book",
    "chapter": "chapter",
    "conference": "paper-conference",
    "proceedings": "book",
    "report": "report",
    "thesis": "thesis",
    "web": "webpage",
    "misc": "document",
    "repository": "software",
    "manual": "report",
    "patent": "patent",
    "reference": "entry-encyclopedia",
}


def to_names(value):
    """Hayagriva names ("Last, First" strings or a list of them) -> CSL names."""
    if value is None:
        return None
    names = value if isinstance(value, list) else [value]
    result = []
    for name in names:
        name = str(name)
        if "," in name:
            family, given = (part.strip() for part in name.split(",", 1))
            result.append({"family": family, "given": given})
        else:
            # Organisations and single names are kept verbatim.
            result.append({"literal": name})
    return result


def to_date(value):
    """Hayagriva date (YYYY, YYYY-MM or YYYY-MM-DD) -> CSL date."""
    parts = [int(p) for p in str(value).split("-") if p.isdigit()]
    return {"date-parts": [parts]} if parts else {"literal": str(value)}


def title_of(value):
    """Hayagriva titles may be plain strings or {value: ..., short: ...} maps."""
    if isinstance(value, dict):
        return value.get("value")
    return value


def hayagriva_to_csl(path):
    entries = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    csl = []
    for key, entry in entries.items():
        item = {"id": key, "type": TYPE_MAP.get(str(entry.get("type", "misc")).lower(), "document")}
        if "title" in entry:
            item["title"] = title_of(entry["title"])
        for field in ("author", "editor"):
            names = to_names(entry.get(field))
            if names:
                item[field] = names
        if "date" in entry:
            item["issued"] = to_date(entry["date"])
        for src, dst in (("publisher", "publisher"), ("doi", "DOI"), ("isbn", "ISBN"),
                         ("volume", "volume"), ("issue", "issue"), ("edition", "edition"),
                         ("page-range", "page"), ("note", "note")):
            if src in entry:
                value = entry[src]
                item[dst] = value.get("name") if isinstance(value, dict) else str(value)
        if "url" in entry:
            url = entry["url"]
            item["URL"] = url.get("value") if isinstance(url, dict) else url
        parent = entry.get("parent")
        if isinstance(parent, list):
            parent = parent[0] if parent else None
        if isinstance(parent, dict) and "title" in parent:
            item["container-title"] = title_of(parent["title"])
        csl.append(item)
    return csl


def adapt_source(text, cite_keys):
    title = None
    match = re.search(r"^#title\[(.*)\]\s*$", text, flags=re.M)
    if match:
        title = match.group(1).strip()
        text = text[:match.start()] + text[match.end():]

    # Drop // comments, but not "//" inside URLs such as https://.
    text = re.sub(r"(^|[ \t])//.*$", r"\1", text, flags=re.M)
    text = re.sub(r"[ \t]+$", "", text, flags=re.M)

    # @key -> #cite("key"), only for keys that exist in the bibliography.
    def cite(m):
        key = m.group(1)
        return f'#cite("{key}")' if key in cite_keys else m.group(0)

    text = re.sub(r"(?<![\w.])@([A-Za-z0-9_:\-]+)", cite, text)
    return text, title


def main():
    parser = argparse.ArgumentParser(description="Convert a Typst document to .docx with pandoc.")
    parser.add_argument("input", type=pathlib.Path, help="Typst source file (.typ)")
    parser.add_argument("-o", "--output", type=pathlib.Path,
                        help="output .docx (default: next to the input, same name)")
    parser.add_argument("--reference-doc", type=pathlib.Path,
                        help="Word template providing styles (fonts, margins, heading styles)")
    args = parser.parse_args()

    if shutil.which("pandoc") is None:
        sys.exit("error: pandoc is not installed")

    source = args.input.resolve()
    output = (args.output or source.with_suffix(".docx")).resolve()
    text = source.read_text(encoding="utf-8")

    pandoc_args = ["--number-sections", "--metadata", "reference-section-title=Bibliography"]
    cite_keys = set()

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)

        bib = re.search(r'#bibliography\(\s*"([^"]+)"', text)
        if bib:
            bib_path = (source.parent / bib.group(1)).resolve()
            csl = hayagriva_to_csl(bib_path)
            cite_keys = {item["id"] for item in csl}
            csl_path = tmp / "bibliography.json"
            csl_path.write_text(json.dumps(csl, ensure_ascii=False, indent=2), encoding="utf-8")
            pandoc_args += ["--citeproc", "--bibliography", str(csl_path)]

        adapted, title = adapt_source(text, cite_keys)
        if title:
            pandoc_args += ["--metadata", f"title={title}"]
        if args.reference_doc:
            pandoc_args += ["--reference-doc", str(args.reference_doc.resolve())]

        # The adapted copy lives in the temp dir, so resources such as images
        # are looked up in the original document's folder.
        adapted_path = tmp / source.name
        adapted_path.write_text(adapted, encoding="utf-8")
        pandoc_args += ["--resource-path", str(source.parent)]

        cmd = ["pandoc", str(adapted_path), *pandoc_args, "-o", str(output)]
        result = subprocess.run(cmd)
        if result.returncode != 0:
            sys.exit(result.returncode)

    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
