#!/usr/bin/env python3
"""build_pack.py - build a printable prompt-pack PDF and a download zip from plain source files.

This is a generalized version of the build pipeline used for the Worked Example prompt packs:
content lives in JSON and text files, the layout lives in one HTML/CSS template, headless Chrome
prints the PDF, and a second pass fills in the table-of-contents page numbers found with pdftotext.

Usage:
    python3 scripts/build_pack.py examples/sample-pack [--out build/sample-pack]

Source folder layout:
    pack.json                     name, version, cover text, brand line, front/back matter (Markdown)
    scenarios.json                one entry per scenario (title, when, lists, notes)
    scenarios/<id>/prompt.txt     the prompt, copied verbatim into the PDF and the zip
    scenarios/<id>/input.txt      the fictional example input
    scenarios/<id>/output.md      the saved AI answer for that example

Requires: Python 3.9+, the `markdown` package, Google Chrome or Chromium, and poppler-utils (pdftotext).
"""
import argparse
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

try:
    import markdown
except ImportError:  # pragma: no cover
    sys.exit("The 'markdown' package is required: pip install markdown")

E = html.escape

LOGO = """<svg viewBox="0 0 1080 1080" class="logo"><circle cx="540" cy="540" r="540" fill="#16263A"/>
<g stroke="#F7F5F0" stroke-width="34" stroke-linecap="round" fill="none"><line x1="330" y1="360" x2="750" y2="360"/>
<line x1="330" y1="480" x2="640" y2="480"/><line x1="330" y1="600" x2="560" y2="600"/></g>
<path d="M600 660 L680 740 L820 560" stroke="#3FB8A8" stroke-width="44" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
<line x1="330" y1="720" x2="520" y2="720" stroke="#F7F5F0" stroke-width="12" stroke-linecap="round" opacity=".55"/></svg>"""

CSS = """
@page { size: Letter; margin: 0.55in 0.65in 0.65in 0.65in;
  @bottom-left { content: "%(name)s"; font: 500 8.5pt 'Inter', sans-serif; color: #6B7684; }
  @bottom-right { content: counter(page); font: 600 9pt 'Inter', sans-serif; color: #16263A; } }
@page cover { margin: 0; @bottom-left { content: none } @bottom-right { content: none } }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: 'Inter', sans-serif; font-size: 10.5pt; line-height: 1.4; color: #16263A; margin: 0; orphans: 3; widows: 3; }
h1 { font-size: 20pt; line-height: 1.15; margin: 2pt 0 6pt; letter-spacing: -0.01em; }
h2 { font-size: 13.5pt; margin: 10pt 0 5pt; break-after: avoid; }
h3 { font-size: 11.5pt; margin: 9pt 0 4pt; break-after: avoid; }
p { margin: 0 0 6pt; }
ul, ol { margin: 0 0 6pt; padding-left: 17pt; }
li { margin-bottom: 1.5pt; }
pre { font-family: 'IBM Plex Mono', monospace; font-size: 9.5pt; white-space: pre-wrap; margin: 0; line-height: 1.35; }
.page, .scen { break-before: page; }
.scen h1, .scen .kicker { break-after: avoid; }
.kicker { font-size: 9.5pt; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: #0F6E66; }
.lede { color: #2A3B50; }
.cover { page: cover; width: 8.5in; height: 11in; background: #16263A; color: #F7F5F0; padding: 1.1in 0.9in; position: relative; }
.cover .logo { width: 1.25in; height: 1.25in; border: 3px solid #3FB8A8; border-radius: 50%%; }
.cover h1 { font-size: 40pt; color: #F7F5F0; margin: 0.55in 0 12pt; line-height: 1.05; }
.cover .sub { font-size: 15pt; color: #CFE9E5; max-width: 5.6in; line-height: 1.35; }
.cover .pill { display: inline-block; margin-top: 22pt; padding: 6pt 12pt; border: 1.5px solid #3FB8A8; border-radius: 20pt; color: #3FB8A8; font-weight: 600; font-size: 11pt; }
.cover .foot { position: absolute; left: 0.9in; bottom: 0.9in; font-size: 11pt; color: #D5DEE3; line-height: 1.5; }
.box { border: 1px solid #D8D3C7; border-radius: 6pt; padding: 7pt 10pt; margin: 6pt 0; }
.box .label { font-size: 9.5pt; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #0F6E66; margin-bottom: 3pt; }
.paper { background: #F7F5F0; }
.output { background: #EEF6F5; border-color: #B9DCD7; }
.txt { white-space: pre-wrap; }
.prompt { border: 1.5px solid #16263A; border-radius: 6pt; padding: 7pt 10pt; margin: 6pt 0; box-shadow: 3pt 3pt 0 #3FB8A8; break-inside: avoid; }
.prompt .ph { font-size: 9pt; font-weight: 700; letter-spacing: .06em; color: #16263A; margin-bottom: 4pt; }
.prompt .ph span { float: right; font-weight: 500; color: #6B7684; text-transform: none; letter-spacing: 0; }
.cols { display: flex; gap: 8pt; }
.cols .box { flex: 1; }
table { border-collapse: collapse; width: 100%%; margin: 3pt 0 8pt; }
th, td { border: 0.8px solid #D8D3C7; padding: 3pt 6pt; text-align: left; vertical-align: top; }
th { background: #EEF2F5; }
tr { break-inside: avoid; }
.tag { display: inline-block; font-size: 9pt; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; padding: 2pt 6pt; border-radius: 3pt; margin-left: 6pt; vertical-align: 1pt; }
.tag.ai { background: #0F6E66; color: #fff; }
.tag.fic { background: #E6E1D5; color: #16263A; }
.tag.ours { background: #FBEEDC; color: #9A4A0B; }
.amber { background: #FBEEDC; border-color: #E8C9A0; }
.amber .label { color: #9A4A0B; }
.checks { list-style: none; padding-left: 0; column-count: 2; column-gap: 14pt; }
.checks li { break-inside: avoid; padding-left: 19pt; position: relative; }
.checks li:before { content: ""; position: absolute; left: 0; top: 3pt; width: 10pt; height: 10pt; border: 1.4px solid #0F6E66; border-radius: 2pt; }
.toc td { border: none; border-bottom: 0.6px dotted #C9C3B5; padding: 4pt 2pt; }
.toc td.n, .toc th.n { text-align: right; width: 0.5in; font-weight: 600; }
.toc th { background: none; border: none; border-bottom: 1.2px solid #16263A; font-size: 9.5pt; letter-spacing: .08em; text-transform: uppercase; }
.record { color: #3A4858; border-top: 1px solid #D8D3C7; padding-top: 5pt; margin-top: 8pt; break-inside: avoid; }
"""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def md(text):
    return markdown.markdown(text, extensions=["tables", "sane_lists", "nl2br"])


def chrome():
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    sys.exit("Google Chrome or Chromium is required to print the PDF.")


class Pack:
    def __init__(self, src, out):
        self.src = os.path.abspath(src)
        self.out = os.path.abspath(out)
        self.meta = json.load(open(os.path.join(self.src, "pack.json"), encoding="utf-8"))
        self.scenarios = json.load(open(os.path.join(self.src, "scenarios.json"), encoding="utf-8"))
        self.name = self.meta["name"]
        self.version = self.meta.get("version", "")
        self.slug = self.meta.get("slug") or re.sub(r"[^A-Za-z0-9]+", "-", self.name).strip("-")

    def sdir(self, s):
        return os.path.join(self.src, "scenarios", s["id"])

    # ---- page builders -------------------------------------------------
    def cover(self):
        m = self.meta
        pill = f"<div class='pill'>{E(m['cover_pill'])}</div>" if m.get("cover_pill") else ""
        foot = "<br>".join(E(x) for x in m.get("cover_footer", []))
        return (f"<section class='cover'>{LOGO}<h1>{E(self.name)}</h1>"
                f"<div class='sub'>{E(m.get('subtitle', ''))}</div>{pill}"
                f"<div class='foot'>{foot}</div></section>")

    def toc(self, pages):
        rows = "".join(
            f"<tr><td>{E(s.get('finder', ''))}</td><td><b>{E(s['number'])}</b> {E(s['title'])}</td>"
            f"<td class='n'>{pages.get(s['id'], '00')}</td></tr>" for s in self.scenarios)
        def refs(items):
            return " &nbsp;&middot;&nbsp; ".join(f"{E(t)} <b>{pages.get(k, '00')}</b>" for t, k in items)
        front = self.meta.get("front_matter", [])
        back = self.meta.get("back_matter", [])
        extra = ""
        if front:
            extra += f"<p><b>Start here:</b> {refs([(f['title'], f['id']) for f in front])}</p>"
        if back:
            extra += f"<p><b>Reference:</b> {refs([(f['title'], f['id']) for f in back])}</p>"
        return (f"<section class='page' id='contents'><div class='kicker'>Contents</div><h1>{E(self.meta.get('contents_heading', 'Find your situation'))}</h1>"
                f"<p class='lede'>{E(self.meta.get('contents_lede', ''))}</p>"
                f"<table class='toc'><tr><th>If you need to&hellip;</th><th>Use this scenario</th><th class='n'>Page</th></tr>{rows}</table>{extra}</section>")

    def matter(self, item, kicker):
        body = md(item.get("body_md", ""))
        return f"<section class='page' id='{E(item['id'])}'><div class='kicker'>{kicker}</div><h1>{E(item['title'])}</h1>{body}</section>"

    def scenario(self, s, total):
        d = self.sdir(s)
        prompt = read(os.path.join(d, "prompt.txt")).rstrip()
        inp = read(os.path.join(d, "input.txt")).rstrip()
        out = re.sub(r"^<!--.*?-->\s*", "", read(os.path.join(d, "output.md")), flags=re.S).strip()
        h = [f"<section class='scen' id='{E(s['id'])}'><div class='kicker'>Scenario {E(s['number'])} of {total}</div><h1>{E(s['title'])}</h1>"]
        if s.get("when"):
            h.append(f"<p class='lede'>{E(s['when'])}</p>")
        if s.get("decide_first"):
            h.append("<div class='box paper'><div class='label'>Decide first (the assistant drafts; you decide)</div><ul>"
                     + "".join(f"<li>{E(x)}</li>" for x in s["decide_first"]) + "</ul></div>")
        h.append(f"<div class='prompt'><div class='ph'>THE PROMPT &middot; REPLACE EVERY [BRACKET] <span>Copy-ready file: prompts/{E(s['id'])}.txt</span></div><pre>{E(prompt)}</pre></div>")
        h.append(f"<div class='box paper'><div class='label'>Fictional example: the input <span class='tag fic'>Fictional</span></div><div class='txt'>{E(inp)}</div></div>")
        h.append(f"<div class='box output'><div class='label'>The AI's answer <span class='tag ai'>Actual output</span></div>{md(out)}</div>")
        if s.get("notes"):
            h.append("<div class='box amber'><div class='label'>What our run showed <span class='tag ours'>Our notes</span></div><ul>"
                     + "".join(f"<li>{E(x)}</li>" for x in s["notes"]) + "</ul></div>")
        if s.get("checks"):
            h.append("<h3>Check before you use it</h3><ul class='checks'>" + "".join(f"<li>{E(x)}</li>" for x in s["checks"]) + "</ul>")
        if s.get("test_record"):
            h.append(f"<div class='record'><b>Test record.</b> {E(s['test_record'])} AI output can differ between runs and between tools.</div>")
        h.append("</section>")
        return "".join(h)

    def build_html(self, pages):
        n = len(self.scenarios)
        body = [self.cover(), self.toc(pages)]
        body += [self.matter(f, "Start here") for f in self.meta.get("front_matter", [])]
        body += [self.scenario(s, n) for s in self.scenarios]
        body += [self.matter(b, "Reference") for b in self.meta.get("back_matter", [])]
        css = CSS % {"name": (self.name + (" \u00b7 " + self.version if self.version else "")).replace("'", "")}
        return (f"<!doctype html><html><head><meta charset='utf-8'><title>{E(self.name)}</title>"
                f"<style>{css}</style></head><body>{''.join(body)}</body></html>")

    # ---- rendering and page discovery ----------------------------------
    def render(self, html_text, pdf):
        src = os.path.join(self.out, "_pack.html")
        with open(src, "w", encoding="utf-8") as f:
            f.write(html_text)
        subprocess.run([chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        "--virtual-time-budget=3000", f"--print-to-pdf={pdf}", "file://" + src],
                       check=True, capture_output=True)

    def find_pages(self, pdf):
        keys = {s["id"]: f"SCENARIO {s['number']} OF {len(self.scenarios)}" for s in self.scenarios}
        for item in self.meta.get("front_matter", []) + self.meta.get("back_matter", []):
            keys[item["id"]] = item["title"]
        n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
        found = {}
        for p in range(2, n + 1):
            t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", pdf, "-"], capture_output=True, text=True).stdout
            head = " ".join(" ".join(t.split()[:12]).split()).upper()
            full = " ".join(t.split()).upper()
            for k, label in keys.items():
                if k in found:
                    continue
                hay = full if k in {s["id"] for s in self.scenarios} else head
                if label.upper() in hay:
                    found[k] = f"{p:02d}"
        return found, n

    # ---- download zip ---------------------------------------------------
    def write_zip(self, pdf):
        folder = os.path.join(self.out, self.slug)
        if os.path.exists(folder):
            shutil.rmtree(folder)
        os.makedirs(os.path.join(folder, "prompts"))
        os.makedirs(os.path.join(folder, "practice-inputs"))
        allp = [f"{self.name}: all prompts\nReplace every [BRACKET]. All examples are fictional.\n"]
        for s in self.scenarios:
            d = self.sdir(s)
            shutil.copy(os.path.join(d, "prompt.txt"), os.path.join(folder, "prompts", s["id"] + ".txt"))
            shutil.copy(os.path.join(d, "input.txt"), os.path.join(folder, "practice-inputs", s["id"] + ".txt"))
            allp.append(f"\n{'=' * 60}\nSCENARIO {s['number']}: {s['title']}\n{'=' * 60}\n\n" + read(os.path.join(d, "prompt.txt")).rstrip() + "\n")
        with open(os.path.join(folder, "prompts", "all-prompts.txt"), "w", encoding="utf-8") as f:
            f.write("".join(allp))
        with open(os.path.join(folder, "README.txt"), "w", encoding="utf-8") as f:
            f.write(f"{self.name.upper()}\n\nStart with {os.path.basename(pdf)}.\n\nprompts/           Each prompt as plain text, ready to copy.\n"
                    "practice-inputs/   The fictional example inputs, so you can practise safely.\n")
        shutil.copy(pdf, os.path.join(folder, os.path.basename(pdf)))
        zp = os.path.join(self.out, self.slug + ".zip")
        if os.path.exists(zp):
            os.remove(zp)
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for root, _, files in os.walk(folder):
                for fn in sorted(files):
                    full = os.path.join(root, fn)
                    z.write(full, os.path.relpath(full, self.out))
        return zp

    def build(self):
        os.makedirs(self.out, exist_ok=True)
        pdf = os.path.join(self.out, self.slug + ".pdf")
        self.render(self.build_html({}), pdf)
        pages, n = self.find_pages(pdf)
        self.render(self.build_html(pages), pdf)
        pages2, n2 = self.find_pages(pdf)
        with open(os.path.join(self.out, "_pages.json"), "w", encoding="utf-8") as f:
            json.dump(pages2, f, indent=1)
        zp = self.write_zip(pdf)
        missing = [s["id"] for s in self.scenarios if s["id"] not in pages2]
        print(f"pdf   {pdf} ({n2} pages)")
        print(f"zip   {zp}")
        print(f"toc   {'stable' if pages == pages2 else 'CHANGED between passes'}; missing: {missing or 'none'}")
        return 0 if pages == pages2 and not missing else 1


def main():
    ap = argparse.ArgumentParser(description="Build a prompt-pack PDF and zip from source files.")
    ap.add_argument("source", help="folder with pack.json, scenarios.json and scenarios/")
    ap.add_argument("--out", help="output folder (default: <source>/build)")
    a = ap.parse_args()
    sys.exit(Pack(a.source, a.out or os.path.join(a.source, "build")).build())


if __name__ == "__main__":
    main()
