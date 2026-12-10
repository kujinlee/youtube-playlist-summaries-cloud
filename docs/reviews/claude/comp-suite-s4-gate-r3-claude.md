Reviewed head: 4eab77cb78c79923ec5574259591cea40cf8ffdf

# Round 3 — `comp-suite-s4-gate` — Claude half

Subject: round 2's fold, `git diff 5decd65c..4eab77cb`, read with the whole of `scripts/check-page-types.py`.

**Result: no High, no Medium, three Low, no BLOCKER.** The rule that replaced "ask the parser where tags are" held against
300,000 generated pages compared with parse5. Two of the three Lows were caused by the fold. Both err towards refusing or
being slow; neither lets a page through.

| id | severity | caused by round 2's fold | BLOCKER |
|---|---|---|---|
| CL3-L1 `==` inside a quoted value stops the whole gate | Low | **yes** (exit 2 at `4eab77cb`, exit 0 at `5decd65c`) | no: test 1 fails, it is a false refusal |
| CL3-L2 time grows with the square of nested `<section` | Low | **yes** (11 s against 0.01 s) | no: test 1 fails, the answer is right, only late |
| CL3-L3 a UTF-16 page is not covered by the wording of the bound | Low | no (exit 0 at both) | no, with a caveat stated below |

## Findings

### CL3-L1 (Low) — `==` inside a quoted value makes the whole gate CANNOT RUN

`scripts/check-page-types.py:279`, `"==" in reader.get_starttag_text()`.

Input, a committed typed page whose body is:

    <section class="hero" style="background:url(data:image/png;base64,iVBORw0KGgo==)">x</section>

`python3 scripts/check-page-types.py --base base`, on Python 3.14.4 and 3.12.9:

- at `4eab77cb`: exit 2, `CANNOT RUN: docs/explainers/2026-12-10-topic-probe.html, line 1: a <section> tag that never ends, or
  holds '==', cannot be read — treat this as NOT RUN`
- at `5decd65c`: exit 0

A script that builds an ordinary section gives the same pair of results:
`h += "<section id='" + (k === 1 ? "a" : "b") + "'>"`.

The reason given for the refusal is that Python 3.12.9 takes `==` for one `=`. That is true only where the `==` separates a
name from a value. Inside a quoted value both Pythons read the first input correctly and identically (run directly on
`html.parser`). So a legitimate page is refused, and because it is exit 2, every other page's findings are hidden until it is
fixed. The message names the line but not a way out, unlike the message for a marked section.

The behaviour is written in the EXIT paragraph, and no page has it today: 0 of 86 tracked pages, and 0 of 163 files in
`~/explainers`. Hence Low.

- **Caused by round 2's fold:** yes, shown above.
- **BLOCKER:** no. Test 1 fails: it is a false refusal, not a false green, data loss or a security hole.
- **Suggested fix:** the smallest is the message: say that `&#61;=` in a value, or `&lt;section` in a script, gets past it. Or
  look for `==` only outside quoted values.

### CL3-L2 (Low) — many `<section` inside one tag take time that grows with the square of their number

`scripts/check-page-types.py:274`, the loop in `literal_sections`. Each literal `<section` is read to the end of its own tag.
When thousands of them share one closing `>`, each is read over all the rest.

Input `"<section " * n + ">"`, timed through `section_problems` on Python 3.14.4:

| n | page size | `4eab77cb` | `5decd65c` |
|---|---|---|---|
| 1000 | 8 KB | 0.68 s | 0.00 s |
| 2000 | 17 KB | 2.68 s | 0.00 s |
| 4000 | 35 KB | 11.13 s | 0.01 s |

With a different attribute name after each, n = 4000 took 34.44 s (39.40 s on 3.12.9), and the process peaked at about 630 MB.
The machine was busy, so the growth is the finding, not the exact seconds.

Nothing realistic has this shape. 4000 ordinary sections take 0.06 s, one 1.1 MB tag takes 0.63 s, and a tag with no end stops
at the first one in 0.00 s. The answer is still correct when it comes, and a CI timeout is a failure, not a pass.

- **Caused by round 2's fold:** yes, shown in the table.
- **BLOCKER:** no. Test 1 fails: no false green.
- **Suggested fix:** none needed. One sentence in BOUNDS would do.

### CL3-L3 (Low) — the encoding bound does not describe a UTF-16 page

`scripts/check-page-types.py:47-48`: "Pages are read as UTF-8: a tag spelled through another declared charset's escapes
(ISO-2022-JP) is not seen."

Input: a file with no byte order mark that starts with `<?xml version="1.0"?><!doctype html><body><p title="` in UTF-16LE, then
the page-type meta tag in plain ASCII, then `">x</p><section class="needs">NEEDS YOU</section>` in UTF-16LE. Every byte is
below 0x80, so it decodes as UTF-8, with a NUL between the letters of `<section`.

- Chromium (Playwright's build), opened from disk: `characterSet` is `UTF-16LE`, one `section.needs`, 18 px high. It is visible.
- The gate, committed as a typed page: exit 0 at `4eab77cb` and at `5decd65c`, on Python 3.14.4 and 3.12.9.
- Chromium, the same file sent with `Content-Type: text/html; charset=utf-8`, the header `explainer-serve.py` sends for `.html`:
  `characterSet` is `UTF-8` and there is no section.

This page uses no escapes and declares no charset, so the second half of the bound does not describe it.

- **Caused by round 2's fold:** no. Exit 0 at both commits.
- **BLOCKER:** no, with the caveat. Tests 2 and 3 pass. Test 1 depends on how the bound is read. I read its first clause, "Pages
  are read as UTF-8", as already covering a page in another encoding, which makes this the same accepted limit as ISO-2022-JP
  with an incomplete example. It also needs a hand-forged file, and our own server does not show the section. A reader who holds
  the bound to its second half only would answer test 1 "yes"; the one-line fix below settles it either way.
- **Suggested fix:** name UTF-16 in the bound, or make a NUL in a page CANNOT RUN.

## The six claims

1. **No visible marked section passes.** Not refuted, outside CL3-L3.
   - 200,000 random pages and 100,000 weighted towards marked sections. In the weighted set parse5 saw a marked section in 68,960;
     the gate reported 41,635 of them and gave CANNOT RUN on 27,325. None passed, on 3.14.4 and 3.12.9. The 200,000 were also run
     on 3.12.12, with no miss.
   - The generator made: character references with and without `;`, for letters and for white space (`&Tab;`, `&NewLine;`,
     `&#32`, zero-padded); NUL, VT, FS, NEL, NBSP and a byte order mark inside tags; lone CR; duplicate `class`; stray slashes,
     quotes and `=`; a `<section` inside another; svg, math, `foreignObject`, `annotation-xml`, CDATA; comment, script, table,
     select, frameset, plaintext and template contexts.
   - Control: the same comparison on `5decd65c` finds 18 passing misses in the first 100,000 and 1,676 in the weighted set, so
     the instrument can see the defect that round 2 found.
   - Shift_JIS, where a lead byte can swallow the next letter: Chromium shows the section and the gate refuses the page.
2. **CANNOT RUN cannot be taken for a pass.** Holds. Exit 2 with "treat this as NOT RUN" on both Pythons, for a tag with no end
   and for `==`, also when a marked section comes first. The CI step runs the gate bare, so exit 2 fails it (read, not run). No
   tracked page triggers it: 86 clean, 137 section tags read. See CL3-L1 for the cost.
3. **The direct `parse_starttag` call works on 3.12 and 3.14.** Holds on 3.12.9, 3.12.12 and 3.14.4; the counts of the comparison
   are identical on all three. For slowness see CL3-L2.
4. **The goal-tree rule still fails** when a section is missing, renamed, given a longer class name, put on a `<div>`, escaped, or
   only quoted in a comment, script, style or attribute value. The real `~/explainers/goal-tree.html` passes, and fails for each
   mark once that mark is renamed or commented out. Two observations, not findings, both unchanged by the fold: a section only
   inside `<template>` counts as held, and on 3.12.9 alone so does one inside `<textarea>` or `<title>`. Our own generator
   writes that page, which is the ground on which X2-M3 was declined.
5. **The changed case, the bounds and the 64/64 note are true.** In a clone with no `node_modules`, the self-test is 64/64, exit 0,
   on 3.14.4 and on 3.12.9. The note in `check-selftest-counts.py` is correct, and is now measured. The bounds are true except
   for the wording in CL3-L3.
6. **The mutations are killed by the cases they name.** All 70 anchors are found exactly once. 22 were run on 3.14.4: the 14 that
   the fold added or changed, and 8 older ones. 16 were run on 3.12.9: the 11 new ones and 5 older ones. Every one went red
   through its named case.

## For the architecture-review question

By a literal reading, round 3 does carry findings that round 2's fold caused: CL3-L1 and CL3-L2, both Low, both shown at the two
commits. Their kind differs from round 2's. X2-H1 was a false green that the fold opened; these are the price of the rule that
closed it. The comparison found no page that the new rule lets through, so I saw no sign that the hole has moved again. Whether
two Lows of this kind meet the arming condition is the coordinator's decision.

## What I ran

- `python3` (3.14.4) and `python3.12` (3.12.9) `scripts/check-page-types.py --self-test`: 64/64 on each, in the worktree and in a
  clone without `node_modules`.
- `scripts/check-page-types.py --base origin/master` on both: exit 0.
- The parse5 comparison described under claim 1, on both commits.
- Seven committed probe pages through the whole gate, at both commits, on both Pythons.
- Nine files opened from disk in Chromium, and three served over HTTP with a UTF-8 header, on a free port.
- Twelve page shapes at three sizes for time, on both Pythons, and at `5decd65c` on 3.14.4.
- The section rule over the 86 tracked pages and the 163 files in `~/explainers`.
- 38 mutation runs, as listed under claim 6, with my own runner rather than `check-plan-code.py`.
- `check-selftest-counts.py --only check-page-types.py`, `check-docs.py` and `check-sweep-growth.py --base origin/master`: exit 0
  each.

## Not run

- The other 43 mutations (27 of the 70 were run on at least one Python), and the repository's own mutation sweep.
- `--built` from the command line over a full set of freshly generated pages; only the section rule was run on the served files.
- Firefox and Safari. Generated pages were compared with parse5, not with Chromium.
- Integration and end-to-end suites: the branch changes no application code.

VERDICT: CONVERGED
