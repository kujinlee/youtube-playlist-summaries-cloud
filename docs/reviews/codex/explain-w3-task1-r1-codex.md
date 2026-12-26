<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:3680), `fetch_w3_mutations`**

Claim: `w3-mutations-grew` can turn MET after Tasks 2–4 add the required mutations.

Instead, it requires every named case to appear on an `ok` line. The `explainer-serve.py`, `regen-pages.py`, and `page_markup.py` suites print failures only, so their passing cases cannot enter `obs["ok"]`. The target remains red even if those suites pass and the required mutations kill. This is the suite-format issue identified in the review request; it is present in the current rule.

Fix: use an execution record that identifies each case actually run, including for suites that normally print only failures. Check that record against the manifest and retain the sweep’s separate mutant-kill observation.

The proposed replacement—exit 0, name in source, and no named failure—is insufficient: a case call can be in an unreachable branch or skipped in the ordinary run. The source still contains its name, and the suite can exit 0 without listing it as failed. Even a sweep can run a conditional case only in the mutant run, leaving the ordinary suite run unproven. Record execution in the shared normal run.

**CX-2 — BLOCKER — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:3591), `set_aside`**

Claim: `w3-home-page-unchanged` excludes only P7(c)’s named changes.

Instead, it collapses whitespace on *every line* before comparing pages. A local call returned equality for `<p>hello  world</p>` and `<p>hello world</p>`. The same normalization hides meaningful changes inside `pre`, scripts, styles, and attributes, none of which P7(c) excludes. A changed home page can therefore be MET.

Fix: compare the page contents without global whitespace normalization after removing only the specified fields. Add a regression case with a meaningful whitespace change outside an exclusion.

**CX-3 — BLOCKER — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:3370), `w3_links_rule`**

Claim: the first build checks that every backlog row retains its text as plain text.

Instead, `rows` is keyed by row number and the check only requires the bold title to occur in the fragment. A generator can omit the rest of a row’s text and still meet the target; repeated fragments with the same row number also overwrite each other in the reader. P5(a) requires each row’s text, not just its title.

Fix: derive the expected rendered text for each fixture row independently, compare the complete row and its multiplicity, and add a case that drops only a non-title part of a row.

**CX-4 — MAJOR — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:3011), `w3_child` and [run_child](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:246)**

Claim: a child that dies or prints nothing makes the fetch NOT RUN, with a failing exit.

Instead, both helpers return ordinary observations for these cases. In an isolated small run, `run_child` returned `(0, '')` for a silent child and `(-15, '')` for a child terminated by SIGTERM. Rules can classify those observations as ordinary NOT MET results; for a non-required target that is expected to be red, that can leave the overall run successful.

Fix: distinguish an unobservable child run from a completed negative observation at the fetch boundary. Treat signal termination and missing required output as NOT RUN, and test the resulting overall exit status for both required and non-required targets.

**CX-5 — MAJOR — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:3490), `input_texts` and `own_words`**

Claim: `w3-held-words` subtracts the text of each world’s tree and backlog as P6(g) specifies.

Instead, `input_texts` selects particular fields and cells and deliberately leaves out state, size, and status words. It also does not collect arbitrary prose from the input documents. Such input text can be retained as page-owned text and placed in the held list, so the list presented for human review is not the set P6(g) defines. The exclusions for format words are an additional decision; P6(g) says to subtract the input text without those exceptions.

Fix: define and test subtraction against the complete relevant input text, including prose and format values, while retaining longest-first, case-insensitive whole-word matching. Add cases where a status word and an input prose passage appear on the page.

**CX-6 — MAJOR — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:3011), `w3_child` timeout**

Claim: no world leaves a process behind.

Instead, `subprocess.run(..., timeout=...)` kills and waits for its immediate child on timeout; it does not own and terminate arbitrary descendants that child started. A generator that starts a long-lived child and then hangs can leave that descendant after the fetch reports NOT RUN. The same concern applies to `run_child`. I did not run a descendant-leak prototype.

Fix: start these children in an owned process group or equivalent tracked process tree, terminate and reap that owned work on timeout, and test with a child that starts a descendant and hangs.

## Held

- **A:** The closure rule compares the map’s component IDs to an independently written list, including duplicates. The template rule reads the three named declarations. These observations alone do not establish every target; CX-2 and CX-3 refute two of them.
- **B:** The exact refusal command is executable by the fixture’s added `cp` allowance. The fourth and fifth link builds run after `goals.html` is removed, which exercises Task 4’s specified unrestricted `--out` and `--fragment-only` behavior. CX-1 prevents the mutation target from becoming MET with the current suite output.
- **C:** The port finder explicitly rejects 7391; world construction puts `HOME` inside its temporary world. The server helper has claimed-server teardown. CX-4 and CX-6 limit the broader child-failure and cleanup claims.
- **D:** `WAVE3_BASE` is the requested full commit hash. CX-2 refutes the exclusion claim.
- **E:** The five IDs in the CI command match `WAVE3_REQUIRED`. The expected command is built from that constant and checked by `pin_red`; unknown required IDs are refused, and the existing ratchet detects an unrequired MET target.
- **F:** The `serve_and_drive` default remains `PAGE_SLUG`, preserving the existing callers’ page choice. The renamed wave-registration case now includes wave 3 while retaining the unknown-wave refusal check.
- **G:** The eight new manifest entries each identify one P1–P8 rule mutation and its corresponding named case. The growth row records eight mutations at the stated 240-second price. This does not prove the sweep result or every case’s red-first history.
- **H:** The warning prefix and required phrase are stricter than P8’s wording; the exact copy command is stricter than P3’s wording. I did not find a contradiction with the specified Task 2–6 interfaces or backlog #1077 in those two choices. CX-5 addresses the format-word exclusion.

## Not checked

- **A:** I did not construct a separate counterexample tree for every one of the 18 targets, or prove that every remaining observation is made on the same built page.
- **B:** I did not run the prohibited wave command or build Tasks 2–6. I did not verify all 13 current red results or independently measure the six base suite counts.
- **C:** I did not exercise a live server, the tray driver, timeout descendants, or every world teardown path. No connection to port 7391 was made.
- **D:** I did not rerun all six suites at the base commit. The pinned hash was inspected directly.
- **E:** I did not execute the complete CI step or mutate every required-ID path.
- **F:** I did not run the full wave 1 or wave 2 acceptance checks.
- **G:** I did not run the mutation sweep, verify each mutant’s kill, or measure the sweep budget or CI step duration.
- **H:** I did not establish that every possible valid refusal or warning formulation would be accepted; the current rules require the particular forms described above.

## Loosening answers
LOOSENING-CHECK 95401cfe3864: not a loosening
LOOSENING-CHECK 6173ce8611ea: not a loosening
VERDICT: NOT CONVERGED
