#!/usr/bin/env python3
"""qa_pdf.py - check that a built pack PDF contains its source files verbatim, and report layout basics.

Generalized from the verification scripts used on the Worked Example packs. It checks:
  * every prompt, practice input and template file appears in the PDF text exactly
    (whitespace, soft hyphens and line-break hyphens are ignored, because PDF text extraction splits lines)
  * every word of each saved AI answer appears in the PDF
  * page count, and fonts embedded (via pdffonts)
  * optionally, that files inside the download zip are byte-identical to their sources

Usage:
    python3 scripts/qa_pdf.py build/Sample-Prompt-Pack.pdf --sources examples/sample-pack [--zip build/Sample-Prompt-Pack.zip]

Requires: pymupdf (pip install pymupdf) and poppler-utils (pdffonts). Exit code 0 = pass.
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import zipfile

try:
    import pymupdf
except ImportError:  # pragma: no cover
    sys.exit("pymupdf is required: pip install pymupdf")


def norm(s):
    return re.sub(r"[\s\u00ad\-\u2011]+", "", s)


def pdf_text(path):
    doc = pymupdf.open(path)
    return "\n".join(p.get_text() for p in doc), doc.page_count


def main():
    ap = argparse.ArgumentParser(description="Verify a pack PDF against its source files.")
    ap.add_argument("pdf")
    ap.add_argument("--sources", required=True, help="pack source folder (scenarios/, templates/)")
    ap.add_argument("--zip", help="download zip to compare with sources")
    a = ap.parse_args()

    text, pages = pdf_text(a.pdf)
    T = norm(text)
    problems = []

    verbatim = sorted(glob.glob(os.path.join(a.sources, "scenarios", "*", "prompt.txt"))
                      + glob.glob(os.path.join(a.sources, "scenarios", "*", "input.txt"))
                      + glob.glob(os.path.join(a.sources, "templates", "*.txt")))
    for f in verbatim:
        if norm(open(f, encoding="utf-8").read()) not in T:
            problems.append(f"not verbatim in PDF: {os.path.relpath(f, a.sources)}")

    for f in sorted(glob.glob(os.path.join(a.sources, "scenarios", "*", "output.md"))):
        s = re.sub(r"<!--.*?-->", "", open(f, encoding="utf-8").read(), flags=re.S)
        s = re.sub(r"[*|]|^\\s*[-:]+\\s*$|^#+ ", "", s, flags=re.M)
        words = re.findall(r"[A-Za-z0-9$.,'\u2019:;()\[\]/]+", s)
        missing = [w for w in words if norm(w) and norm(w) not in T]
        if missing:
            problems.append(f"answer words missing from PDF: {os.path.relpath(f, a.sources)}: {missing[:8]}")

    fonts = subprocess.run(["pdffonts", a.pdf], capture_output=True, text=True).stdout.splitlines()[2:]
    not_embedded = [l.split()[0] for l in fonts if len(l.split()) >= 5 and "yes" not in l.split()[-4:-1]]

    if a.zip:
        with zipfile.ZipFile(a.zip) as z:
            names = z.namelist()
            for f in verbatim:
                base = os.path.basename(os.path.dirname(f))
                kind = "prompts" if f.endswith("prompt.txt") else "practice-inputs"
                if not f.endswith(("prompt.txt", "input.txt")):
                    continue
                match = [n for n in names if n.endswith(f"{kind}/{base}.txt")]
                if not match:
                    problems.append(f"missing from zip: {kind}/{base}.txt")
                elif z.read(match[0]) != open(f, "rb").read():
                    problems.append(f"zip copy differs from source: {match[0]}")

    print(f"pages: {pages}")
    print(f"verbatim source files checked: {len(verbatim)}")
    print(f"fonts not embedded: {not_embedded or 'none'}")
    for p in problems:
        print("FAIL", p)
    print("PASS" if not problems else f"{len(problems)} problem(s)")
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
