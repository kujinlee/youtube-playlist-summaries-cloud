# Architecture review (Phase 6, very narrow): the text of the Stop hook's watch refusal (`idle-stop-1128`, backlog #1128)

**Verdict: REDESIGN, design (b).** The facts stay, one sentence each. The remedy becomes ONE constant text, the same
in every state, built on one command: `python3 scripts/agent-watchdog.py 30 --from-ledger`. No rule joins a fact to a
remedy any more, so no combination is left to get wrong. `agent-watchdog.py` is not changed. This reverses item 1 of
the round 2 ruling (advise by name, never `--from-ledger`); section 2 says why. Once this text is built, a later
finding about its wording is declined unless it shows a printed command that fails without saying so.

**Subject:** `watch_message` in `scripts/check-idle-stop.py` at `986ecfca3`; the rulings and reviews of rounds 1 to 3;
the old text at `49d96eba9`; in `scripts/agent-watchdog.py`: `parse_args`, `main`, `report`, `ledger_builders`.
**Armed by** rounds 2 and 3, each with findings in this text that the fold before had caused. **Runs:** one scratch
git project outside the repository (a copy of `scripts/`, real worktrees, real watchdogs, a made-up ledger, its own
`HOME`), now deleted; macOS. Every row of the two tables of runs was RUN.

## 1. What the reader needs, and where each part of the knowledge belongs
The reader is a model that has just been refused. It needs: what the hook saw and did not see; one thing to do that
either puts it right or says loudly why not; and the two ledger commands that settle a single builder.
- **The hook knows** which builders no heartbeat covers, which it could not measure, which have no worktree, whether the ledger was read whole, and whether the heartbeats were read. It says these; nothing else is its own.
- **The watchdog knows** whether a worktree can be watched, and says so: `CANNOT RUN <name>: <why>. Treat it as NOT WATCHED`, then the command that keeps watching the others. `--from-ledger` calls `ledger_builders`, the SAME function the hook asks, so that command watches exactly the set the hook demands.
- **What the present text repeats or guesses, and can go:** a by-name command for each state of a builder (a guess at what the watchdog parses: wrong for a colon, an equals sign, an id given twice); "if that answers CANNOT RUN" (the watchdog's answer, said in advance); "read the ledger and watch by name each builder it lists" (by hand, what `--from-ledger` does); "end the turn if a watchdog names EVERY builder" (a guess at what the hook counts). Each was the site of a finding: CX2-2, CL3-1, CL3-3, CL3-4, CX2-3, CL3-6.

## 2. The designs, on every state the reviews name
"By name" is the command the present text prints. `FL` is `python3 scripts/agent-watchdog.py 30 --from-ledger`.
| State | (a) by name, one command per builder | (b) `FL`, constant text |
|---|---|---|
| seen in flight | runs; one job per builder | runs; the next stop exits 0 |
| NOT MEASURED, a spent budget | when discovery itself failed nothing is listed: the reader composes commands | runs: it measures with its own 4 s; the next stop exits 0 |
| NOT READ (not a git worktree) | its own command exits 2 and names it | exits 2 at once, names it, prints the command for the others |
| no worktree | a template `<ID>=<PATH>` | alone: exits 2, "nothing to watch"; after `--set-worktree`: runs. A running one takes the entry up at its next poll (62 s) |
| a bad ledger line; a ledger that is a directory; no main checkout | by name for what was read; the rest composed by hand | exits 2 at once and names the same problem the hook named |
| unread heartbeats | "end the turn if ..." | the same text: "already running: read its output" |
| a heartbeat that does not count (60 minutes; a killed watchdog) | a false sentence today (CL3-2) | sentence corrected; `FL` runs; the next stop exits 0 |
| a path with a colon | exit 2, "the worktree .../co is missing": NO command by name can watch it | runs; the heartbeat names `.../co:lon` |
| an id with `=` | exit 2: no command by name can watch it | runs |
| an id with a leading dash | runs; `--done -x` exits 2 | runs; `--done=-x` exits 0 |
| a worktree that is gone | left out by the hook; a hand-made list meets it (CL3-3) | left out by both, by the one function |
| one id on two ledger lines (new) | exit 2, "given twice. Nothing is being watched" | runs; both paths in the heartbeat |

- **(a) cannot be repaired.** For a colon or an equals sign no pair exists that the watchdog parses, so (a) needs `--from-ledger` for those anyway, and a rule that picks it: one more combination.
- **Why the round 2 ruling is reversed.** It removed `--from-ledger` because that command refuses a ledger it cannot read whole (CX2-1). That refusal is loud, names the fault, and the hook refuses over the same ledger whatever any watchdog does: the ledger must be corrected in both designs. Advising by name moved the failure to states the reader can correct with NO printed command. A spent budget, the commonest "problem", needed no repair: `FL` ran.
- **(c) the watchdog goes on watching the good worktrees and names the others: rejected.** Its exit IS the report: a background job wakes the session only by exiting. `write_beat` lists every watch, so the heartbeat would name the broken worktree and the hook would count it covered: a loosening of the stop gate, unless the heartbeat changes too. Exit code 2 changes meaning, and 40 of the 158 mutation entries and 53 lines of the 171 cases name CANNOT RUN (counted by search, not read one by one). It buys nothing that (b) lacks.
- **(c'), smaller, NOT needed here, worth a backlog row:** on a ledger problem at arming the watchdog also prints the by-name command for the builders it did read, so a good builder is watched while a bad line waits.
- **(d)** none better found. The old text (`49d96eba9`) already had (b)'s command; its defects were false FACTS.

**Smallest with no printed remedy failing in silence: (b).** Cost: `watch_message` goes from 37 lines to about 20 and
one constant; the table case keeps its fact letters and compares the remedy as ONE literal; the two cases that assert
"never `--from-ledger`" are turned round. In `check-idle-stop.json` two mutations die with the code they edit ("a
builder that was not read shares the seen builders' command", "a running watchdog is said to settle what no watchdog
covers"), "the block message drops the NOT WATCHABLE repair" is re-anchored, and ONE is added (the constant advises
by name again). Net minus one: the nightly sweep gets no heavier.

## 3. The text, final
Head, unchanged: `⛔ IDLE STOP REFUSED (backlog #848): a background agent is live, and one that goes idle wakes no one. `
Then each fact that holds, in this order, joined by one space:
1. builders seen: `In flight (uncommitted changes or a recent change): <ids>.`
2. each builder whose reason begins `NOT `: `<id>: <reason>; may be in flight.`
3. builders without a worktree: `NOT WATCHABLE: <ids> (a live agent bears the id; its ledger entry has no worktree).`
4. a ledger problem: `The in-flight ledger was NOT READ whole: <problem>; a builder may be missing here.`
5. heartbeats unread: `The heartbeats were NOT READ (<why>), so whether a watchdog runs is not known.` Otherwise, when 1 or 2 holds: `No heartbeat that counts names the worktree of <ids of 1 and 2>.`

Then ALWAYS, word for word (the constant `WATCH_DO`; it begins with one space):
> DO: (1) Settle what the ledger has wrong: give an entry its worktree, or correct it (python3 scripts/session-state.py --set-worktree \<ID> \<PATH>), and close a finished builder's entry (python3 scripts/session-state.py --done=\<ID>). (2) Then run \`python3 scripts/agent-watchdog.py 30 --from-ledger\` as ONE BACKGROUND Bash job (run_in_background); if that exact command is already your running job, read its output instead of starting a second. It reads the main checkout's ledger itself and watches every builder in flight there. (3) If it exits at once, its output says what it could not watch or read: correct that as in (1), or in the main checkout's .claude/inflight.jsonl, and run (2) again; while a builder stays unwatchable, run the command that the output gives for the others.

**The rule that joins them:** none. Each fact depends on its own input only; the remedy depends on nothing.

**RUN, each command on the state it is printed for.** The words of (1) and (3) were tightened after the runs ("or
correct it"; the ledger's full name); the three commands are the ones run.
| State | Command | Exit | Then |
|---|---|---|---|
| seen (2 builders) | `FL` | runs | stop exits 0 |
| NOT READ beside a good one | `FL` | 2 at once | its by-name line for the good one: runs. `--done=nogit` 0, `FL` again: runs, stop exits 0 |
| spent budget (git slowed 3 s for the hook) | `FL` | runs | stop exits 0. Git slowed for the watchdog too: exit 2, names the timeout |
| no worktree, alone | `FL` before (1) | 2, "nothing to watch" | `--set-worktree blind <PATH>` 0, `FL`: runs, stop exits 0 |
| a bad ledger line | `FL` | 2, names line and file | line removed, `FL`: runs, stop exits 0 |
| ledger is a directory; no main checkout | `FL` | 2, names the fault | nothing is watched until it is corrected |
| heartbeats unread while `FL` runs | none started | | folder readable again: stop exits 0 |
| a 60-minute watchdog runs; a watchdog killed by SIGKILL | `FL` | runs | stop exits 0 |
| colon, `=`, leading dash, gone, one id twice, in ONE ledger | `FL` | runs | stop exits 0; 5 paths in the heartbeat |
| ids `-x` and `a=b` | `--done=-x`, `--done=a=b` | 0, 0 | `--done -x`: 2. `--set-worktree -x <PATH>`: 0 |

On the real ledger today `ledger_builders` reads whole: no problem, 2 builders, 1.1 s (read only; nothing started).

## 4. CL3-1 to CL3-7: all met by the design, none declined
| Finding | How |
|---|---|
| CL3-1 one seen builder ends the watch of the others | `--from-ledger` builds each watch from the ledger, never from a parsed pair. RUN. |
| CL3-2 "No fresh heartbeat" said while one is fresh | "No heartbeat that counts names ...": true for a 60 minute window and for a dead process. RUN. |
| CL3-3 no way out when a listed worktree is gone | No command is composed by hand; the one function leaves it out. RUN. |
| CL3-4 a relative ledger path in a linked worktree | The text says "the main checkout's .claude/inflight.jsonl". |
| CL3-5 the words that say WHEN are not covered | The remedy is one literal and the table case compares all of it: no word is free. |
| CL3-6 "end the turn" accepts a 60 minute watchdog | "End the turn" is gone. Only "that exact command" (30, `--from-ledger`) excuses a second start. |
| CL3-7 `--done -x` fails | The text prints `--done=<ID>`. RUN: exit 0 for `-x` and for `a=b`. |
Also closed: CX2-2 and CX2-3 (no shared by-name command; nothing to name "every" of). CX2-1: answered in section 2.

## 5. What stays imperfect: the bound for `watch_message`'s docstring
> BOUND (Phase 6, 2026-12-30). The remedy is one constant text, not fitted to the facts: while the ledger cannot be read whole its command exits 2 at once and names the fault, and that exit is the report. A watchdog that runs but cannot write its heartbeat, or has stopped polling, says so only in its own output, so the refusal repeats; and the by-name command the watchdog prints for the others cannot carry a path with a colon or an id with `=`: it exits 2 naming that builder, and only `--from-ledger` watches it.

## 6. What would show this verdict wrong
A state in which `FL` keeps running, writes its heartbeat, and leaves an in-flight builder of the ledger unwatched
without naming it: then the one function is not one, a defect of `agent-watchdog.py` and not of words. Or the real
ledger is often unreadable whole: then build (c') first.
**NOT RUN:** the two self-tests against the new text (the scratch copy of the hook's self-test stops on a missing
launcher file, so the cases to change are from reading: the table case and the two at "never recommending"); any
mutation run; Linux; a real Stop hook in a live session; a watchdog that has stopped polling; the round 1 reviews
were read only through the rulings.
