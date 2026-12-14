# An explainer declares its subject, and the subject's home page links back — implementation plan (backlog #475)

> **Anchor:** `comprehensibility-suite` — **ADR:** 0010, 0016
> **Goal:** Each status and explainer page answers one question under one design, so the project can be understood from its pages.

**Status:** 🟠 current — DRAFT plan, written 2026-12-12 at `a35b652a1` from backlog #475 and the approved spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` (§2 the topic page's *Links out to* cell, §3
*An explainer declares its subject: decided, not built*, §4 the `node:<slug>` correction). DRAFT pending dual
review: Phase 2, dual adversarial review to convergence or the round cap (`docs/review-method.md` §0 Q4c) before
any task is dispatched. Nothing is built. ⟳ Review r1 folded (`docs/reviews/coordinator/subject-backlinks-plan-r1-coordinator.md`):
OPEN QUESTION 1 is answered option C (Task 2b), the delivery path is after-merge (Decision 5). ⟳ Review r2 folded
(`docs/reviews/coordinator/subject-backlinks-plan-r2-coordinator.md`): the HEAD-built checks run after their
commits (Task 4 Step 6, Task 5 Step 6), and a subject after the first `</style>` is refused (2.12). ⟳ Review r3
REDESIGN (`docs/reviews/coordinator/subject-backlinks-plan-r3-coordinator.md`): r2's golden files are GONE. "The
page is unchanged when no subject page exists" is checked ONCE, by Task 4 Step 6's masked diff of two builds
(Global constraints → *The masked diff*); the permanent cases assert only what stays true of the code (3.1, 3.10,
4.1, 4.9).

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax. Read the spec passage each task
> names before writing code: the plan states decisions, the spec states reasons.

**Goal:** A topic page written from now on says what it is about in one `<meta name="subject">` line, and the
backlog row or the node it is about shows a link to it. A page about a PR or a concept declares that and gets no
link. No page that exists today is rewritten.

**Architecture:** Three decisions carry the plan. (1) The subject is declared ONCE, in the fragment, beside the
page type, and is read by one function in `scripts/page_markup.py` — the read path `page_type` and `walks` already
use (`_meta_contents`, an `html.parser` read, never a regex). The composer reads it and writes no meta, so
the composed page's head holds exactly what its fragment's head holds; its one addition is a visible subject line
drawn from the meta into the page, never into the fragment (Task 2b). (2) Each home-page generator asks ONE reader
(`subject_pages`) which pages declare which subject and draws the links with ONE drawer (`explained_html`); the
generators differ only in where the element sits on a card. (3) Which page type is a subject kind's home is ONE
table (`SUBJECT_HOME`): `backlog` → `backlog-table`, `node` → `goals`. `PR` and `concept` are not in it, and that
absence is the whole of "they get none".

**Tech stack:** Python 3.12, standard library; each script's own `--self-test` with its OWN case helper, whose
signatures differ: `page_markup.py` `case(label, got, want)`, `check-page-types.py` `case(name, got, want)`,
`brief-compose.py` `case(name, ok, detail="")`, `gen-backlog-page.py` `case(name, fn)`, `gen-goals-page.py`
`eq(label, got, want)`; mutation manifests in `scripts/mutations/*.json`, pinned in `scripts/mutations/expected_mutations.py`.

**Spec:** `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`; history in
`docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md` §6 row 7 and §7 (*Explainer ↔ subject*).
The row: backlog #475, whose **FAILS IF** has two parts — (a) *an explainer written after the spec has no
`subject` meta*; (b) *a row or node subject whose page does not link back*. Part (a) is tested in Tasks 2 and 5,
part (b) in Tasks 3, 4 and 5.

## What was measured for this plan (2026-12-12, at `a35b652a1`)

Every command was run from the worktree's top directory. ⟳ Review r1 (R1-CX-M1): the first draft printed a
placeholder `F` where the pattern belongs, and those commands, run as printed, return 130 and 0. Each command
below is the literal one, RE-RUN 2026-12-12 at `d8cad635e` (no file under `docs/explainers/` changed since
`a35b652a1`); the Value column is its output.

| Claim | Value | Command or source |
|---|---|---|
| Composed pages tracked under `docs/explainers/` | 86 | `git ls-files docs/explainers \| grep '\.html$' \| grep -vc '\.fragment\.html$'` |
| Fragments tracked there | 44; 2 of them have no tracked page (10-15 `brief-status-alignment`, 10-28 `topic-suite-roles-review`) | `git ls-files docs/explainers \| grep -c '\.fragment\.html$'`; `for f in $(git ls-files docs/explainers \| grep '\.fragment\.html$'); do git ls-files --error-unmatch "${f%.fragment.html}.html" >/dev/null 2>&1 \|\| echo "$f"; done` printed those two |
| Files there carrying any `<meta name="subject">` | **0** | `git grep -l 'name="subject"' -- docs/explainers \| wc -l` |
| Other subject-like markers | none: the only `<meta name=…>` names in the directory are `viewport` (83 files), `page-type` (14) and `walks` (14) | `git grep -ho '<meta name="[a-z-]*"' -- docs/explainers \| sort \| uniq -c` |
| Pages that declare a page type | 7, every one `walkthrough`; their 7 fragments too | `git grep -l '<meta name="page-type"' -- docs/explainers \| grep -vc '\.fragment\.html$'` → 7; the same with `grep -c` → 7; `git grep -ho '<meta name="page-type" content="[a-z-]*"' -- docs/explainers \| sort \| uniq -c` → 14 `walkthrough` |
| Pages that declare `page-type` `topic` | **0** tracked; **0** in the main checkout's `docs/explainers` (163 `*.html`: 104 pages, 59 fragments, the four generated pages and their fragments among them). `~/explainers` is a SYMLINK to that same directory (`readlink ~/explainers`), so it is counted once, not as a third directory | `git grep -l '<meta name="page-type" content="topic"' -- docs/explainers \| wc -l` → 0; `grep -l '<meta name="page-type" content="topic"' <main>/docs/explainers/*.html \| wc -l` → 0; `ls <main>/docs/explainers/*.html \| wc -l` → 163 (`<main>` is the main checkout, the first path `git worktree list` prints) |
| Lines of the legacy list | 79 (86 pages less the 7 typed) | `wc -l < scripts/legacy-explainer-pages.txt` |
| Who owns each home page | `backlog #N` → `/backlog-table`, built by `scripts/gen-backlog-page.py` (`card` draws a row, `id="i<N>"`); `node:<slug>` → `/goals`, built by `scripts/gen-goals-page.py` (`render_goal` draws a node, `id` from `page_markup.node_id`). `/features` is `scripts/gen-features-page.py` and `/goal-tree` is `scripts/goal-tree.py`; neither is edited | the `REGENERABLE` table in `scripts/regen-pages.py`; the two functions read |
| Where the generators write, and where explain pages live | each generator's `DEFAULT_OUT` is `~/explainers/<page>.html`; a project's hand-written pages live in its own `docs/explainers/` (the delivery contract sets `EXPLAINER_SERVE_ROOT` to it). So a generator cannot find the pages beside its own output | `DEFAULT_OUT` in the three generators; `GENERATED_DIR` and its comment in `scripts/explainer-serve.py`; `served_root` in `scripts/brief-compose.py` |
| Cost of reading every page's metas | 0.48 s for the 86 pages (9,823 KiB); 0.23 s for the 44 fragments | a loop calling `page_markup._meta_contents(text, "subject")` on each file, timed once |
| Scripts whose suites compose a `topic` fragment | `brief-compose.py`, `ask_answerer.py`, `check-explain-wave1.py` (`explainer-serve.py`'s suite writes typed pages directly and composes none) | `git grep -c 'content=\\\?"topic\\\?"\|TYPE_LINE' -- scripts` |
| Mutation pins | `page_markup.py` 122, `brief-compose.py` 191, `gen-backlog-page.py` 86, `gen-goals-page.py` 42, `check-page-types.py` 70, `ask_answerer.py` 69, `check-explain-wave1.py` 108 | `scripts/mutations/expected_mutations.py` |
| Mutation manifests | 116 | `ls scripts/mutations/*.json \| wc -l` |
| Self-test case counts and run times of the scripts above | not measured | no suite was run for this plan |
| The served pages | NOT LOOKED AT | no server was started |

**What the zeros mean.** No page declares a subject, and no page is a typed topic page — not in git, not in the
main checkout's `docs/explainers` (which `~/explainers` is). So "a topic page declares a subject" has no existing violator, and this
plan needs no second legacy list: the page-type legacy list already separates the pages written before the gate.

## Decisions this plan makes

Each is mechanical, or settled by a spec passage named here. The reviewers are asked to attack 2, 3 and 5.

1. **Grammar, exact.** The meta's content, with ASCII white space trimmed at both ends, is one of: `backlog #N`
   (N digits, no leading zero), `node:<slug>` (`page_markup.SLUG`), `PR #N`, `concept`. Case matters. Anything else
   is refused, naming the four forms; `goal:<slug>` and `feature:<slug>` are refused with the sentence *a node is
   declared `node:<slug>`* (spec §4's correction).
2. **Only a topic page declares a subject, and every topic page must.** "An explainer" in the 11-02 spec is the
   page whose question is *How does this one subject work?* — the type the 12-02 spec names `topic` (§2). A
   walkthrough's subject is the document it `walks`, and `/goals` already lists a node's documents; so a
   `subject` on a walkthrough, or on a fragment that declares no type, is REFUSED (as a topic's `walks` is).
3. **The home of a node subject is `/goals`,** not `/features` or `/goal-tree`. Spec §2: `/goals` links *a node →
   its documents*; `/features` must NOT show what `/goals` owns; `/goal-tree` must NOT show *a node's … documents
   (`/goals`)*. The row's words "the goals/features view" predate that table.
4. **The generators read composed PAGES, not fragment files.** The link names the page; a fragment with no page
   has nothing to link to (2 exist); the page-type gate already reads pages; and the page's head is its fragment's
   (`brief-compose.py`: *"`compose` writes no meta: the declaration passes through"*). The spec's word is "reads
   the fragments"; the declaration is still made only in the fragment. Task 5 fails a page that disagrees with
   its tracked fragment.
5. **The generators read the `docs/explainers/` of the tree they RUN in, never the directory they write into —
   and on the normal path that tree is `origin/master`, so a home page links a new topic page only after the page
   MERGES.** ⟳ Review r1 (R1-CX-H1 = R1-CL-A1): the draft said "from the working tree, so an uncommitted page is
   linked". False: `regen-pages.py` (and so the Refresh button and the edit hooks) runs every generator as
   `<clone>/scripts/<generator>.py` inside a fresh private clone of `origin/master` (its docstring, *EVERY PAGE IS
   BUILT FROM A FRESH `origin/master`*, backlog #408), and each generator finds its repository from its own file
   (`gen-backlog-page.REPO`, `gen-goals-page.ROOT`). The delivery path is therefore AFTER-MERGE, and the plan does
   not change it. A check that wants HEAD's pages runs the generators from the worktree itself with an explicit
   `--out` into a temporary directory, AFTER the code is committed (Task 4 Step 6, Task 5 Step 6), never reading `~/explainers` (a symlink to the
   MAIN checkout's `docs/explainers`, written from master).
6. **Existence is the gate's question, not the composer's.** The composer checks grammar only; it never opens
   `docs/backlog.md` or `docs/features.md` (it ships to projects that have neither). A subject naming no row or no
   node is a ⚠ line from the generator and a failure of the gate.
7. **A closed row keeps its link.** The backlog page draws closed rows; the card of a closed row draws its link.
8. **A bare node stays bare when a topic page explains it** (⟳ review r1, R1-CL-L4: decided, not left implicit).
   `gen-goals-page.is_bare` is about the node's OWN content (no document anchored to it, no ADR, no request, no
   `done:`, no `was:`); a topic page is not one of those, and `/goals` keeps the ~30 name-only nodes one line each so
   they do not bury the cards that carry decisions. The link is drawn on the one line, and `is_bare` is not edited.
   Case 4.3 holds it; its mutation guards this decision.

## OPEN QUESTION 1 — answered: option C, the composer draws the topic page's subject line

⟳ Review r1 (R1-CX-H2 + R1-CL-M2; coordinator ruling). Spec §2's topic row gives a topic page's *Links out to*
cell as *"its declared subject (backlog #475)"*, and the row owns it: deferring it would close backlog #475 with
that cell unbuilt. Options A (defer) and B (the server draws it at view time) are withdrawn. **Option C:**
`brief-compose.py` already reads the subject to validate it (Task 2), so it draws one visible line from it into the
composed page, with the SAME hrefs `page_markup.key_link` builds for every other link to those homes — Task 2b.
`scripts/explainer-serve.py` is NOT edited. **Structural:** every new topic page shows its subject from now on.

The cost the draft named for C — *every recompose must keep the line in step* — is met by construction: the line
is drawn from the meta at EVERY compose, and the fragment copied beside the page never holds it (case 2b.6).

## Global constraints

- **No page that exists today is rewritten**, and no line leaves `scripts/legacy-explainer-pages.txt` (spec 11-02
  §8 Q7). No task adds a subject to a legacy page.
- **With no subject page, each generator's WHOLE page is the page the fork point's generator builds** — the page,
  not only the cards. ⟳ Review r1 (R1-CX-M2): so the `.explained` CSS rule is emitted ONLY when at least one card
  carries a back-link; an unconditional rule would change every page. ⟳ Review r3 REDESIGN: "unchanged" is a
  property of a CHANGE (two versions of the code), so it is checked ONCE, by building both versions and comparing
  them (Task 4 Step 6, with *The masked diff* below) — never by a permanent case. A permanent case would need a
  frozen copy of the old page, and a frozen copy drifts with everything the page reads (r2's golden files, deleted:
  R3-CL-H1, R3-CL-M1). ⟳ Review r2 (R2-CX-M1) still holds, by other means: the baseline is the PRE-change
  generator's output, never the new `build` compared with itself.
- **A permanent case asserts only what stays true of the code**, and reads no file outside its own fixture: with no
  subject page, the built page holds no element of class `explained` and no `.explained` CSS rule (3.1, 4.1); with
  one subject page, exactly that subject's card holds the element and the rule appears once (3.10, 4.9). Each is
  asserted on the element and the rule, never on the bare word: the real pages already hold the word `explained`
  in prose (measured at `a41be4994`: 12 lines of `/backlog-table`, 1 of `/goals`; neither holds
  `class="explained"` or `.explained`).
- **`page_markup.key_link` stays the one place an href to a home page is built** (backlog #470): the link to an
  explain page is a new kind there, never an f-string in a generator.
- **Never a bare number sign** in prose, a commit subject or a case name: `backlog #N`, `PR #N`.
- **A mutation is a two-file edit.** A task that edits a manifested script edits its manifest and its pin in the
  same commit; run the anchor resolve (`docs/superpowers/plans/2026-11-24-dashboard-retire.md` → *The anchor
  resolve*) over ALL manifests after every task.
- **Sweep cost.** `gen-backlog-page.py`'s suite is the slowest per mutation of the scripts touched; Task 3 adds at
  most 4 mutations to it. `python3 scripts/check-sweep-growth.py` is PR-only: run it locally before each push.
- **After any edit to `docs/backlog.md`** run `python3 scripts/gen-backlog-page.py --self-test`.
- **Every script this plan touches states its case count in its docstring** (⟳ review r3, R3-CL-L1), in the form
  `--self-test  # N cases`, and `scripts/check-selftest-counts.py` pins all seven. Stated counts, read 2026-12-12
  at `a41be4994` with `grep -n 'self-test  *# [0-9]* cases' scripts/<script>`: `page_markup.py` **272**,
  `brief-compose.py` **317**, `gen-backlog-page.py` **254**, `gen-goals-page.py` **95**, `check-page-types.py`
  **64**, `ask_answerer.py` **136**, `check-explain-wave1.py` **176**. The step that ADDS cases to a script (each task's Step 1) sets
  its docstring count in that same step: the stated count plus the helper calls the step wrote (one numbered case
  of a table may be several calls, so the calls are counted, never the table's rows). The task's Step 3 confirms it
  against the run with `python3 scripts/check-selftest-counts.py`. After S1 run `python3 scripts/check-shipping-sets.py`.
- **Cite symbols, never line numbers.** No single command over about 270 seconds; sweep one script at a time
  (`python3 scripts/check-plan-code.py --mutate . --only <script>`). Each slice opens as a DRAFT PR at its first
  commit. Commit explicit paths with `git commit -F -`.

### The masked diff — the ONE comparison of two builds (⟳ review r3 REDESIGN; closes R3-CL-L2)

Task 4 Step 6 is its only caller. It takes two directories, each holding a built `backlog-table.html` and
`goals.html`, and compares each page with its twin after replacing what seven named masks match (six fields; the
provenance stamp is masked on each page). The mask is defined HERE and nowhere else; a step that compares two builds runs this command as printed and never writes its own.

```bash
python3 -c '
import difflib, pathlib, re, sys
MASKS = [
    ("backlog-table.html", "provenance stamp", r"(generated <time>)[^<]*(</time>)"),
    ("backlog-table.html", "source sha", r"(docs/backlog\.md @ <b>)[0-9a-f]+(</b>)"),
    ("backlog-table.html", "build time", r"(<b>Built</b> )[^<\n]*()"),
    ("backlog-table.html", "row age", r"(<time datetime=\"\d{4}-\d\d-\d\d\" title=\"\d{4}-\d\d-\d\d \d\d:\d\d\">)(?:today|yesterday|\d+d ago)(</time>)"),
    ("goals.html", "provenance stamp", r"(generated <time>)[^<]*(</time>)"),
    ("goals.html", "eyebrow date and sha", r"(Generated from the node tree · )[^<]*(</div>)"),
    ("goals.html", "work band sha", r"(derived from git at )[0-9a-f?]+(</span>)"),
]
before, after = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
rc = 0
for page in ("backlog-table.html", "goals.html"):
    texts, counts = [], []
    for side in (before, after):
        text, hits = (side / page).read_text(encoding="utf-8"), []
        for owner, name, pattern in MASKS:
            if owner == page:
                text, n = re.subn(pattern, lambda m, name=name: m.group(1) + "[" + name + "]" + m.group(2), text)
                hits.append((name, n))
        texts.append(text.splitlines())
        counts.append(hits)
    stale = [name for hits in counts for name, n in hits if n == 0]
    if stale:
        print("CANNOT RUN: " + page + ": a mask matched nothing (" + ", ".join(sorted(set(stale))) + ") - treat this as NOT RUN")
        sys.exit(2)
    diff = list(difflib.unified_diff(texts[0], texts[1], "before/" + page, "after/" + page, lineterm="", n=0))
    said = ", ".join(name + " x" + str(n) for name, n in counts[1])
    if diff:
        rc = 1
        print("DIFFERS: " + page + ": " + str(sum(1 for d in diff if d.startswith("@@"))) + " hunk(s) outside the masked fields (" + said + ")")
        print("\n".join(line[:240] for line in diff))
    else:
        print("ok - " + page + ": no difference outside the masked fields (" + said + ")")
sys.exit(rc)
' "$T/before" "$T/after"
```

**Its three answers.** Exit 0 and two `ok - ` lines: no difference outside the masked fields. Exit 1 and a
`DIFFERS:` line with the hunks: a difference, which is a FAILURE of the step that ran it. Exit 2 `CANNOT RUN`: a
mask matched nothing in a page, so the mask no longer fits the page and the comparison says nothing; a missing or
undecodable page is a Python traceback and exit 1. Neither is ever a pass.

**The fields it masks, and why each differs between two builds.** Only the VALUE is replaced; the text around
it stays and is compared. The Hits column is the count the command printed at `a41be4994`.

| Page | Field | The text it sits in | Why it differs between two builds | Hits |
|---|---|---|---|---|
| both | provenance stamp | `generated <time>2026-12-12 09:14 · a41be4994</time>` in the page bar | it is the build's minute and the short sha of the commit the generator ran in | 1 each |
| `/backlog-table` | source sha | `docs/backlog.md @ <b>a41be4994</b>` | the short sha of the commit the generator ran in | 1 |
| `/backlog-table` | build time | `<b>Built</b> 2026-12-12 09:14 PST` | the build's minute | 1 |
| `/backlog-table` | row age | the words `today`, `yesterday` or `14d ago` inside a row's `<time datetime="…" title="…">` | `_ago` counts whole days from the BUILD clock, so a row passes a 24-hour mark between two builds | 898 |
| `/goals` | eyebrow date and sha | `Generated from the node tree · 2026-12-12 · a41be4994` | the commit date and short sha of the commit the generator ran in | 1 |
| `/goals` | work band sha | `derived from git at a41be499` | the sha of the commit the generator ran in | 22 |

Three of these (source sha, eyebrow, work band) are equal in Task 4 Step 6's two builds, which sit on one commit;
they are masked so the same command also compares two builds from two commits, which is how it was measured.

**NOT masked, on purpose.** The absolute date and minute in a row age's `datetime` and `title` attributes; the
backlog page's `last edited` stamp (the last commit time of `docs/backlog.md`); every count the pages draw (the
goals page's document count among them, the line R3-CL-H1 was about); every card. A difference in any of them is
reported.

**Measured 2026-12-12 at `a41be4994`, with this command** (every build written with `--out` into a scratch
directory outside the repository; the fork point is `a35b652a1`, which is also `origin/master`):

| Before | After | Result |
|---|---|---|
| HEAD, built 09:14 | HEAD, built again 09:15 | exit 0, `ok - ` for both pages |
| `origin/master`'s `scripts/` over HEAD's other files (Task 4 Step 6's recipe; the generators are equal on the two commits, so nothing changed) | HEAD | exit 0, `ok - ` for both pages |
| `origin/master` whole, in a detached worktree | HEAD | exit 1: `/backlog-table` `ok - `; `/goals` DIFFERS in 2 hunks, both TRUE — the document count `76` → `77` and the 4-line card of this plan, the one file under `docs/superpowers/` this branch adds |

The third row is why Step 6 holds every file but `scripts/` equal: a fork-point checkout also carries the fork
point's DOCUMENTS, and the pages draw documents. It also shows the mask hides no such difference. The row-age field
was FOUND by the second row's first run, before it was masked: three rows stamped `2026-11-28 09:19` read `13d ago`
in the 09:14 build and `14d ago` in the 09:20 one.

**BOUND.** The fields were found by diffing builds made minutes apart on one day. A field that changes on a longer
clock and is drawn outside these six is not masked; it would show as a `DIFFERS` hunk on a run with no code
difference, never as a silent pass. The remedy is a row in the table above, with its reason, never a wider pattern.

## Slices

| Slice | Tasks | Branch | Mergeable alone because |
|---|---|---|---|
| S1 the declaration | 1, 2, 2b | `subject-s1-declare` | a reader, a compose rule and the composer's subject line; no page declares `topic` today, so nothing existing is refused or recomposed differently, and no home page draws yet |
| S2 the back-links | 3–4 | `subject-s2-backlinks` | each generator reads a directory that holds no subject today, so each page is unchanged until a subject page exists (Task 4 Step 6 checks it on two builds) |
| S3 the gate | 5–6 | `subject-s3-gate` | reads what S1 and S2 produced; closes the row |

S1 first (Task 2b follows Task 2 in the same file). Tasks 3 and 4 touch disjoint scripts and may run in parallel after S1 merges. S3 follows S2 (its
`--built` rule reads S2's element). The shared ledgers (`docs/backlog.md`, `expected_mutations.py`,
`scripts/sweep-growth.jsonl`) are the coordinator's at landing.

## Review focus

Six inputs the row implies and its FAILS IF does not name. Each has a case in the task that owns the code.

1. **`PR #7` and `backlog #7` at once.** Two pages, one about each. Expected: row 7's card links the backlog
   page only (Task 3: 3.4 end to end, and 3.9 feeding `attach_explainers` both keys directly, the case its
   kind-blind mutation can reach) — the adjacent negative for "`PR #N` gets none".
2. **A subject naming a row or node that does not exist** (a typo, a renumbered row, a `proposed:` node with no
   card). Expected: no link, a ⚠ line naming page and subject from the generator (3.6, 4.5), a failure of the
   gate (5.3). BOUND: a renumbered row that now names a DIFFERENT existing row links there, confidently wrong.
3. ⟳ 12-13 RETIRED with `page_title` (a5bbaf98c; the key-bearing input is backlog #960). **A title that contains a key** (`How backlog #475 works`). Expected: one `<a>`, no `<a>` inside it, and
   `link_html` leaves it alone (1.11, 3.7). ⟳ r4 retreat: no title is drawn any more — a link shows its file
   name (cases 1.30, 3.11 and 4.10: a page whose `<title>` says X is drawn by its file name, never X).
4. **A page declaring a subject twice, or in a comment or script.** Expected: two are refused naming both; one
   inside a comment or a script is not a declaration (1.5, 1.6).
5. **A page that is unreadable, or not UTF-8, in the directory.** Expected: a note naming it; the other pages
   are still linked; never silence and never a crash of the whole page (1.13).
6. **A server whose root is not the project's `docs/explainers/`.** The link is `/<page name>`; it resolves only
   where that directory is served. Expected: stated as a BOUND (Task 4), not solved.

---

## S1 — the declaration

### Task 1: one reader, one table, one drawer

**Files:**
- Modify: `scripts/page_markup.py`, `scripts/mutations/page_markup.json`, `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `_meta_contents`, `_events`, `page_type`, `SLUG`, `key_link`, `escape` (all in `page_markup.py`).
- Produces:
  - `SUBJECT_META = "subject"`; `SUBJECT_FORMS = ("backlog #N", "node:<slug>", "PR #N", "concept")`;
  - `SUBJECT_HOME: dict[str, str] = {"backlog": "backlog-table", "node": "goals"}` — a subject kind to the page
    type that links back. A kind absent from it gets no link;
  - `subject(document: str) -> tuple[str, str] | None` — `("backlog", "475")`, `("node", "<slug>")`,
    `("PR", "12")`, `("concept", "")`; `None` when there is no declaration; RAISES `ValueError` on two
    declarations (naming both) and on a content outside Decision 1's grammar (naming the four forms). PURE;
  - `key_link("page", name)` — a new kind: `/<name>` when `name` is a page file name (`[A-Za-z0-9]` then
    `[A-Za-z0-9._-]*`, ending `.html`, not ending `.fragment.html`), else `None`;
  - ~~`page_title(document: str) -> str`~~ — REMOVED (⟳ 2026-12-13, S2 review r4: the pre-committed retreat of
    `docs/reviews/architecture-review-2026-12-12-page-title.md`, *Stop condition* (4)). Its last form read the
    title only in the frame `brief-compose.py`'s `compose` writes; r4 found it returning a title a browser does not
    build, so no title is read and no replacement reader is written;
  - `EXPLAINED_CLASS = "explained"`; `explained_html(pages: Sequence[str]) -> str` — `""` for no
    page; else ONE `<div class="explained">` holding the label `Explained by` and one `<a href>` per page NAME, the
    href from `key_link("page", name)`, the text the escaped file name (⟳ r4 retreat: never a title). A
    page `key_link` will not link is drawn as text, never a link to nothing. No count is drawn (`/goals` shows
    no counts);
  - `subject_pages(directory: pathlib.Path) -> tuple[dict[tuple[str, str], list[tuple[str, str]]], list[str]]`
    — IO. Reads every `*.html` directly in `directory` that is not a `*.fragment.html` and is not a GENERATED
    page, skipped BY NAME before it is opened: `<t>.html` for each `t` in `PAGE_TYPES` and not in `HAND_TYPES`
    (the four `REGENERABLE` pages; ⟳ review r1, R1-CL-L5 — in the main checkout `backlog-table.html` alone is
    several MB, and it is no explainer). Returns
    `{(kind, key): [page name, …]}` for the kinds in `SUBJECT_HOME` only, each list sorted (⟳ r4 retreat: no title),
    and NOTES, one sentence per page that was not read as declared: unreadable, not UTF-8 (read with
    `errors="replace"` is NOT used here — a page that does not decode is a note), a refused `subject`, a refused
    `page-type`, or a `subject` on a page whose type is not `topic` (Decision 2). A directory that does not
    exist returns `({}, [])`: a project with no explain pages has no links, which is a normal state.

| # | Behaviour | Trigger | Expected |
|---|---|---|---|
| 1.1 | each of the four forms is read | `backlog #475`, `node:page-suite`, `PR #12`, `concept` | the four tuples above |
| 1.2 | white space at the ends is trimmed, inside is not | `"  backlog #5 "`; `backlog  #5`; `backlog#5` | read; refused; refused |
| 1.3 | the grammar is exact | `Backlog #5`, `backlog #05`, `backlog 5`, `PR 12`, `node: x`, `node:X`, `concepts`, `""` | each refused, the message names the four forms |
| 1.4 | the retired spellings say what replaced them | `goal:x`, `feature:x` | refused, the message holds `node:<slug>` |
| 1.5 | two declarations are refused | two metas, equal or not | `ValueError` naming both |
| 1.6 | a declaration that is not a tag is none | the meta inside `<!-- -->`, inside `<script>` | `None` |
| 1.7 | none is none | a page with a `page-type` and no `subject` | `None` |
| 1.8 | the table names two kinds, and only two | `SUBJECT_HOME` against the literal `{"backlog": "backlog-table", "node": "goals"}`; every value is a key of `PAGE_TYPES` and not in `HAND_TYPES` | equal; true (the identity case, an independent literal) |
| 1.9 | a page name links, anything else does not | `2026-12-12-topic-x.html`; `x.fragment.html`, `../x.html`, `a/b.html`, `x.md`, `""` | `/2026-12-12-topic-x.html`; `None` each |
| 1.10 | the drawer draws nothing for nothing | `explained_html([])` | `""` |
| 1.11 | one link per page, its file name escaped, never a nested link (⟳ r4 retreat: the title input is gone) | pages `a.html`, `b.html` and `x & <b>.html` | two `<a>`, hrefs from `key_link`, each drawn by its file name; the unlinkable name is text, its `<` and `&` escaped; `page_tokens` of the result sees no `<a>` inside an `<a>`; `link_html` of it is unchanged |
| 1.12 | the reader groups by subject, at two inputs | a directory with pages A (`backlog #7`), B (`backlog #7`), C (`node:alpha`), D (`PR #7`), E (`concept`) — each of A–E declaring `<meta name="page-type" content="topic">` as well (Decision 2: a subject on an untyped page is a note, not a subject) — F (no subject, untyped), and A's own `.fragment.html` | `{("backlog","7"): [A, B], ("node","alpha"): [C]}`; no note; D, E, F and the fragment in no list |
| 1.13 | a page that cannot be read as declared is a note, and the rest are still read | G not UTF-8; H with two subjects; I a walkthrough with a subject; J untyped with a subject; A as above | four notes, each naming its page and why; A still listed |
| 1.14 | a missing directory is empty, not an error | a path that does not exist | `({}, [])` |
| 1.15 | a generated page is not read | 1.12's directory plus `backlog-table.html` and `goals.html`, each a typed-topic page declaring `backlog #7` (a subject-shaped declaration where none belongs), and `goals.html` also not UTF-8 | the result equals 1.12's exactly: neither page in a list, no note (a read would have listed one and noted the other) |

- [ ] **Step 1: Write the failing cases** 1.1–1.15 in `page_markup.py`'s suite, and in this same step set the
  docstring's `--self-test  # 272 cases` to 272 plus the helper calls written (at least 15). Run `python3
  scripts/page_markup.py --self-test`. Expected: FAIL, each for the missing name.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite and `python3
  scripts/check-selftest-counts.py`. Expected: PASS.
- [ ] **Step 4: Add 9 mutations**, each expecting the case named: two declarations accepted (1.5); a commented
  declaration read (1.6); `backlog #05` accepted (1.3); `goal:x` read as a node (1.4); `PR` added to
  `SUBJECT_HOME` (1.8); `subject_pages` returns every kind, not only `SUBJECT_HOME`'s (1.12); a refused page
  aborts the read instead of becoming a note (1.13); the file name written unescaped (1.11; ⟳ 12-13 was the title, retired with `page_title`); the generated-name skip
  removed (1.15). Each anchors to a line Step 2 adds. Pin `page_markup.py` at **131** (122 + 9); sweep `--only scripts/page_markup.py`; run the anchor resolve.
- [ ] **Step 5: Commit:** `Explainer subject: one reader of the declaration, one table of home pages (backlog #475)`.

**FAILS IF:** a listed case is red.

### Task 2: a topic fragment declares its subject, or does not compose

**Files:**
- Modify: `scripts/brief-compose.py` (`compose_kind`, `TYPE_LINE`'s refusal sentence, the suite's topic
  fixtures), `scripts/mutations/brief-compose.json`, `scripts/mutations/expected_mutations.py`
- Modify: `scripts/ask_answerer.py` (only its suite's topic fixtures and stand-in composers), its manifest and
  pin only if an anchor moved
- Modify: `scripts/check-explain-wave1.py` (`FIRST_FRAGMENT` gains `<meta name="subject" content="concept">`)
- Modify: `.agents/skills/shared/explainer-delivery.md` (the one place the delivery loop is described),
  `.agents/skills/explain-topic/SKILL.md` only where it cites the declaration (`python3
  scripts/check-explainer-delivery.py` decides: the skill cites, never restates)
- NOT modified: the four generators (each composes with a generated `--slug` and `--out`, rule 2 of
  `compose_kind`, which reads no subject)

**Interfaces:**
- Consumes: `subject`, `SUBJECT_META`, `SUBJECT_FORMS` (Task 1).
- Produces: `compose_kind` refuses four more inputs; nothing else about a compose changes.

The rule, added to `compose_kind` where the type is already known:
- `topic` → `subject(content)` must return a tuple. `None` is refused with the line to add (`<meta
  name="subject" content="concept">` and the other three forms); a `ValueError` is refused with its message.
  ⟳ Review r2 (R2-CX-M2): the declaration must also sit in what becomes the page's HEAD — `compose` puts everything
  after the fragment's FIRST `</style>` in the body (`head, body = content.split("</style>", 1)`). So when
  `subject(content)` is a tuple and `subject(content.split("</style>", 1)[0])` is `None`, the fragment is refused:
  *the subject meta must sit before the first `</style>`, in the page's head*. (A fragment with no `</style>` passes
  this rule and is refused by `compose` as today; one subject before and one after is two declarations, already
  refused by `subject`.)
- `walkthrough` → a declared subject is refused: *a walkthrough's subject is the document it walks*.
- no type (rules 2 and 3: a generated page, a recompose of a legacy page) → a declared subject is refused: *only a
  topic page declares a subject; declare the page type first*. An untyped fragment with NO subject composes
  exactly as today.

Every refusal exits as the untyped-fragment refusal does today, and writes no file.

| # | Behaviour | Trigger | Expected |
|---|---|---|---|
| 2.1 | a topic with each form composes | four topic fragments, one per form | each composes; the page's head holds exactly one `subject` meta, equal to the fragment's |
| 2.2 | **a NEW topic page with no subject is refused** | a topic fragment, no subject, `--out` naming no existing file | refused; the message holds the meta line and the four forms; the output directory is unchanged |
| 2.3 | **a NEW topic page with an unknown subject is refused** | `content="goal:x"`; `content="backlog 5"` | refused each, naming the forms; nothing written |
| 2.4 | **a legacy page with no subject is NOT refused** | an untyped fragment with no subject, recomposed over an existing untyped page | composes, exit 0; the page's head holds no `subject` meta (⟳ review r3 REDESIGN: a permanent case asserts what stays true of the code, never "equal to today's composer") |
| 2.5 | a generated page is not asked | an untyped fragment, `--slug backlog-table --out <file>` | composes, exit 0; the page's head holds no `subject` meta |
| 2.6 | a walkthrough does not declare one | a valid walkthrough fragment plus a subject | refused, naming `walks` |
| 2.7 | an untyped fragment does not declare one | 2.4's fragment plus a subject | refused; the existing page is unchanged |
| 2.8 | two subjects are refused before anything is written | a topic with two | refused naming both; nothing written |
| 2.9 | a recompose keeps the subject | compose 2.1's page, then recompose from the fragment copied beside it | still exactly one `subject` meta, the same |
| 2.10 | the composer never opens the backlog or the node tree | a topic about `backlog #999999`, composed in a directory with no `docs/` | composes (Decision 6) |
| 2.11 | the answerer's write-back still composes | `ask_answerer`'s end-to-end fixture, its topic fragment now declaring `concept` | its existing cases pass unchanged |
| 2.12 | **a subject after the first `</style>` is refused** (⟳ review r2, R2-CX-M2) | the suite's topic fixture that composes (2.1's, form `concept`) with its subject meta MOVED: `<meta name="page-type" content="topic">` and `<title>` before `<style>…</style>`, then `<meta name="subject" content="concept">` after the `</style>`, `--out` naming no existing file | refused; the message holds `</style>`; the output directory is unchanged. RED without the rule: the fragment composes, and the composed page's head holds no `subject` meta |

- [ ] **Step 1: Write the failing cases** 2.1–2.10 and 2.12 in `brief-compose.py`'s suite, beside the `comp-suite
  8.x` cases, and in this same step set its docstring's `--self-test  # 317 cases` to 317 plus the helper calls
  written (at least 11). Run `python3 scripts/brief-compose.py --self-test`. Expected: 2.2, 2.3, 2.6, 2.7, 2.8, 2.12 FAIL
  (composed where a refusal is expected).
- [ ] **Step 2: Implement** the rule. Give every topic fixture in the three suites a subject (`concept` unless
  the case is about the subject). `ask_answerer.py` (**136**) and
  `check-explain-wave1.py` (**176**) gain no case — only their fixtures change — so their stated counts stay; if a
  case is added to either, its count is set in the step that adds it. Run the three suites: `brief-compose.py`,
  `ask_answerer.py`, `check-explain-wave1.py`; then `python3 scripts/check-selftest-counts.py`. Expected: PASS.
- [ ] **Step 3: Edit the delivery document:** the paragraph *A NEW page declares its type* gains the subject
  line for a topic, the four forms with one sentence each on when to choose it, the visible subject line the
  composer draws (Task 2b), and one sentence on delivery (Decision 5): *the row's or node's home page links the
  page at the first rebuild after the page MERGES — every rebuild path builds from `origin/master`, so rebuilding
  before the merge does not show it.* No rebuild instruction is given (⟳ review r1, R1-CX-H1). Run `python3 scripts/check-explainer-delivery.py` and `python3 scripts/check-docs.py`.
- [ ] **Step 4: Add 5 mutations** to `brief-compose.json`: a topic with no subject composes (2.2); a refused
  subject composes (2.3); a walkthrough's subject is accepted (2.6); an untyped fragment's subject is accepted
  (2.7); the head-placement check removed, so a subject after the first `</style>` composes (2.12). Each anchors
  to a line Step 2 adds. Pin `brief-compose.py` at **196** (191 + 5); sweep `--only scripts/brief-compose.py`; anchor resolve.
- [ ] **Step 5: Commit:** `Composer: a topic fragment declares its subject (backlog #475)`.

**FAILS IF:** a topic fragment with no subject, a subject outside the grammar, or a subject after the fragment's
first `</style>`, composes a page; or an untyped fragment with no subject (2.4), or a generated page (2.5), is
refused. *(Row part (a), at the moment of writing.)*

### Task 2b: the topic page shows its subject, as a link to its home (OPEN QUESTION 1, option C)

**Files:**
- Modify: `scripts/brief-compose.py` (a new `subject_line_html` and `with_subject_line`, one call in `main` on the
  text handed to `compose_page`), `scripts/mutations/brief-compose.json`, `scripts/mutations/expected_mutations.py`
- NOT modified: `scripts/explainer-serve.py` — the line is in the composed page, so the server serves it as it
  serves any page. Task 6 drops `scripts/explainer-serve.py` from backlog #475's *touches* cell when it closes the
  row, and says why.

**Interfaces:**
- Consumes: `subject`, `key_link`, `origin_repo`, `escape` (`page_markup`); `compose_kind`, `compose_page`, `main`.
- Produces:
  - `SUBJECT_LINE_CLASS = "subject-of"`;
  - `subject_line_html(subj: tuple[str, str] | None, repo_slug: str | None) -> str` — PURE. `""` for `None` and
    for `("concept", "")` (a concept page's subject is the page itself; there is no home to link). Otherwise ONE
    `<p class="subject-of">About <a href="…">KEY</a></p>`, KEY the escaped key text (`backlog #N`,
    `node:<slug>`, `PR #N`), the href ONLY from `key_link`: `key_link("backlog", N)` → `/backlog-table#i<N>`;
    `key_link("node", slug, view="goals")` → `/goals#goal-<slug>` (`node_id`, `NODE_ID_PREFIX`); `key_link("PR",
    N, repo_slug)` → `https://github.com/<repo>/pull/<N>`. When `key_link` returns `None` (a PR with no GitHub
    `origin`), KEY is drawn as plain text inside the `<p>`, never a link to nothing. (The composer never reads
    `docs/backlog.md`, so `page_markup.ROWS` is unset and `missing_row` is False: Decision 6 holds.)
  - `with_subject_line(content: str, line: str) -> str` — PURE. `content` unchanged when `line` is `""`; else
    `line` inserted immediately after the fragment's FIRST `</style>` (where `compose` splits head from body), so it
    is the first thing in the body.
- `main`: only when `compose_kind` returned `topic`, `doc = compose_page(with_subject_line(content,
  subject_line_html(page_markup.subject(content), page_markup.origin_repo(<the repo compose_kind was given>))),
  …)`. The fragment written beside the page stays `content` — undrawn — so a recompose from it draws the line once.

| # | Behaviour | Trigger | Expected |
|---|---|---|---|
| 2b.1 | **a row subject links to its row** | a topic fragment declaring `backlog #475`, composed | the page holds one `.subject-of` element, as the body's first element, holding one `<a href="/backlog-table#i475">backlog #475</a>` |
| 2b.2 | **a node subject links to its node on `/goals`** | `node:page-suite` | one `<a href="/goals#goal-page-suite">` inside `.subject-of` |
| 2b.3 | **a PR subject links to the PR** | `PR #12`, `subject_line_html` given `repo_slug` `"o/r"` | one `<a href="https://github.com/o/r/pull/12">PR #12</a>` |
| 2b.4 | a PR with no GitHub origin is text, not a link | `PR #12`, `repo_slug` `None` | `.subject-of` holds `PR #12` and no `<a>` |
| 2b.5 | a concept page draws nothing | a topic fragment declaring `concept` | no `subject-of` anywhere; the page equals the page composed from the same fragment with `with_subject_line` bypassed, byte for byte |
| 2b.6 | the fragment never holds the line, and a recompose draws it once | compose 2b.1's page; read the fragment copied beside it; recompose from that copy | the copy holds no `subject-of`; the recomposed page holds exactly one `.subject-of` element |
| 2b.7 | the hrefs ARE `key_link`'s (an identity case, an independent literal) | `subject_line_html` for `("backlog","7")`, `("node","alpha")`, `("PR","3")` with `"o/r"` | each href equals the literal `/backlog-table#i7`, `/goals#goal-alpha`, `https://github.com/o/r/pull/3` AND equals `key_link`'s value for the same key |
| 2b.8 | the final link pass leaves the line alone | 2b.1's page through `page_markup.link_html` | the `.subject-of` element is byte-equal before and after; `page_tokens` sees no `<a>` inside an `<a>` |
| 2b.9 | an untyped or generated compose is untouched | 2.4's and 2.5's composes | each page holds no element of class `subject-of`: no line is drawn where no subject may be declared |

- [ ] **Step 1: Write the failing cases** 2b.1–2b.9 in `brief-compose.py`'s suite (helper `case(name, ok,
  detail)`), and in this same step raise the docstring's `--self-test  # N cases` (N as Task 2 left it) by the
  helper calls written (at least 9). Run `python3 scripts/brief-compose.py --self-test`. Expected: 2b.1–2b.4, 2b.6–2b.8 FAIL for the
  missing names; 2b.5 and 2b.9 pass before and after.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, `python3
  scripts/ask_answerer.py --self-test` and `python3 scripts/check-explain-wave1.py --self-test` (their topic
  fixtures declare `concept` from Task 2, so their pages are unchanged by this task), then `python3
  scripts/check-selftest-counts.py`. Expected: PASS.
- [ ] **Step 4: Add 4 mutations** to `brief-compose.json`: the backlog arm returns `""` (2b.1); the node href built
  with `view="features"` (2b.2, 2b.7); a `None` href drawn as `<a href="None">` (2b.4); the drawn content written
  to the fragment copy instead of `content` (2b.6). Each anchors to a line Step 2 adds. Pin `brief-compose.py` at
  **200** (196 + 4); sweep `--only
  scripts/brief-compose.py`; anchor resolve.
- [ ] **Step 5: Commit:** `Composer: a topic page shows its subject as a link to its home (backlog #475)`.

**FAILS IF:** a composed topic page about `backlog #N`, `node:<slug>` or `PR #N` (with a GitHub origin) holds no
visible link to that subject's home, at the href `key_link` gives; or the fragment beside it holds the line.
*(Spec §2, the topic row's* Links out to *cell.)*

---

## S2 — the back-links

### Task 3: a backlog row links to the pages that explain it

**Files:**
- Modify: `scripts/gen-backlog-page.py` (`card`, `main`, `build` — one CSS rule for `.explained`, emitted only
  when some row's `explained` is non-empty — a new `attach_explainers`), `scripts/mutations/gen-backlog-page.json`, `scripts/mutations/expected_mutations.py`
- NOT created: any golden file (⟳ review r3 REDESIGN; r2's Step 0 is deleted)

**Interfaces:**
- Consumes: `subject_pages`, `explained_html`, `SUBJECT_HOME` (Task 1); `parse`, `card`, `build`, `report_run`,
  `SAMPLE`.
- Produces: `EXPLAINERS = REPO / "docs/explainers"`; `EXPLAINED_RULE: str` — the ONE CSS rule for `.explained`,
  the text `build` adds;
  `attach_explainers(rows: list[dict], found: dict) -> list[str]` — sets `r["explained"]` (a list, possibly
  empty) on every row from `found`'s `("backlog", N)` entries, and returns one sentence per entry whose N is no
  row. PURE. `card` draws `explained_html(r.get("explained") or [])` inside `.body`, after the `.meta` line and
  OUTSIDE the `<details>`, so the link shows without opening the entry.

`main` calls `subject_pages(EXPLAINERS)` once, then `attach_explainers`, before `build`; it prints the reader's
notes and the unplaced sentences as `⚠` lines on BOTH exit paths (the channel `explainer-serve._regenerate`
already collects into the Refresh button's warning). `build`'s signature does not change; `build` adds
`EXPLAINED_RULE` to its `<style>` only when `any(r.get("explained") for r in rows)` (Global constraints, R1-CX-M2).

| # | Behaviour | Trigger | Expected |
|---|---|---|---|
| 3.1 | **no subject page: no element, no rule** (⟳ review r3 REDESIGN: a property of the code, read from no file) | `rows = parse(SAMPLE.splitlines())`; `attach_explainers(rows, {})`; then `build(rows, "sha", "2026-01-01 00:00", "stamp")` | `page_tokens` of the output finds no element of class `explained`; the output holds neither `EXPLAINED_RULE` nor the selector text `.explained`; every row's `explained` is `[]`. RED: the rule emitted unconditionally, or an empty element drawn on every card. (That the REST of the page is unchanged is Task 4 Step 6's masked diff, not this case) |
| 3.2 | a row's card links its page | `found = {("backlog","7"): [("a.html","A")]}` | row 7's `<article id="i7">` holds one `.explained` element with one link to `/a.html`; no other card holds `.explained` |
| 3.3 | two rows, two pages (two inputs in one case) | rows 7 and 9, pages A→7, B→9, C→9 | 7 links A only; 9 links B and C, in name order |
| 3.4 | **a `PR #7` page and a `concept` page draw nothing** | a fixture directory holding four real page files: A `backlog #7`, D `PR #7`, E `concept`, C `node:alpha`; read by `subject_pages`, attached, built | the built fragment holds `/a.html` once, inside row 7's card, and holds none of `/d.html`, `/e.html`, `/c.html` anywhere |
| 3.5 | a closed row keeps its link | row 7 closed | its card still holds the link |
| 3.6 | a subject naming no row is said, not dropped | `("backlog","999")` with no row 999 | no card changes; the returned sentence names the page and `backlog #999` |
| 3.7 | the final link pass leaves the element alone | 3.2's fragment through `page_markup.link_html` (⟳ 12-13: the key-bearing TITLE went with `page_title`, a5bbaf98c; a refused NAME holding `backlog #7` is backlog #960) | the `.explained` element is byte-equal before and after; `check-page-links.py`'s page rules report nothing for the fragment |
| 3.8 | the link is on the card, not inside the folded entry | 3.2's card parsed with `page_tokens` | the `.explained` element's open tags do not include `details` |
| 3.9 | **the attachment boundary is kind-aware** (⟳ review r1, R1-CX-H3: `subject_pages` drops `PR` keys, so only a DIRECT input can reach a kind-blind `attach_explainers`) | rows 7 and 9; `attach_explainers(rows, {("backlog","7"): [("a.html","A")], ("PR","7"): [("d.html","D")], ("concept",""): [("e.html","E")]})` | row 7's `explained` is exactly `[("a.html","A")]`; row 9's is `[]`; the returned list is empty (an entry of another kind is neither attached nor reported) |
| 3.10 | **one subject page: exactly that card, and the rule once** | 3.2's rows built (one page, about row 7) | the whole page holds exactly ONE element of class `explained`, inside `<article id="i7">`; `EXPLAINED_RULE` occurs exactly once, inside the page's `<style>`. RED: the rule never emitted, emitted twice, or the element drawn on a second card |

- [ ] **Step 1: Write the failing cases** 3.1–3.10 (helper `case(name, fn)`), and in this same step set the
  docstring's `--self-test  # 254 cases` to 254 plus the helper calls written (at least 10). Run `python3
  scripts/gen-backlog-page.py --self-test`. Expected: FAIL on 3.1–3.10, each for the missing name
  `attach_explainers` or `EXPLAINED_RULE`. (3.1 describes today's page, so it fails ONLY on the missing name; the
  mutation of Step 4 is what shows it can go red on behaviour.)
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, then `python3
  scripts/check-selftest-counts.py`, `python3 scripts/check-page-links.py --self-test` and `python3
  scripts/check-page-links.py --sources`. Expected: PASS.
- [ ] **Step 4: Add 4 mutations:** `attach_explainers` attaches every entry whose NUMBER matches, whatever its
  kind (3.9 — the mutation that draws `PR #7` on row 7; 3.4 cannot reach it, the reader having dropped the `PR`
  key); the element moved inside `<details>` (3.8); the unplaced sentence dropped (3.6); `EXPLAINED_RULE`
  emitted unconditionally (3.1: the page with no subject page then holds the rule). Each anchors to a line Step 2
  adds. Pin `gen-backlog-page.py` at **90** (86 + 4); sweep `--only scripts/gen-backlog-page.py`
  (if the local 10-minute refusal fires, that is the scope rule: sweep the four new entries by name); anchor
  resolve.
- [ ] **Step 5: Commit:** `Backlog page: a row links to the pages that explain it (backlog #475)`.
- [ ] **Step 6: The two-build check** is Task 4 Step 6: ONE run covers both home pages, after both tasks' Step 5
  commits. This task is not done until that run has printed `ok - backlog-table.html`.

**FAILS IF:** a page whose subject is `backlog #N`, in `docs/explainers/`, has no link inside row N's card on a
freshly built page; or a page whose subject is `PR #N` or `concept` is linked anywhere on it.

### Task 4: a node links to the pages that explain it

**Files:**
- Modify: `scripts/gen-goals-page.py` (`render_goal` in BOTH its shapes, `main`, one CSS rule, a new
  `attach_explainers`), `scripts/mutations/gen-goals-page.json`, `scripts/mutations/expected_mutations.py`
- Modify: `scripts/regen-pages.py` — NOT its tables. Only if its suite's case *every path in
  `PAGE_SOURCES["goals"]` occurs in `gen-goals-page.py`* needs no change (it does not: no source is added)
- NOT created: any golden file, and no `GOLDEN_RECORDS` (⟳ review r3 REDESIGN; r2's Step 0 is deleted, and with it
  R3-CL-L3's subject)

**Interfaces:**
- Consumes: `subject_pages`, `explained_html` (Task 1); `collect`, `render_goal`, `render_cards`, `build`.
- Produces: `EXPLAINERS = DOCS / "explainers"`; `EXPLAINED_RULE: str` — the ONE CSS rule for `.explained`, the
  text `build` adds;
  `attach_explainers(records: list[dict], found: dict) -> list[str]` — sets `a["explained"]` on every record
  from `found`'s `("node", slug)` entries; returns one sentence per entry whose slug has no record. PURE.
  `render_goal` draws `explained_html(a.get("explained") or [])`: in a full card as its own element after the
  purpose sentence; in a BARE card (one line) after the sentence, and the node stays bare (Decision 8: `is_bare`
  is not edited). `build` adds `EXPLAINED_RULE` to `CSS`'s `<style>` only when `any(a.get("explained") for a
  in anchors)` (Global constraints, R1-CX-M2).

A slug is matched against the records `collect` returns — the nodes that have a card. A `was:` former slug is
NOT matched: the declaration names the node as it is called now (a note says so, naming the current slug when
one record lists it under `was`).

| # | Behaviour | Trigger | Expected |
|---|---|---|---|
| 4.1 | **no subject page: no element, no rule** (⟳ review r3 REDESIGN: a property of the code, read from no file) | the suite's own record literal `_busy` (local to `self_test`, used where it stands): `records = [copy.deepcopy(_busy)]`; `attach_explainers(records, {})`; then `build(records, "abc1234", "2026-02-02", "generated 2026-02-02 10:00")` | `page_tokens` of the output finds no element of class `explained`; the output holds neither `EXPLAINED_RULE` nor the selector text `.explained`; the record's `explained` is `[]`. RED: the rule emitted unconditionally, or an empty element drawn on every card. (That the REST of the page is unchanged is Step 6's masked diff, not this case) |
| 4.2 | a node's card links its page, at two inputs | nodes `alpha` and `beta`; pages C→alpha, K→beta, L→beta | the element with `id` `node_id("alpha")` holds C only; `beta`'s holds K and L |
| 4.3 | a bare node links too, and stays bare (Decision 8) | `alpha` bare — no document, ADR, request, `done:` or `was:` — with page C→alpha | its one-line card holds the link to `/c.html`; its class is still `goal bare`; `is_bare` for `alpha` is still True and the page's bare count is unchanged |
| 4.4 | **`PR` and `concept` pages draw nothing; a backlog page draws nothing here** | Task 3's four-file fixture directory | the page holds `/c.html` once, inside `alpha`'s card, and none of `/a.html`, `/d.html`, `/e.html` |
| 4.5 | a subject naming no card is said | `node:nope`; `node:old-name` where a record has `was: old-name` | no card changes; one sentence each, the second naming the current slug |
| 4.6 | a child's link is in the child's card, not counted to the parent | `beta` a child of `alpha`, page K→beta | `alpha`'s own `.explained` element (the one not inside a `.kids` element) does not hold K |
| 4.7 | no count is drawn | 4.2's page | the `.explained` element holds no digit (⟳ r4 retreat: the file names drawn hold none) |
| 4.8 | **the attachment boundary is kind-aware** (the direct input, as 3.9; the reader would drop a `PR` key) | nodes `alpha` and `beta`; `attach_explainers(records, {("node","alpha"): [("c.html","C")], ("PR","beta"): [("d.html","D")], ("backlog","alpha"): [("a.html","A")]})` | `alpha`'s `explained` is exactly `[("c.html","C")]`; `beta`'s is `[]`; the returned list is empty |
| 4.9 | **one subject page: exactly that card, and the rule once** (⟳ review r3 REDESIGN) | nodes `alpha` and `beta`, neither a child of the other; ONE page C→alpha; built | the whole page holds exactly ONE element of class `explained`, inside the element with `id` `node_id("alpha")`; `EXPLAINED_RULE` occurs exactly once, inside the page's `<style>`. RED: the rule never emitted, emitted twice, or the element drawn on `beta`'s card |

- [ ] **Step 1: Write the failing cases** 4.1–4.9 (helper `eq(label, got, want)`), and in this same step set
  the docstring's `--self-test  # 95 cases` to 95 plus the helper calls written (at least 9). Run `python3
  scripts/gen-goals-page.py --self-test`. Expected: FAIL on 4.1–4.9, each for the missing name `attach_explainers`
  or `EXPLAINED_RULE`. (4.1 describes today's page, so it fails ONLY on the missing name; the mutation of Step 4 is
  what shows it can go red on behaviour.)
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, `python3 scripts/check-selftest-counts.py`,
  `python3 scripts/regen-pages.py --self-test`, `python3 scripts/check-page-links.py --self-test`. Expected: PASS.
  (The real-page check is Step 6, after the commit: ⟳ review r2, R2-CX-H1.)
- [ ] **Step 4: Add 5 mutations:** the bare shape draws nothing (4.3); every kind attached by key (4.8 — 4.4 cannot
  reach it, the reader having dropped the `PR` key); a `was` slug matched silently (4.5); the unplaced sentence
  dropped (4.5); `EXPLAINED_RULE` emitted unconditionally (4.1: the page with no subject page then holds the
  rule). Each anchors to a line Step 2 adds. Pin `gen-goals-page.py` at **47** (42 + 5); sweep
  `--only scripts/gen-goals-page.py`; anchor resolve.
- [ ] **Step 5: Commit:** `Goals page: a node links to the pages that explain it (backlog #475)`.
- [ ] **Step 6: The two-build check of S2 — the fork point's generators against HEAD's, on the same files** (⟳
  review r3 REDESIGN; ⟳ review r1, R1-CX-H1: `regen-pages.py --all` would build master's code and prove nothing; ⟳
  review r2, R2-CX-H1: it runs after the commits, never before). This is the ONE place the plan checks "with no
  subject page, each home page is unchanged". Run it once BOTH Task 3's Step 5 and Task 4's Step 5 commits are on
  `subject-s2-backlinks` — when the two tasks ran in parallel, the coordinator runs it after landing the second.
  Preconditions, each checked: `git status --porcelain` prints nothing (so the worktree IS HEAD); `git log
  --format=%s origin/master..HEAD` lists both commit subjects; `git grep -l 'name="subject"' -- docs/explainers |
  wc -l` prints 0 (no subject page exists, so no link is owed). Then, each line its own call (one backlog build
  took 56 s):

  ```bash
  T=$(mktemp -d); mkdir -p "$T/after" "$T/before"; FORK=$(git merge-base HEAD origin/master); echo "$T $FORK"
  python3 scripts/gen-backlog-page.py --out "$T/after/backlog-table.html"
  python3 scripts/gen-goals-page.py --out "$T/after/goals.html"
  git worktree add --detach "$T/base" HEAD && git -C "$T/base" checkout "$FORK" -- scripts
  (cd "$T/base" && python3 scripts/gen-backlog-page.py --out "$T/before/backlog-table.html")
  (cd "$T/base" && python3 scripts/gen-goals-page.py --out "$T/before/goals.html")
  git worktree remove --force "$T/base"
  ```

  `$T` does not outlive a call: set it again from the echoed value in each later call. The `before` worktree is
  HEAD's tree with ONLY `scripts/` taken from the fork point, so the two builds read the same documents and differ
  in the generators' code alone (measured: a whole fork-point checkout also differs by every document the branch
  added — Global constraints → *The masked diff*). `--force` is needed because that checkout leaves `scripts/`
  staged; the worktree is removed whether or not a build failed. Then run **the masked diff of Global constraints,
  exactly as printed there**, on `"$T/before"` and `"$T/after"`. **Expected: exit 0 and two `ok - ` lines.** Exit 1
  (`DIFFERS`) is a failure: a hunk is a byte the change added to a page with no subject page. Exit 2 (`CANNOT RUN`)
  is NOT RUN, never a pass. Never read or write `~/explainers` here, and never write a second mask. **A correction**
  is a further commit on the branch (`git commit -F -`, explicit paths), after which this step re-runs from its
  preconditions; the check passes only on a run with a clean tree.

**FAILS IF:** a page whose subject is `node:<slug>`, in `docs/explainers/`, has no link inside that node's card
on a freshly built `/goals`; or a `PR`, `concept` or backlog subject is linked on it.

**BOUNDS (S2, stated; each with its lagging observation).**
- *The link appears at the first rebuild after the topic page MERGES, not at compose* (Decision 5). Every rebuild
  path — `regen-pages.py`, the Refresh button, the edit hooks — builds from a fresh `origin/master` clone, which
  holds no unmerged page. `PAGE_SOURCES` is not widened either: `docs/explainers/` is rewritten by every answered
  question, and a `/_stale` banner over two home pages on each would be noise. Lagging observation: a topic page
  about a row has MERGED, a rebuild has run since, and the row's card still shows no link. (Before the merge, no
  link is the designed state, not the failure.) Task 2's sentence in the delivery document is the leading half.
- *The link resolves where the project's `docs/explainers/` is the served root* (Review focus 6). Lagging
  observation: a 404 from a card's link on a server started with another root.
- *A generator run directly in a worktree reads that worktree's pages* (as backlog #901 records for other
  sources) and, without `--out`, writes into `~/explainers` — the MAIN checkout's directory. Every step of this
  plan that runs a generator directly passes `--out` into a temporary directory.

---

## S3 — the gate

### Task 5: the gate reads the declarations, and the built pages

**Files:**
- Modify: `scripts/check-page-types.py` (a new `fragment_texts`, a new `subject_problems`, a new
  `backlink_problems`, one line each in `problems`, the `NOT CHECKED` line, the docstring's rule list, case count
  and the `--built` usage line; `snapshot` is NOT edited),
  `scripts/mutations/check-page-types.json`, `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `subject`, `SUBJECT_HOME`, `EXPLAINED_CLASS`, `key_link`, `node_id`, `page_tokens` (page_markup);
  `declaration`, `snapshot` (unchanged), `page_texts`, `built_pages`, `_git`, `_sibling`, `CannotRun` (this script); the row numbers
  from `gen-backlog-page.parse` and the node slugs from `gen-goals-page`'s tree reader, each asked of its owner
  through `_sibling`, never copied.
- Produces: `fragment_texts(repo: pathlib.Path, rev: str) -> dict[str, str]` — IO; `{page name: its tracked
  fragment's text}` for every regular `*.fragment.html` under `docs/explainers/` at `rev`, keyed by the page name
  the fragment belongs to (`x.fragment.html` → `x.html`); RAISES `CannotRun` on one that is not UTF-8;
  `subject_problems(pages: dict[str, str], fragments: dict[str, str], rows: set[int], nodes:
  set[str]) -> list[str]` — PURE; `backlink_problems(pages: dict[str, str], built: dict[str, str]) ->
  tuple[list[str], int]` — PURE; the problems, and the count of drawn links to pages HEAD does not track.

⟳ Review r1 (R1-CL-M1): `snapshot` is LEFT ALONE. It is called twice in `problems` — on HEAD and again on the fork
point (`there, list_there, _odd = snapshot(repo, fork)`) — and its pages feed the "a new page declares its type"
and legacy-list rules, which exclude fragments. Widening its tuple would break the second unpack; putting
fragments into its `blobs` would make them pages for those rules. Rule 5.5 reads fragments through the SEPARATE
`fragment_texts(repo, "HEAD")`, called only from `problems` on HEAD.

| # | Property | Trigger | Expected |
|---|---|---|---|
| 5.1 | **a typed topic page declares a subject** | a tracked page, `page-type` `topic`, no subject | FAIL naming the page and the line to add |
| 5.2 | **a legacy page is not asked** | a page on the legacy list with no subject; a typed walkthrough with none | no problem |
| 5.3 | a subject names something that exists | `backlog #999` with no such row; `node:nope` | FAIL each, naming page and subject |
| 5.4 | a refused declaration fails with its reason | a topic page with `goal:x`; with two subjects; a walkthrough with a subject; a listed legacy page with a subject | FAIL each, with `subject`'s or Decision 2's sentence |
| 5.5 | a page and its tracked fragment agree | the page says `backlog #7`, its fragment `concept`; the fragment has none | FAIL each, naming both values. A page with no tracked fragment is not asked |
| 5.6 | **the home page links back** (`--built`) | a topic page about `backlog #7`; the built backlog page's row 7 card holds no link to it | FAIL: *backlog #7's card on /backlog-table does not link `<page>`* |
| 5.7 | the same for a node, at a second input | a topic page about `node:alpha`; built `/goals` without the link; then with it | FAIL; then no problem |
| 5.8 | **`PR #N` and `concept` get none** (`--built`) | a tracked page about `PR #7`, and row 7's built card links it; a `concept` page linked from a node's card | FAIL each: *links a page whose subject is … — only a row or node subject is linked back* |
| 5.9 | a link on the wrong card fails | the page about `backlog #7` linked from row 9's card only | FAIL twice: 7 does not link it; 9 links a page about another subject |
| 5.10 | a drawn link to a page HEAD does not track is counted, not failed | the built card links `new.html`, untracked | no problem; the count is 1 and the last line says so |
| 5.11 | the element is found where the generators put it | Task 3's and Task 4's real output for one page each, read by this rule | the link IS found (a renamed class would make 5.6 unable to fail) |
| 5.12 | no `--built` is said, not passed | run without it | the last line adds *whether each row or node subject is linked back* to NOT CHECKED |
| 5.13 | an unreadable owner is CANNOT RUN | `docs/backlog.md` missing; the node tree unreadable | exit 2, *treat this as NOT RUN* |
| 5.14 | the real repository passes | this repository at the task's commit, without `--built`, and with `--built "$T"` holding pages built from HEAD — run as Step 6, AFTER Step 5's commit (⟳ review r2, R2-CX-H1) | exit 0 |
| 5.15 | a fragment is still not a page (the fork-point path is unchanged) | a fixture branch that adds `n.html` (typed topic, `concept`) and its `n.fragment.html` since the fork, and is otherwise clean | no "undeclared new page" or legacy-list problem names `n.fragment.html`; 5.5 compares the two and finds them agreeing |

- [ ] **Step 1: Write the failing cases** 5.1–5.13 and 5.15 over the suite's fixture repository (`fixture_git`),
  one negative per property (helper `case(name, got, want)`), and in this same step set the docstring's
  `--self-test  # 64 cases` to 64 plus the helper calls written (at least 14). Run `python3 scripts/check-page-types.py
  --self-test`. Expected: FAIL.
- [ ] **Step 2: Implement**, including Step 6's recipe as the docstring's `--built` usage line. **Step 3: Run**
  the suite. Expected: PASS. (The real-repository check is Step 6, after the commit: ⟳ review r2, R2-CX-H1 — the
  gate reads declarations from git's `HEAD`, so before the commit it would test the PREVIOUS commit.)
- [ ] **Step 4: One mutation per property that can fail** (5.1, 5.3, 5.4, 5.5, 5.6, 5.8, 5.9, 5.10, 5.12, 5.13,
  5.15 — the last: `fragment_texts`' result merged into the HEAD pages: 11 entries). Each anchors to a line Step 2 adds. Pin
  `check-page-types.py` at **81** (70 + 11); run `python3
  scripts/check-selftest-counts.py`; sweep `--only scripts/check-page-types.py`; anchor resolve.
- [ ] **Step 5: Commit:** `Page-type gate: a topic page declares its subject, and its home page links back (backlog #475)`.
- [ ] **Step 6: The real repository, at that commit** (5.14). Preconditions, each checked: `git status
  --porcelain` prints nothing (so the working tree IS HEAD), and `git log -1 --format=%s` is Step 5's subject or a
  correction made under this step. Run `python3 scripts/check-page-types.py --base origin/master`; then build the
  generated pages FROM HEAD into a temporary directory and point `--built` at it — never `~/explainers`, and never
  `regen-pages.py`, which builds master's code and pages (⟳ review r1, R1-CX-H1 = R1-CL-A1). `T=$(mktemp -d)`;
  `python3 scripts/gen-backlog-page.py --out "$T/backlog-table.html"`; `python3 scripts/gen-goals-page.py --out
  "$T/goals.html"`; `python3 scripts/gen-features-page.py --out "$T/features.html"`; `python3 scripts/goal-tree.py
  --page --out "$T/goal-tree.html"` (the two home pages are what this rule reads; the other two are built because
  `built_pages` refuses a `--built` directory missing any generated type); then `python3
  scripts/check-page-types.py --base origin/master --built "$T"`. Expected: exit 0 both. **A correction** is a
  further commit (`git commit -F -`, explicit paths; a code change re-runs Step 3 and, if a manifested line moved,
  Step 4's sweep and anchor resolve before it), after which this step re-runs from its preconditions with a fresh
  `$T`; the check passes only on a run with a clean tree.

**FAILS IF:** the row's FAILS IF, both parts — (a) a tracked topic page with no `subject` meta is green; (b) with
`--built`, a row or node subject whose built home page does not link the page is green.

**BOUND.** CI runs this gate without `--built` (it builds no pages), so part (b) on the REAL pages is checked
where the pages are built: locally from HEAD (Step 6's recipe), and in each generator's suite on fixtures (3.4,
3.9, 4.4, 4.8), which CI does run. ⚠ **POPULATION (r1, R1-CL-L3):** at this slice's close HEAD tracks no typed topic page: its typed pages are 7 walkthroughs (14 files with their fragments), and no file declares a `subject`. So
Step 6's run on the real pages checks SUBJECT and part (b) over ZERO pages until the first topic page merges; until
then the generator suites' fixtures are the real check, and the first real one is that page's PR. Lagging
observation: a MERGED topic page about a row whose card shows no link after a rebuild (Decision 5).

### Task 6: the documents and the rows

**Files:**
- Modify: `docs/process-checklists.md` (the full row of `check-page-types.py` under *Mechanically enforced
  checks — the full rows*), `docs/dev-process.md` (the one pointer row of `check-page-types.py`: add *a topic page
  declares its subject* in as few words as fit — `check-docs.py` holds the line budget; if it warns, shorten the
  row, do not add a line), `docs/backlog.md`, `docs/roadmap-to-launch.md`,
  `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` (§3's row *An explainer declares its
  subject*: `decided, not built` becomes built, naming this plan — a status correction, no decision changes)

**Interfaces:** consumes Tasks 1, 2, 2b, 3, 4 and 5; produces nothing.

- [ ] **Step 1: Write the full row and the pointer row.** Run `python3 scripts/check-docs.py`.
- [ ] **Step 2: Rows.** Close backlog #475 with this plan's PRs, its Status naming the three BOUNDS of S2 and the
  one of Task 5. Correct row 475's *Touches* cell: drop `scripts/explainer-serve.py` (option C draws the topic
  page's subject line in the composer, Task 2b; the server is not edited) and add `scripts/brief-compose.py` if
  absent. Backlog #384's Status drops backlog #475 from what is left. Tick the roadmap.
- [ ] **Step 3: Run** `python3 scripts/gen-backlog-page.py --self-test`, `python3 scripts/check-docs.py`,
  `python3 scripts/check-reference-namespace.py`, `python3 scripts/check-anchors.py`, `python3
  scripts/check-test-counts.py --self-test`.
- [ ] **Step 4: Commit:** `Backlog #475 closed: explainer subjects declared, gated and linked back`.

**FAILS IF:** backlog #475's row is closed while `python3 scripts/check-page-types.py --base origin/master
--built "$T"`, `$T` holding the generated pages built from the closing commit by Task 5 Step 6's recipe, is not
exit 0; or spec §3 still says *not built* for it; or row 475's *Touches* cell still names
`scripts/explainer-serve.py`.

---

## Self-review (run 2026-12-12, by the plan's author)

| Part of the row | Task |
|---|---|
| `<meta name="subject">` in the fragment, four forms | 1 (reader), 2 (composer) |
| `node:<slug>`, never `goal:` or `feature:` (spec 12-02 §4) | 1 (1.4), 2 (2.3) |
| the generator of the subject's home page reads and draws the link | 3 (`backlog`), 4 (`node`) |
| `PR #N` and `concept` get none | 1 (1.8, 1.12), 3 (3.4, 3.9), 4 (4.4, 4.8), 5 (5.8) |
| spec §2: a topic page links out to its declared subject | 2b (2b.1 row, 2b.2 node, 2b.3 PR; 2b.7 the hrefs are `key_link`'s) |
| pages written before the spec are not rewritten | Global constraints; 2 (2.4), 2b (2b.9), 5 (5.2) |
| with no subject page, each home page is unchanged, whole page | 4 Step 6 (two builds, the masked diff), once; the permanent halves are 3.1, 3.10, 4.1, 4.9 (no element and no rule without a subject page; one element and one rule with one) |
| FAILS IF (a): a new explainer with no subject | 2 (2.2, 2.3) at compose; 5 (5.1) in CI |
| FAILS IF (b): a row or node subject whose page does not link back | 3, 4 on fixtures; 5 (5.6, 5.7) on pages built from HEAD |

**The two cases the brief for this plan asked for by name:** a case that goes red if the back-link were drawn
for `PR #N` or `concept` — 3.9 and 4.8 (the attachment boundary, direct), 3.4 and 4.4 (generators, end to end),
5.8 (gate), 1.8 and 1.12 (the table and the reader), each killing a mutation except the two end-to-end cases
(whose kind-blind mutation the reader makes unreachable); an unknown or missing subject on a NEW page refused
while a legacy page is not — 2.2 and 2.3 against 2.4 (composer), 5.1 and 5.4 against 5.2 (gate).

**Not built by this plan:** subjects for the 79 legacy pages; a `/_stale` banner when a new subject page appears
(S2's first BOUND); a home-page link before the topic page merges (Decision 5); a subject on a walkthrough.
`scripts/explainer-serve.py`, named in the row's *touches* cell, is NOT edited: option C puts the subject line in
the composed page (Task 2b), and Task 6 corrects the cell.

**Pins are arithmetic, not measurements:** each "pin at N" is the measured pin above plus the mutations the task
adds; a task that adds a different number states its own. ⟳ Review r3 REDESIGN, recomputed 2026-12-12 at
`a41be4994` against the manifests' entry counts (each equals its pin): `page_markup.py` 122 + 9 = **131**;
`brief-compose.py` 191 + 5 = **196**, + 4 = **200**; `gen-backlog-page.py` 86 + 4 = **90**; `gen-goals-page.py`
42 + 5 = **47**; `check-page-types.py` 70 + 11 = **81**; `ask_answerer.py` 69 and `check-explain-wave1.py` 108
unchanged. The redesign deleted no mutation and added none: the two that named the golden cases (*the rule emitted
unconditionally*, 3.1 and 4.1) still name 3.1 and 4.1, which now fail on the rule's presence instead of a byte
difference. Every mutation anchors to code its own task adds; cases 3.10 and 4.9 carry no mutation of their own.

**Not verified by the author:** no suite was run (the r1 fold re-ran only the counting commands of the measured
table; the r3 redesign BUILT the two home pages, four times, to measure the masked diff, and ran nothing else); the case names quoted from other scripts'
suites were read, not executed; whether `gen-goals-page.collect` returns a record for a `proposed:` node was not
checked (4.5 holds either way: a slug with no record is a sentence).
