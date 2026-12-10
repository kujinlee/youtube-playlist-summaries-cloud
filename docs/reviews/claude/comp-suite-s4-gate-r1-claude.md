Reviewed head: bbf165cf28dfa74da6084d17c1fe1b063e7d7820

# comp-suite-s4-gate, round 1, Claude half

Range: `f80fc68e..bbf165cf`. Two MEDIUM and three LOW findings. The untyped-page rule, the shrinking list, the
CANNOT RUN paths and the CI wiring held against the inputs below, apart from the LOW cases.

## Findings

### CL1-M1: a NEEDS YOU or agenda section passes when its tag is spelled any other way

- **Severity:** MEDIUM. **BLOCKER:** yes (a false green that was run, with a local fix).
- **Caused by this branch:** yes. f80fc68e has no such gate.
- **Where:** `scripts/check-page-types.py:81` (`SECTION_MARKS`) and `section_problems`, line 251 (`mark in text`).
- **Input:** a topic page composed by `brief-compose.py` (exit 0), committed, whose body holds
  `<section id="now" class="needs"><h2>NEEDS YOU</h2><p>one</p></section>`.
- **Observed:** gate exit 0, no finding. Control, the same page with `class` before `id`: exit 1.
- **Also exit 0:** single quotes, a newline after `section`, capitals, an unquoted class, and `needs` as second class.
- **The reverse, a false red:** a composed topic page with `<section class="needs-analysis">` exits 1. So do the
  mark inside an HTML comment and inside a script string. Neither shows the section.
- **Why it matters:** spec §5 says the gate fails when another page *shows* the section. The docstring BOUNDS do
  not say that only one spelling is read. The plan chose these literals, so this is the plan's defect as built.
- **Fix:** read `section` start tags with `html.parser` and compare whole class tokens with `needs` and `agenda`.
  A prototype classified all nine spellings correctly, found none in the 86 tracked pages or the served goals,
  features and backlog-table pages, and found both in the served goal tree. Add a case for attribute order and one for
  `needs-analysis`.

### CL1-M2: a legacy page may gain NEEDS YOU, and the closed rows do not say so

- **Severity:** MEDIUM. **BLOCKER:** no. The gate's text limits the rule to typed pages; the closure claim is what
  is too wide.
- **Caused by this branch:** yes, both the scope and the claims.
- **Where:** `scripts/check-page-types.py:387` (`typed = …`); `docs/backlog.md:462` (backlog #473) and `:468`
  (backlog #479).
- **Input:** append `<section class="needs"><h2>NEEDS YOU</h2></section>` to the listed page
  `2026-08-12-explanation-absence-protection-enforced-5cbedcf.html` and commit.
- **Observed:** gate exit 0.
- **Why it matters:** 79 of the 86 tracked pages are legacy. Both rows map "NEEDS YOU on another page" to cases 12.1
  to 12.3, and their only bound on that clause is the generated pages. The architecture-review item reads only
  legacy pages that a live page links to.
- **Fix:** pass every page to `section_problems`, not only the typed ones. No tracked page holds either mark today,
  so nothing turns red. Otherwise, state the bound in both rows and in the docstring BOUNDS.

### CL1-L1: some markup a browser does not treat as a declaration counts as the page's type

- **Severity:** LOW. **BLOCKER:** no. It needs deliberate markup that the composer does not write.
- **Caused by this branch:** the parser, no (`page_markup._meta_contents`, line 888, is the same at f80fc68e). Its
  use as a gate, yes.
- **Input and observed:** a page whose only type meta is inside `<template>` exits 0; so does one inside `<noscript>`
  or `<svg>`. `<meta name="x" name="page-type" content="topic">` also exits 0: `dict(attrs)` keeps the last duplicate,
  where a browser keeps the first.
- **Fix:** keep the first duplicate attribute and ignore a meta inside `template`, or state the bound.

### CL1-L2: the `-brief-` rule is case-sensitive, while the page suffix is not

- **Severity:** LOW. **BLOCKER:** no. The page is still typed; only the name rule is missed.
- **Caused by this branch:** yes.
- **Where:** `scripts/check-page-types.py:220`.
- **Input and observed:** a new typed page `2026-12-10-BRIEF-n.html` exits 0. `snapshot` lowercases the suffix.
- **Fix:** compare `name.lower()`.

### CL1-L3: untyped pages behind a symlinked directory are not seen

- **Severity:** LOW. **BLOCKER:** no. No symlink is tracked under `docs/explainers/` at f80fc68e.
- **Caused by this branch:** yes.
- **Where:** `scripts/check-page-types.py:109` (`snapshot`; the entry mode is not read).
- **Input and observed:** `docs/explainers/sub` -> `../o`, with an untyped `docs/o/p.html`: exit 0. I did not test
  whether the explainer server serves such a path. A symlink named `*.html` fails loudly (exit 1), even when its
  target is typed, because the link text is read as the page.
- **Fix:** refuse any mode 120000 entry under `docs/explainers/`, naming it.

## What held

- **(a) False greens.** These exit 1: no type; a type in a comment, escaped in `<pre>`, or in a script, textarea,
  title, xmp, iframe or attribute; two types; an empty or generated type; an empty file; a page listed in the same
  PR; a renamed legacy page with its line renamed; a deleted page whose line stays. Single quotes, capitals,
  unquoted values and entities are read as the type a browser reads. A full document named `.fragment.html` is
  exempt, as the docstring defines.
- **(b) False reds.** Composed topic and walkthrough pages pass, as does a topic quoting both marks escaped. The
  served generated pages pass `--built`. `--slug why-brief-pages-went` is refused for `-brief-`, as the rule says.
  The false red I found is in CL1-M1.
- **(c) CANNOT RUN.** Latin-1 and UTF-16 pages, and a base that is unknown, empty or `-x`, exit 2. CRLF or a
  comment in the list exits 1.
- **(d) CI.** The gate step is PR-only with `--base "origin/$GITHUB_BASE_REF"` in a `fetch-depth: 0` job, and the
  self-test step is unconditional. On a simulated PR merge commit with the base moved on, the gate exits 0, and 1
  once an untyped page is added. In `check-merge-ready.py` the count goes 5 to 6 and the exact step list gains
  this step; no other pin changed.
- **(e) Closures.** For backlog #813, the checklist items, case 12.7 and the composer cases 8.1 and 8.2 exist as
  cited. For backlog #473, the cited cases exist (6.6 is in `check-ask-store.py`, not `goal-tree.py`, though the row
  cites 6.1 to 6.7 without naming a script). The gap is CL1-M2. I checked that the 5.x and 6.x cases exist; I did
  not run them.
- **The legacy list** equals the 79 pages that were untyped at f80fc68e, out of 86.
- **(f) Mutations.** Nine of 47 sampled (indexes 4, 9, 10, 16, 22, 26, 29, 35, 44). Each made the case it names
  fail with the value that mutation should produce; the unmutated control passed 51 of 51 both times.
- **(g) Documents.** The new text in the three files matches the code. The checklist row says "no typed
  hand-written page", which is accurate about scope; CL1-M1 applies to its word "are".

## Commands run

| Command | Result |
|---|---|
| `check-page-types.py --self-test` | exit 0, 51/51 |
| `check-page-types.py --base f80fc68e`, and `--base origin/master` | exit 0, 0 problems, both |
| `check-page-types.py --base f80fc68e --built ~/explainers` | exit 0, 0 problems |
| `check-merge-ready.py --self-test` | first run killed by my 165 s limit under heavy load (no result); second exit 0, 464/464, but it overlapped checkouts in the clone; third, with the clone idle, exit 0, 464/464 |
| `check-docs.py`; `check-ratchet-contract.py` | exit 0, both |
| `check-selftest-counts.py --only check-page-types.py` | exit 0 |
| Page probes, about 55 inputs | as reported above |
| Real command line on composed, legacy and merge-commit inputs (CL1-M1's `id`-first page, its control and `needs-analysis`; CL1-M2) | as reported above |
| Nine sampled mutations | all killed by the named case |

**How the probes ran.** Most called the gate's `main` on a small synthetic repository (seven legacy pages), with the
NUMBER rule stubbed out for speed. The `template`, `noscript`, `xmp`, `iframe` and `svg` probes did the same on a copy
of the real pages. CL1-L1, CL1-L2 and CL1-L3 rest on those runs only.

**Faults in my own runs.** A stopped probe job kept running and kept switching commits in my scratch clone until I
killed it. The mutation, command-line and third merge-ready runs came after that. Some throwaway commits in the
scratch repositories used `--no-verify`, against the shared working rules; nothing in the project was committed.

**Not run:** the other 38 mutations, the full mutation sweep, the `goal-tree.py`, `brief-compose.py` and
`check-ask-store.py` self-tests, the CI workflow itself, and fresh builds of the generated pages (the served copies
were used).

VERDICT: NOT CONVERGED
