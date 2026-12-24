Reviewed head: 9a8268b3587e106dfef9e4276fa872c0a1e523b4

# Explain plugin wave 3, page spec: round 2, Claude half

Subject: `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md`.

**Facts rows: 57 of 57 run, 57 reproduce, none left out.** The only differences are clock times, commit ids and
checksum values (F14, F17, F37, F69), and one blank line that F9 and F66 print and the paste omits.

Kinds: (a) an untrue present-behaviour sentence outside §3; (b) a facts row that does not reproduce; (c) other.
There are no findings of kind (a) or (b).

## Findings

### CL-1 — MAJOR — (c) — caused by the fold
**Cut J no longer names two files it must change, and this repository's CI goes red without them.**

- **Place:** the cuts table, row J, Files: `gen-features-page.py` only. Before the fold the cell also named
  `explainer-serve.py` and `regen-pages.py`, at 2.0 h. The fold took both out and lowered the price by 0.5 h (§2).
- **Input:** build cut J as written: the features generator's destination comes from `served_root`, it answers
  `--print-out`, and no other file changes.
- **What happens:**
  1. `scripts/regen-pages.py`, the suite case "fix-493 r1 (Codex M1): every generator writes its page into the
     directory the markers go to", goes red. It requires the literal
     `pathlib.Path.home() / 'explainers' / 'features.html'` for every generator but the backlog one. CI runs that
     suite (`.github/workflows/ci.yml:1105`).
  2. `scripts/explainer-serve.py`, `SERVED_ROOT_PAGES`, holds only `backlog-table`. With `EXPLAINER_SERVE_ROOT` set,
     a failed features rebuild puts its mark under `HOME`, while the page is now in the page root. The served page
     never reads as failed.
  3. `regen-pages.py`, `make_own_root`, reads the same set. It does not make a missing project root for the features
     generator, as it does for the backlog one. Its docstring says such a generator then refuses on every run.
- **Evidence run:** two scratch copies of `scripts/*.py`, one with the generator changed as cut J says; the case's
  own text was taken from `regen-pages.py` and executed on each.
  Unchanged: `CASE PASS`. Changed: `CASE FAIL`, got `['<HOME>/explainers/features.html']`, want
  `["pathlib.Path.home() / 'explainers' / 'features.html'"]`.
  With the server's root set to another folder and a failed features rebuild marked:
  `served page reads failed: False`, page root `['features.html']`, home `['features.html.regen-failed']`.
  `make_own_root`: the folder was made for `gen-backlog-page.py` and not for `gen-features-page.py`.
- **Why the document does not catch it:** P7 (a) runs the suites of "the four scripts of the cuts table", and
  `regen-pages.py` is not one. §5 carries "every reader of the server's list of pages" to the plan, but the cut no
  longer changes that list, and the hours were lowered for not changing it.
- **What should happen:** r1 CL-1 was about what Refresh does in a *new project*. That is answered by the new cell
  text and P4 (d), and needs no file removed. Put both files back in cut J, with the hours and mutation entries, and
  add their two suites to P7 (a). Under Q5a option C the same wiring is needed in the new project too.

### CL-2 — MAJOR — (c) — caused by the fold
**P8 (d) does not reach the failure it was added for.**

- **Place:** P8 (d): `scripts/brief-compose.py` "is replaced by a file that exits 3", and the build must exit 1 with
  the page unchanged.
- **Input:** that replacement, in the world, where `EXPLAINER_SERVE_ROOT` is set and no `--out` is given, after cut J.
- **What happens:** after cut J the generator asks the composer file for the page root, by loading it, before it
  builds anything. That is what "where the backlog page goes" means in `gen-backlog-page.py`, `default_out`. The
  replaced file ends that load.
  - Built like the backlog generator, the run ends at exit 2, so P8 (d) is red although no tray was lost.
  - If the build turns that load failure into exit 1, P8 (d) passes before any page is composed. A cut K that
    replaces a page having its tray on "any other failure" would still pass. That is exactly the gap CX-1 raised.
- **Evidence run:** the cut-J generator in a staged world with that file and a page holding `id="qbox"`: prints `3`,
  `rc 2`, page unchanged. Today's `gen-backlog-page.py` in the same world: prints `3`, `rc 2`, with and without
  `--print-out`. F69 shows exit 1 only because today's features generator never loads the composer to find its
  destination.
- **What should happen:** the stand-in must still answer `served_root` when loaded and fail only when run as a
  program; or (d) must pass `--out`. The item should also observe that the composing step was reached.

### CL-3 — MAJOR — (c) — caused by the fold
**P7 (d) can hold only on the pull request, though the items are run on the merged tree and by CI on master.**

- **Place:** P7 (d), "at least one entry more than at the merge base"; §1, "run on the merged tree"; P1 (e), a CI
  step that requires every case of P1 to P8.
- **Input:** the instrument run on `master` after the merge, on the merged tree, or on any later branch.
- **What happens:** there the merge base with `master` already holds wave 3. No list is longer than itself, so (d) is
  false and P7 fails. CI's ordinary job runs on pushes to `master` (`ci.yml`, `on:`) and on every later pull request,
  so the required case turns red as soon as the wave lands. In the same runs P7 (a)'s count and P7 (c) compare the
  tree with itself and cannot fail.
- **Evidence:** read, not run: no wave-3 instrument exists. Wave 2 met the same need with a fixed commit:
  `check-explain-waves.py:1529`, `BASE_COMMIT = "1b995b75"`, used by its "page unchanged" item.
- **What should happen:** name a fixed commit from before the wave for (a), (c) and (d), as wave 2 does; or state
  that (d) is observed once, on the pull request, and is not part of the required case.

### CL-4 — MINOR — (c) — caused by the fold
**P7 (a) and P7 (d) pull against each other for the backlog generator.**

- **Place:** P7 (a) lets the first-page tray cases move out of `gen-backlog-page.py` and counts the two files
  together. P7 (d) counts each script's mutation list alone.
- **Input:** cut K shares the first-page tray code through `brief-compose.py`.
- **What happens:** the entries bound to that code must leave `scripts/mutations/gen-backlog-page.json` with it (for
  example the entry "the seed remedy is dropped", whose edit is the retry line in `main`). (d) still demands that the
  list end longer than it began. A correct build must then add unrelated entries to reach a number.
- **What should happen:** (d) counts the two lists together where (a) counts the two suites together.

### CL-5 — MINOR — (c) — caused by the fold
**Q5a option C is described and priced against wave 2, not against option A.**

- **Place:** Q5a, column C, "As A, and 17 more components [F73]"; "C is 16.75 h at the next-project bar"; "NOT RUN
  with all 17 installed".
- **What is true:** F73's 17 are the components outside *wave 2*, and three of them are `check-anchors`,
  `check-features` and `gen-features-page`, which A already has. C is A and **14** more. The 16.75 h is the price of
  the runner's whole closure of 26, including wave-2 components already shipped. The 14 sum to **8.75 h** in the
  inventory.
- **Evidence run:** F73's command, its `outside:` lines less the three, and `next_project_hours` summed over the
  rest from `docs/marketplace/inventory.json`.
- **What should happen:** 14 components and 8.75 h, plus cut J's wiring (CL-1). The owner is otherwise shown nearly
  twice the added price. The recommendation may well stand.

### CL-6 — MINOR — (c) — caused by the fold
**The instrument's own mutation list is not named.**

- **Place:** the paragraph under the cuts table, and the Mutations line of §2: "the entries for the three cuts".
- **What happens:** the eight cases are added to `scripts/check-explain-waves.py`, which no cut edits. It has its own
  list, `scripts/mutations/check-explain-waves.json`, with 244 pinned entries. Wave 2's commit `1afaec4c3` changed
  the instrument, that list and the pin file together. The scope and the hours leave this out.
- **What should happen:** name the list in the Set line or the Mutations line, and say which line prices it.

## Round 1 findings

| r1 | Answered? |
|---|---|
| CL-1 Refresh in a new project | Yes, by the cell, P4 (d), F67 and Q5a. The way it was done caused CL-1 above; option C carries CL-5. |
| CL-2 mutation lists, pins, growth line | Yes for the cuts. CL-3, CL-4 and CL-6 are defects of the added text. |
| CL-3 F7's count | Yes. The row reproduces. |
| CL-4 page-root definition | Yes. F62, F11, F12 and F71 show what is cited. |
| CL-5 CI step | Yes, P1 (e). See CL-3 for what it does to P7. |
| CX-1 a second way to fail the composer | Not yet: see CL-2. |

## Held

- Every §3 row reproduces, F67 to F74 included.
- The hours add up: 1.5 + 3.5 + 2.5 = 7.5; 2.0 + 7.5 + 1.0 + 2.5 = 13.0; with 7.5 = 20.5; 18.5 + 2.0 = 20.5; Q3's
  12.5; Q4's 10.5 and 11.5. Right as sums; CL-1 and CL-6 say what they leave out.
- P1 (a) to (d): the three-component subset closes on a copy of the map [F2].
- P2 (e) can be met and can fail: the backlog generator, run with `--out` in a fresh world, wrote there and left the
  page root unmade.
- P4 (d): the page's Refresh script posts to `/regenerate` (`page_chrome.py:1029`), and the server's answer is F67's.
- The new definitions, the faulty-tree table's F74 cells and the F70 and F72 citations match their rows.
- Q3's and Q4's tables: the "Today" cells match their rows. I found no missing situation and no better option.
- The callers of `key_link` in `brief-compose.py` pass their own arguments; checking them is left to the plan, which
  can settle it.
- The boundary with the checkers spec: read as far as its scope and done items need; no contradiction found.

## Not checked

- The full suites of `regen-pages.py` and `explainer-serve.py`. For CL-1 I ran the one case's own text and the
  marker path, not the suite, because a full run may reach the network.
- P4 (a) to (c): the driver's library is not installed in this worktree [F8].
- Seven of the nine settings in P2 (d), which the spec marks NOT RUN.
- The full mutation sweep and `check-explain-waves.py --run`, which the brief excludes.
- Whether the argued hours are right as estimates.

VERDICT: NOT CONVERGED
