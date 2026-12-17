Reviewed head: a1b455af7a6621698e242488779345d221585774

# sweep-data-exempt (backlog #978) — round 1, CLAUDE half

Reviewed: `git diff origin/master...HEAD` at a1b455af7, worktree `.claude/worktrees/sweep-data-exempt`.
Code only (`scripts/check-plan-code.py`, `scripts/mutations/check-plan-code.json`, `expected_mutations.py`,
`sweep-growth.jsonl`); the explainer page was not reviewed.

## What I ran

| Check | Result |
|---|---|
| `python3 scripts/check-plan-code.py --self-test` | rc=0, 675/675, 57 s |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves once — 118 manifests, 9336 entries |
| A probe calling `select_manifests` on the real tree (`sweep_sources` + `module_sources`) | outputs quoted in the findings below |
| **Independent re-measure of the declared readers.** I exported HEAD with `git archive` into the scratchpad and ran every target's `--self-test` except the harness. A `sitecustomize` audit hook was on `PYTHONPATH`, so child Pythons were covered too, and it logged every open of a `*backlog.md`. I then ran them all again with `docs/backlog.md` replaced by a sentinel and `.git` removed, as in the staged tree. | Targets that opened the LIVE file: exactly check-canonical-source, check-features, check-page-types, gen-backlog-page and gen-features-page. backlog_status, batch-ci, check-reference-namespace, goal-tree, mkt_seed_repo and regen-pages opened only fixture copies in temp directories. Under the sentinel, these flipped to rc=1: check-features, check-page-types, gen-backlog-page and gen-features-page. check-publishability and check-shipping-sets also flipped, but they fail without `.git` even with the original backlog (`git ls-files … exited 128`), so that is a no-git artefact, not a reader. **The declaration reproduces.** Bound: batch-ci timed out at 250 s under 8-way load in the sentinel run (its first run opened only fixture copies). The hook sees Python `open` only: a non-Python subprocess read (`cp`, `grep`) is invisible to it and to the author's audit alike. The sentinel run covers that class for outcome flips. |

## Findings

### MEDIUM-1 — Under a sample key, the stale fallback can select NONE of the declared readers. The case that claims "fails SAFE" passes only because it runs without a key, and CI always passes one.

`scripts/check-plan-code.py:643` promises that a stale declaration "selects MORE, never fewer". The case at
`scripts/check-plan-code.py:9572` ("a STALE declaration fails SAFE and LOUD") checks that only with
`key=None`. On a pull request, CI always passes `--sample-key` (the head SHA, `ci.yml:1780`). Under a key, the
stale path goes to rule 7's SHARED branch at `:926`, and that branch is now SAMPLED. `hit` is empty
(backlog.md is neither a target nor a manifest), so the selection is the bare 20% random sample. The declared
readers, the targets most likely to be broken by the edit, are not unioned in.

Input: the real tree plus one new target `scripts/check-newholder.py` containing `X='backlog.md'`, and diff
`["docs/backlog.md"]`.

| key | selected | declared readers kept |
|---|---|---|
| none | None (WHOLE) | 5 of 5 |
| `…00` | 24 | 2 of 5 |
| `…03` | 24 | **0 of 5** |
| `…01`, `…04`, `…05`, `…06` | 24 | 1 of 5 |

- Observed: a stale declaration under a key sweeps fewer of the files known to read backlog.md than the fresh
  declaration does (5).
- Expected, per the comment: more, never fewer.

Mitigation, which is why this is not HIGH: the real-tree case "the DATA declaration of docs/backlog.md is current"
goes red on the same PR. `check-plan-code self-test` runs on every CI push (`ci.yml:1142`), so a stale tree
cannot merge green, and the nightly FULL sweep is a second backstop. Escape from both: none found.

Fix: in the stale branch, `picked.setdefault(t, []).append(path)` for every declared reader that is still a
target, then fall through. Add a keyed variant to the stale case, with a mutant that drops the union.

### LOW-1 — The staleness pin tracks quoted literals, not readers. Its stated BOUND names one of several blind spots, and repairing it is unchecked.

`scripts/check-plan-code.py:645` says a NEW target that walks `docs/` is the blind spot. There are more, and
each leaves the pin equal while the declaration goes wrong:

- **An existing holder starts reading the live file.** 14 of the 19 pinned holders already quote the name and are
  not readers (backlog_status, batch-ci, check-docs, goal-tree and others). If any of them gains a self-test case
  that opens the live file, the holders do not change, so the pin does not change.
- **A non-target module quotes the name.** `_data_literal_holders` is computed over `readers` (targets) only,
  never `mods`, so a non-target library that quotes the name is not counted. Today there are none (measured:
  `[]`).
- **A path built without a quoted literal.** A path built by an f-string (`f"{d}/backlog.md"`) is not counted.

When the pin does fire, the red says "re-measure", but the audit instrument is not committed (no script in the
diff performs the open audit). The cheapest way back to green is to paste the new holder set into the pin, and
nothing checks that the readers were actually re-measured.

The nightly FULL sweep backstops all of these, so this is a bound to state, not a hole. Fix: widen the BOUND
comment to list these blind spots, and commit the audit as a `--measure-data` mode or a scratch script cited by
path.

### LOW-2 — The batch-ci docstring is now false, and backlog-only members are attributed more narrowly

`scripts/batch-ci.py:713` says "MEASURED 2026-11-07: a `docs/backlog.md` edit reaches 64 of 89 targets … so most
failures BISECT". `reached()` calls `select_manifests` with no key, so it now gets the DATA answer: 5 targets.
Consequence: when a backlog edit breaks a target outside the declaration (the LOW-1 blind spots), batch-ci ejects
the member that touched that target's code, an innocent one, instead of bisecting. This is the same class the
docstring already accepts for `_walks_dir`, but the stated measurement should be updated.

### LOW-3 — Under a key, a sampled run's log names only the FIRST sampled path

`scripts/check-plan-code.py:959`: `whys[0]` plus "(and N more path(s) sampled)". A path sampled because it is
unplaceable or SHARED selects no target of its own, so it never appears in a per-target line either. The
log never says which other path(s) were sampled or why. The PR's own case pins this:

- Input: `["package.json", "supabase/x.sql"]` under `_SK1`.
- The log reads `sampled: package.json changes what is installed under a staged root (and 1 more path(s) sampled)`.
- `supabase/x.sql` is not named anywhere in it.

Fix: emit one `  sampled: <why>` line per entry of `whys[1:]`.

### LOW-4 — The rule-3 comment still says "a FULL from one of those stays FULL"

`scripts/check-plan-code.py:583` still describes rules 4–8 as forcing FULL beside a harness change. The ⟳ #978
note below it overrides this for 4, 7-SHARED and 8 under a key, but a reader of rule 3 alone gets the old
answer. Reword it to "(rule 6's no-target manifest stays FULL)".

## Checked and found sound

- **DATA path mixed with code paths.** The code's ordinary selection is unioned with the readers, and two code
  paths are witnessed.
- **DATA path with the harness.** The sample plus the readers.
- **DATA path with a FULL trigger (no key).** FULL, with the `data:`/`stale:` note carried.
- **Rename or delete of backlog.md.** `ci.yml` diffs with `--no-renames`, so it arrives as D plus A. The D side
  selects the 5 readers, whose controls go red; the A side takes the ordinary rules (real tree: 73 selected).
- **A reader that is itself changed.** For example `gen-backlog-page.py`, which is SHARED by its own name
  (61 of 116): FULL with no key, sampled under one. That is pre-existing behaviour and not loosened by this diff.
- **Events.** Non-PR events and an empty key stay WHOLE. A manifest with no target stays FULL under a key.
- **Mutants.** I read all 15. Each edits one logic site and names a case whose input exercises it. None is
  equivalent by inspection. `--anchors` shows each anchor resolves once. Missing: a mutant for the MEDIUM-1 union
  once it exists.
- **Fail-open handlers.** None were added. The new code has no `try`.

VERDICT: NOT CONVERGED
