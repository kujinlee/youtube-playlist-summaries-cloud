# Architecture review (Phase 6) — explain wave-1 plan: the acceptance run (Task 11) and the per-task footer

- **Subject:** `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at `2bd869b9`: Task 11 (*The acceptance
  run*) and *The standard per-task footer*. The library Task 11 drives: `scripts/mkt_isolate.py` (`run_isolated`,
  `read_audit`, `foreign_paths`, `boundary`, `SITECUSTOMIZE`). The server: `scripts/explainer-serve.py` (`start`,
  `detach_streams`). The filing grammar: `scripts/codex-review.py` (`review_identity`) and
  `scripts/check-review-rounds.py` (`parse`, `GAP`, `audit`).
- **Armed by:** THRASHING, in two components. `acceptance-run`: round 2's C1 and C2 came from round 1's C1 fold,
  and round 3's F1 and F4 came from round 2's fold. `per-task-footer`: round 2's C5 came from round 1's C7 fold,
  and round 3's F3 came from round 2's C5 fold (`explain-wave1-plan-r{1,2}-coordinator.md`,
  `docs/reviews/claude/explain-wave1-plan-r3-claude.md`).
- **Read first:** `CONTEXT.md`, `docs/adr/` (0001–0016: none names `mkt_isolate`, the audit record or the review
  filing grammar, so no ADR constrains this choice), `docs/review-method.md` (*The arming condition — full
  account*), the two coordinator round documents, the four review halves, spec §6, and the code named above.
- **Changed by this review:** this file. The fold that follows it (`explain-wave1-plan-r3-coordinator.md`) changes
  the plan. No code changed. `mkt_isolate.py` is unchanged.
- **Tagging:** **[M]** = measured by me (a command run, or code quoted by symbol). **[I]** = inferred.
- **Baseline [M]:** `git archive 2bd869b9` into the session scratch directory, `git init` + `git add -A`. Python
  3.14.4 (`/usr/local/bin/python3`), macOS. Nothing on GitHub was read. Nothing ran in the worktree, the main
  checkout or `~/explainers`. Every port was one the probe found free, never 7391.
- **Instruments:** five probes on the copy, each through the real `mkt_isolate` imported as a library.
  - `probe1.py`: a world, the real `explainer-serve.py`, and a `drive.py` inside the world. Three records: A (start,
    `GET`, `--status`, `--stop`, wait), B (the same without `--stop`), C (a later record while B's server serves).
  - `probe2.py` / `probe3.py`: the six real suites through `run_isolated`, with two allow lists.
  - `an.py`: the raw `audit.jsonl` of a world, counted per run token.
  - `probe5.py`: every review id the footer prescribes through `review_identity` and `parse`; then
    `check-review-rounds.py` on the copy with a Codex-only half, without and with a coordinator file.
  - Scratch files: `<session scratchpad>/p6w1/`.

## Conclusion

**The thrashing is structural in both components, and it has one shape: the plan described an instrument it had
not run on its real subject. For the acceptance run the instrument is the right one for ONE thing (which files
Python opened) and the wrong one for the two other things the folds asked of it (which process survived; whether
the capture was complete). The redesign uses it for the one thing only. That removes the class the three rounds
kept hitting. It does not remove the wider class "a fold writes an unrun sentence about a library"; it narrows it
with two code blocks that every fold must re-run.**

1. **The audit record is the right instrument for the forked server's READS [M].** In record A the page the
   server served and the stdlib's `http/server` `.pyc` are in the driver's `opened`. The fork keeps the hook and
   the run token. Round 2's premise holds through the real `run_isolated`, not only in a hand-built hook.
2. **It is the wrong instrument for the server's LIFETIME [M].** In record B the server (pid 53310) was alive and
   its port answered after the record was read, and `unobservable` held no `outlived the record` entry.
   `read_audit` builds `started` from `start` events and asks `alive()` only of those; a forked child writes no
   `start`. Round 3's F1 is confirmed. A look from outside the world saw the survivor at once (`_alive(pid)` True,
   `connect_ex` 0).
3. **It is the wrong instrument for COMPLETENESS, and round 2's fold would have failed the live run on that
   alone [M] — no round found this.** The fold made any `earlier:` entry NOT MET. Three of the six real suites
   (`fixture_git.py`, `explainer-serve.py`, `ask_answerer.py`) produce an `earlier:` entry by themselves, because
   they start their child Pythons with an env that drops the run token. In one world, the four suites run there
   left 7,626 events from 156 pids under no token, and each suite's own record held exactly ONE pid.
4. **The exemption round 3 asked for already exists, and what it leaves is one path [M].**
   `foreign_paths(opened, base_prefix, world.root)` leaves only `/dev/null` — in record A (115 opened), in record B
   (107) and in every suite's record (39 to 681 opened). The real server never opens `/etc/apache2/mime.types`:
   `explainer-serve.py` does not use `mimetypes`. Round 3 saw that file in a hand-built child that imported
   `http.server` and guessed a type; the real `GET` path does not.
5. **A second unrun premise sat next to the first [M].** The plan passes an unnamed `allow` to `build_world`. With
   `python3` and `git`, three suites fail inside the world for a missing program (`node`, `sleep`, `lsof`,
   `mktemp`). With eight names all six exit 0.
6. **The footer has the same shape [M].** Its review ids were written, never run. Of the ids the footer
   prescribed, the wrapper refuses one, and the corrected one creates a one-half subject that
   `check-review-rounds.py` fails until a `REVIEW GAP:` line exists in a file Codex cannot write.

**Chosen: option (a), narrowed.** Step 7 judges `RunRecord.opened` through the imported `foreign_paths` with one
named exemption, `os.devnull`. The survivor is found by the acceptance command from outside the world. No
`unobservable` entry is judged; all are printed. Details in §3.

**Observations that would make this conclusion wrong:**
- A run of the premise block where `foreign_paths` leaves a path other than `/dev/null` (a Linux Python, or a
  change that makes the server read a system file). Then the exemption is too small and point 4 does not hold there.
- A `start()` that stops forking (a spawned child writes its own `start`, and may not inherit the token). Then
  point 1 has to be re-measured, and point 2 may reverse.
- A suite whose top process delegates everything to children, so that its one-pid record sees nothing of interest.
  Then the suite half of step 7 is weaker than this review says, and option (c) is worth its cost.
- An executor who finds that `acceptance` cannot be written against these two library facts alone.

## 1. The finding chain

| Round | Finding | What it is | Caused by the previous fold? | Can a redesign remove it? | Kind |
|---|---|---|---|---|---|
| r1 | C1 | Task 11 called the `mkt_isolate` CLI once per step; `build_world` refuses a root that is not empty | no | — | an unrun premise about the library |
| r2 | C1 | the r1 fold (library mode) passed the page root and port through `world.env`; `boundary` refuses the key | **yes** | yes: run the call | an unrun premise about the library |
| r2 | C2 | the r1 fold left the server's start and `--stop` in separate records | **yes** | yes: run it | an unrun premise about the library |
| r3 | F1 | the r2 fold judged an `outlived the record` entry the library never emits for a forked child | **yes** | yes: judge no entry | a claim about what the library emits |
| r3 | F2 | step 7 counts the stdlib; no exemption is named | no (older than r2) | yes: import `foreign_paths` | a rule restated in prose, not imported |
| r3 | F4 | behaviours 7 and 8 name "the live run" as a suite input | **yes** | yes: two named worlds | a case with no world |
| P6 | P-A | the r2 fold judged `earlier:`; three real suites emit it by design | **yes** (found here, by measurement) | yes: judge no entry | a claim about what the library emits |
| P6 | P-B | `allow` is unnamed; three suites fail in a `python3`+`git` world | no (r1's library-mode fold) | yes: a named constant | an unrun premise about the library |
| r1 | C7 | the plan had no single per-task review procedure | no | — | — |
| r2 | C5 | the r1 fold's footer left out the behaviours-table review | **yes** | partly | a restated copy of the checklist |
| r3 | F3 | the r2 fold's id for that review is refused by the wrapper | **yes** | yes: run the ids | an id written and never run |

**Root cause, `acceptance-run`.** A `RunRecord` is one top process's Python opens, plus a list of what could not
be seen. The subject is a daemon that forks and six suites that start scrubbed children. The units do not match.
Each fold bridged the gap with a sentence about what the library does, and of the six such sentences the three
folds wrote, one was ever run (fork inheritance, by r2). The five that were not run produced C1, C2, F1, P-A and
P-B. This is not a wording floor: each finding is a behaviour that a 60-line probe reproduces.

**Root cause, `per-task-footer`.** The footer is a second copy of `docs/process-checklists.md` plus review ids
the author composed. r2's C5 is the copy drifting from its source. r3's F3 is an id that no script was asked
about. The footer already says "where the two differ, the checklist wins", so the copy's drift has a stated
resolution; the ids had none.

## 2. What was measured

**The server's record (`probe1.py`) [M].**

| Record | Driver | rc | `opened` | inside the world | left by `foreign_paths` | non-`ALWAYS` `unobservable` |
|---|---|---|---|---|---|---|
| A | start, `GET` 200, `--status`, `--stop`, wait | 0 | 115 | 21 | `/dev/null` | `git:` |
| B | the same, no `--stop` | 0 | 107 | 13 | `/dev/null` | `git:` — and NO `outlived the record` |
| C | a later `GET` against B's server | 0 | — | the served page is NOT in C's `opened` | — | `earlier: 2 event(s) from pid(s) 53310 …` |

- In the raw log, the forked server's pid is the one pid under A's token (and under B's) with no `start` event.
- `set(world.env) == set(ENV_KEYS)` held, the page was written under `<repo>/docs/explainers`, and the driver's
  children received the two variables from `{**os.environ, …}`.

**The six suites (`probe3.py`), allow list `python3,git,node,sh,lsof,ps,sleep,mktemp` [M].**

| Suite | rc | cases | `opened` | left by `foreign_paths` | `unobservable` kinds |
|---|---|---|---|---|---|
| `page_chrome.py` | 0 | 241/241 | 61 | none | `git`, `node` |
| `page_markup.py` | 0 | 207/207 | 39 | none | none |
| `fixture_git.py` | 0 | 60/60 | 116 | none | `earlier`, `git`, `python`, `sh` |
| `explainer-serve.py` | 0 | 343/343 (85 s) | 611 | `/dev/null` | `earlier`, `git`, `lsof`, `node`, `ps`, `python`, `sleep` |
| `ask_answerer.py` | 0 | 127/127 | 681 | none | `absent`, `claude`, `earlier`, `git`, `python` |
| `brief-compose.py` | 0 | 265/265 | 112 | none | `git`, `node` |

- With `python3,git` only: `page_chrome.py` 229/241, `brief-compose.py` 236/237, `fixture_git.py` exits 1. With
  `node` and `sh` added but not `lsof`, `ps`, `sleep`, `mktemp`: `fixture_git.py` 59/60, `explainer-serve.py` 329/343.
- These are today's suites on today's tree. The wave-1 tree does not exist yet, and Task 9 changes two of the
  expected rcs to 4. The table measures the instrument, not the plan's step 1 and 2 results. **[I]** that the
  wave-1 tree needs the same eight programs.

**The rule (`foreign_paths`) at its edges [M].** A `.pyc` under `base_prefix`: allowed. A path under
`<base_prefix>/…/site-packages/`: returned. `/usr/lib/python3/dist-packages/x.py` with base `/usr`: returned. A
file of the source copy: returned. In the world, `sys.prefix` is the world root, so only `sys.base_prefix` (read
by running the world's Python) names the stdlib.

**The footer's ids (`probe5.py`) [M].**

| Id | `review_identity` | `parse(<id>.md)` |
|---|---|---|
| `explain-w1-task1-behaviours-codex` (r2's) | `(None, "CANNOT RUN — --review-id … is not a …")` | `None` |
| `explain-w1-task1-behaviours-r1-codex` | `('codex', …)` | `('explain-w1-task1-behaviours', 1, 'codex')` |
| `explain-w1-task1-r1-codex` | `('codex', …)` | `('explain-w1-task1', 1, 'codex')` |
| `explain-w1-task1-r1-claude` | `('claude', …)` | `('explain-w1-task1', 1, 'claude')` |
| `explain-w1-task1-r1-coordinator` | `(None, "CANNOT RUN … names coordinator …")` — right: the wrapper files no coordinator document | `('explain-w1-task1', 1, 'coordinator')` |
| `explain-w1-task1-behaviours-r1-coordinator` | refused, the same way | `('explain-w1-task1-behaviours', 1, 'coordinator')` |

- On the copy, with `docs/reviews/codex/explain-w1-task1-behaviours-r1-codex.md` alone:
  `check-review-rounds.py` rc 1, "explain-w1-task1-behaviours round 1: only codex — claude neither ran nor
  recorded a `REVIEW GAP:` line".
- With `docs/reviews/coordinator/explain-w1-task1-behaviours-r1-coordinator.md` holding
  `REVIEW GAP: claude — the behaviours-table review is Codex-only (…)`: that subject is no longer listed. (The
  run still exits 1 on the copy for this plan's own round 3, which had no coordinator document yet.)

## 3. The candidates

| | Design | Premises | Measured? | Verdict |
|---|---|---|---|---|
| (a) | judge `opened` through `foreign_paths` + a named exemption; drop the `outlived the record` claim | the server's reads are in the record; `foreign_paths` leaves a small, nameable residue; a survivor is visible from outside | all three **[M]** | **chosen, narrowed** |
| (b) | judge only what the record of each top process sees; prove the forked server with the server suite's own cases | the record cannot see the fork | **false [M]**: it can | rejected |
| (c) | change `mkt_isolate` (a `start` for a forked child, or pids on `RunRecord`), as a task with its manifests | the library is the only place the gap can close | **false [M]** for what wave 1 must prove | not now |

**(a), narrowed — three decisions.**
1. **Step 7 is `foreign_paths(record.opened, base_prefix, world.root)` minus `{os.devnull}`, over every record.**
   The rule is imported, so there is no second copy. A site-packages path under the prefix stays a failure. Any
   other system path is a failure naming the path, and the exemption grows by one name in a reviewed change.
2. **The survivor check is the acceptance command's own, from outside.** After `drive.py`'s record ends: the pid
   from `drive.py`'s JSON line must not exist, and the port must refuse a connection. This does not depend on
   what the library emits, and not on `drive.py` telling the truth about its own wait.
3. **No `unobservable` entry is judged.** Narrower than the brief's (a), which dropped only `outlived the
   record`. Point 3 of the conclusion is why: `earlier:` is ordinary for three suites. Every entry is printed
   under its step, and two bounds are stated in words.

**(b) rejected.** Its premise is that the record cannot follow the fork. It can. (b) would throw away the one
end-to-end observation that works, and replace it with the server suite inside a world, whose record holds one
pid of the many it starts.

**(c) not now, and what it would close.** One bound remains under (a): the reads of a suite's child Pythons are
in the log under no token and are judged by nothing. Only a library change (attributing a tokenless event to
the record it was written during, which today cannot be told apart from a survivor's) closes that. Wave 1's
FAILS IF (spec §6) is about "the capture", and the spec's own *What the run can observe* bounds the capture, so
the acceptance claim does not need it. `mkt_stage.py` also calls `run_isolated`, so (c) is a change with a second
caller and mutation manifests. **A lead for the coordinator, not filed by this review:** one backlog row,
"`mkt_isolate`: a record cannot attribute the opens of a child that drops the run token".

**The footer.** One design, no alternatives worth a table: the id is `explain-w1-task<N>-behaviours-r1-codex`;
the gap line and the dispositions live in `docs/reviews/coordinator/explain-w1-task<N>-behaviours-r1-coordinator.md`,
because the wrapper files Codex's message and Codex writes no file; and the plan carries a block that runs every
prescribed id through both scripts.

**What makes this a redesign and not a fourth patch.** Two fenced blocks in the plan, both run on a copy today:
the Task 11 premises through the real `run_isolated` and the real server, and the footer's ids through the two
scripts. Every fold's "re-extract and run" step now executes them. A fold that adds a sentence about what a
record holds, or an id, without adding it to a block is detectable by reading the block.

## 4. What I tried and failed to find

- A path other than `/dev/null` left by `foreign_paths`, across eight records. None.
- A case where the fork loses the run token (`setsid`, the `dup2` of fds 0–2 in `detach_streams`). None: the
  hook's file descriptor is not 0–2.
- An ADR or a `CONTEXT.md` entry that fixes how the acceptance run observes. None.
- A reason the outside survivor check could miss the server. One, stated as a bound: a server that drops its
  pidfile and its port and still runs. `--status` reads the pidfile, so `drive.py` would have no pid to print;
  the command treats a missing pid as step 4 NOT MET.

## 5. Decided here and written nowhere else until the fold

1. A `RunRecord` is used to judge `opened` and nothing else. Its `unobservable` list is a printed bound.
2. The world's allow list for this run is eight named programs.
3. A behaviours-table review is a one-half subject whose gap line is the coordinator's.
4. The round headers use `aim: deliverable` or `aim: instrument` only. The r1 and r2 headers used `process` and
   `test`, and `check-review-decision.py` answered CANNOT RUN on this subject for it **[M]**. The fold corrects
   the four values.

## 6. For the coordinator

| Round-3 finding | Under the chosen design |
|---|---|
| F1 | fixed: the entry is not judged; the command's outside check replaces it (behaviour 9, and its mutation) |
| F2 | fixed for the stdlib (`foreign_paths` imported; behaviour 11). **Its `mime.types` half is rejected [M]**: the real server does not open it. The one real residue, `/dev/null`, is exempted by name |
| F3 | fixed: `-r1-codex`, the coordinator file, and the ids block |
| F4 | fixed: the stub world and the small world are named, and each behaviour row names its world |

**Thrashing or prose floor?** Thrashing. Per finding: C1, C2, F1, P-A and P-B are each a behaviour of
`mkt_isolate` that a probe reproduces; F3 is an rc 2 from the wrapper. None is a matter of wording.

**Does the redesign remove the class?**
- *Claims about what the record's `unobservable` list says*: **removed**. The design judges none.
- *A rule restated in prose*: **removed** for step 7 (imported) and for the review ids (run in a block).
- *A fold writing an unrun sentence about a library*: **narrowed, not removed**. The blocks cover the premises
  known today. A new premise outside them is still possible, and the only guard is that a fold re-runs the
  blocks and adds to them.
- *The footer as a copy of the checklist*: **not removed**. The copy remains; "the checklist wins" is its rule.
