Reviewed head: d650a21fdb985366e618c1a735c8185b53cd47f3
# Plan #811, round 3: Claude half (adversarial)

**Subject:** `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` at `5726a90e0313f8478563b9e922f196502ab7726a`.
**Read:** the whole plan (1209 lines, in ranges), the r1 and r2 coordinator notes, the r2 Codex review, spec §5.2 (lines 545–575) and §5.1's table rows 488–492, `ci.yml`'s `concurrency:` block, and the `run-hook.sh` #513 path.

**The r2 fixes hold where they were aimed.** F1: every success prints `{}`, and Task 5 row 21 runs the real wrapper. F3: `seen` holds completed runs, and the sha clause now tests it (Task 4 rows 20–21). F4: the `-R`/`--repo` skip comes with doubt for any other option (Task 3 row 32). F5: the fallback is now a STOP, not an unbuilt channel. F7: no re-run is used. Two of the fixes introduced new defects, in the same components (C1 and C2 below). By the coordinator's r2 note, that meets the THRASHING condition for `fail_closed` and `s1b_probe`.

## Findings

### C1 — High — fix_induced: yes (r2 F2, building on r1 M1 → r2 F1; component `fail_closed`)
**Where:** Task 5 *It fails CLOSED* (plan lines 607–610), *The launcher* (612–618), rows 16, 23 and 25; P4 (line 114).
**Defect:** the two shell-level fixed denies (the wrapper's, when the script cannot start or gives a half answer, and `run-hook.sh`'s, when the main checkout lacks the hook) fire on the raw trigger pattern alone. The plan never says either one reads `ALLOW_CI_OVER_CAPACITY=1`. Since F4, the pattern is `push` or `\bgh\b`. So whenever those paths fire, the following are denied, and the override does not let them through:
- every `gh` command, including `gh pr merge`, `gh pr view` and `gh run cancel` (the layer-4 action);
- every text containing `push`.

That breaks two Global Constraints:
- line 59: "The override passes a CANNOT RUN as well as a REFUSE (P12), so the coordinator is never locked out";
- line 50 and spec line 566: "`gh pr merge` is never refused".

The CANNOT RUN text (line 629) tells the reader to "prefix ALLOW_CI_OVER_CAPACITY=1 to proceed", which these paths ignore. The launcher path is a real state, not a theoretical one. It fires when the main checkout is on a branch or commit without the hook while the session's settings (read at start) still register it, for example during a bisect or a checkout of an old branch in the main tree.
**Fix:**
1. Both fixed denies pass when the raw command text holds the override prefix (exit 0, a NOT RUN line on stderr).
2. Both name the recovery in their text: "the main checkout lacks `.claude/hooks/ci-capacity.sh`; fast-forward it" or "the script could not start".
3. Add rows: wrapper row 16 and launcher row 25 repeated with the override prefix expect no deny; and `gh pr merge 7 --squash` through the launcher's missing-hook path is a stated, tested outcome.
4. Do one of two things. Either narrow the shell-level pattern to the start argv pairs (`git … push`, `gh … pr|run|workflow|api`), so that `gh pr view`/`gh pr merge` are not denied merely because the script is absent; or write the merge refusal into *Bounds* as an accepted departure from §5.1.

### C2 — High — fix_induced: yes (r2 F6/F7; component `s1b_probe`)
**Where:** Task 10 `overlap_verdict` rules 4–6 (lines 963–968) and fixtures 1–9.
**Defect:** rule 4 returns HELD if **at least one** in-window sample shows LATE with no job. Rule 6 says "samples of both shapes" is INCONCLUSIVE, but rule 4 is evaluated first, so a mixed log is HELD and never reaches rule 6. In the real probe, LATE is requested while EARLY is in progress (Step 3: within 60 s), and a run's jobs are created a few seconds after the run. So the first 15-second sample after LATE's creation can show no jobs even when LATE is only waiting for a RUNNER. That one sample turns a runner-starved run, which rule 5 exists to recognise and which F6 asked to be told apart from the group holding it, into HELD, and the probe **PASSes**. In Task 13 Step 3 the same ordering produces a false FAIL.
**Evidence:** a literal transcription of rules 1–6 gives HELD for one no-job sample followed by 63 samples with 39 queued jobs, and STARVED for the same log without the first sample (scratch `ov.py`, rc 0; table below). No fixture covers a mixed log.
**Fix:**
- HELD requires **every** in-window sample taken at least G seconds (for example 30) after `LATE.createdAt` to show no job, and at least one such sample.
- Samples of both shapes are INCONCLUSIVE, explicitly before rules 4 and 5.
- Add fixture 10: one early no-job sample, then queued samples → INCONCLUSIVE.
- Add a mutation: `all` becomes `any` in rule 4 → fixture 10 goes red.

### C3 — High — fix_induced: no (component `reservation`; P16 / r1 M2)
**Where:** Task 4 *Rules*, line 502 ("decides every start of the command (P16), and writes only if all are admitted"); Task 3 rows 10 and 26; Task 5 row 11.
**Defect:** each start of a compound command is decided against the runs and the reservations already on file. Sibling starts from the same command are not in that count. Interleaving at limit 1 with nothing in flight: `git push origin feat other` (two open pull requests, both clean), or `git push origin feat && gh pr create --fill`. Each Start sees 0 runs and 0 reservations, so each is ADMITTED, both reservations are written, and the command starts **two** heavy runs. Task 5 row 11 does not catch this: its world ("only the second is over the limit") is an own-run push plus a `pr-create` at the limit, which independent decisions already refuse.
**Fix:**
1. Decide the starts in order, adding each admitted start as a provisional reservation that the later starts of the same command count. Then the own-run exception, which requires "NO live reservation", also sees its siblings.
2. Add a Task 4 row: nothing in flight, `git push origin feat other` → REFUSE (the whole command), file byte-identical.
3. Add a mutation: provisional reservations are not counted → that row goes red.

### C4 — Medium — fix_induced: no (component `reservation`)
**Where:** Task 3 row 1 and `Start` (line 181); Task 4's `is_own_run` (`branch` None → "NEVER", line 518).
**Defect:** the plan never says how `gh pr create`, `gh pr reopen <n>` or `gh pr ready <n>` gets its `branch`. For `pr-create` it would be `--head`, else the current branch; for the others, the pull request's head. If the executor leaves `branch=None`, which the interface allows and no row forbids, every `gh pr create` writes a reservation that ends only at 600 s. For ten minutes after opening a pull request, every heavy start is refused, including the own-run push of a review fix to that same pull request (the push exception requires no live reservation, line 404).
**Fix:** state the resolution:
- `pr-create`: `--head`/`-H`, else the cwd's current branch, with sha = that branch's tip;
- `pr-reopen`/`pr-ready`: the open-PR lookup by number;
- unresolvable: doubt.

Then add a Task 4 row: an admitted `gh pr create` reservation is dropped when a run on its branch, created after `at`, appears.

### C5 — Medium — fix_induced: no (component `gh_query`; r1 X5 / L2 chose the heuristic)
**Where:** *Interfaces* runs query (line 229) and Task 2 row 5.
**Defect:** truncation is detected only when the 100th row is not completed. The query lists ALL workflows (four or more runs per push). A heavy run that is older than the 100 newest runs and still in flight is therefore missed whenever row 100 happens to be completed: the count is low, and the gate ADMITs. A heavy run held long in the queue (20 slots, 39 jobs a run) is exactly the old in-flight run this hits. This is "admit when it cannot see".
**Fix:** count heavy runs from `gh run list --workflow CI --limit 100 …`. The workflow is the definition of heavy, so 100 rows then span many days. Keep the tail rule on that list. Read the light runs for Task 6 from a separate query whose truncation only weakens advice. Then state the remaining bound in *Bounds*.

### C6 — Medium — fix_induced: no; r2 F5 raised its cost (component `hook_channel`)
**Where:** Task 5 Step 1 (lines 670–684), repeated by Task 11 Step 1.
**Defect:** the measurement command, `claude -p --settings <scratch.json> "Run: echo hi; …"`, does not allow the `Bash` tool. In headless mode an unallowed tool is denied, and whether that happens depends on the user's own settings, so the command is not reproducible. A denied call fires no PostToolUse or PostToolUseFailure event, which makes P15 a false FAIL, and it may also stop additionalContext reaching the model. Since F5, a missing sentinel **stops S1 and asks the owner a question**. In addition, no control separates "the hook never fired" (wrong matcher, settings not loaded) from "it fired and the context was not delivered".
**Fix:**
- Pin the tool permission in the command: `--allowedTools Bash`, or a permission mode in the scratch settings.
- Add a falsifier ordering: if the PreToolUse log is empty, the measurement is NOT RUN (fix the harness and re-run); only a logged PreToolUse with no sentinel in the answer FAILs P11.

### C7 — Low — fix_induced: no (component `classifier`)
**Where:** Task 3 *How a command is read*, item 5.
**Defect:** `gh repo sync -b <branch>` updates a remote branch on the server. When that branch is an open pull request's head, it starts a heavy `synchronize` run. Item 5 reads it as positively not a start.
**Fix:** treat `gh repo sync` with `-b`/`--branch` like `pr-update` (counts; the branch from the flag), and with no `-b` as doubt. Add a row to Task 3.

## Checked, no finding
- **The race between two sessions:** `replaces` comes from classify's pre-lock list, but `decide` needs every in-flight run to be in `replaces`, so a stale list can only REFUSE. It never admits.
- **The flock:** it dies with its holder, and a reservation expires at 600 s, so the gate cannot refuse forever.
- **`gh pr merge` on the normal path:** not a start (row 19).
- **The S1b key:** it is shared only by runs whose merge commit carries the new `ci.yml`, so other pull requests cannot join the probe's group.
- **The master push and the schedule:** they keep today's keys. Parsed: the YAML block (Ruby).

## What I ran

| Check | rc | Result |
|---|---:|---|
| Extracted Python interface block, executed | 0 | runs |
| Two JSON blocks, `json.loads` | 0 | parse |
| YAML block, `ruby -ryaml` | 0 | parses; the group expression is a string (GitHub evaluation not run) |
| Transcription of `overlap_verdict` rules 1–6 on a mixed-sample fixture | 0 | `HELD` (mixed), `STARVED` (all queued): C2 |
| `python3 scripts/check-docs.py` | 0 | pass |
| `python3 scripts/check-anchors.py` | 0 | pass |
| `python3 scripts/check-plan-file-tags.py` | 0 | pass |

(A first attempt wrapped these in `timeout`, which is absent on macOS, and gave rc 127. They were re-run without it; the rows above are the re-run.)

## NOT RUN
- GitHub calls of any kind: probe, run listing, PR listing.
- `claude -p` hook-seam measurements (C6's claim about headless permission comes from the documentation; it is not measured here).
- `check-reference-namespace.py` and `check-doc-citations.py` (both read the committed tree against `origin/master`; Codex ran them in r2 against `b28e88f6`, not `5726a90e`).
- Any implementation self-test or mutation (nothing is built).
- The plan's fenced bash block (it is the list of gates).

VERDICT: NOT CONVERGED
