# Worked Example ops

Build and QA tooling behind **Worked Example**, a small studio that publishes practical AI workflows for everyday office work, each shown with a real saved output and its limits.

This repo holds the pipeline used to turn tested prompts into printable prompt packs and checked social posts: Python build scripts, automated QA checks, the production and QA playbooks, and blank record templates. The paid packs themselves are **not** included. Everything under [`examples/`](examples/) is demo content written for this repo.

## What's here

| Path | What it does |
|---|---|
| [`scripts/build_pack.py`](scripts/build_pack.py) | Builds a prompt-pack PDF and download zip from JSON and text sources. Lays out the cover, contents, front matter, one page per scenario (prompt, fictional input, saved AI answer, notes, checks) and back matter. Prints with headless Chrome, then does a second pass to fill in contents page numbers found with `pdftotext`. |
| [`scripts/build_sheet.py`](scripts/build_sheet.py) | Builds a cross-tool test sheet (`.xlsx`) so each prompt can be re-run in other AI tools and recorded against its pass/fail criteria. |
| [`scripts/qa_pdf.py`](scripts/qa_pdf.py) | Checks that every prompt, input and template appears verbatim in the built PDF, that each saved answer's words are present, that fonts are embedded, and that zip contents match the sources. |
| [`scripts/qa_overlap.py`](scripts/qa_overlap.py) | Measures n-gram overlap between a new document and earlier ones, to catch reused wording, with an option to ignore shared boilerplate. |
| [`scripts/qa_captions.py`](scripts/qa_captions.py) | Checks social captions against standing rules: length by the scheduler's count, hashtag count, banned phrases, no product price, disclosure and prompt kept verbatim, no trailing newline. |
| [`docs/production-workflow.md`](docs/production-workflow.md) | Roles, stages and records from idea to approved product. |
| [`docs/qa-checklist.md`](docs/qa-checklist.md) | The manual and automated QA checklist for a finished pack. |
| [`docs/social-caption-rules.md`](docs/social-caption-rules.md) | Caption rules, post-scheduling checks and vertical-video safe zones. |
| [`templates/`](templates/) | Blank test-run log and QA report. |
| [`examples/`](examples/) | A demo two-scenario pack, a demo test-sheet spec and sample captions. |
| [`tests/`](tests/) | Unit tests for the caption and overlap checks, plus an end-to-end build test when Chrome is available. |

## Quick start

```bash
pip install markdown openpyxl pymupdf      # plus Google Chrome/Chromium and poppler-utils

# Build the demo pack
python3 scripts/build_pack.py examples/sample-pack --out build/sample-pack

# Check the result against its sources
python3 scripts/qa_pdf.py build/sample-pack/Sample-Prompt-Pack.pdf \
    --sources examples/sample-pack --zip build/sample-pack/Sample-Prompt-Pack.zip

# Build a cross-tool test sheet
python3 scripts/build_sheet.py examples/test-sheet/workflows.json --out build/test-sheet.xlsx

# Check captions
python3 scripts/qa_captions.py --before examples/captions/before examples/captions/status-update-card.txt

# Run the tests
python3 -m unittest discover -s tests -v
```

## How the pack build works

```
pack.json + scenarios.json + scenarios/<id>/{prompt,input,output}
        │
        ▼
  HTML/CSS template ──► headless Chrome ──► PDF (pass 1)
        │                                      │
        │                              pdftotext finds each section's page
        ▼                                      ▼
  HTML with page numbers ◄─────────────────────┘
        │
        ▼
  PDF (pass 2) ──► zip with prompts/, practice-inputs/ and the PDF ──► qa_pdf.py
```

Content and layout are kept apart: writers edit text files, and the design lives in one template. Because the PDF is always regenerated from the sources, the sources stay the single source of truth.

## Related repos

- [practical-voyager-site](https://github.com/1leescott/practical-voyager-site): WordPress export, site health check and social publishing tooling for The Practical Voyager
- [grok-agent-ops](https://github.com/1leescott/grok-agent-ops): reusable agent skills and multi-AI operations patterns

## License

MIT. See [LICENSE](LICENSE). Worked Example product content is not part of this repository.
