<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:6605) — Claims C and D.** The sibling composer is loaded in the parent process outside any timeout. A slow or hung import can exceed both `COMPOSE_TIMEOUT` and the caller’s bound. If it consumes the budget, the warning attributes the failure to the composer rather than the import.

In a scratch copy, I set `COMPOSE_TIMEOUT` to 0.05 seconds, made the first child immediately refuse, and delayed `_sibling("brief-compose")` by 0.2 seconds:

```text
$ HOME=... EXPLAINER_SERVE_ROOT=... python3 /tmp/cx-review-LC4bJL/causeprobe.py
retry timeout: 0
elapsed: 0.37 reason: brief-compose did not finish in 0.05s | (re-run once with --source ...; that gave no tray either)
```

The first child returned immediately; the delay was in the parent. The current shared-limit case checks the timeout argument after a short sleep, so this wrong implementation passes it. The case also assumes its remaining time is strictly positive and can fail under sufficient load.

**Smallest fix:** put the retry decision and composer loading inside a bounded child, account for the whole deadline, and distinguish exhaustion before retry from a child timeout. Test a delayed import and zero remaining time.

**CX-2 — MAJOR — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:6615) — Claim C.** `_seed_retry` catches an import failure, but after a successful child compose `_has_tray` imports the same sibling without a guard. If that import fails, `write_page` exits without writing either the page or its warning.

In a scratch copy, I used the valid seed as `tray_source` so the child succeeded, then made the parent’s `_sibling("brief-compose")` raise `SystemExit`:

```text
$ HOME=... EXPLAINER_SERVE_ROOT=... python3 /tmp/cx-review-LC4bJL/failprobe.py
successful child, failed import: SystemExit will not load page exists: False
```

**Smallest fix:** guard the tray-validation import too and turn its failure into the warning path; add a case where the child succeeds but the parent import fails.

**CX-3 — MAJOR — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:10548) — Claim G.** The case named for an unloadable composer cannot report its own failure if the guard stops catching `SystemExit`: the exception aborts the case before `case(...)` runs. A mutation sweep requiring the named `[FAIL]` line cannot attribute that failure.

I changed only `_seed_retry`’s `except (Exception, SystemExit)` to `except Exception` in the scratch harness:

```text
$ HOME=... EXPLAINER_SERVE_ROOT=... python3 /tmp/cx-review-LC4bJL/probe.py unloadable
unloadable ABORT: SystemExit will not load FAILURES: []
```

**Smallest fix:** catch the trial’s exception in the case and compare the result as a failure value, so the named case emits `[FAIL]`.

**CX-4 — MAJOR — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:6608) — Claim C.** With no seed, the warning correctly says the file is absent but instructs the reader to rerun with that absent file. It does not say to restore or install it first.

```text
$ HOME=... EXPLAINER_SERVE_ROOT=... python3 /tmp/cx-review-LC4bJL/missingprobe.py
brief-compose: no page in .../pages contains an Ask tray. Refusing to write a brief without it. For a project's first page, re-run with
  --source .agents/skills/explain-topic/seed-page.html
(the seed page .../no-seed-project/.agents/skills/explain-topic/seed-page.html is not in this tree, so no first-page retry was made)
```

**Smallest fix:** replace or qualify the inherited retry instruction when the seed is missing, and say to restore the shipped seed before rebuilding.

## Held

- **E, limited to the call-site mutation:** removing `seeded=seeded` produced `FAILURES: ['explain wave 4 cut 2: a first page has the question box']` in the scratch harness.
- **G, selected mutations:** replacing the remaining timeout with `COMPOSE_TIMEOUT` failed the named shared-limit case. Changing “from the seed page” to “from seed” failed both the first-page case and the report-wording case. CX-3 describes the unloadable mutation.
- **H, anchors and counts:** `python3 scripts/check-plan-code.py --anchors .` reported: `every mutation anchor resolves exactly once ... 126 manifests, 11444 entries`. The two new edits reached their named cases in the scratch harness; the growth row records 26 seconds for two entries.
- **K:** **not a loosening** in this four-file diff at the flagged guard or the two `regen-pages.py` lines. The report call was split into two statements while retaining its inputs and refusal behavior.

## Not checked

- **A and B:** I did not exercise a browser, submit a question, or verify a second build and every possible partial or duplicate tray.
- **C:** The findings refute the general claim; I did not independently exercise every listed crash and refusal.
- **D:** I did not measure the real 30- and 60-second bounds end to end. CX-1 demonstrates the unbounded step with a shortened limit.
- **E:** I searched the specified locations and tested the call-site mutation, but did not execute every other caller.
- **F:** I did not compare this repository’s generated page byte for byte.
- **G and J:** I did not establish every case’s independence or every plan-table and FAILS IF outcome. The scratch cut-2 control reported no failures. A full scratch `goal-tree.py --self-test` had not completed after more than a minute, so I terminated the process I started; it is not a passing suite result.
- **H:** I did not run the full mutation sweep. The two new mutations reached their named cases in the scratch harness, rather than a complete CI sweep.
- **I:** I searched first-page references but did not establish the truth of every relevant sentence and comment.
- **K:** The conclusion is scoped to the supplied diff and flagged paths, not an independent comparison of unrelated earlier changes.

The scratch folder was deleted. No repository file was changed.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: not a loosening
LOOSENING-CHECK 2ee3a62ea535: not a loosening
LOOSENING-CHECK ba6e3033008f: not a loosening
LOOSENING-CHECK e625d61f4336: not a loosening
LOOSENING-CHECK 10f1d57f7a89: not a loosening
LOOSENING-CHECK 48881d62a577: not a loosening
LOOSENING-CHECK 5ff26a8e5e1c: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
