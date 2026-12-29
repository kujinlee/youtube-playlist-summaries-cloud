Reviewed head: 98951d52a42fa48b5f7a2f72116c6602ada6e0ba

Subject: `docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md`, round 3, Claude alone. The suite is
§3's commands: **29 of 29 rows run, 29 reproduced in every part an item or a cut rests on.** Three rows differ in a
detail nothing rests on (see `## Held`). No row could not be run.

## Findings

### CL-1 — MINOR — P4 (d) and §2's table: a page from an earlier snapshot is written for more refusals than the two named

- **Place:** P4 (d), "Where the row promises a page with that code (no login, or an unreadable ledger line …) … Where
  the row promises none, no page is newer than the start"; §2's table, rows `docs/asks/` and "a remote `origin`"
  ("exit 2 …", after this wave "same"); §4, "A broken ledger line, or no login, still leaves a page".
- **Kind:** (c). The table's cells are incomplete rather than false: what they do state is what happens.
- **Round 2's fold caused it:** yes. P4 (d) and the "earlier complete snapshot" wording of the `gh` row are from it.
- **Input:** a world as §1 describes, one complete snapshot logged by `gt --out o.html`. Then (1) `docs/asks/` moved
  away, `gt --out e2.html`; (2) the folder put back, the remote `origin` renamed, `gt --out e3.html`.
- **What happens:** both exit 2, name the missing thing, and print `goal tree page -> e2.html` / `-> e3.html`. Both
  files are written, from the earlier snapshot, exactly as for the login and the ledger line.
- **What should happen:** the document should say this for those rows too, or P4 (d) should say when its second half
  is observed. As written, a case for the asks or the origin row that runs in a world with an earlier snapshot goes
  red on behaviour the table says stays the same. In a new world the item is met, so it can be met and can fail.
- **Exact fix:** in P4 (d), replace the last sentence with: "Every other row whose code is not 0 is run in a world
  with no snapshot, and there no page is newer than the start." Add one line under §2's table: "A missing
  `docs/asks/` or `origin` also writes the page of an earlier complete snapshot when there is one, as the login and
  the ledger line do." Add the same two inputs to §4's sentence.

### CL-2 — MINOR — cut 5: no done item observes the `session-state.py` half, nor the word `master` on the page

- **Place:** cut 5 (files `goal-tree.py`, `session-state.py`, 2.0 hours) against P4 and P10; the only observation
  about a `main` project is §2's row "a branch named `master`", "exit 0, a page".
- **Kind:** (c). **Round 2's fold caused it:** no.
- **Input:** a world whose only branch is `main`, here and at `origin`. `goal-tree.py` is a scratch copy with its
  `origin/master`, `refs/heads/master` and related git arguments above the suite changed to `main`.
  `session-state.py` is the file as it is today, unedited.
- **What happens:** `gt --out only-gt.html` exits 0 and writes the page, so P4's row for the branch passes with half of
  the cut not built. In that world `session-state.py --done u-orig`, on an entry whose thread names `backlog #1`
  (which is in the committed threads file), prints "thread NOT CHECKED — origin/master:docs/goal-threads.md could not
  be read (exit 128: fatal: invalid object name 'origin/master'.)". With `session-state.py` changed to `main` as
  well, the same command prints only "ledger: removed". Separately, the page of a `main` project says
  "(master <sha>)" beside its newest time (`scripts/goal-tree.py:6219`), and no item looks for that.
- **What should happen:** each file cut 5 names has one observation that is false when that file is left alone. P8 (d)
  asks for a mutation entry per script and cut, so the gap is not wide open, but that entry is on our side and says
  nothing about a `main` project.
- **Exact fix:** add to P4: "(e) In the world on `main`: the page text holds no word `master`; and
  `python3 scripts/session-state.py --done <id>`, for an entry whose thread names a ref of the committed threads
  file, prints no line holding `NOT CHECKED` or `origin/master`." No hours change: it is one more world of a case
  part J already prices.

## Held

**The six round 2 findings are answered.**

| Round 2 | Answered by | Checked by |
|---|---|---|
| CX-1, a refusal that also writes a page | P4 (d), the `gh` and ledger rows | F8, F23, F29 run again; what is left is CL-1 |
| CX-2, documented examples not exercised | P9 (b), (c), (d) | F21 and F10 run again: a hand-written entry and thread line are both shown |
| CX-3, the command file here | P8 (c) | F28 run in a clone. With the page root unset the features page's root is also `~/explainers`, so "under the scratch home" agrees with cut 1 |
| CX-4, two prices for A | the two-price table | inventory read: 1.0, 1.0, 0.5 or 2.0, 0.5; sums 3.0 and 4.5; the 1.5 h gap of `hook-regen-backlog-page` is right |
| CX-5, what the runner reads live | question 1, "What the owner gets" | read against `regen-pages.py` and `goal-tree.py` |
| CX-6, no evidence for the clone | F28 and F29 | both run in a clone |

**Claim 1, the facts.** All 29 rows were run. Differences that matter to no item or cut:

- F11: `no .claude/plans` counted 2 lines, not 4. No item uses that count.
- F8 and F28: page sizes 23,357 and 153,699 bytes, not 23,427 and 156,833. The size depends on paths, time and commit.
- F17, second half: reproduced when the stand-in answers the artifact query with `{"t":0,"a":[]}`. With empty output
  the line reads "CANNOT VERIFY — gh output unparseable". The row says "with none", which leaves the form open.

F16: in the world goal-tree 283/290 then the missing fixture, session-state stops on the missing settings file,
agent-watchdog 168/170, check-ask-store 25/26, backlog_status 105/106, the other five pass when `node` is on `PATH`.
In the clone goal-tree gave 1127/1127. Without `node` on `PATH` six goal-tree cases and one gen-status-ask-page case
fail; that was my environment, not the row.

**Claim 2, sentences about today.** Each one I checked cites a row that shows it, or says READ, INFERRED, NOT RUN or
NOT VERIFIED. None is untrue. The nearest is CL-1's incomplete cells.

**Claim 3, the done items.** P1, P2, P3, P5 to P10: each has an observation a person can make from the item alone and
that is false today or is a stated guard on what holds. P4: CL-1 and CL-2.

- P8 (b) also catches a wrong cut 4: if our archive link were decided by whether the page root holds the archive, a
  clone with a scratch home would lose it, and (b) asks for it.

**Claim 4, the cuts.** Callers searched over `scripts/`, `.claude/`, `.agents/`, `.github/` and `docs/*.md`.

- `DEFAULT_OUT` of `goal-tree.py`: used there, and read by one `regen-pages.py` case, which cut 1 names. The page
  checkers pass `--out`. The start-up hook calls another mode.
- `_initial_pending`: defined and used only in `backlog_vocab.py`; `backlog_status.py` reads the value it sets. Carried
  to the plan as item 3.
- Cut 5's two files are enough for the page. `backlog_status.py` and `check-reference-namespace.py` also hold
  `origin/master`, as defaults of modes the page build does not use; a world on `main` built the right tree with only
  the two named files changed.

**Claim 5, closure.** F1 to F4 reproduced, "0 gaps" for the subset of 24. The question box's seed page is in it.

**Claim 6, the questions.** The tables of questions 1 to 3 state what the runs show. No plainly better option is
missing.

**Claim 7, the owner's answers.** Kept. `gh` and `origin` stay required, nothing is published, and the two refusals
that would stop the page altogether (the runner, the branch) are removed by cuts 1 and 5.

**Claim 8, the hours.** Cuts 2.0 + 0.5 + 1.0 + 1.0 + 2.0 + 1.0 + 0.5 + 0.5 = 8.5; with 0.75, 3.75, 0.5 and 1.5 the
total is 15.0; ×1.67 to ×2.11 is 25 to 32. 5,474 over 3,285 is 1.67. The ten `next_project_hours` sum to 5.75.
A minus B: 2.5 h is 4.2 to 5.3, 4.0 h is 6.7 to 8.4, rounded as stated.

## Not checked

- Real GitHub: a stand-in answered for `gh` everywhere, as the spec says of itself.
- A real browser, and the Refresh button with a runner registered.
- Where the text of the `/agenda` command lives (the spec says NOT VERIFIED too).
- The mutation sweep, `check-plan-code.py --mutate` and `check-explain-waves.py --run`: not run, by the brief.
- The suites, here, of the scripts the cuts edit other than `goal-tree.py`: the spec says NOT RUN too.
- Whether 2.0 hours is right for cut 5: my changed copy is a test of reach, not a build.

Commands whose text mixes push-like words with shell syntax were put in script files in a scratch folder; everything
they did was local to that folder. One local clone was made from a local bare copy, with a scratch home folder. The
real `~/explainers/goal-tree.html` has the same time and size as before.

VERDICT: CONVERGED
