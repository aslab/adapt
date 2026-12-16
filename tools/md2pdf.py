#!/usr/bin/env python3
"""Convert a Markdown document to a printable A4 PDF with pandoc and XeLaTeX.

Usage:
    python3 doc/md2pdf.py doc/development.md [-o output.pdf]

Written for the planning documents in doc/ (development.md, sys_self_mc_comparison.md).
The output defaults to the input name with a .pdf extension.

Requirements: pandoc (3.x), XeLaTeX (TeX Live with fvextra, fancyhdr, titling,
newunicodechar, etoolbox) and the DejaVu fonts (Serif, Sans, Sans Mono).

The source is first adapted in a temporary copy (the original file is never modified):

* HTML comments before the first heading (file banners) are removed, so that the first
  level-1 heading is the first block and becomes the document title, with the date below it.
* The hand-written "Contents" or "Table of contents" list is removed, because its GitHub-style anchors do
  not work in LaTeX; pandoc's --toc writes a real table of contents instead.
* Each pipe-table separator row is rewritten so column widths are proportional to
  their content, and no column is narrower than its longest word.

Layout: A4, 2 cm margins, 10 pt DejaVu Serif, table of contents on its own page,
code and diagrams in small DejaVu Sans Mono with long lines wrapped, line breaks
allowed after underscores and slashes in identifiers and paths, page numbers and
a running header with the current section. ✔, ✓, ✗ and ✘ are taken from DejaVu Sans,
because DejaVu Serif lacks them.
"""
import argparse
import datetime
import pathlib
import re
import subprocess
import tempfile

HEADER = r"""
\usepackage{newunicodechar}
\newfontfamily\symbolfont{DejaVu Sans}
\newunicodechar{✔}{{\symbolfont ✔}}
\newunicodechar{✗}{{\symbolfont ✗}}
\newunicodechar{✓}{{\symbolfont ✓}}
\newunicodechar{✘}{{\symbolfont ✘}}
\usepackage{fvextra}
\DefineVerbatimEnvironment{Highlighting}{Verbatim}{breaklines,breakanywhere,commandchars=\\\{\},fontsize=\scriptsize}
\RecustomVerbatimEnvironment{verbatim}{Verbatim}{breaklines,breakanywhere,fontsize=\scriptsize}
\usepackage{etoolbox}
\AtBeginEnvironment{longtable}{\footnotesize}
\AtBeginEnvironment{quote}{\small}
\setlength{\emergencystretch}{3em}
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\footnotesize\leftmark}
\fancyfoot[C]{\footnotesize\thepage}
\renewcommand{\headrulewidth}{0.3pt}
\usepackage{titling}
% allow line breaks after underscores and slashes in long identifiers and paths
\let\oldunderscore\_
\renewcommand{\_}{\oldunderscore\allowbreak}
\XeTeXinterchartokenstate=1
\newXeTeXintercharclass\slashclass
\XeTeXcharclass`\/=\slashclass
\XeTeXinterchartoks\slashclass 0 = {\allowbreak}
% start the body on a new page after the table of contents
\let\oldtableofcontents\tableofcontents
\renewcommand{\tableofcontents}{\oldtableofcontents\clearpage}
"""


def strip_leading_comments(text: str) -> str:
    # pandoc only promotes the first H1 to the title when it is the document's first block
    return re.sub(r"\A(?:\s*<!--.*?-->)+\s*", "", text, flags=re.S)


def strip_contents(text: str) -> str:
    # Plain-line form: a line "Contents", up to the first "---" rule after it.
    text = re.sub(r"\nContents\n.*?\n---\n", "\n", text, count=1, flags=re.S)
    # Heading form: "## Contents" or "### Table of contents", up to the next heading.
    return re.sub(r"\n#{1,6} (?:Table of )?[Cc]ontents\n.*?(?=\n#{1,6} )", "\n", text,
                  count=1, flags=re.S)


def proportional_tables(text: str) -> str:
    lines = text.split("\n")
    out = []
    i = 0
    sep_re = re.compile(r"^\|(\s*:?-{3,}:?\s*\|)+\s*$")
    while i < len(lines):
        if i + 1 < len(lines) and lines[i].startswith("|") and sep_re.match(lines[i + 1]):
            start = i
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            rows = [lines[start]] + lines[start + 2:j]
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            ncol = max(len(r) for r in cells)
            weights, minfrac = [], []
            for c in range(ncol):
                col = [r[c] for r in cells if c < len(r)]
                lengths = [len(x) for x in col]
                avg = sum(lengths) / len(lengths)
                weights.append(max(4.0, (avg + max(lengths)) / 2))
                # never narrower than the longest unbreakable word (about 95 chars per line)
                longest_word = max((len(w) for x in col for w in re.split(r"[\s_/]+", re.sub(r"[`*]", "", x))), default=3)
                minfrac.append(min(0.45, (longest_word + 2) / 95))
            frac = [w / sum(weights) for w in weights]
            for _ in range(5):  # enforce minimums, give the rest proportionally to the others
                fixed = [i for i in range(ncol) if frac[i] < minfrac[i]]
                if not fixed:
                    break
                for i in fixed:
                    frac[i] = minfrac[i]
                free = [i for i in range(ncol) if i not in fixed]
                rest = 1 - sum(frac[i] for i in fixed)
                tot_free = sum(weights[i] for i in free) or 1
                for i in free:
                    frac[i] = rest * weights[i] / tot_free
            dashes = [max(3, round(100 * f)) for f in frac]
            out.append(lines[start])
            out.append("|" + "|".join("-" * d for d in dashes) + "|")
            out.extend(lines[start + 2:j])
            i = j
        else:
            out.append(lines[i])
            i += 1
    return "\n".join(out)


def main(src: str, dst: str) -> None:
    text = pathlib.Path(src).read_text()
    text = proportional_tables(strip_contents(strip_leading_comments(text)))
    with tempfile.TemporaryDirectory() as tmp:
        md = pathlib.Path(tmp, "in.md")
        md.write_text(text)
        hdr = pathlib.Path(tmp, "header.tex")
        hdr.write_text(HEADER)
        cmd = [
            "pandoc", str(md), "-o", dst,
            "--from", "markdown+pipe_tables+backtick_code_blocks-yaml_metadata_block",
            "--pdf-engine=xelatex",
            "--shift-heading-level-by=-1",   # first setext H1 becomes the document title
            "--toc", "--toc-depth=2",
            "--columns=60",                   # makes pandoc use the separator-row widths
            "-H", str(hdr),
            "-V", "papersize=a4",
            "-V", "geometry:a4paper,margin=2cm,headheight=14pt",
            "-V", "fontsize=10pt",
            "-V", "documentclass=article",
            "-V", "mainfont=DejaVu Serif",
            "-V", "sansfont=DejaVu Sans",
            "-V", "monofont=DejaVu Sans Mono",
            "-V", "colorlinks=true", "-V", "linkcolor=blue!50!black", "-V", "urlcolor=blue!50!black",
            "-V", "toccolor=black",
            "-V", f"date=Version of {datetime.date.today():%-d %B %Y}",
            "--resource-path", str(pathlib.Path(src).parent),
        ]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert a Markdown document to an A4 PDF.")
    parser.add_argument("input", help="Markdown file")
    parser.add_argument("-o", "--output", help="PDF file (default: input name with .pdf)")
    args = parser.parse_args()
    main(args.input, args.output or str(pathlib.Path(args.input).with_suffix(".pdf")))
