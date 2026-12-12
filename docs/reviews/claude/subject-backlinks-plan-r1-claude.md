Reviewed head: 2a03bba711822e7454502a3fc2c9ea4c9c549666

# Review r1 (Claude half) — plan `2026-12-12-explainer-subject-backlinks.md` (backlog #475)

Subject: `docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md` at 2a03bba71, worktree
`plan-475-subject`. Spec: `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` (approved;
the owner's answers were not re-argued). Mandate: refute. Every citation below was read at 2a03bba71.

## Findings

### R1-CL-A1 — HIGH — Decision 5 is false: every rebuild path builds from an `origin/master` clone, never the working tree

- **Where.**
  - Plan:84-85 (Decision 5: *"The generators read the project's own `docs/explainers/`, from the working tree
    (so a page composed and not yet committed is linked)"*).
  - Plan:271-273 (Task 2 Step 3: after composing, *"rebuild its home page (`python3 scripts/regen-pages.py
    --page backlog-table` ...)"*).
  - Plan:371-381 (S2 BOUNDS).
  - Plan:423-424 and Plan:459 (Task 5 Step 3 and Task 6 FAILS IF: `regen-pages.py --all`, then
    `check-page-types --built ~/explainers`).
- **The code.**
  - `scripts/regen-pages.py:41`: *"EVERY PAGE IS BUILT FROM A FRESH `origin/master`, NEVER FROM THE CALLER'S
    WORKING TREE (backlog #408)"*.
  - `:60`: generators run as `<tree>/scripts/<generator>.py` with `cwd=<tree>` inside a private clone.
  - `:98`: *"this edit appears after it merges"*.
  - `:493`: `Popen([... tree / "scripts" / script], cwd=tree ...)`.
  - The generators locate the repository from their own file (`gen-backlog-page.py:88` `REPO`;
    `gen-goals-page.py:60` `ROOT`). Run by regen, the generators therefore read the clone's
    `docs/explainers/`, which is master's tracked pages.
- **Failure scenarios.**
  1. The author follows Task 2 Step 3. The rebuilt card does not link the new page, because the page is
     uncommitted and the clone does not hold it. The documented step does nothing until merge.
  2. **False RED in Task 5's own gate.** A branch adds a topic page about `backlog #N` (Task 6's closing branch
     may do so, as will any later one). `regen-pages.py --all` builds from master, which lacks the page, so
     `--built ~/explainers` reports *"backlog #N's card does not link <page>"* (case 5.6) and exits 1.
     - 5.14 and Task 6's FAILS IF pass today only because 0 topic pages exist (plan:49).
     - The first real use breaks the gate's documented invocation.
  3. `~/explainers` is the main checkout's `docs/explainers` (a symlink), not the worktree's.
     - `--built ~/explainers` run from a worktree compares the worktree's HEAD declarations against pages built
       from master and written into the main checkout. That is three different trees.
     - Running a generator directly from a worktree (the only way to get "working tree" behaviour) writes its
       output into the owner's `~/explainers` (`DEFAULT_OUT`).
- **Fix.**
  - Restate Decision 5: the generators read the pages of the tree they run in. Under regen that is master's
    tracked pages, so the link appears after merge.
  - Change Task 2 Step 3's delivery step to say so, and drop the rebuild instruction, or replace it with "the
    link appears at the first rebuild after the page merges".
  - Rewrite S2 BOUND 1's lagging observation to match.
  - For the gate's `--built` part, build the two home pages from HEAD into a temp directory: run the
    generators in the worktree with an explicit `--out <tmp>`. Then compare HEAD's declarations with HEAD's
    built pages.
  - Add a case that fails when the `--built` input and the declarations come from different trees: a
    declaration present in HEAD but absent from the build's source.

### R1-CL-M1 — MEDIUM — Task 5 changes `snapshot`'s shape, but `snapshot` has two callers

- **Where.** Plan:400-401 (*"this task also keeps HEAD's `*.fragment.html` texts"*).
- **The code.** `scripts/check-page-types.py:129` `snapshot(repo, rev)` returns a 3-tuple and is called at
  `:436` on HEAD and again at `:450` on the fork point (`there, list_there, _odd = snapshot(repo, fork)`).
- **Failure scenario.** Widening the tuple, or putting fragments into the existing `blobs` dict, changes the
  fork-point path as well. Fragments would then count as pages for the "new page declares its type" and
  legacy-list rules, which today exclude them. A 4-tuple also breaks the `:450` unpack.
- **Fix.** Name the approach. Either add a separate `fragment_texts(repo, "HEAD")` reader, or add a keyword
  `with_fragments=False`. Then add a case where a fragment that is new since the fork raises no
  "undeclared new page" problem.

### R1-CL-M2 — MEDIUM — OPEN QUESTION 1, option A: no contradiction of the row, but spec §2's cell is left unmet and must be tracked

- **Where.** Plan:91-110; spec §2 table, topic row (*Links out to*: *"its declared subject (backlog #475)"*);
  backlog row 475 (`docs/backlog.md:464`).
- **Assessment.** A does not contradict the binding FAILS IF.
  - Row 475's FAILS IF and spec §7's *Explainer ↔ subject* falsifier ask only for the meta and the home page's
    back-link.
  - Spec §2 is a role table that does not say who draws the link.
  - However, §2 attributes the cell to backlog #475 by name. Closing #475 (Task 6 Step 2, plan:450) with the
    cell unbuilt therefore leaves a spec statement pointing at a closed row.
  - Row 475's *Touches* cell names `scripts/explainer-serve.py`, which only option B touches. That is a sign
    the row's author expected B.
- **Fix.**
  - Under A, Task 6 files the new row with its own FAILS IF ("a served topic page with a row or node subject
    shows no link to it").
  - Task 6 edits spec §2's cell to cite the new row instead of #475.
  - Task 6 drops `explainer-serve.py` from #475's touches when it closes the row.
  - Otherwise the closure reader shows #475 closed while §2 still names it.

### R1-CL-L1 — LOW — case 1.12's fixture does not say pages A–E are typed `topic`

- **Where.** Plan:206.
- **Failure scenario.** Under Decision 2, a subject on an untyped page is a note, not a subject. If the fixture
  pages carry only a subject meta, the expected value (`no note`, A and B grouped) is wrong. The implementer
  either fails the case or quietly changes the reader to accept untyped pages, which weakens Decision 2.
- **Fix.** State that A–E declare `page-type topic` and F is untyped. Add a G that is untyped and carries a
  subject: it is in no list and produces one note.

### R1-CL-L2 — LOW — the tech-stack line names a helper signature two of the five suites do not have

- **Where.** Plan:29 (*"each script's own `--self-test` with its `case(name, got, want)`"*).
- **The code.** `brief-compose.py:2313` `case(name, ok, detail)`; `gen-backlog-page.py:2938` `case(name, fn)`.
  Only `page_markup.py:1155` matches.
- **Fix.** Say "its own case helper". Implementers copying the stated shape will write cases that do not run.

### R1-CL-L3 — LOW — the measured table counts `~/explainers` as a third directory

- **Where.** Plan:49 (*"0 of the 176 files in `~/explainers`"*).
- **The code.** `~/explainers` is a symlink to the main checkout's `docs/explainers` (171 html files counted
  in this review). The row counts one directory twice, and 176 does not reproduce.
- **Fix.** Name it as the same directory and give the reproducing command and count.

### R1-CL-L4 — LOW — case 4.3 keeps a node `bare` while it draws a link; the spec does not settle this

- **Where.** Plan:352.
- **The code.** `gen-goals-page.py:454` `is_bare` defines bare as "nothing more to draw than the one line".
  A drawn link is more to draw.
- **Fix.** Either make a linked node a full card (and drop 4.3's "stays bare"), or state the choice and its
  reason in Decision 4/Task 4 so the mutation on 4.3 guards a decided behaviour.

### R1-CL-L5 — LOW — `subject_pages` cost over the main checkout includes the generated pages

- **Where.** Plan Task 3/4, `attach_explainers` reading `docs/explainers/`.
- **Failure scenario.** In the main checkout, `docs/explainers/` also holds the generated pages, including the
  multi-MB `backlog-table.html` and its fragment. A reader that html-parses every `*.html` for metas parses
  them on every build. The measured cost covered tracked hand-written pages only.
- **Fix.** Skip the `REGENERABLE` pages and their fragments by name, or stop reading at `</head>`. Add a case
  where a generated page carrying a subject-shaped string is not read.

## Verified with no problem

- `compose` writes no meta (`brief-compose.py:2088`), so a declaration passes through from the fragment only.
- `key_link` raises on an unknown kind (`page_markup.py:245`), so a new `page` kind is the right single place.
- `link_html` exempts keys inside an `<a>`, so an explain link on a card is not double-linked.
- Mutation pins and the manifest count (116) match the plan's stated starting points.
- Typed topic fixtures elsewhere (`check-explain-wave1.py:421`; `ask_answerer.py:2603/2606/2656`;
  `explainer-serve.py:8143/8293`) are covered by Task 2's suite runs. The seed fragment is composed through
  `compose_page`, which bypasses `compose_kind`, so the new refusal does not touch it.

VERDICT: NOT CONVERGED
