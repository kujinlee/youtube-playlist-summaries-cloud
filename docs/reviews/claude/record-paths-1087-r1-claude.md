Reviewed head: 1c1e5d043549cc9892d20e387f41a0a0bcad2387

# Record paths as data (backlog #1087), round 1, Claude half

Diff: `645a54922..1c1e5d043`. All runs on macOS.

## Findings

### CL-1 (MAJOR): the three single-file keys cannot see a target that walks `docs/`; before this change that target was selected, now it is left out with nothing said

- **Where:** `scripts/check-plan-code.py`, `DATA_PATHS` keys `docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md`, `docs/goal-threads.md`; `_data_literal_holders` (its file branch); the #1087 comment block.
- **Claim:** a new script that quotes the folder makes the declaration stale (D). The comment block restates one remaining bound for these keys: "a target ALREADY in the pin that starts reading does not move it".
- **What is true:** that holds for the four TREE keys only. A single-file key's pin holds quoters of the file's own path or name (plus the 58 unresolved closures). A target that reads the file through `(ROOT / 'docs').rglob('*.md')` is not in it.
- **Evidence:** I added one target to the real tree's sources, `for p in (ROOT / 'docs').rglob('*.md'): p.read_text()`, and ran `select_manifests` of both commits on one changed file, no key:

  | changed file | at 645a54922 | at 1c1e5d043 | new target selected now | `stale:` line |
  |---|---|---|---|---|
  | `docs/roadmap-to-launch.md` | full | 2 | no | none |
  | `docs/goal-threads.md` | 90, new target in | 5 | no | none |
  | `docs/marketplace/spend-log.md` | 80, new target in | 1 | no | none |

  The reader `check-canonical-source.py` is this kind of reader today, and it is absent from all three pins. So the pin already fails to see one of the readers it guards.
- **How it is reached:** one pull request adds a `docs/` walker as a target, or makes one of the targets outside the pin walk `docs/`. A later pull request that edits only the roadmap does not run it. The second form is not covered by the restated bound either, because that target is NOT already in the pin.
- **Why not a BLOCKER:** no reader is missing today (see A), it takes two pull requests, and the nightly sweep still runs that manifest. The same hole was accepted and written down for `docs/backlog.md` (#978, the bullet "a NEW target that walks `docs/`"). Here it is new for three files that rule 7 covered, and neither the #1087 comment nor the backlog row says so.
- **Fix:** give the three new file keys the directory holders as well (pin `DOCS_HOLDERS`, computed as for a TREE key), so any new quoter of `docs` makes them stale. Add the walker above as a case on a single-file key. If the hole is kept, state it in the #1087 comment and in the row's **Bounds**.

### CL-2 (MINOR): four figures in backlog row 1087 do not come out of `--plan-shards` at 645a54922

- **Where:** `docs/backlog.md` row 1087; the comment block's "a documents-only diff 93 of 126".
- **Evidence:** `--plan-shards` run on an export of 645a54922's `scripts/`:

  | statement | written | measured at 645a54922 |
  |---|---|---|
  | backlog, a plan, two reviews, the decision log, the roadmap | 93 manifests, 153,469 s | no key: FULL (`docs/roadmap-to-launch.md` is named by 67 of 124). With a key it varies: 89 to 96 manifests, 185,981 to 203,982 s over 6 keys |
  | `session-state.py` with the backlog | 60 manifests, 180,688 s | 59 manifests, 182,645 s, the same with and without a key, and the same at 1c1e5d043 |
  | the whole sweep | 212,779 s | 216,941 s (217,116 s at 1c1e5d043), from `check-sweep-growth.py` |

  153,469 s cannot be right for that diff: the decision log (`docs/reviews/decision-scheme/decision-log.jsonl`) alone selects 81 manifests, 184,903 s. The error understates the gain, so the conclusion stands.
- **Not affected:** 78 manifests, 120,733 s, 120 shards for one plan or one review; all the "after" figures; the 26% and 13% shares.
- **Fix:** re-run and replace the figures, and name the sample key, or say that the "before" is a full sweep without one.

### CL-3 (MINOR): "one review file selected 77 manifests before" is 78

- **Where:** the name of the real-tree #1087 case in `scripts/check-plan-code.py`, and the `expect` text of the mutation that names it in `scripts/mutations/check-plan-code.json`.
- **Evidence:** the case's own path, `docs/reviews/claude/2099-r1-claude.md`, selects 78 at 645a54922. The comment block and the backlog row also say 78. A new spec or ask selects 77.
- **Fix:** 77 becomes 78 in the case name and the `expect` text together.

### CL-4 (MINOR): the checker's own suite does depend on `docs/reviews/` in two shapes, and the comment says its outcome does not

- **Where:** the "NOT listed: this script" bullet in `scripts/check-plan-code.py`; "The checker itself is not a reader" in backlog row 1087.
- **Evidence:** `--self-test` in scratch copies of the staged tree:
  - a link to a folder added under it (`docs/reviews/zz-latest -> claude`): 737 of 738. The sampled-stage case got 16 kept files and wanted 14, since `sampled_root` follows the link and the case's `os.walk` does not.
  - a dangling link added (`docs/reviews/zz-gone.md`): 737 of 738, the #565 "regular file" case.
  - unchanged tree: 738 of 738. Also 738 with new files and a new folder added, and with `docs/asks`, `docs/superpowers`, the roadmap, the goal threads or the spend log deleted.
- **Why MINOR:** no such link exists in these folders today, and `ci.yml` runs this self-test on every pull request ("check-plan-code self-test"), so the failure is loud and not the silent one. Leaving the checker out of the lists is sound. Only the blanket sentence is wrong: replacing text could not show a dependence on file type.
- **Fix:** say "does not depend on their TEXT; a link under `docs/reviews/` reds it, and CI runs this self-test on every pull request".

## Held

- **A.** I audited independently with my own hook (opens, listings, existence checks, children included) in a staged tree. 124 of 126 suites completed, and the readers seen equal the declared lists for all seven keys. The non-Python child commands I listed name no record file. The only suite with a Linux-only branch that touches git listings is `check-review-recorded.py`, already a declared reader of reviews and specs.
- **B.** Leaving the checker out is sound, apart from the wording in CL-4.
- **C.** `docs/reviews`, `docs/reviewsx/a.md`, `docs/superpowers/plans.md`, `docs/superpowers/other/x.md`, `docs/asks.md`, `docs/marketplace/spend-log.md.bak` and `./docs/reviews/a.md` get no key. `docs/backlog.md` and a dated explainer page keep their own key. CI lists changes with `--name-only -z --no-renames`, so a deleted file and both sides of a rename are looked up by path like any other. A diff over all the keys selects the union.
- **D.** For the TREE keys, a new quoter of `docs` gives a `stale:` line, and the selection contained every declared reader without a key and under two keys. The single-file keys are CL-1.
- **E.** 8 record files x 10 other paths (a script, a helper, the harness, `package.json`, app code, a manifest, a memory file, a dated page, a migration, an untargeted module) x 2 orders x 3 key settings: the mixed selection always held the union of the parts.
- **F.** The entries for `docs/backlog.md` (66 holders) and `docs/explainers/` (124) equal those at 645a54922, readers and pins. All nine live pins equal the declared ones. The 58 of `NAMED_FILE_HOLDERS` are exactly the targets with an unresolved closure.
- **G.** `_quotes_dir` is a function of its two string arguments and both form the cache key.
- **H.** The changed ordinary-rule cases use `docs/reviews/` as an ordinary path, and `data={}` keeps that. The rule they name is still what decides them.
- **I.** The self-test passes 738 of 738. I applied the five new mutations and the #980 entry re-anchored in this diff to copies of the staged tree: each goes red through the case it names. Dropping the new log line, dropping a reader of asks, and letting a tree match win over an exact key also go red. `--anchors` binds all 10,959 entries. The growth row covers the predicted +175.0 s exactly (5 x 35.0 s). The diff re-anchors one existing mutation, not three.
- **J.** Reproduced: 14 manifests, 35,956 s, 71 shards; a plan 7, 19,297 s, 36; a review 8, 8,394 s, 16; 7,505 files; no merge of the last 120 on master touched `docs/memory/`. The `docs/dev-process.md` row is accurate.

## Not checked

- **A.** `batch-ci.py` never finished under the audit hook within my time limit (partial runs showed no record file). `check-plan-code.py` did not finish under it either; B covers it by perturbation. `check-stalled-work.py` finished with one failing case, a 3 s deadline case, on a loaded machine; it showed no record-file access. Nothing ran on Linux. I audited unmutated suites only, so a mutant that starts reading a record file would not show.
- **D/E.** Synthetic and real sources through `select_manifests`; no CI run.
- **I.** No mutation sweep ran. Only the mutations named above were applied, each under one hash seed.
- **J.** The totals over the last 60 merges, and the statement that no suite went red with the files it does not read deleted, were not re-measured.

VERDICT: NOT CONVERGED
