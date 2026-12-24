Reviewed head: f9e81439b84585c0d4762e2a8480ad763570d559

# Round 1, Claude half: explain-plugin wave 3, the page

Subject: `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md` ("the spec"). The companion
`2026-12-24-explain-plugin-wave-3-checkers-design.md` was read for the boundary only.

Kinds: (a) untrue present-behaviour sentence outside §3; (b) facts row that does not reproduce; (c) something else.

**Rows: 49 of 49 ran. 48 reproduce, 1 does not (F7, one count).** None was unable to run. Clock times, commit
ids and the checksum value of F37 differ by nature and are counted as reproducing.

## Findings

### CL-1 · MAJOR · (c) · Refresh is promised in a new project, cannot work there, and no item looks

- **Place:** the cuts table, row J, column "After this spec is built" (line 33): "the server's Refresh knows the
  page". The table's subject is "In a new project"; its Files cell lists `regen-pages.py`.
- **Input:** a world built by the spec's `mkworld.py`, the features page in its page root, the wave-1 server started
  in the world on a spare port with a scratch `HOME`; then
  `POST /regenerate` with `{"page": "features"}`, which is what the page's own Refresh button sends.
- **What happens:** `GET /features` answers 200. The POST answers **400**, `no page runner is registered — nothing is
  rebuildable in this install.` The button (`↻`) is on the page the reader gets.
- **Why the cuts do not change it:** `scripts/regen-pages.py` belongs to the components `regen-pages` and
  `hook-regen-pages`. Neither is in the wave-3 subset (wave 2's eleven and the three), so the file is not in the
  world, `PAGE_RUNNER` stays `None`, and `explainer-serve.py:_regenerate` refuses before it looks at the page name.
  Cut J's edit to the server's list of pages has an effect only in this repository.
- **No item can go red for it:** P1 to P8 never press Refresh. All eight pass while the promise is missing.
- **What should happen:** either the cell says Refresh is this repository's only, and the "Not claimed" list says a
  new project's Refresh button answers 400 until the runner ships; or the runner is in the subset, priced, with an
  item that presses Refresh. §5's "how the server's Refresh reaches the failure mark" does not cover this: it
  assumes a Refresh that runs. Adding components changes Q5a's answer, so the second choice is the owner's.

### CL-2 · MAJOR · (c) · Cuts J, K and M need mutation-list changes that no cut names

- **Place:** the Files column, lines 33 to 35; §5 (lines 330 to 332).
- **Input:** the mutation lists of the files the cuts edit, against what the cuts change.
- **What happens:** `scripts/mutations/gen-backlog-page.json` holds an entry whose edit is the seed-retry line
  `composed = _compose(frag_path, out, "--source", str(seed))`, and one on the `_seed_names` stub. P7 (a) says that code's cases may
  move to the file cut K shares it through; when they move, both entries lose their place. `expected_mutations.py` pins
  a count for each script (gen-features-page 101, gen-backlog-page 148), and `ci.yml`'s step "check-plan-code anchors
  (every manifest)" is red on an unbound entry. New cases with their own mutations also need a row in
  `scripts/sweep-growth.jsonl`.
- **Evidence it is needed:** wave 2 did this same work for the backlog page in commit `1afaec4c3`. It changed ten
  files, among them `gen-backlog-page.json`, `check-explain-waves.json`, `expected_mutations.py` and
  `sweep-growth.jsonl`. The spec names none, §5 does not carry them, and a search of the spec for "mutation" finds
  nothing. The companion names the lists for its own cuts L and N.
- **What should happen:** the Files cells name the mutation lists, as the companion's do, and §2's hours are stated
  to include them. No owner decision is needed. CI would catch a forgotten entry, so nothing ships broken; the
  defect is that the cuts and their price leave the work out.

### CL-3 · MINOR · (b) · F7 prints 90 headers, the row says 89

- **Input:** the F7 command at the reviewed head.
- **What happens:** the output is as written except `90 headers` for `89 headers`. Both checkers exit 0, so P7 (b)'s
  "holds" stands.
- **Cause:** `git diff --stat 8f77bff09 HEAD` shows one added file, the checkers spec, which carries an Anchor
  header. The row was not re-run at `8f77bff09`.
- **What should happen:** nothing now beyond knowing it; §2 already has the rows re-run on `master`. The count moves
  whenever a spec lands, so it is best cut from the row.

### CL-4 · MINOR · (c) · "Every page" is not written to the page root after this wave

- **Place:** "Page root", line 21: "after this wave, the one folder every page is written to and served from".
- **What happens:** `gen-goals-page.py:111` and `goal-tree.py:152` hold
  `DEFAULT_OUT = pathlib.Path.home() / "explainers" / …` whatever the variable says, and no cut touches them (wave 4).
- **Why it matters:** cut M decides links by "that page's file is in the page root". Where the variable is set and
  the goals pages were built, they are in `~/explainers`, so the features page shows plain words and the run says it
  did not link to them. Only this repository, run with the variable set, can be there before wave 4. P7 (c) runs with
  it unset.
- **What should happen:** the definition says "the backlog and features pages", and the bound on M names this case.

### CL-5 · MINOR · (c) · Nothing says the eight items are run again after the acceptance run

- **Place:** P1 (c), §2 "Set", §4 risk 1.
- **What happens:** the only CI step the spec asks for is the closure command. Waves 1 and 2 each also have a step
  that runs their targets (`check-explain-waves.py --wave 1 --run --require …` and `--wave 2 --run --require …`). Risk 1
  answers template rot with "the instrument builds from the templates on every run", which protects nothing if no
  step runs it. An edit to `gen-features-page.py` after the wave could break the first build in a new project with
  CI green.
- **What should happen:** the spec names a `--wave 3 --run --require` step, or says there is none and drops the
  answer to risk 1.

## Held

Each was tried and not refuted.

- **Facts.** 48 rows as above. `git diff --stat 8f77bff09 HEAD` touches only the two spec files, so the rows' subject
  has not moved.
- **Citations.** Every cited row read against the sentence citing it, in the plain-words section, the cuts and fault
  tables, the "Before" lines, §2, §4 and Q3 to Q5a. No untrue present-behaviour sentence was found. In the fault table
  the last row, a well-formed `done:` line, is a fault only for want of a thread record; F56 shows that.
- **P5.** Today's page in a world, with one commit whose subject ends `(#7)`, holds only `/backlog-table#…`, `/goals#…`,
  `/goal-tree#…`, `/features#…` and `#…` links; the commit's number is plain text. No link is empty or `None`.
- **P6.** Besides the `built` paragraph, the self-test sentence and the legend line, no visible text about this
  repository was found on the page of a world.
- **P2 (d).** The composer decides its root by the current folder and the features generator runs it from the
  repository's top, unlike the backlog generator. Making the nine settings agree needs only files cut J and K name.
- **P8 (c)** can still be set up after cut J: the composer never lifts a tray from the page it is about to write.
- **P1 and the subset.** A copy of the map with the subset closes with `0 gaps`. With the template declared and the
  file absent, the check prints `REFUSED: … does not exist`, so P1 (a) does go red if the declaration outruns the file.
- **Waves 1 and 2.** No P item asks that they still hold though cut K edits wave 2's generator; the two CI steps named in
  CL-5 do.
- **Owner questions.** Each "Today" cell matches its row. No missing situation or plainly better option was found.
- **The two documents.** No observation is claimed by both. C4 (d) re-runs the page's eight items after cut N edits the
  generator. Both build orders can be carried out: only cut L is free of the page, and the companion says so.
- **Hours.** 2.0 + 3.5 + 2.5 = 8.0; 1.5 + 8.0 + 2.5 = 12.0; with 6.5, 18.5; the option totals 11.5, 9.5 and 10.5 follow.

## Not checked

- That the template with `scripts/features-template.md` on disk also closes: the file does not exist, and none was
  put in the tree. Only the refusal was observed.
- The seven settings of P2 (d) the spec marks NOT RUN, and the suites of `explainer-serve.py` and `regen-pages.py`.
- The tray in a driver or a browser (jsdom is not installed in the worktree).
- F7 at `8f77bff09` itself.
- The three-page state of this repository's own features page (P7 (c)): the owner's pages were not touched.

VERDICT: NOT CONVERGED
