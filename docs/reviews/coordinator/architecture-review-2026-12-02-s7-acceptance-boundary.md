# Architecture review (Phase 6) — PR #676, explain wave 1 S7: what `acceptance` treats as CANNOT RUN

- **Subject:** `scripts/check-explain-wave1.py`, the `acceptance` function (`:832`) and its outer `except` clause
  (`:957`), `accept_main` (`:973`), the seam `wave1_tree` (`:173`), and the three entries of
  `scripts/mutations/check-explain-wave1.json` that anchor inside that one clause (`:484`, `:495`, `:506`).
- **Armed by:** THRASHING, as the round 3 coordinator document records. Round 2's Codex M1 came from the round 1
  fold; round 3's Claude H1 came from the round 2 fold. Both are in this one clause.
- **Read first:** `CONTEXT.md`, `docs/adr/` (ADR-0014 bears on it: `accept_main` is driven through `main`), the
  three coordinator round documents, the round 3 Claude half, backlog row 252, `docs/process-checklists.md:152-166`.
- **Changed by this review:** this file only. No code, no other document, nothing on GitHub.
- **Tagging:** **[M]** = measured by me (a command run, or code quoted). **[I]** = inferred, not measured.
- **Baseline [M]:** head `cf150b81`. `check-explain-wave1.py --self-test` in a `git archive HEAD` copy: rc 0, 133/133.
- **Instruments:** (1) a probe that drives `acceptance` with a stand-in `iso` at constructed inputs and prints the rc
  or the exception; (2) the command line itself, `--acceptance`, at nine refusal inputs; (3) a second archive copy
  ("alt") with the restructuring of §3 applied; (4) an archive copy of the round 2 fold commit `ea73ee89`.

## Conclusion

**The thrash was half structural and half process. Neither half is a merge blocker. The head is correct on every
precondition input rounds 1 to 3 named. Two backlog rows are owed; nothing is owed in this PR.**

1. **The structural half is a seam applied to one of two exceptions.** `wave1_tree` converts the map reader's
   `Refused` to `NotRun` at `:182`. It lets the reader's `CannotRun` through. So `acceptance` had to name a type
   that belongs to a module it may not have loaded. Round 1 named it with a call; round 2 named it with a
   conditional. Converting both at `:182` removes the type from the clause. Measured: 3 changed lines, 133/133.
2. **The process half is an anchor pass that nothing calls and a checklist rule that says it does not exist.**
   Round 3's H1 would have been refused in 4 seconds by a command that was not in the round 2 gate list.
3. **Four unfound siblings exist [M].** Each ends in a traceback. None reads as MET or as rc 0. All are Low.
4. **One rc contract, two channels [M].** Every refusal is rc 2. `accept_main` prints its own to stderr and
   `acceptance` prints its own to stdout.

**The observations that would make this conclusion wrong:**

- **A false pass:** an input on which a precondition failure, or a traceback, ends as rc 0 or as a step MET. I
  found none in 9 probe inputs and 9 command-line inputs. One such input makes §3 a merge blocker.
- **A consumer of the rc:** something that reads `--acceptance`'s exit code and treats 1 as "ran, NOT MET". A
  traceback exits 1. No workflow under `.github/workflows/` runs `--acceptance` [M], so today a person reads it.

## 1. The finding chain, per finding

| Round | Finding | What it is | Caused by the previous fold? | Can a redesign remove it? | Kind |
|---|---|---|---|---|---|
| r1 Codex H2 | a source tree that is no git checkout ends in a traceback | the reader's `CannotRun` crossed `acceptance` uncaught | no (first round) | **yes** — convert it where `Refused` is converted | mechanism |
| r2 Codex M1 | a refusal with the reader missing raises `FileNotFoundError` | `_css().CannotRun` in the clause loads the reader while handling | **yes** — the r1 fold wrote it | **yes** — same conversion; the clause then names no reader type | mechanism |
| r2 Codex M2 | `--port 65536` raises `OverflowError` | a refusal function that raises a third type | no | partly — see S4 below | mechanism |
| r3 Claude H1 | two r1 mutation anchors resolve nowhere | the r2 fold rewrote the anchored line | **yes** | no — any rewrite of an anchored line does it. A gate removes the cost, not the event | process |

**Where the clause came from [M]** (`git show <sha>:scripts/check-explain-wave1.py`, the clause at `:957`):

| Commit | The clause |
|---|---|
| `a941143b^` (before round 1) | `except (NotRun, iso.CannotRun)` |
| `a941143b` (r1 fold) | `except (NotRun, iso.CannotRun, _css().CannotRun, OSError)` |
| `ea73ee89` (r2 fold) | `except (NotRun, iso.CannotRun, OSError, *((_CSS.CannotRun,) if _CSS is not None else ()))` |
| `cf150b81` (r3 fold) | unchanged; two manifest entries re-pointed |

**The clause was correct after round 2.** Round 3 found nothing wrong with what it catches. So the mechanism half
stopped thrashing one round before the review armed. The arming condition does not look at that, and should not.

## 2. The structural cause

**`acceptance` decides "precondition or bug" by exception type, and the types come from three owners.** Its own
(`NotRun`), the sandbox's (`iso.CannotRun`), and the map reader's (`_CSS.CannotRun`). An `except` tuple is evaluated
when an exception arrives, not when the function starts. So any name in it that needs work to resolve does that
work inside the handler.

The reader's type is the only one of the three that needs work, and only because of where it enters:

| Reader call inside the `try` | What it can raise | Converted? |
|---|---|---|
| `tree(...)` → `wave1_tree` → `load_map` | `Refused` | **yes**, to `NotRun`, at `:182` |
| `tree(...)` → `wave1_tree` → `load_map`, `component_files` → `tracked()` | `CannotRun` | **no** |
| `css.exec_edges` (step 5, `:924`) | `CannotRun` | caught locally at `:925` |

`wave1_tree` already owns the conversion. It does half of it. That is the whole structural finding.

**The clause still evaluates an attribute of an injected object at handling time [M].** `iso.CannotRun` is read from
whatever `iso` the caller passed. A stand-in without the attribute turns a refusal into `AttributeError` (probe S5).
The real module always has it, and the docstring at `:835` lists it as required. Low, and stated for completeness.

## 3. The restructurings, measured

**A. Convert at the seam (the "alt" copy) [M].** Two lines added to `wave1_tree` after `:183`
(`except css.CannotRun as e: raise NotRun(f"the map {MAP} cannot be read: {e}") from e`), and the clause at `:957`
shortened to `except (NotRun, iso.CannotRun, OSError) as e:`.

- `--self-test`: rc 0, **133/133**. No case changed.
- The r1 input (a source tree that is no git checkout) stays rc 2 and still names `git ls-files`.
- The r2 input (a refusal with the reader missing) stays rc 2, and can no longer be written wrong: the clause holds
  no reader name. `_CSS` is then read only inside `_css()`.
- **Cost:** 3 lines of code. In the manifest: the `:484` entry moves to the new line in `wave1_tree`; the `:495`
  entry's anchor shrinks; the `:506` entry (round 2's) has nothing left to mutate and is removed, pin 45 → 44.
  The six fetches that call `wave1_tree` (`:405`-`:494`) run under `run`, which already reports any exception as NOT RUN
  (`:647`); their message changes from "the fetch raised CannotRun" to the `NotRun` text. No case pins the old text [M].

**B. A precondition phase separated from the run.** Not built. It does not remove the type list: the phase still
has to say which exceptions are refusals. It would stop a late `OSError` (step 7's `read_bytes`) reading as CANNOT
RUN, which today it does. I found no input where that matters. **[I]**

**C. Load the reader eagerly as a precondition.** Not built. It makes the r2 input unreachable and leaves the
foreign type in the clause. A is smaller and removes the cause.

**D. Catch `Exception`.** Ruled out by round 1's decision B (a bug must crash). Not re-opened.

## 4. Unfound siblings [M]

Probe: `acceptance` with a stand-in `iso`, one constructed input each. Controls: every step MET → rc 0; a refusal → rc 2.

| # | Input | Result | Where | Severity |
|---|---|---|---|---|
| S1 | the contract file holds one non-UTF-8 byte | `UnicodeDecodeError`, traceback | `:923` reads strict UTF-8; `:925` catches `OSError` and `CannotRun` only | Low |
| S2 | the server's `--status` reports pid `2**70` | `OverflowError`, traceback | `os.kill` at `:802`, reached from `:917` and again from the `finally` at `:965` | Low |
| S3 | `drive.py` says `pages: [5]`, or `pages: {"a": 1}` | `TypeError` / `KeyError`, traceback | `:901`, `repo / PAGE_ROOT / pages[0]` | Low |
| S4 | port 65536 reaches the real `mkt_isolate.preflight` | `OverflowError` | `scripts/mkt_isolate.py:287`; its own command line: `--port 65536` → rc 1, traceback | Low |
| S5 | a stand-in `iso` with no `CannotRun`, at a refusal | `AttributeError` | `:957` | Low |

- **S1 has a second cause: the contract is read twice with two decoders.** `acceptance` reads it strict at `:923`;
  `exec_edges` reads it again with `errors="replace"` (`scripts/check-shipping-sets.py:722`), and returns a set on
  the same bytes [M]. One reader, called once, removes S1.
- **S2 and S3 are one class: what the subject printed is used unvalidated.** The pid and the page name come from
  inside the world. A defective server should read step 4 or step 3 NOT MET. It reads as a traceback, exit 1.
  Exit 1 is also NOT MET's code, so the rc is right and the report is lost.
- **S4 is round 2's M2, fixed one layer too high.** `accept_main` refuses the port at `:984`. `preflight`, which
  returns a list of reasons for every other bad world, still raises on this one. The port's validity is now held in
  two places: the range in `accept_main`, port 7391 in `acceptance` (`:855`).
- **`fetch_page_root` has the round 1 shape, harmlessly.** `:436` is `except (OSError, _css().CannotRun)`. A second
  load failure there is caught by `run`'s `except Exception` (`:647`) and reads NOT RUN. Not a defect. **[I]** (read, not run)
- **Not constructed:** `_kill(pid)` at `:965` signals whatever pid the subject's `--status` named, if it is alive
  and is not this process. A stale pidfile naming a reused pid would have it kill an unrelated process of the same
  user. **[I]**, NOT RUN, and outside the armed component. It is listed so that the row below can carry it.

## 5. The mutation binding

**Three entries anchor inside one physical line [M].** The manifest loader refuses two entries with the same anchor
(the r1 coordinator document), so each takes a different span of the same `except` tuple. Any edit to that line can
unbind all three. The round 2 fold edited it and unbound two.

**The mechanism exists and would have caught it in 4 seconds [M].** In an archive copy of the r2 fold `ea73ee89`:

    python3 scripts/check-plan-code.py --mutate . --only scripts/check-explain-wave1.py
    → rc 1 in 4 s: both entries named, "anchor NOT FOUND in the delivered file — refused before any tree is staged (backlog #252)"

That is `anchor_problems` (`scripts/check-plan-code.py:2115`), the pass backlog row 252 added in PR #405.

**Why it did not fire. Three reasons, all measured:**

1. **Nothing calls it except `--mutate`.** It is not in `.githooks/pre-push` (which runs `check-plan-leak.py` only),
   not in a Claude hook, and not in `check-plan-code.py --self-test`. The r2 gate table lists `--self-test`
   508/508, which applies no anchor to the live manifests.
2. **The rule that obliges the re-resolve says no command exists.** `docs/process-checklists.md:158-162`, rule 4 of
   the coordinator-fold exception: "⚠ There is NO cheap command for it today … Until backlog #252 lands". Row 252
   closed on 2026-10-29. The r2 fold was a coordinator fold, so this was the rule that applied to it.
3. **Its green answer does not look green.** At the head, where every anchor binds, the same command prints
   `REFUSED LOCALLY … NOTHING WAS MEASURED`, rc 2, after a 45-second control run (52 s in all) [M]. A folder who
   wants "do my anchors bind?" gets a refusal either way and must read which one.

**A second thing rule 4's neighbour says [I], not investigated:** rule 5 of the same exception sends the round after
a coordinator fold to Codex. Round 3 here went to the Claude half, by alternation. Whether the 2026-10-28
alternation rule supersedes rule 5 is not written where I read.

## 6. Composition: `acceptance` and `accept_main`

Command line, in an archive copy, world outside it [M]:

| Input | rc | Printed on | Refused by |
|---|---|---|---|
| `--port 65536` | 2 | stderr | `accept_main` |
| `--port x` | 2 | stderr | `accept_main` |
| no `--world`; an unknown flag | 2 | stderr (usage, no `CANNOT RUN`) | `accept_main` |
| `--port 7391` | 2 | stdout | `acceptance` |
| `--world` inside the repository | 2 | stdout | `acceptance` |
| `--world` not empty | 2 | stdout | `acceptance` |
| `--world` through a symlink loop | 2 | stdout (`CANNOT RUN: OSError: …`) | `acceptance` |
| `--world` under a regular file | 2 | stdout (`CANNOT RUN: NotADirectoryError: …`) | `acceptance` |

- **One rc contract.** Every refusal is 2, and no world directory is created by a refused run.
- **Two channels.** A reader of stdout alone sees nothing for the first three rows. Low.
- **`run` and `acceptance` disagree about a crash, by decision.** Under `--run`, any exception in a fetch is NOT
  RUN, rc 2 (`:647`). Under `--acceptance`, an unlisted exception is a traceback, exit 1. Round 1 decided the
  second. The two are in one script and one docstring; the difference is written at `:959-960` only.
- **Not constructed:** `accept_main` calls `fixture_git.isolated(...)` at `:988` outside `acceptance`'s `try`. A
  failed `mkdtemp` there would be an `OSError` that nothing converts. **[I]**, NOT RUN.

## 7. Decided this slice and not written down

- **"A bug crashes" means exit 1, which is NOT MET's code.** Decision B chose the traceback. Nobody chose the number.
- **A coordinator fold's gate list has no anchor line.** Round 1's fold ran the resolve by hand and said so. Round
  2's did not, and its gate table gave no sign that a line was missing.

## 8. For the coordinator

- **Before the merge: nothing.** No finding here is a BLOCKER. From round 4 the cap files everything else. A fold of
  §3A would edit the thrashing line a third time and move three manifest entries, with no round left to read it.
- **FILE, row 1 — the boundary (S, defect, Low):**

  > **Do:** in `wave1_tree`, convert the map reader's `CannotRun` to `NotRun` beside the `Refused` conversion, and
  > shorten `acceptance`'s clause to `(NotRun, iso.CannotRun, OSError)`. Measured at `cf150b81` in a copy: 133/133,
  > no case changed. Move the Codex H2 mutation to the new line, shrink the OSError entry's anchor, remove the
  > Codex M1 entry (nothing left to mutate), pin 45 → 44. Read the contract once, through the reader's own decoder
  > (S1). Validate what `drive.py` said before using it: `pid` an int that `os.kill` accepts, `pages` a list of
  > strings; anything else is that step NOT MET (S2, S3). Have `mkt_isolate.preflight` return a reason for a port
  > outside 1–65535 (S4), then drop the copy of that range in `accept_main` or keep it and say why. Print
  > `accept_main`'s refusals where `acceptance` prints its own. Decide whether `_kill` may signal a pid the subject
  > named without checking it is the server. **FAILS IF:** a constructed input of architecture review 2026-12-02 §4
  > ends in a traceback.

- **FILE, row 2 — the anchor pass (S, tooling):**

  > **Do:** give `check-plan-code.py` an entry point that runs `anchor_problems` over every manifest and exits 0 or
  > 1, with no control run and no local-duration refusal. Call it from the fold gate list and from pre-push.
  > Rewrite `docs/process-checklists.md` rule 4 of the coordinator-fold exception to name that command; its
  > "there is NO cheap command … until backlog #252 lands" has been false since 2026-10-29. Measured at `ea73ee89`:
  > `--mutate . --only scripts/check-explain-wave1.py` refuses both unbound anchors in 4 s; at `cf150b81` the same
  > command spends 52 s and prints a refusal that is not about anchors. **FAILS IF:** a fold commit with an anchor
  > that resolves nowhere can be pushed without a refusal.

- **Size:** both rows S. Row 1's code change is under 20 lines.

## NOT RUN

- A live `--acceptance` run (a real world, the real server). Every `acceptance` result above is from a stand-in `iso`.
- The mutation sweep, whole or per entry. The manifest consequences in §3A are read from the entries, not applied.
- The two inputs marked "not constructed" (`_kill` on a reused pid; a failed `mkdtemp` in `fixture_git.isolated`).
- Document gates over this file, except `check-docs.py` (rc 0).
- Nothing on GitHub was read; PR #676's CI state is unknown to this review.

VERDICT: FILE
