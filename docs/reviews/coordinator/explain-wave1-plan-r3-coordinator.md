# Round 3 — `explain-wave1-plan` — coordinator — NOT CONVERGED (Claude); Phase 6 convened; folded

Subject: `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at `938a14d7` (reviewed head), folded on
branch `explain-wave1-plan` from `2bd869b9`. The approved spec is
`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`.

REVIEW GAP: codex — alternation

The one half that ran:
- Claude: `docs/reviews/claude/explain-wave1-plan-r3-claude.md`. 0 BLOCKER, 3 MAJOR, 1 NIT. NOT CONVERGED.

Round 3 runs one half (`docs/review-method.md`, *Round topology*). `fix_induced` below is as round 3 stated it.

```yaml
round: 3
fixes_nontrivial: true
subject: explain-wave1-plan
halves:
  claude: ran
  codex: gap
findings:
  - {id: F1, severity: High, aim: deliverable, fix_induced: true, component: acceptance-run, disposition: fixed}
  - {id: F2, severity: High, aim: deliverable, fix_induced: false, component: acceptance-run, disposition: fixed}
  - {id: F3, severity: High, aim: instrument, fix_induced: true, component: per-task-footer, disposition: fixed}
  - {id: F4, severity: Low, aim: instrument, fix_induced: true, component: acceptance-run, disposition: fixed}
```

**Counts.** 4 findings: **0 BLOCKER, 3 MAJOR, 1 NIT.** All 4 are fixed. One half of F2 is rejected (below).
None is filed.

## Thrashing: armed, and answered

Rounds 2 and 3 both carry findings caused by the previous round's fold, in `acceptance-run` and in
`per-task-footer`. The arming condition of `docs/dev-process.md` is met in both. The Phase 6 review is
**`docs/reviews/coordinator/architecture-review-2026-11-29-w1plan-acceptance-run.md`**. This fold applies its
design and does not patch the seam a third time.

**Thrashing or prose floor?** Thrashing. Per finding: F1 is a behaviour of `read_audit` that a probe reproduces
(a live forked server, no entry). F2 is a count of real opens. F3 is an rc 2 from `codex-review.py`. F4 is a
suite case with no world to run in. None is wording.

**The design the review chose.**
- `acceptance-run`: option (a), narrowed. Step 7 judges `RunRecord.opened` only, through the imported
  `foreign_paths(opened, base_prefix, world.root)` with one named exemption, `os.devnull`. The acceptance
  command finds a surviving server itself, from outside the world. No `unobservable` entry is judged; every one
  is printed. `mkt_isolate.py` is unchanged.
- `per-task-footer`: every review id is run through `review_identity` and `parse` in a block the plan carries.
  The behaviours-table review is a one-half subject whose gap line the coordinator writes.

## Findings

| Id | Sev | Finding | Verified | Disposition |
|---|---|---|---|---|
| F1 | MAJOR | Behaviour 9, its mutation, step 7 and FAILS IF depend on an `outlived the record` entry that the library never emits for a forked child | **Held.** Through the real `run_isolated` and the real server: the server was alive and its port answered after the record, and `unobservable` held no such entry | **Fixed.** No step judges that entry. After `drive.py`'s record ends, the command checks the pid from `drive.py`'s JSON line (`os.kill(pid, 0)`) and the port, from outside. Behaviour 9 now expects step 4 NOT MET from that check alone, with a `drive.py` that lies about its wait. Mutation: the outside check dropped |
| F2 | MAJOR | Step 7 counts stdlib reads, so the live run cannot pass; `mime.types` needs a decision | **The stdlib half held** (115 opens in the server's record, 94 outside the world). **The `mime.types` half is false for the real server**: `explainer-serve.py` never calls `mimetypes`, and after `foreign_paths` the only path left in the server's record and in all six suites' records is `/dev/null`. Round 3 measured a hand-built child that imported `mimetypes` | **Stdlib half fixed**: step 7 is `foreign_paths` imported, with `base_prefix` read from the world's own Python; new behaviour 11 (a site-packages path under the prefix is NOT MET; `/etc/hosts` is NOT MET). **`mime.types` half REJECTED**, with the measurement. The one real residue, `os.devnull`, is exempted by name; any other system path is a failure naming the path |
| F3 | MAJOR | The footer's id `explain-w1-task<N>-behaviours-codex` is refused by the wrapper; the corrected id needs a `REVIEW GAP` line the footer does not place | **Held.** `review_identity` returns `(None, "CANNOT RUN …")`. With `-r1-`, a Codex-only half makes `check-review-rounds.py` exit 1 on a copy; a coordinator file with the gap line clears it | **Fixed.** Id `explain-w1-task<N>-behaviours-r1-codex`; the gap line and the dispositions go in `docs/reviews/coordinator/explain-w1-task<N>-behaviours-r1-coordinator.md` (Codex writes no file, so the line cannot live in its half). The plan carries a block that asserts every footer id through both scripts |
| F4 | NIT | Behaviours 7 and 8 name "the live run" as a suite input | **Held** | **Fixed.** `acceptance(tree, world_dir, port, iso=mkt_isolate)` is one function with two named worlds: the **stub world** (a stand-in `iso` that counts calls and returns canned records) and the **small world** (the real library over a fixture tree with a forking fixture server). Every behaviour row names its world |

## What Phase 6 found that no round had

Both are defects of earlier folds, found by measurement, and fixed in this fold. They are not round-3 findings and
are not in the header above.

| Id | Finding | Measured | Fixed by |
|---|---|---|---|
| P-A | Round 2's fold made any `earlier:` entry NOT MET. Three of the six real suites emit one by themselves | `fixture_git.py`, `explainer-serve.py` and `ask_answerer.py` start child Pythons with an env that drops the run token; each suite's record held ONE pid | no `unobservable` entry is judged; new behaviour 12 (the entries are printed, rc unchanged); the bound is stated in Task 11 |
| P-B | The plan passes an unnamed `allow` to `build_world` | with `python3` and `git`, three suites fail in a world for a missing program; with eight names all six exit 0 | `ALLOW` is a named constant of eight programs, re-measured by the executor on the wave-1 tree |

**A lead, not filed here:** the reads of a suite's child Pythons are in the audit log under no token and are
judged by nothing. Closing that needs a change to `mkt_isolate` (the review's option (c)). The coordinator of the
session decides whether it becomes a backlog row.

## Also changed in this commit

- `explain-wave1-plan-r1-coordinator.md` (C7, m1) and `explain-wave1-plan-r2-coordinator.md` (C3, C5): `aim` was
  `process` or `test`. `check-review-decision.py` accepts `deliverable` or `instrument` only, and answered CANNOT
  RUN for this subject. The four values are now `instrument`. Nothing else in those files changed.
- `docs/reviews/decision-scheme/decision-log.jsonl`: two rows for this subject. `check-decision-scheme.py` failed
  it (2+ rounds, no row). One row records rounds 1–2 as an accrete bet that lost; one records this redesign and
  its bet for round 4.

## The plan's code, re-run

All five fenced blocks were extracted from the folded plan and run on a `git archive` copy of `2bd869b9`
(`git init`, `git add -A`), Python 3.14.4, macOS.
- Both JSON blocks parse.
- The closure algorithm: `skill-explain-topic` 22; `explainer-serve`, `gen-features-page`, `regen-pages` 20;
  `brief-compose` 3.
- The footer-ids block: `footer ids: ok`, rc 0.
- The Task 11 premise block: `task 11 premises: ok`, rc 0. It runs the real server in a real world and kills it.

**Not run:** the acceptance command (it does not exist yet); anything on Linux.

## Round 4

Round 4 is Codex's (alternation), and the round cap applies from it: a finding is FILED unless it is a BLOCKER
(`docs/review-method.md` §0 Q4c). The bet for round 4 is in the decision log.
