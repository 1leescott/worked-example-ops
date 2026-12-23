# Production workflow: from idea to a checked digital product

This is the workflow Worked Example uses to build small AI prompt packs and guides. It is written as a general playbook, with the product content left out.

## Roles

| Role | Job |
|---|---|
| Owner | Approves the product idea, the final files, the listing and any publishing. Nothing goes on sale without the owner's explicit approval. |
| Product lead | Writes the spec, plans the scenarios, keeps the decision log, and assembles the approval package. |
| Builder | Runs the prompts, saves every answer, and builds the PDF, covers and zip with the scripts in [`scripts/`](../scripts/). |
| Independent reviewer | Checks the finished files against the spec and the QA checklist without relying on the builder's own notes. |

One person or agent can hold more than one role, but the independent review should not be done by whoever built the files.

## Stages

1. **Spec.** Write down the audience, the problem, the list of scenarios, what each scenario page contains, the file formats, and what "done" means. Keep the spec in version control or with dated copies.
2. **Scenario design.** For each scenario, write the prompt, a fictional input, and a short "check before you use it" list. Use fictional names and organisations only.
3. **Test runs.** Run each prompt once in a fresh session with its fictional input. Save the raw answer with the date, time and tool used. If a run is repeated, keep both answers and say why it was re-run.
4. **Review the answers.** Write short "what our run showed" notes, including mistakes. Label any edits that were not run as untested.
5. **Build.** Generate the PDF and zip from the source files with `build_pack.py`. The sources are the single source of truth; never edit the PDF by hand.
6. **QA.** Run the automated checks (`qa_pdf.py`, `qa_overlap.py`) and the manual checklist in [qa-checklist.md](qa-checklist.md). Fix, rebuild, and re-run.
7. **Independent review.** A second reviewer repeats the key checks on the final files and records what passed, what failed and what was not checked.
8. **Owner approval.** Present the final files, the QA results and any open issues. Wait for explicit approval before listing or publishing.
9. **Listing and launch.** Prepare the listing text, covers and thumbnails. After publishing, download the live files and compare them with the approved files.

## Records to keep

- Spec, with dated revisions.
- Test-run log: scenario, tool, date and time, number of runs, file with the saved answer.
- QA results and the independent review.
- Decision log: what the owner approved, changed or rejected, and when.
- Launch record: what went live, when, and the check that the live files match the approved ones.

## Rules that keep the product honest

- Say "tested" only for prompts that have a saved run, and name the tool that was used.
- Do not claim testing on tools that were not used.
- Show mistakes and limits found in the runs.
- Use fictional examples only, and say so.
- No invented time savings, outcomes, popularity or sales claims.
