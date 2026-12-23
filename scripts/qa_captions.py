#!/usr/bin/env python3
"""qa_captions.py - check social captions against a set of standing caption rules.

Generalized from the QA script used for Worked Example Instagram captions. For each caption it checks:
  * length under a limit, counted the way schedulers such as Buffer count (characters + line breaks)
  * an exact number of hashtags (or a maximum)
  * banned phrases (for example "link in bio")
  * no product price (a "$" amount is allowed only on a line that marks it as part of a fictional example)
  * a required disclosure line, optionally unchanged from an approved "before" copy
  * a prompt block that must stay verbatim, optionally compared with the approved "before" copy
  * no trailing newline and no carriage returns (so queued text matches the approved file byte for byte)

Usage:
    python3 scripts/qa_captions.py captions/*.txt
    python3 scripts/qa_captions.py --rules rules.json --before before/ captions/*.txt

Rules file (all keys optional; defaults shown in DEFAULT_RULES). Exit code 0 = all pass, 1 = any fail.
Standard library only.
"""
import argparse
import json
import os
import re
import sys

DEFAULT_RULES = {
    "max_count": 2000,            # Buffer-style count: characters + line breaks; must be strictly under
    "count_line_breaks": True,
    "exact_hashtags": 3,          # set to null to skip
    "max_hashtags": None,
    "banned_phrases": ["link in bio"],
    "no_product_price": True,
    "required_disclosure_prefix": "Tested with",   # set to null to skip
    "prompt_marker": "Copy this prompt:",          # set to null to skip the prompt checks
    "prompt_ends": ["\n\nTakeaway:", "\n\nBefore you", "\n\nLimits:", "\n\nRemember:"],
    "require_fictional_note": True,
    "no_trailing_newline": True,
}

PRICE = re.compile(r"\$\s?\d+(\.\d+)?\s*(Workflow|Kit|Pack|Guide|Course)|\(\s*\$\d|\bprices?\s*[:=]|\bpriced\b|\bcosts?\s+\$", re.I)
EXAMPLE_FIGURE = re.compile(r"fictional[^\n]*\$", re.I)


def block(text, start, ends):
    i = text.find(start)
    if i < 0:
        return None
    j = len(text)
    for e in ends:
        k = text.find(e, i + len(start))
        if k >= 0:
            j = min(j, k)
    return text[i:j].rstrip("\n")


def check(path, rules, before_dir=None):
    c = open(path, encoding="utf-8", newline="").read()
    res = {}
    count = len(c) + (c.count("\n") if rules["count_line_breaks"] else 0)
    res["count"] = count
    if rules.get("max_count"):
        res["under_limit"] = count < rules["max_count"]
    tags = re.findall(r"(?<!\w)#\w+", c)
    res["hashtags"] = len(tags)
    if rules.get("exact_hashtags") is not None:
        res["exact_hashtags"] = len(tags) == rules["exact_hashtags"]
    if rules.get("max_hashtags") is not None:
        res["max_hashtags"] = len(tags) <= rules["max_hashtags"]
    for phrase in rules.get("banned_phrases", []):
        res["no_" + re.sub(r"\W+", "_", phrase.lower()).strip("_")] = phrase.lower() not in c.lower()
    if rules.get("no_product_price"):
        dollar_lines = [l for l in c.split("\n") if "$" in l]
        res["no_product_price"] = not PRICE.search(c) and all(EXAMPLE_FIGURE.search(l) for l in dollar_lines)
    if rules.get("require_fictional_note"):
        res["fictional_note"] = "fictional" in c.lower()
    prefix = rules.get("required_disclosure_prefix")
    if prefix:
        res["disclosure_present"] = sum(1 for l in c.split("\n") if l.startswith(prefix)) == 1
    marker = rules.get("prompt_marker")
    if marker and marker in c:
        res["prompt_present"] = True
    if rules.get("no_trailing_newline"):
        res["no_trailing_newline_or_cr"] = not c.endswith("\n") and "\r" not in c

    if before_dir:
        bpath = os.path.join(before_dir, os.path.basename(path))
        if os.path.exists(bpath):
            b = open(bpath, encoding="utf-8", newline="").read()
            if prefix:
                db = [l for l in b.split("\n") if l.startswith(prefix)]
                da = [l for l in c.split("\n") if l.startswith(prefix)]
                res["disclosure_unchanged"] = db == da
            if marker:
                ends = rules.get("prompt_ends", [])
                res["prompt_block_unchanged"] = block(b, marker, ends) is not None and block(b, marker, ends) == block(c, marker, ends)
        else:
            res["before_copy_found"] = False
    ok = all(v for v in res.values() if isinstance(v, bool))
    return ok, res


def main():
    ap = argparse.ArgumentParser(description="Check captions against standing caption rules.")
    ap.add_argument("captions", nargs="+")
    ap.add_argument("--rules", help="JSON file overriding DEFAULT_RULES")
    ap.add_argument("--before", help="folder with approved 'before' copies of the same file names")
    a = ap.parse_args()
    rules = dict(DEFAULT_RULES)
    if a.rules:
        rules.update(json.load(open(a.rules, encoding="utf-8")))
    all_ok = True
    for p in a.captions:
        ok, res = check(p, rules, a.before)
        all_ok &= ok
        fails = " ".join(k for k, v in res.items() if isinstance(v, bool) and not v)
        print(f"{'PASS' if ok else 'FAIL'} {os.path.basename(p)}: count={res['count']} hashtags={res['hashtags']}" + (f" failed: {fails}" if fails else ""))
    print("ALL PASS" if all_ok else "SOME FAIL")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
