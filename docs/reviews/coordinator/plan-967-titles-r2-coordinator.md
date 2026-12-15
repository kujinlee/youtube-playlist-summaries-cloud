# Round 2 — `plan-967-titles` (backlog #967 plan, /transcripts section titles) — coordinator

REVIEW GAP: claude — alternation (round 2 runs ONE half; both halves ran in round 1).

Half: `docs/reviews/codex/plan-967-titles-r2-codex.md`; it reviewed the round-1 fold `61566b2c2`.

```yaml
round: 2
fixes_nontrivial: true
subject: plan-967-titles
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-1, severity: High, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: fixed}
  - {id: R2-CX-2, severity: High, aim: deliverable, fix_induced: true, component: titles-plan-cache, disposition: fixed}
  - {id: R2-CX-3, severity: Medium, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: fixed}
  - {id: R2-CX-4, severity: Medium, aim: deliverable, fix_induced: true, component: titles-plan-isolation, disposition: fixed}
  - {id: R2-CX-5, severity: High, aim: deliverable, fix_induced: true, component: titles-plan-opt-in, disposition: fixed}
  - {id: R2-CX-6, severity: Low, aim: deliverable, fix_induced: true, component: titles-plan-claims, disposition: fixed}
```

Codex: NOT CONVERGED (3 High, 2 Medium, 1 Low).

**`fix_induced` is true for all six, by the same test each time:** each sits in code or prose that round 1's fold
wrote — the `on_new` save and `flock` (CX-1), retention by `seen` (CX-2), `kill_live` (CX-3), the narrowed
isolation claim (CX-4), the Q2 mechanism (CX-5) and the fail-stop rewording (CX-6). One round of fix-induced
findings does not arm Phase 6; a second consecutive one in the same component would (`dev-process.md`, *the arming
condition is thrashing*). `titles-plan-bound` carries two this round (CX-1, CX-3).

**R2-CX-5 — the opt-in is now a FILE, and it is better than the environment variable.** The switch is
`titles.on` beside the page, in `.cache/transcripts/`, read with `is_file()` on every build:
- it does not depend on how the server was started, and needs no restart (case 4.4 turns it on between two builds
  of one process);
- it cannot ship or be committed: the root `.gitignore` has `/.cache/` (checked with `git check-ignore -v`), and
  the directory's own `.gitignore` written by `write_private` is `*`;
- it sits beside the cache it governs, so another `--out` carries its own switch;
- the off-line names the exact path to create.

BOUNDS recorded in Decision 7: `git clean -X` deletes it (titling off, said on the page); in an install that does
not ignore `.cache`, a switch made before the first page is untracked until the first build writes the
directory's `.gitignore`. The page header shows an absolute local path, only on the private cache page.

One line per finding:

- R2-CX-1: fixed — no save runs under the pass's lock (`on_new` gets a copy, outside it); a save waits at most
  `TITLE_SAVE_WAIT` = 5 s for the lock, then returns False and the page says the titles were not saved; the bound
  is 140 + 5 + 60 ≤ 240 — Decision 5, Task 3 code and cases 3.12, 3.17; Task 4 `save_titles`, case 4.16.
- R2-CX-2: fixed — EVERY build stamps `seen` on what it shows (a GET's and a titling-off build's included), and
  the merge never lets an older `seen` replace a newer one — Decision 10, Task 4 `title_all`/`save_titles`,
  case 4.17. Pruning by absence from the archive was rejected: it costs a 3.6 s archive read per save.
- R2-CX-3: fixed — `kill_live(shut)` sets a per-pass `shut` event under `LIVE_LOCK`; `call_model` registers its
  child under the same lock only if `shut` is not set, and otherwise kills it — Task 2 code, case 3.18.
- R2-CX-4: fixed — the `title_argv`, `call_model`, `kill_live` and `title_sections` docstrings say what is ASKED
  and what is shown, nothing more — Decision 4, Task 2.
- R2-CX-5: fixed — the file switch above — Decision 7, Decision 12, Tasks 4 and 5, Task 6 Step 1b, open
  question 2. `.claude/settings.json` is no longer touched.
- R2-CX-6: fixed — "fails 5 times" withdrawn; the text says no call starts after 5 failures and at most 10
  fail — Decision 5, Review focus 3.

**Also found at the fold (not a review finding):** `title_all` relied on `title_sections`'s DEFAULT `workers`,
which is bound when `def` runs, so case 4.10's patch of `TITLE_WORKERS` never reached the pass and 4.10 was red
(0 titles on disk, not 5). `title_all` now passes `workers=TITLE_WORKERS`.

**Folded; verified in scratch, not in the repository.** The plan's blocks, re-assembled by their first lines into the
unedited script: Tasks 1–4 alone gave 58/58, 65/65, 83/83 and 100/100, rc 0 each; all five gave 109/109 (median 15.6 s
over three idle runs). 59 mutations (57 new: 7, 8, 14, 19, 9; plus the re-bound RB1, RB2) were each applied alone to
the whole script: all 59 went red by their named case, with the summary line printed every time (the pin is 44 + 57 =
101). `check-fixture-variation.py` rc 0 with 53 examined keys and 9 EXEMPT entries (round 1's `save_titles.at` and
`save_titles.path` are now dead, since 4.16/4.17 vary them; `titles_how.path` is new); its self-test 87/87.

**NOT RUN at the fold:** any real model call; the live gate (Task 6); `check-plan-code.py --mutate` / `--anchors`
(the manifest is not edited by a plan); the `explainer-serve` self-test; a measured `TITLE_BUILD_ROOM`; the
mutations against each task's intermediate script (only against the whole).

Round 3: Claude (alternation); Codex half REVIEW GAP — alternation.
