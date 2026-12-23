#!/usr/bin/env python3
"""qa_overlap.py - measure n-gram overlap between one document and one or more reference documents.

Used to check that a new pack is written in its own words and does not reuse text from an earlier
product, and to spot shared example details (names, objects) that would make two products feel alike.
Shared boilerplate (footer, brand line, disclosure) can be listed so it is not counted as overlap.

Usage:
    python3 scripts/qa_overlap.py NEW.pdf --ref OLD1.pdf OLD2.md [--n 6 8] [--boilerplate "brand line here"]
    python3 scripts/qa_overlap.py NEW.pdf --ref OLD.pdf --terms toner printer "front desk"

Accepts .pdf (via pdftotext), or any text/Markdown file. Standard library + poppler-utils.
"""
import argparse
import re
import subprocess


def words(path):
    if path.lower().endswith(".pdf"):
        text = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True).stdout
    else:
        text = open(path, encoding="utf-8").read()
    return re.findall(r"[a-z0-9']+", text.lower())


def grams(ws, n):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def main():
    ap = argparse.ArgumentParser(description="N-gram overlap check between documents.")
    ap.add_argument("doc")
    ap.add_argument("--ref", nargs="+", required=True)
    ap.add_argument("--n", nargs="+", type=int, default=[6, 8])
    ap.add_argument("--boilerplate", nargs="*", default=[], help="phrases to ignore in the overlap report")
    ap.add_argument("--terms", nargs="*", default=[], help="shared example words to count in the new document")
    ap.add_argument("--show", type=int, default=12, help="how many overlapping phrases to print")
    a = ap.parse_args()

    doc = words(a.doc)
    boiler = [" ".join(re.findall(r"[a-z0-9']+", b.lower())) for b in a.boilerplate]
    for ref in a.ref:
        rw = words(ref)
        for n in a.n:
            g = grams(rw, n)
            hits = []
            for i in range(len(doc) - n + 1):
                t = tuple(doc[i:i + n])
                if t in g:
                    s = " ".join(t)
                    if not any(b and (b in s or s in b) for b in boiler) and s not in hits:
                        hits.append(s)
            print(f"{ref}: {n}-gram overlaps (excluding boilerplate): {len(hits)}")
            for s in hits[:a.show]:
                print("   ", s)
    joined = " ".join(doc)
    for term in a.terms:
        print(f"term '{term}': {joined.count(term.lower())}")


if __name__ == "__main__":
    main()
