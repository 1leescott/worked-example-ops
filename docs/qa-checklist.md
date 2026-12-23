# Product QA checklist

Run this on the final files, after the last rebuild. Automated checks are in [`scripts/`](../scripts/); the rest is manual.

## Content accuracy
- [ ] Every prompt in the PDF matches its source `prompt.txt` exactly (`qa_pdf.py`).
- [ ] Every practice input and template matches its source exactly (`qa_pdf.py`).
- [ ] Each saved AI answer in the PDF matches the saved run; any change after the run (such as replacing a name) is disclosed on the page.
- [ ] Weekdays and dates in the fictional examples agree with each other.
- [ ] Page numbers in the contents match the pages (`build_pack.py` reports whether the contents were stable).

## Claims and disclosure
- [ ] "Tested" is used only where there is a saved run, and the tool is named.
- [ ] Tools that were not used are named only in a "not tested" statement.
- [ ] Mistakes found in the runs are shown and explained.
- [ ] Edits that were not run are labelled as untested.
- [ ] No time-saving, outcome, popularity or sales claims.
- [ ] Fictional examples are marked as fictional.

## Examples and originality
- [ ] First names only, no real organisations; all fictional.
- [ ] No confidential or personal data patterns (emails, phone numbers, account numbers).
- [ ] Overlap check against earlier products shows only shared boilerplate (`qa_overlap.py`).

## Design and files
- [ ] Fonts embedded (`pdffonts`; `qa_pdf.py` reports this).
- [ ] Body text, prompts, examples and checklists are readable at the planned size.
- [ ] Prompt cards, templates and checklists are not split across pages.
- [ ] No nearly empty pages, unless by design.
- [ ] Files in the download zip are byte-identical to their sources (`qa_pdf.py --zip`).
- [ ] Spelling checked.
- [ ] Licence, disclaimer and responsible-use pages present.

## Listing
- [ ] Price, refund wording and disclosure match what the owner approved.
- [ ] Listing text makes no claims the product does not support.
