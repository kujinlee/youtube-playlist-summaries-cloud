Reviewed head: 2ebee495603359af3f5f7a6536d03e4775cc9d85

# Round 1 — `subject-s2-backlinks` — Claude half (adversarial code review)

Scope: `git diff origin/master..HEAD` for slice S2 of backlog #475 (plan
`docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md`, Tasks 3 and 4 and its Global constraints):
`page_markup.subject_pages` with the backlog #950 fstat refusal, `gen-backlog-page.attach_explainers` / `card` /
`build` / `main`, `gen-goals-page.attach_explainers` / `render_goal` / `build` / `main`, their cases, the three
mutation manifests, `expected_mutations.py`, `sweep-growth.jsonl`, and backlog rows #949-#951.

## What was run (each on head `2ebee4956`)

| Check | Result |
|---|---|
| `python3 scripts/page_markup.py --self-test` | `309/309 passed` |
| `python3 scripts/gen-goals-page.py --self-test` | `104/104 self-test cases passed` |
| `python3 scripts/gen-backlog-page.py --self-test` | `264/264 passed` (34 s) |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/gen-goals-page.py` | `47 mutation(s), 47 killed, 47 attributed to the case each names, 0 survivor(s)`. The first run was CANNOT RUN (the worktree has no `node_modules`); re-run with a temporary symlink to the main checkout's `node_modules`, removed afterwards |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/page_markup.py` (same symlink) | `138 mutation(s), 138 killed, 138 attributed …, 0 survivor(s)` |
| The four new `gen-backlog-page.json` entries, applied by hand to a scratch copy (the full sweep, 90 x ~22 s, is over the time budget) | each goes red on exactly the case it names (3.9, 3.8, 3.6, 3.1). Three other cases (the regen hook ones) were red in all four runs: the scratch copy has no `.claude/hooks`, so they are ambient, not caused by the mutation |
| `python3 scripts/check-selftest-counts.py --only` the three scripts | verified: 309 / 104 / 264 equal the docstrings |
| `python3 scripts/check-page-links.py --self-test` | `108/108 self-test cases passed` |
| `subject_pages` over the worktree's `docs/explainers` (130 pages) and the main checkout's (163) | `found {}`, `notes 0`, 0.56 s / 0.82 s. No subject page exists, so no link and no new warning line today |

The full `check-selftest-counts.py` run showed `check-plan-code.py` and `check-shipping-sets.py` red. I ran
`check-plan-code.py --self-test` alone: its 3 failures are all "`node_modules/*` is missing" (the worktree has no
`node_modules`). That is the environment, not this diff.

## Hunt results (inputs constructed, probe in the scratchpad, reader in a daemon thread joined at 10 s)

**Hostile pages, one directory:** `ok.html` (title holding `<script>` and `backlog #9`), symlinks to `/dev/zero` and
`/dev/tty`, a self-loop symlink, a dangling symlink, a FIFO, non-UTF-8 bytes, two subject metas, a subject meta in
`<body>` after `</style>`, one inside `<style>`, one inside a comment, a walkthrough with a subject, a file named
`Upper Case.html`, an attribute-break attempt `content="backlog #7" onmouseover="x"`, a page with no title, a page
whose only `<title>` is inside an `<svg>`, a `backlog-table.html` declaring a subject, and a directory `dir.html`.
**Returned with no hang.** Devices and the FIFO became "not a regular file" notes, the loop and dangling links
"could not be read" notes, bad bytes the "not UTF-8" note, two metas the "two subject declarations" note, and the
walkthrough the "not a topic page" note. The metas inside `<style>` and inside a comment were not read as
declarations. `backlog-table.html` and `dir.html` were skipped. The title was escaped (`&lt;script&gt;`). The
attribute-break attempt parsed as `backlog #7` plus a separate attribute, which is correct.

**Swap after the check (backlog #950):** case 1.18 covers it. Removing `O_NONBLOCK` by hand turns 1.18 red
(`_hung18` True). That is good, though no manifest entry pins it (F4).

**Wrong card or wrong home:** a `PR #7`, `concept`, `node:` or `backlog` page lands only on its own home (3.4,
3.9, 4.4, 4.8 hold; sweep-confirmed). `render_cards` draws every record `collect` returns, so a node-keyed link
never lands on a record that has no card. Goals titles holding `backlog #9`, `PR #3` or `node:beta` were run
through `link_html`. Result: `nested_anchors` `[]` and `unlinked_keys` `[]`, so the link pass draws no anchor
inside an anchor.

**No subject page leaves both home pages unchanged:** the rule is conditional in both `build`s (3.1 / 4.1, each
with a killed mutation), the element is `""` with no pages, and `render_goal`'s full shape appends nothing when
empty. The coordinator's masked two-build diff gave exit 0 and two `ok - ` lines. I did not re-run it.

**Known defect (b) — case 1.17 re-shape.** Confirmed by hand on a scratch copy: with the r2 regular-file check
dropped, 1.17 is the only red, and the differing element is `"p.html" in _opened17` (got True, want False). That is
the "it is never opened" clause the case name states. The mutation dies for the reason the case names, so this is
not a finding.

**Plan fidelity:** cases 3.1-3.10 and 4.1-4.9 exist and assert what the Task 3 / Task 4 tables say. Both
manifests carry the mutations Step 4 names (4 and 5). The pins are 90 / 47 / 138, and the docstring counts
264 / 104 / 309. Cases 4.1 and 4.9 build under `_docs_at` and assert the count that fixture produces (backlog #949).

## Findings

**F1 — LOW (known defect a)** — `scripts/page_markup.py:1062-1074`. The note built before the open, "is not a
regular file … so it is not opened", is reused on the fstat path at line 1073. On that path the file WAS opened
(`_open_page` returned a descriptor). Failure scenario: a page swapped for a FIFO after the type check produces a
note that states a false fact about what the reader did. A person debugging a race reads "not opened" and looks
in the wrong place. Evidence: case 1.18 expects that same note text for exactly this opened path. Fix: a second
sentence for the fstat path ("was opened but is not a regular file …"). Both stay "not a regular file" so the
cases' `"not a regular file" in n` still holds.

**F2 — LOW** — `scripts/page_markup.py:1020-1023` (`explained_html`) with `subject_pages`. A subject page whose
file name `key_link("page", …)` refuses (`PAGE_NAME` allows no space, for example `Upper Case.html`) still
attaches to row 7. It is drawn as `<span>Upper</span>`: text, no link, and no ⚠ note from either generator.
Failure scenario: Task 3's FAILS IF ("a page whose subject is `backlog #N` … has no link inside row N's card") is
met with no warning on the Refresh channel. Evidence: the probe's `('backlog','7')` output
`<span>Explained by</span> <span>Upper</span> · <a href="/ok.html">…`. The composer probably never writes such a
name, so this is not reachable on the normal path. Fix (any one): `subject_pages` notes a name `key_link` will
not link, or S3's gate refuses it.

**F3 — LOW** — `scripts/mutations/page_markup.json:1658`. The r2 entry is still named "…so a FIFO is opened (and
blocks)". After backlog #950 the mutant no longer blocks: `O_NONBLOCK` plus fstat refuse the FIFO, and the mutant
dies by 1.17's recorded `_open_page` call. `expected_mutations.py` says this correctly, but the entry's name now
states a mechanism that is false. Fix: rename it to "…so a FIFO is opened (case 1.17 records the open)".

**F4 — LOW** — `scripts/page_markup.py:1036` and `:1079-1080`. Two clauses of the backlog #950 fix have no
manifest entry. (i) Dropping `O_NONBLOCK` is killed by 1.18 when done by hand (hang detected), but the sweep does
not know it, so a later edit could unbind 1.18 from the flag unnoticed. This is the same gap backlog #951 closed
for the directory skip. (ii) Replacing the `finally: os.close(fd)` so the refused descriptor is not closed:
**309/309 still pass**. No case observes a descriptor leak. Practical impact is small, since one descriptor leaks
per refused page per build. Fix: one mutation naming 1.18 for (i). For (ii), a case that counts open descriptors
(`os.listdir('/dev/fd')`) before and after a refused page, or file it.

**F5 — LOW (inherited from S1, not new in this diff)** — `scripts/page_markup.py:999-1010` and `:1077-1078`.
(i) `page_title` takes the first `<title>` anywhere, so a topic page with no head title is linked under the text
of an inline SVG's `<title>` (probe: `svgtitle.html` → "SVG T"). (ii) A regular file is read whole with no size
bound, so a multi-GB `*.html` in `docs/explainers/` is read into memory on every home-page build (S1's
`read_bytes()` had the same property). Neither is reachable from the composer's output. Recorded so S3's gate can
decide; no action asked of S2.

No BLOCKER, HIGH or MEDIUM finding. The link sits on the right card, no PR or concept page links anywhere, a page
with no subject page is unchanged, and every hostile page returned. The cases go red with their defect present
(the sweep for gen-goals-page and page_markup; by hand for gen-backlog-page's four new entries).

VERDICT: CONVERGED
