Reviewed head: 9f64d4db23a8fe70901271409dcd8b342860e396

# Explain wave 3, Task 2 (cut J): first review, Claude half

Change: `git diff 4d0947b61..9f64d4db2`. All runs used copies of the tree in one temporary folder, with HOME inside it.
No BLOCKER and no MAJOR within Task 2's scope; three MINOR. One already filed defect is worse than its row says: see
"Known, but worse than filed".

## Findings

### CL-1 — MINOR — `scripts/gen-features-page.py`, `main`: a refused build can leave an empty page folder

- **Claim:** the comment at line 2550 says the folder is "made only now, so a refused build leaves no folder behind".
- **What is true:** `page_chrome.assert_wired(fragment, ...)`, the last check that can refuse the page, runs AFTER the
  `mkdir` on the build path. `gen-backlog-page.py` runs it before (line 5815, `mkdir` at 5823).
- **Evidence:** a copy whose `assert_wired` raises, with the project's own root missing. Both generators end with exit 1 and
  the same message; backlog makes nothing, features makes `docs/explainers`. An ordinary refusal (G7) makes nothing.
- **Reach:** only a code fault in the page's wiring triggers it.
- **Fix:** move `assert_wired` above the `mkdir`. A case with a failing wiring check and a missing root would hold it.

### CL-2 — MINOR — `scripts/sweep-costs.json`: the price's recorded source describes the old price

- **Claim:** `gen-features-page.py` costs 4.8 s a run (control, re-control, mutation), `samples: 1`.
- **What is true:** the file's `sources` note for this script (line 35) still says "PR #787 ... control 2.1 s, 100
  consecutive mutants, median gap 2.05 s". The diff changes the four numbers and not the note, so the table attributes
  4.8 s to a CI timing that measured 2.05 s. Nothing in the table says 4.8 is a scaled local estimate.
- **Why it matters:** `sweep-costs.py --keep` carries the row forward together with that note.
- **Fix:** rewrite the note with the local timings, the scaling and the reason (both generators run as children).

### CL-3 — MINOR — `scripts/bootstrap-explainers.sh`, header comment: says the root is fixed under home

- **Claim (line 11):** "`scripts/explainer-serve.py` hardcodes `Path.home()/"explainers"` as its root, and every generator
  writes there."
- **What is true:** the server reads its root through `served_root`, and with `EXPLAINER_SERVE_ROOT` set neither the backlog
  page nor, since this change, the features page is written there. The sentence was already false before this task.
- **Fix:** say it is the default when `EXPLAINER_SERVE_ROOT` is unset.

## Known, but worse than filed (backlog row 1077, rule 3, assigned to Task 3)

A RELATIVE root passes the generator's own check against the current folder, but the composer runs with `cwd=ROOT` and
resolves it again there. The row does not state the consequences, which I ran:

| Run from | Root | Features build | Backlog build |
|---|---|---|---|
| a subfolder, or outside the tree | relative, present | exit 1, "names no directory" | exit 0 |
| another project that also has `docs/explainers` | `docs/explainers` | exit 1, but the page IS written, into the generator's own project | exit 0, right folder |
| the same, with an older `features.html` already there | `docs/explainers` | **exit 0, "wrote docs/explainers/features.html"; that file is still the old one, the new page is in the generator's own project** | exit 0, right folder |

The last row is a page in the wrong place reported as success. By the brief's scale it would be a BLOCKER if Task 2 claimed
this setting. I do not count it against Task 2: the nine settings of P2 (d) do not include it, and the fix is assigned to
Task 3. The filed fix (make the root and output absolute before the composer runs) covers all three rows. Two requests:
K13 should include the two-project input with an old page present, and wave 3 should not ship without rule 3. Making
`out` and the root absolute here instead would be a small change.

## Held

- **A.** With a root set, home stayed empty after: a build, `--print-out`, `--fragment-only`, `--out`, a build with
  `docs/features.md` missing (exit 2), a build with the composer missing (exit 1), and a failed-build marker from
  `mark_pages`, which landed beside the page in the root.
- **B.** `--print-out` matched `gen-backlog-page.py` (path with the name exchanged, exit code, refusal text, nothing
  created) at 20 settings: the nine, plus empty, trailing slash, relative (own missing, own present, from a subfolder, from
  outside), read-only, dangling link, own path a file, tilde, and a space. Wherever a path was accepted,
  `generated_page("features")` named the same file; for a relative root the spelling differs, as it does for backlog.
  Seeded builds agreed for absolute roots; refused settings exited 2 and made nothing; read-only failed in both.
- **C.** The generator resolves its root in `default_out()`, at run time, through `served_root`. I found no other code
  reading the old constant or home path for this page; the features hook goes through `regen-pages.py`. Prose: CL-3.
- **D.** The builder's report is right: a missing root with no seed page ends with exit 1 and an empty folder. This
  contradicts neither the plan nor P2 as planned. The plan gives the build half to K13 ("without the seed retry a build in
  a missing root cannot succeed") and says the folder "stays, empty, if the build failed after making it".
  `gen-backlog-page.py` also makes its folder after rendering and before composing. Task 3 can build on it.
- **E.** Root unset: the page and its fragment from the old and the new generator, on one tree and one home, had an empty
  `diff` and the same location.
- **F.** `explainer-serve.py` 574/574 with 574 `ok` lines and no duplicate name; `regen-pages.py` 172/172 with 172. With one
  failing case each printed `[FAIL]` and one `ok` line fewer (573, 171), and the tally followed.
  `check-selftest-counts.py --only` on the three suites passed.
- **G.** All seven new mutations go red, each through the case it names. Cases the builder never saw red:
  - J4 goes red when `--out` is ignored, and when `--fragment-only` also composes. Worth having.
  - J7 goes red when the unset default is another file under home. Its name claims the place, and equality with a run told
    that path; it does not claim equality with the page BEFORE the change, and cannot show it. E above does.
  - J2's two comparison checks go red when the "differ" clause, the "made a folder" clause or the path check is removed.
  - One mutant of mine survives: making the `mkdir` unconditional, so that `--out` also makes its folder. No case name
    claims that behaviour.
- **H.** The three notes in `regen-pages.py` and the comment above `SERVED_ROOT_PAGES` are true. The edge count 487 passes
  in `check-shipping-sets.py --self-test` (241/241). The 402 s row states the re-price and `check-sweep-growth.py` accepts
  it; about 278 s of it is the re-price of the existing runs. Docstring case counts match (rule 5).

## Not checked

- The 519 older mutations, `check-explain-waves.py --wave 3 --run`, and any real CI timing of the 4.8 s estimate.
- B: builds at a tilde, a space or a trailing-slash root were not run separately; only `--print-out` was.
- C: a text search, not a trace of every command that could build a path at run time.
- F: `merge_shards` and the split self-test were read, not driven with a failing shard.
- H: which two edges raised 485 to 487 was inferred from the code and the passing pin, not listed one by one.
- Nothing was run against port 7391, GitHub or the network.

VERDICT: CONVERGED
