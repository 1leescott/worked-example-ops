# Social caption rules and QA

Standing rules used for Worked Example Instagram captions, written as a general checklist. `scripts/qa_captions.py` checks the mechanical rules.

## Caption rules
- No product price in the caption. Prices stay on the slides or the product page.
- Say "linked in our bio", never "link in bio".
- Use exactly 3 relevant hashtags.
- Stay well under 2,000 characters by the scheduler's count (Buffer counts each line break as two characters).
- Keep tested prompts and testing disclosures verbatim. If the slides or video say the prompt is in the caption, the full prompt stays in the caption.
- Fictional examples only; no unsupported time-saving or outcome claims; truthful disclosures.
- Save approved captions without a trailing newline, and queue them byte for byte.

## After scheduling
- Reopen the scheduled post and compare the saved caption byte for byte with the approved file.
- Check the channel, scheduled time and media as well.

## Vertical video (9:16) safe zones
For a 1080 x 1920 frame:
- Keep the top 480 px clear of headlines, cards and key text, so the feed crop and the username overlay do not cover them.
- Keep the bottom 440 px (below y = 1480 px) clear of key text and subtitles.
- Keep at least 80 px margin on the left and 120 px on the right, clear of the like, comment and share icons.
- Centre headlines and content cards in the safe middle band (y = 480 to y = 1480).
- Check every render against both the Reels overlay and the 4:5 feed crop before approval.

## Running the check

```bash
python3 scripts/qa_captions.py examples/captions/status-update-card.txt
python3 scripts/qa_captions.py --before examples/captions/before examples/captions/*.txt
```

Override the defaults with a JSON rules file (`--rules rules.json`), for example to allow up to 5 hashtags.
