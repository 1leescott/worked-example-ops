#!/usr/bin/env python3
"""build_sheet.py - build a cross-tool test sheet (.xlsx) for a set of AI prompts.

Generalized from the owner test sheet used to re-run Worked Example workflows in other AI tools.
For each workflow the sheet holds the exact prompt, a ready-to-paste fictional input, a description
of a good result, and up to four pass/fail criteria, plus blank columns for the tester to record
the result, the tool, its plan or version, the date and notes.

Usage:
    python3 scripts/build_sheet.py examples/test-sheet/workflows.json --out build/test-sheet.xlsx

Input JSON:
    {"title": "...", "instructions": ["..."], "workflows": [
        {"id": "W01", "name": "...", "prompt": "...", "input": "...",
         "good_result": "...", "criteria": ["...", "...", "...", "..."]}]}

Requires: openpyxl (pip install openpyxl).
"""
import argparse
import json
import os
import sys

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:  # pragma: no cover
    sys.exit("openpyxl is required: pip install openpyxl")

HEAD_FILL = PatternFill("solid", fgColor="1F3864")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
BORDER = Border(*(Side(style="thin", color="BFBFBF"),) * 4)
MAX_CRITERIA = 4

DEFAULT_INSTRUCTIONS = [
    "1. Use a fresh chat for each workflow. Paste the prompt with its fictional input.",
    "2. Do not edit the prompts. Replace only the [square-bracket] placeholders with the matching input.",
    "3. Use only the fictional inputs in this sheet. Do not paste real work or personal information.",
    "4. Record honestly: mark each criterion Pass, Fail or Not checked, including failures.",
    "5. Record the tool name and the plan or version exactly as the tool shows it, and the date.",
    "6. Keep the AI's answer (paste it into Notes) so the result can be checked.",
    "7. Report results exactly as recorded. Claim nothing for a tool that was not run.",
]


def header_row(ws, values):
    ws.append(values)
    for c in ws[ws.max_row]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.border = BORDER


def build(spec, out):
    workflows = spec["workflows"]
    wb = Workbook()

    ins = wb.active
    ins.title = "Instructions"
    lines = [(spec.get("title", "Cross-tool test sheet"), True), ("", False), ("Purpose", True)]
    if spec.get("purpose"):
        lines.append((spec["purpose"], False))
    lines += [("", False), ("How to run each workflow", True)]
    lines += [(t, False) for t in spec.get("instructions", DEFAULT_INSTRUCTIONS)]
    lines += [("", False), ("Tabs", True),
              ('"Test sheet": one row per workflow, with the prompt, the input, what a good result looks like, and yellow columns for the tester.', False),
              ('"Criteria": the pass/fail criteria for each workflow, as a reference.', False)]
    for i, (text, bold) in enumerate(lines, 1):
        c = ins.cell(row=i, column=1, value=text)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if bold:
            c.font = Font(bold=True, size=13 if i == 1 else 11)
    ins.column_dimensions["A"].width = 130

    ts = wb.create_sheet("Test sheet")
    hdr = ["Workflow", "Workflow name", "Exact prompt", "Ready-to-paste fictional input", "What a good result looks like"]
    for k in range(1, MAX_CRITERIA + 1):
        hdr += [f"Criterion {k}", f"C{k} Pass/Fail"]
    hdr += ["Overall (Pass / Fail / Partial)", "Tool name", "Plan / version (as the tool shows it)", "Date run",
            "Notes (paste the AI's answer or key observations)"]
    header_row(ts, hdr)
    n_fixed = 5
    input_cols = {n_fixed + 2 * k for k in range(MAX_CRITERIA)} | set(range(n_fixed + 2 * MAX_CRITERIA, len(hdr)))
    for w in workflows:
        crit = list(w.get("criteria", []))[:MAX_CRITERIA]
        crit += [""] * (MAX_CRITERIA - len(crit))
        row = [w["id"], w["name"], w.get("prompt", ""), w.get("input", ""), w.get("good_result", "")]
        for c in crit:
            row += [c, None]
        row += [None] * 5
        ts.append(row)
        for ci, c in enumerate(ts[ts.max_row], 1):
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = BORDER
            if ci in input_cols:
                c.fill = INPUT_FILL
        ts.cell(row=ts.max_row, column=1).font = Font(bold=True)
    widths = [9, 24, 55, 60, 60] + [32, 10] * MAX_CRITERIA + [14, 18, 20, 13, 45]
    for i, width in enumerate(widths, 1):
        ts.column_dimensions[get_column_letter(i)].width = width
    ts.freeze_panes = "C2"

    last = len(workflows) + 1
    if workflows:
        dv = DataValidation(type="list", formula1='"Pass,Fail,Not checked"', allow_blank=True)
        ts.add_data_validation(dv)
        for k in range(MAX_CRITERIA):
            col = get_column_letter(n_fixed + 2 * k + 1)
            dv.add(f"{col}2:{col}{last}")
        dv2 = DataValidation(type="list", formula1='"Pass,Fail,Partial"', allow_blank=True)
        ts.add_data_validation(dv2)
        col = get_column_letter(n_fixed + 2 * MAX_CRITERIA)
        dv2.add(f"{col}2:{col}{last}")

    cs = wb.create_sheet("Criteria")
    header_row(cs, ["Workflow", "Workflow name", "Criterion #", "Criterion"])
    for w in workflows:
        for k, text in enumerate(w.get("criteria", [])[:MAX_CRITERIA], 1):
            cs.append([w["id"], w["name"], k, text])
    for col, width in zip("ABCD", [10, 40, 11, 90]):
        cs.column_dimensions[col].width = width
    for row in cs.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    cs.freeze_panes = "A2"

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    wb.save(out)
    print(f"saved {out} ({len(workflows)} workflows)")


def main():
    ap = argparse.ArgumentParser(description="Build a cross-tool prompt test sheet (.xlsx).")
    ap.add_argument("spec", help="JSON file describing the workflows")
    ap.add_argument("--out", default="build/test-sheet.xlsx")
    a = ap.parse_args()
    with open(a.spec, encoding="utf-8") as f:
        build(json.load(f), a.out)


if __name__ == "__main__":
    main()
