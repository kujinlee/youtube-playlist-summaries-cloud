Reviewed head: cb201ea1597a60329b48297c78af45132bc298ed

Trials ran in a scratch folder with a scratch HOME, calling the branch's own `agenda_facts` over made-up logs; "master" is the same script from `git archive origin/master`. The clock is 2026-11-05 09:00 and the snapshot's plan was set 2026-11-03 08:00, with PR #62 merged after it, unless said otherwise.

## Findings

### CL1-1 — MAJOR — a new plan with a step whose status source is a PR is never judged: `KeyError`

- **Place:** `newest_plan` in `scripts/check-stalled-work.py`, the `unread` dict.
- **Claim:** "that plan is the one judged"; the docstring says such steps say `cannot`.
- **True instead:** `derive_agenda` calls `derive_thread`, which calls `_pr_state`, which indexes `src["merged_by_pr"]`; `derive_thread` then indexes `src["open"]`. `unread` holds neither, so the call raises, and the hook prints `stale agenda NOT CHECKED: KeyError: 'merged_by_pr'` until the next logged snapshot.

```
'PR #5 · land it'                 -> ([], ["agenda-unread:KeyError: 'merged_by_pr'"])
'backlog #11 · a · status: PR #5' -> ([], ["agenda-unread:KeyError: 'merged_by_pr'"])
'backlog #11, PR #5 · x'          -> ([], ["agenda-unread:KeyError: 'merged_by_pr'"])
'land PR #5' (a mention only)     -> ([], [])
```

- **How common:** over this repository's real agenda log (read only), `derive_agenda(plan, unread)` raises for 35 of 64 recorded plans, and 9 of the 28 recorded since 2026-12-01 have such a step. The self-test misses it because every plan in the new cases names only `backlog #11`.
- **Smallest fix:** add `"merged_by_pr": None, "open": {}` to `unread`. Tried: with the first key alone, 35 raise `KeyError('open')`; with both, 0 of 64 raise. Add a case whose new plan has a `PR #N` step.

### CL1-2 — MAJOR — a pipe at the agenda log's path hangs the hook, which master did not do

- **Place:** `newest_plan`, through goal-tree's `read_agenda_log`, which tests `path.exists()` and then calls `read_bytes()`.
- **Claim:** a log that cannot be read raises and becomes a NOTE; the script's ONE DEADLINE bounds the whole measurement.
- **True instead:** opening a FIFO with no writer blocks. `agenda_facts` has no time bound, and it runs after the last deadline check in `collect`. The snapshot log beside it is protected by `path.is_file()`; the agenda log is not.

```
MASTER  FIFO -> ([{'kind': 'agenda', 'subject': 'PR #62 (merged 11-04 09:00)', 'age': '49 h 00 m'}], [])
BRANCH  FIFO -> HANG, cut by my 5 s alarm
```

- **Weight:** I know of nothing that makes a pipe there, so it is unlikely; it is MAJOR by the rule "a stated behaviour that does not hold". I measured the function, not the whole hook.
- **Smallest fix:** in `newest_plan`, before `agenda_gap` is called (it reads the log too), raise when the path exists and is neither a regular file nor a directory. One case with `os.mkfifo`.

### CL1-3 — MINOR — a NOTE becomes a silent all-clear when the snapshot's agenda was malformed and the log is repaired

- **Place:** `newest_plan`, `merges={"rows": []}`.
- **True instead:** a goal tree run over a malformed agenda log logs a snapshot whose agenda is `{"malformed": …}`. Once the log is repaired, its plan is judged with empty merges, although that plan was set BEFORE the snapshot and merges may lie between the two. Master said NOT CHECKED. A snapshot holding no agenda, with an older plan now in the log, is also silent on the branch.

```
snapshot 11-04 10:00 malformed, repaired log's plan set 11-04 09:30
MASTER -> ([], ['agenda-unread:ValueError: its agenda is malformed: …'])
BRANCH -> ([], [])
```

- It lasts until the next logged snapshot, and goal threads that merged are still seen.
- **Smallest fix:** when the plan's `at` is not later than the snapshot's `at`, give `merges` an `unread` reason, so that the NOTE stays.

### CL1-4 — MINOR — the BOUND does not say that a finished plan can be called stale

- **Place:** the docstring of `newest_plan`.
- **True instead:** every step with a source reads `cannot`, so `plan_done` is false. A plan over 24 h old whose rows are all done, and which no snapshot has yet captured, gives STALE-AGENDA by age. Goal-tree, with the row read as done, gives that plan no age. The script's header says "A plan whose steps are all done … have no age here".

```
hook, plan 49 h old, its one row done -> ([{'kind': 'agenda', 'age': '49 h 00 m'}], [])
goal-tree derive of the same plan     -> ['merged'], overage None
```

- It needs 24 h with no logged snapshot, and no FRESH plan is called stale. **Smallest fix:** one clause in the BOUND.

## Held

- **A**, except where CL1-1 stops the judgement. `newest_plan` takes `agendas(...)[-1]`, the same record a live goal-tree run takes (`cur[-1]`). Run: equal minutes (told apart by id), several plans after the snapshot, a plan closed with no successor (the snapshot's own plan is kept, and it is the last one), a snapshot with no agenda, a plan stamped in the future (no age, clear). There is no "withdrawn" record kind. The clock change was read, not run: `plan_minutes` compares instants.
- **B**, for the bound "until the next logged snapshot": `fingerprint` includes the agenda with its id and time, so a new plan makes the next complete snapshot a logged one (read, not run). No fresh plan was reported stale. The exceptions to "says all of what is lost" are CL1-3 and CL1-4.
- **C**, except the pipe (CL1-2). Missing, empty and a dangling link give the old verdict; not UTF-8, a folder, no permission and a line cut in the middle each give a NOTE with the reason.
- **D.** With the real logs (94 MB of snapshots, 110 KB of agendas), 7 runs each: `agenda_facts` median 14.0 ms, against 6.5 ms with `newest_plan` replaced by a function that returns the snapshot. About 8 ms more.
- **E.** The branch's and master's `row_gives` were compared over the 1,423 transcript files found for this project: 301,446 rows whose text holds a usage or a notice, 3,235 model notices, 0 different answers. 0 notices name `<synthetic>`; 0 rows of another type carry a usage or a model.
- **F.** Both self-tests pass in the worktree (122/122 and 388/388). Five of the seven new mutations were applied by hand in a scratch copy: both of #1124, and "not judged", "the logged plan replaces the snapshot's own" and "a log that holds no plan is an error" of #1123. Each went red through the case it names. The other two (oldest plan, unread merges) were judged by reading and hold. The manifests hold 295 and 91 entries, as `expected_mutations.py` says.
- **G**, by reading. `suite_servers()` and `LEAK_CASE` in `scripts/explainer-serve.py` are the teardown and the final check for live servers, both marked #863; rows 863, 888, 890 and 1023 agree with what row 1076 says of them.
- **H.** Not a loosening of any gate: the stalled-work hook is advice and always exits 0, and no allow-list or threshold moved. `scripts/sweep-growth.jsonl` gains the 69 s that seven mutations cost, by its normal route. The one place that says less than before is CL1-3.

## Not checked

- G: the counts of servers left behind ("0 for each") were not measured again; none of the six self-tests was run for it.
- C: the hang was not run through the whole hook with `gh`, only through `agenda_facts`.
- F: two of the seven mutations were not run; the sweep itself was not run, by rule.
- The Codex half was not read.

VERDICT: NOT CONVERGED
