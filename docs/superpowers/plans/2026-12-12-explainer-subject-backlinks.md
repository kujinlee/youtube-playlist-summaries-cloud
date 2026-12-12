# An explainer declares its subject, and the subject's home page links back — implementation plan (backlog #475)

> **Anchor:** `comprehensibility-suite` — **ADR:** 0010, 0016
> **Goal:** Each status and explainer page answers one question under one design, so the project can be understood from its pages.

**Status:** 🟠 current — DRAFT plan, written 2026-12-12 at `a35b652a1` from backlog #475 and the approved spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` (§2 the topic page's *Links out to* cell, §3
*An explainer declares its subject: decided, not built*, §4 the `node:<slug>` correction). DRAFT pending dual
review: Phase 2, dual adversarial review to convergence or the round cap (`docs/review-method.md` §0 Q4c) before
any task is dispatched. Nothing is built. One OPEN QUESTION below; it does not block S1–S3.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax. Read the spec passage each task
> names before writing code: the plan states decisions, the spec states reasons.

**Goal:** A topic page written from now on says what it is about in one `<meta name="subject">` line, and the
backlog row or the node it is about shows a link to it. A page about a PR or a concept declares that and gets no
link. No page that exists today is rewritten.

**Architecture:** Three decisions carry the plan. (1) The subject is declared ONCE, in the fragment, beside the
page type, and is read by one function in `scripts/page_markup.py` — the read path `page_type` and `walks` already
use (`_meta_contents`, an `html.parser` read, never a regex). The composer only reads it; it writes no meta, so
the composed page holds exactly what its fragment holds. (2) Each home-page generator asks ONE reader
(`subject_pages`) which pages declare which subject and draws the links with ONE drawer (`explained_html`); the
generators differ only in where the element sits on a card. (3) Which page type is a subject kind's home is ONE
table (`SUBJECT_HOME`): `backlog` → `backlog-table`, `node` → `goals`. `PR` and `concept` are not in it, and that
absence is the whole of "they get none".

**Tech stack:** Python 3.12, standard library; each script's own `--self-test` with its `case(name, got, want)`
helper; mutation manifests in `scripts/mutations/*.json`, pinned in `scripts/mutations/expected_mutations.py`.

**Spec:** `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`; history in
`docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md` §6 row 7 and §7 (*Explainer ↔ subject*).
The row: backlog #475, whose **FAILS IF** has two parts — (a) *an explainer written after the spec has no
`subject` meta*; (b) *a row or node subject whose page does not link back*. Part (a) is tested in Tasks 2 and 5,
part (b) in Tasks 3, 4 and 5.

## What was measured for this plan (2026-12-12, at `a35b652a1`)

Every command was run from the worktree's top directory. `F` is `'\.fragment\.html$'`.

| Claim | Value | Command or source |
|---|---|---|
| Composed pages tracked under `docs/explainers/` | 86 | `git ls-files docs/explainers \| grep '\.html$' \| grep -vc F` |
| Fragments tracked there | 44; 2 of them have no tracked page (10-15 `brief-status-alignment`, 10-28 `topic-suite-roles-review`) | `git ls-files docs/explainers \| grep -c F`; a loop asking `git ls-files --error-unmatch` for each fragment's page |
| Files there carrying any `<meta name="subject">` | **0** | `git grep -l 'name="subject"' -- docs/explainers \| wc -l` |
| Other subject-like markers | none: the only `<meta name=…>` names in the directory are `viewport` (83 files), `page-type` (14) and `walks` (14) | `git grep -ho '<meta name="[a-z-]*"' -- docs/explainers \| sort \| uniq -c` |
| Pages that declare a page type | 7, every one `walkthrough`; their 7 fragments too | `git grep -l '<meta name="page-type"' -- docs/explainers`, split by F |
| Pages that declare `page-type` `topic` | **0** tracked; 0 untracked in the main checkout's `docs/explainers`; 0 of the 176 files in `~/explainers` | `grep -l '<meta name="page-type" content="topic"'` over each directory |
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
main checkout, not in `~/explainers`. So "a topic page declares a subject" has no existing violator, and this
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
5. **The generators read the project's own `docs/explainers/`,** from the working tree (so a page composed and
   not yet committed is linked), never the directory they write into.
6. **Existence is the gate's question, not the composer's.** The composer checks grammar only; it never opens
   `docs/backlog.md` or `docs/features.md` (it ships to projects that have neither). A subject naming no row or no
   node is a ⚠ line from the generator and a failure of the gate.
7. **A closed row keeps its link.** The backlog page draws closed rows; the card of a closed row draws its link.

## OPEN QUESTION 1 — does the topic page itself show its subject as a link?

Spec §2 gives a topic page's *Links out to* cell as *"its declared subject (backlog #475)"*. The row's FAILS IF
has no clause about it: it requires the declaration and the home page's link back, and says nothing of a visible
link ON the explain page. A meta is invisible to a reader. The spec does not say who draws a visible link, or
whether one is wanted.

| | Option | Costs |
|---|---|---|
| **A ★ recommended** | Not in this plan. The declaration and the back-link ship (S1–S3); a visible link on the page is filed as its own backlog row at landing, with this question in it | the *Links out to* cell is met only by whatever the author writes in the page's text |
| B | The server draws one line under the page's chrome when the page is VIEWED (as it draws a walkthrough's approval banner), from `key_link` — no recompose, no second copy | one more view-time read in `scripts/explainer-serve.py` (pin 301, the costliest suite in the repository); a fourth slice |
| C | The composer writes the line into the page | the composer's rule *"the page holds exactly what its fragment holds"* ends; every recompose must keep the line in step |

S1–S3 are the same under A, B and C, so the plan proceeds while this waits. Transitional or structural:
**structural** if B or C (a new thing every topic page shows); A defers it.

## Global constraints

- **No page that exists today is rewritten**, and no line leaves `scripts/legacy-explainer-pages.txt` (spec 11-02
  §8 Q7). No task adds a subject to a legacy page.
- **With no subject page, each generator's output is byte-identical to today's** once the build time is cut. Each
  generator task holds a case for it.
- **`page_markup.key_link` stays the one place an href to a home page is built** (backlog #470): the link to an
  explain page is a new kind there, never an f-string in a generator.
- **Never a bare number sign** in prose, a commit subject or a case name: `backlog #N`, `PR #N`.
- **A mutation is a two-file edit.** A task that edits a manifested script edits its manifest and its pin in the
  same commit; run the anchor resolve (`docs/superpowers/plans/2026-11-24-dashboard-retire.md` → *The anchor
  resolve*) over ALL manifests after every task.
- **Sweep cost.** `gen-backlog-page.py`'s suite is the slowest per mutation of the scripts touched; Task 3 adds at
  most 3 mutations to it. `python3 scripts/check-sweep-growth.py` is PR-only: run it locally before each push.
- **After any edit to `docs/backlog.md`** run `python3 scripts/gen-backlog-page.py --self-test`.
- **A script whose docstring states its case count** (`check-page-types.py` does) has that count updated in the
  same commit (`python3 scripts/check-selftest-counts.py`). After S1 run `python3 scripts/check-shipping-sets.py`.
- **Cite symbols, never line numbers.** No single command over about 270 seconds; sweep one script at a time
  (`python3 scripts/check-plan-code.py --mutate . --only <script>`). Each slice opens as a DRAFT PR at its first
  commit. Commit explicit paths with `git commit -F -`.

## Slices

| Slice | Tasks | Branch | Mergeable alone because |
|---|---|---|---|
| S1 the declaration | 1–2 | `subject-s1-declare` | a reader and a compose rule; no page declares `topic` today, so nothing existing is refused, and nothing draws yet |
| S2 the back-links | 3–4 | `subject-s2-backlinks` | each generator reads a directory that holds no subject today, so each page is byte-identical until a subject page exists |
| S3 the gate | 5–6 | `subject-s3-gate` | reads what S1 and S2 produced; closes the row |

S1 first. Tasks 3 and 4 touch disjoint scripts and may run in parallel after S1 merges. S3 follows S2 (its
`--built` rule reads S2's element). The shared ledgers (`docs/backlog.md`, `expected_mutations.py`,
`scripts/sweep-growth.jsonl`) are the coordinator's at landing.

## Review focus

Six inputs the row implies and its FAILS IF does not name. Each has a case in the task that owns the code.

1. **`PR #7` and `backlog #7` at once.** Two pages, one about each. Expected: row 7's card links the backlog
   page only (Task 3, 3.4) — the adjacent negative for "`PR #N` gets none".
2. **A subject naming a row or node that does not exist** (a typo, a renumbered row, a `proposed:` node with no
   card). Expected: no link, a ⚠ line naming page and subject from the generator (3.6, 4.5), a failure of the
   gate (5.3). BOUND: a renumbered row that now names a DIFFERENT existing row links there, confidently wrong.
3. **A title that contains a key** (`How backlog #475 works`). Expected: one `<a>`, no `<a>` inside it, and
   `link_html` leaves it alone (1.11, 3.7).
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
  - `page_title(document: str) -> str` — the text of the first `<title>`, white space folded, `""` when none
    (first `grep -n 'title' scripts/page_markup.py scripts/explainer-serve.py`: reuse a reader that exists);
  - `EXPLAINED_CLASS = "explained"`; `explained_html(pages: Sequence[tuple[str, str]]) -> str` — `""` for no
    page; else ONE `<div class="explained">` holding the label `Explained by` and one `<a href>` per page, the
    href from `key_link("page", name)`, the text the escaped title, or the file name when the title is empty. A
    page `key_link` will not link is drawn as text, never a link to nothing. No count is drawn (`/goals` shows
    no counts);
  - `subject_pages(directory: pathlib.Path) -> tuple[dict[tuple[str, str], list[tuple[str, str]]], list[str]]`
    — IO. Reads every `*.html` directly in `directory` that is not a `*.fragment.html`. Returns
    `{(kind, key): [(page name, title), …]}` for the kinds in `SUBJECT_HOME` only, each list sorted by page name,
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
| 1.11 | one link per page, the title escaped, never a nested link | two pages, one titled `How backlog #475 works & <b>` | two `<a>`, hrefs from `key_link`; the title's `<` and `&` escaped; `page_tokens` of the result sees no `<a>` inside an `<a>`; `link_html` of it is unchanged |
| 1.12 | the reader groups by subject, at two inputs | a directory with pages A (`backlog #7`), B (`backlog #7`), C (`node:alpha`), D (`PR #7`), E (`concept`), F (no subject, untyped), and A's own `.fragment.html` | `{("backlog","7"): [A, B], ("node","alpha"): [C]}`; no note; D, E, F and the fragment in no list |
| 1.13 | a page that cannot be read as declared is a note, and the rest are still read | G not UTF-8; H with two subjects; I a walkthrough with a subject; J untyped with a subject; A as above | four notes, each naming its page and why; A still listed |
| 1.14 | a missing directory is empty, not an error | a path that does not exist | `({}, [])` |

- [ ] **Step 1: Write the failing cases** 1.1–1.14 in `page_markup.py`'s suite. Run `python3
  scripts/page_markup.py --self-test`. Expected: FAIL, each for the missing name.
- [ ] **Step 2: Implement.** **Step 3: Run.** Expected: PASS.
- [ ] **Step 4: Add 8 mutations**, each expecting the case named: two declarations accepted (1.5); a commented
  declaration read (1.6); `backlog #05` accepted (1.3); `goal:x` read as a node (1.4); `PR` added to
  `SUBJECT_HOME` (1.8); `subject_pages` returns every kind, not only `SUBJECT_HOME`'s (1.12); a refused page
  aborts the read instead of becoming a note (1.13); the title written unescaped (1.11). Pin `page_markup.py` at
  **130**; sweep `--only scripts/page_markup.py`; run the anchor resolve.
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
- Produces: `compose_kind` refuses three more inputs; nothing else about a compose changes.

The rule, added to `compose_kind` where the type is already known:
- `topic` → `subject(content)` must return a tuple. `None` is refused with the line to add (`<meta
  name="subject" content="concept">` and the other three forms); a `ValueError` is refused with its message.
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
| 2.4 | **a legacy page with no subject is NOT refused** | an untyped fragment with no subject, recomposed over an existing untyped page | composes; the page is byte-equal to what today's composer writes for it (the build time cut) |
| 2.5 | a generated page is not asked | an untyped fragment, `--slug backlog-table --out <file>` | composes, byte-equal to today's |
| 2.6 | a walkthrough does not declare one | a valid walkthrough fragment plus a subject | refused, naming `walks` |
| 2.7 | an untyped fragment does not declare one | 2.4's fragment plus a subject | refused; the existing page is unchanged |
| 2.8 | two subjects are refused before anything is written | a topic with two | refused naming both; nothing written |
| 2.9 | a recompose keeps the subject | compose 2.1's page, then recompose from the fragment copied beside it | still exactly one `subject` meta, the same |
| 2.10 | the composer never opens the backlog or the node tree | a topic about `backlog #999999`, composed in a directory with no `docs/` | composes (Decision 6) |
| 2.11 | the answerer's write-back still composes | `ask_answerer`'s end-to-end fixture, its topic fragment now declaring `concept` | its existing cases pass unchanged |

- [ ] **Step 1: Write the failing cases** 2.1–2.10 in `brief-compose.py`'s suite, beside the `comp-suite 8.x`
  cases. Run `python3 scripts/brief-compose.py --self-test`. Expected: 2.2, 2.3, 2.6, 2.7, 2.8 FAIL (composed
  where a refusal is expected).
- [ ] **Step 2: Implement** the rule. Give every topic fixture in the three suites a subject (`concept` unless
  the case is about the subject). Run the three suites: `brief-compose.py`, `ask_answerer.py`,
  `check-explain-wave1.py`. Expected: PASS.
- [ ] **Step 3: Edit the delivery document:** the paragraph *A NEW page declares its type* gains the subject
  line for a topic, the four forms with one sentence each on when to choose it, and one step: after composing a
  page about a row or a node, rebuild its home page (`python3 scripts/regen-pages.py --page backlog-table` or
  `--page goals`). Run `python3 scripts/check-explainer-delivery.py` and `python3 scripts/check-docs.py`.
- [ ] **Step 4: Add 4 mutations** to `brief-compose.json`: a topic with no subject composes (2.2); a refused
  subject composes (2.3); a walkthrough's subject is accepted (2.6); an untyped fragment's subject is accepted
  (2.7). Pin `brief-compose.py` at **195**; sweep `--only scripts/brief-compose.py`; anchor resolve.
- [ ] **Step 5: Commit:** `Composer: a topic fragment declares its subject (backlog #475)`.

**FAILS IF:** a topic fragment with no subject, or a subject outside the grammar, composes a page; or 2.4's or
2.5's page differs from today's by a byte other than the build time. *(Row part (a), at the moment of writing.)*

---

## S2 — the back-links

### Task 3: a backlog row links to the pages that explain it

**Files:**
- Modify: `scripts/gen-backlog-page.py` (`card`, `main`, one CSS rule for `.explained`, a new
  `attach_explainers`), `scripts/mutations/gen-backlog-page.json`, `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `subject_pages`, `explained_html`, `SUBJECT_HOME` (Task 1); `parse`, `card`, `build`, `report_run`.
- Produces: `EXPLAINERS = REPO / "docs/explainers"`;
  `attach_explainers(rows: list[dict], found: dict) -> list[str]` — sets `r["explained"]` (a list, possibly
  empty) on every row from `found`'s `("backlog", N)` entries, and returns one sentence per entry whose N is no
  row. PURE. `card` draws `explained_html(r.get("explained") or [])` inside `.body`, after the `.meta` line and
  OUTSIDE the `<details>`, so the link shows without opening the entry.

`main` calls `subject_pages(EXPLAINERS)` once, then `attach_explainers`, before `build`; it prints the reader's
notes and the unplaced sentences as `⚠` lines on BOTH exit paths (the channel `explainer-serve._regenerate`
already collects into the Refresh button's warning). `build`'s signature does not change.

| # | Behaviour | Trigger | Expected |
|---|---|---|---|
| 3.1 | no subject page, no change | the suite's `SAMPLE` rows; `found` empty | `card`'s output for every row equals today's, byte for byte |
| 3.2 | a row's card links its page | `found = {("backlog","7"): [("a.html","A")]}` | row 7's `<article id="i7">` holds one `.explained` element with one link to `/a.html`; no other card holds `.explained` |
| 3.3 | two rows, two pages (two inputs in one case) | rows 7 and 9, pages A→7, B→9, C→9 | 7 links A only; 9 links B and C, in name order |
| 3.4 | **a `PR #7` page and a `concept` page draw nothing** | a fixture directory holding four real page files: A `backlog #7`, D `PR #7`, E `concept`, C `node:alpha`; read by `subject_pages`, attached, built | the built fragment holds `/a.html` once, inside row 7's card, and holds none of `/d.html`, `/e.html`, `/c.html` anywhere |
| 3.5 | a closed row keeps its link | row 7 closed | its card still holds the link |
| 3.6 | a subject naming no row is said, not dropped | `("backlog","999")` with no row 999 | no card changes; the returned sentence names the page and `backlog #999` |
| 3.7 | the final link pass leaves the element alone | 3.2's fragment through `page_markup.link_html`, the title holding `backlog #7` | the `.explained` element is byte-equal before and after; `check-page-links.py`'s page rules report nothing for the fragment |
| 3.8 | the link is on the card, not inside the folded entry | 3.2's card parsed with `page_tokens` | the `.explained` element's open tags do not include `details` |

- [ ] **Step 1: Write the failing cases** 3.1–3.8. Run `python3 scripts/gen-backlog-page.py --self-test`.
  Expected: FAIL on 3.2–3.8; 3.1 passes before and after.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, then `python3 scripts/check-page-links.py --self-test`
  and `python3 scripts/check-page-links.py --sources`. Expected: PASS.
- [ ] **Step 4: Add 3 mutations:** `attach_explainers` attaches every entry whose NUMBER matches, whatever its
  kind (3.4 — the mutation that draws `PR #7` on row 7); the element moved inside `<details>` (3.8); the unplaced
  sentence dropped (3.6). Pin `gen-backlog-page.py` at **89**; sweep `--only scripts/gen-backlog-page.py` (if the
  local 10-minute refusal fires, that is the scope rule: sweep the three new entries by name); anchor resolve.
- [ ] **Step 5: Commit:** `Backlog page: a row links to the pages that explain it (backlog #475)`.

**FAILS IF:** a page whose subject is `backlog #N`, in `docs/explainers/`, has no link inside row N's card on a
freshly built page; or a page whose subject is `PR #N` or `concept` is linked anywhere on it.

### Task 4: a node links to the pages that explain it

**Files:**
- Modify: `scripts/gen-goals-page.py` (`render_goal` in BOTH its shapes, `main`, one CSS rule, a new
  `attach_explainers`), `scripts/mutations/gen-goals-page.json`, `scripts/mutations/expected_mutations.py`
- Modify: `scripts/regen-pages.py` — NOT its tables. Only if its suite's case *every path in
  `PAGE_SOURCES["goals"]` occurs in `gen-goals-page.py`* needs no change (it does not: no source is added)

**Interfaces:**
- Consumes: `subject_pages`, `explained_html` (Task 1); `collect`, `render_goal`, `render_cards`.
- Produces: `EXPLAINERS = DOCS / "explainers"`;
  `attach_explainers(records: list[dict], found: dict) -> list[str]` — sets `a["explained"]` on every record
  from `found`'s `("node", slug)` entries; returns one sentence per entry whose slug has no record. PURE.
  `render_goal` draws `explained_html(a.get("explained") or [])`: in a full card as its own element after the
  purpose sentence; in a BARE card (one line) after the sentence, and the node stays bare.

A slug is matched against the records `collect` returns — the nodes that have a card. A `was:` former slug is
NOT matched: the declaration names the node as it is called now (a note says so, naming the current slug when
one record lists it under `was`).

| # | Behaviour | Trigger | Expected |
|---|---|---|---|
| 4.1 | no subject page, no change | the suite's records; `found` empty | `render_cards` equals today's, byte for byte |
| 4.2 | a node's card links its page, at two inputs | nodes `alpha` and `beta`; pages C→alpha, K→beta, L→beta | the element with `id` `node_id("alpha")` holds C only; `beta`'s holds K and L |
| 4.3 | a bare node links too, and stays bare | `alpha` bare | its one-line card holds the link; its class is still `goal bare` |
| 4.4 | **`PR` and `concept` pages draw nothing; a backlog page draws nothing here** | Task 3's four-file fixture directory | the page holds `/c.html` once, inside `alpha`'s card, and none of `/a.html`, `/d.html`, `/e.html` |
| 4.5 | a subject naming no card is said | `node:nope`; `node:old-name` where a record has `was: old-name` | no card changes; one sentence each, the second naming the current slug |
| 4.6 | a child's link is in the child's card, not counted to the parent | `beta` a child of `alpha`, page K→beta | `alpha`'s own `.explained` element (the one not inside a `.kids` element) does not hold K |
| 4.7 | no count is drawn | 4.2's page | the `.explained` element holds no digit outside a title |

- [ ] **Step 1: Write the failing cases** 4.1–4.7. Run `python3 scripts/gen-goals-page.py --self-test`.
  Expected: FAIL on 4.2–4.7.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite, `python3 scripts/regen-pages.py --self-test`, `python3
  scripts/check-page-links.py --self-test`, then build the real pages once (`python3 scripts/regen-pages.py
  --all`) and confirm both pages are unchanged but for their build stamps (no subject page exists yet).
- [ ] **Step 4: Add 4 mutations:** the bare shape draws nothing (4.3); every kind attached by key (4.4); a `was`
  slug matched silently (4.5); the unplaced sentence dropped (4.5). Pin `gen-goals-page.py` at **46**; sweep
  `--only scripts/gen-goals-page.py`; anchor resolve.
- [ ] **Step 5: Commit:** `Goals page: a node links to the pages that explain it (backlog #475)`.

**FAILS IF:** a page whose subject is `node:<slug>`, in `docs/explainers/`, has no link inside that node's card
on a freshly built `/goals`; or a `PR`, `concept` or backlog subject is linked on it.

**BOUNDS (S2, stated; each with its lagging observation).**
- *The link appears at the next rebuild, not at compose.* `PAGE_SOURCES` is not widened: `docs/explainers/` is
  rewritten by every answered question, and a `/_stale` banner over two home pages on each would be noise.
  Lagging observation: a topic page about a row, served, and no link on the row's card until a merge, an edit
  hook or the Refresh button rebuilds the page. Task 2's step in the delivery document is the leading half.
- *The link resolves where the project's `docs/explainers/` is the served root* (Review focus 6). Lagging
  observation: a 404 from a card's link on a server started with another root.
- *A generator run in a worktree reads that worktree's pages* (as backlog #901 records for other sources).

---

## S3 — the gate

### Task 5: the gate reads the declarations, and the built pages

**Files:**
- Modify: `scripts/check-page-types.py` (a new `subject_problems`, a new `backlink_problems`, one line each in
  `problems`, the `NOT CHECKED` line, the docstring's rule list and case count),
  `scripts/mutations/check-page-types.json`, `scripts/mutations/expected_mutations.py`

**Interfaces:**
- Consumes: `subject`, `SUBJECT_HOME`, `EXPLAINED_CLASS`, `key_link`, `node_id`, `page_tokens` (page_markup);
  `declaration`, `snapshot`, `page_texts`, `built_pages`, `_sibling`, `CannotRun` (this script); the row numbers
  from `gen-backlog-page.parse` and the node slugs from `gen-goals-page`'s tree reader, each asked of its owner
  through `_sibling`, never copied.
- Produces: `subject_problems(pages: dict[str, str], fragments: dict[str, str], rows: set[int], nodes:
  set[str]) -> list[str]` — PURE; `backlink_problems(pages: dict[str, str], built: dict[str, str]) ->
  tuple[list[str], int]` — PURE; the problems, and the count of drawn links to pages HEAD does not track.

`snapshot` today drops fragments from the pages it returns; this task also keeps HEAD's `*.fragment.html` texts,
keyed by their page's name, for rule 5.5.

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
| 5.14 | the real repository passes | this repository at the task's commit, with and without `--built` | exit 0 |

- [ ] **Step 1: Write the failing cases** 5.1–5.13 over the suite's fixture repository (`fixture_git`), one
  negative per property. Run `python3 scripts/check-page-types.py --self-test`. Expected: FAIL.
- [ ] **Step 2: Implement.** **Step 3: Run** the suite; then on the real repository: `python3
  scripts/check-page-types.py --base origin/master`, and after `python3 scripts/regen-pages.py --all`, the same
  with `--built ~/explainers`. Expected: exit 0 both (5.14).
- [ ] **Step 4: One mutation per property that can fail** (5.1, 5.3, 5.4, 5.5, 5.6, 5.8, 5.9, 5.10, 5.12, 5.13:
  10 entries). Pin `check-page-types.py` at **80**; update the docstring's case count; run `python3
  scripts/check-selftest-counts.py`; sweep `--only scripts/check-page-types.py`; anchor resolve.
- [ ] **Step 5: Commit:** `Page-type gate: a topic page declares its subject, and its home page links back (backlog #475)`.

**FAILS IF:** the row's FAILS IF, both parts — (a) a tracked topic page with no `subject` meta is green; (b) with
`--built`, a row or node subject whose built home page does not link the page is green.

**BOUND.** CI runs this gate without `--built` (it builds no pages), so part (b) on the REAL pages is checked
where the pages are built: locally, and in each generator's suite on fixtures (3.4, 4.4), which CI does run.
Lagging observation: a topic page about a row whose card shows no link after a rebuild.

### Task 6: the documents and the rows

**Files:**
- Modify: `docs/process-checklists.md` (the full row of `check-page-types.py` under *Mechanically enforced
  checks — the full rows*), `docs/dev-process.md` (the one pointer row of `check-page-types.py`: add *a topic page
  declares its subject* in as few words as fit — `check-docs.py` holds the line budget; if it warns, shorten the
  row, do not add a line), `docs/backlog.md`, `docs/roadmap-to-launch.md`,
  `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` (§3's row *An explainer declares its
  subject*: `decided, not built` becomes built, naming this plan — a status correction, no decision changes)

**Interfaces:** consumes Tasks 1–5; produces nothing.

- [ ] **Step 1: Write the full row and the pointer row.** Run `python3 scripts/check-docs.py`.
- [ ] **Step 2: Rows.** Close backlog #475 with this plan's PRs, its Status naming the three BOUNDS of S2 and the
  one of Task 5. Backlog #384's Status drops backlog #475 from what is left. If OPEN QUESTION 1 is answered A or
  is unanswered at landing, file the visible-link row with the question's table in it. Tick the roadmap.
- [ ] **Step 3: Run** `python3 scripts/gen-backlog-page.py --self-test`, `python3 scripts/check-docs.py`,
  `python3 scripts/check-reference-namespace.py`, `python3 scripts/check-anchors.py`, `python3
  scripts/check-test-counts.py --self-test`.
- [ ] **Step 4: Commit:** `Backlog #475 closed: explainer subjects declared, gated and linked back`.

**FAILS IF:** backlog #475's row is closed while `python3 scripts/check-page-types.py --base origin/master
--built ~/explainers` is not exit 0 at the closing commit; or spec §3 still says *not built* for it.

---

## Self-review (run 2026-12-12, by the plan's author)

| Part of the row | Task |
|---|---|
| `<meta name="subject">` in the fragment, four forms | 1 (reader), 2 (composer) |
| `node:<slug>`, never `goal:` or `feature:` (spec 12-02 §4) | 1 (1.4), 2 (2.3) |
| the generator of the subject's home page reads and draws the link | 3 (`backlog`), 4 (`node`) |
| `PR #N` and `concept` get none | 1 (1.8, 1.12), 3 (3.4), 4 (4.4), 5 (5.8) |
| pages written before the spec are not rewritten | Global constraints; 2 (2.4), 5 (5.2) |
| FAILS IF (a): a new explainer with no subject | 2 (2.2, 2.3) at compose; 5 (5.1) in CI |
| FAILS IF (b): a row or node subject whose page does not link back | 3, 4 on fixtures; 5 (5.6, 5.7) on built pages |

**The two cases the brief for this plan asked for by name:** a case that goes red if the back-link were drawn
for `PR #N` or `concept` — 3.4 and 4.4 (generators), 5.8 (gate), 1.8 and 1.12 (the table and the reader), each
with a mutation; an unknown or missing subject on a NEW page refused while a legacy page is not — 2.2 and 2.3
against 2.4 (composer), 5.1 and 5.4 against 5.2 (gate).

**Not built by this plan:** a visible subject link on the topic page (OPEN QUESTION 1); subjects for the 79
legacy pages; a `/_stale` banner when a new subject page appears (S2's first BOUND); a subject on a walkthrough.
`scripts/explainer-serve.py`, named in the row's *touches* cell, is NOT edited under option A.

**Pins are arithmetic, not measurements:** each "pin at N" is the measured pin above plus the mutations the task
adds; a task that adds a different number states its own.

**Not verified by the author:** no suite was run and no page was built; the case names quoted from other scripts'
suites were read, not executed; whether `gen-goals-page.collect` returns a record for a `proposed:` node was not
checked (4.5 holds either way: a slug with no record is a sentence).
