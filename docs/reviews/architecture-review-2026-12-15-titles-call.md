# Architecture review (Phase 6) — what a timed-out title call is SAID to have done (backlog #967 slice S1)

Convened 2026-12-15 by round 3 of `titles-s1` (`docs/reviews/coordinator/titles-s1-r3-coordinator.md`): rounds 2
and 3 each carry a finding caused by the fold before it, in the component `titles-call`. Subject: `call_model` in
`scripts/transcript_browser.py` at `f91214fd5`, its `except BaseException` handler (`:461-487`). Nothing was
implemented here; this document names the change and the fold makes it. No ADR is reopened: none in `docs/adr/`
decides this subject, and `CONTEXT.md` has no term for it. The earlier Phase 6 review of this plan
(`architecture-review-2026-12-15-transcript-titles-pass.md`, the pass as one child process) is taken as settled and
is not touched by anything below.

`check-review-decision.py --subject titles-s1` at this head, run for this review:

```
ARCHITECTURE_REVIEW — thrashing: 'titles-call' carried fix-induced findings in r2 and r3
  scope-rank: titles-call — titles-call leads by 1 (n1=3 n2=2)
              ranking: titles-call > titles-parse > titles-key > titles-pass
```

The component that armed the review and the component `review_scope` ranks first are the same one.

## Verdict — a design defect, a small one, and the cure is a deletion

**The defect.** After a timeout, `call_model` chooses between three sentences: "no answer in N s", "the call
exited but its output stayed open for N s", and (since round 3) "…whether the call exited could not be told
(SIGCHLD is ignored)". The choice is a claim about WHY nothing came back. It is made from three readings of
process state: a `poll()` before the kill, the `returncode` after the reap, and the process's SIGCHLD disposition.
None of the three is a reliable witness of the cause, and each fold added one to cover the last one's blind spot:

| Round | What the fold added | What the next round found in it |
|---|---|---|
| r1 fold (Claude L3) | `exited = p.poll() is not None` before the kill | R2-CX-L1: a child that exits between that `poll()` and the kill reads "no answer" |
| r2 fold (R2-CX-L1) | `exited = exited or returncode >= 0` after the reap | R3-CL-L1: under `SIGCHLD = SIG_IGN` CPython records 0 for a killed child, so it reads "exited" |
| r3 fold (R3-CL-L1) | `blind = getsignal(SIGCHLD) is SIG_IGN`, checked before `exited` | **found by this review, below** |

**The next one is already there.** The round-3 fold checks `blind` first and then claims the exit "could not be
told". Under `SIG_IGN` the pre-kill `poll()` still tells a running child (`None`) from one that is gone (not
`None`): only the CODE is lost. So a run that really exited while its output was held open now gets a sentence
that says its exit could not be told, when the `poll()` on the line above had just told it. EXECUTED for this
review (Python 3.14.4, a fake binary in the scratchpad, no model call, `SIGCHLD` set to `SIG_IGN`):

```
running child, poll(): None
killed child, returncode: 0
child that EXITED 7 by itself, poll(): 0
call_model under SIG_IGN, run exited + output held -> no answer in 3 s, and whether the call exited
                                                      could not be told (SIGCHLD is ignored)
poll() results seen inside call_model: [0, 0]
```

That is a fourth finding of the same class, caused by the round-3 fold, in the same handler. A round 4 would have
reported it or one like it. Others of the class are reasoned, not run: `SA_NOCLDWAIT` set without `SIG_IGN`, and
a `waitpid(-1)` elsewhere in the process, each give the same substituted 0 and are invisible to `getsignal`.

**"Can a redesign remove it?" — yes.** If the handler makes no claim about whether the call exited, none of the
four findings can be stated. That is the test `review-method.md` (*The stop condition*) gives for a mechanism
defect, as against a branch-coverage or prose floor. It is a mechanism defect of the shape that document calls a
stale credential: the sentence needs a fact the handler has no sound way to obtain.

**It is small.** Every one of these findings is about a sentence. No call was ever cached, titled or retried
wrongly because of it. Both reviewers who met it said so and proposed a stated bound, not code: round 1 ("**Fix:**
optional … If not fixed, state it as a BOUND", `docs/reviews/claude/titles-s1-r1-claude.md:128-129`) and round 3
("Do not add more machinery. The reason sentence cannot be made exact without one, and it is only a sentence",
`docs/reviews/claude/titles-s1-r3-claude.md:129-130`). The coordinator chose code both times. That choice is what
thrashed.

## Does anything depend on the reason? — the consumers

The reason is a string from the moment it leaves `call_model`. Every consumer in S1, in order
(`scripts/transcript_browser.py` at `f91214fd5`):

| Where | Code | What it does with the reason |
|---|---|---|
| `:559-560` | `except TitleFailed as exc:` / `return str(exc)` | turns it into a string; no test of its content |
| `:581-582` | `if isinstance(got, str):` / `failed[key] = got` | tests only that it IS a string (a failure), stores it |
| `:568` | `"failures" if len(failed) >= TITLE_FAIL_STOP` | counts failures; reads no reason |
| `:584` | `cache[key] = {…}` in the `else` branch only | nothing is cached for any failure, whatever its reason |
| `:526-527` | `elif k in why:` / `s["sum"] = {"state": "failed", "why": str(why[k])}` | copies it onto the section |
| `:588-589` | `"failed": len(failed), … "why": failed` | returns the count and the dict |

The consumers the plan still has to build (`docs/superpowers/plans/2026-12-15-transcript-titles.md`), read for
this review:

| Where in the plan | Code | What it does with the reason |
|---|---|---|
| `:1789` (`title_rounds`, S2) | `why.update(rep.get("why") or {})` | merges the dicts |
| `:2085` (`section_head`, S3) | `f' … ⚠ title FAILED ({html.escape(str(sm.get("why", "")))}) — showing the message'` | prints it |
| `:2500` | "**Not built by this plan:** … retrying a failed section sooner than the next Refresh" | every failure waits for the next Refresh alike |

No line, built or planned, branches on what the reason says. Every failure is: no title, nothing cached, the
section marked failed with the sentence in brackets, due again at the next Refresh. The three timeout sentences
buy a reader a different bracketed phrase and nothing else.

Two more facts from the plan settle which sentence to keep:

- Decision 8 (`:228-229`): "The reason is a CLASS of failure (`no answer in 45 s`, `the reply was not the JSON
  object asked for`), never model or transcript text." The plan's own example of the timeout reason is the plain
  one.
- Task 2's code as planned (`:718`): `raise TitleFailed(f"no answer in {timeout:g} s") from None`, with no
  `poll()` before it. The exit classification is not in the plan. The round-1 fold added it.

So collapsing to one sentence does not move the spec or the plan. It returns the handler to what the plan wrote.

## Recommendation — ONE sentence for a timeout; the handler reads no process state

**The change, in `call_model`'s handler.** Keep everything that carries behaviour: `except BaseException`, the
kill, the bounded reap, closing the pipe without draining it, and raising a non-timeout exception again. Delete
the three lines of classification state (`exited` twice, `blind`) and two of the three raises:

```python
        except BaseException as exc:
            p.kill()
            try:
                # reap it; never drain its pipe, which a process it started may hold open until the group dies
                p.wait(timeout=KILL_DRAIN)
            except subprocess.TimeoutExpired:
                pass
            finally:
                p.stdout.close()
            if not isinstance(exc, subprocess.TimeoutExpired):
                raise
            raise TitleFailed(f"no answer in {timeout:g} s") from None
```

**No returncode in the timeout sentence.** The brief for this review offered "one reason plus the raw returncode
as data". This review recommends against it. After the kill the code is `-9`, or the run's own code if it won the
race, or 0 under `SIG_IGN`: putting it in the sentence puts the same racy reading back on the page, and the next
review reads it as a claim. "No answer in N s" says what the module SAW (`communicate` did not return in N s) and
nothing about why. The reasons on the non-timeout paths keep their `(exit N)`: there `communicate` returned and
the code came from an ordinary wait.

**The bound replaces the code**, in the docstring where the "⟳ r1 … a run that EXITED while its output stayed
open … is said to have done that" sentence is now. Suggested text: *"BOUND: `no answer in N s` says what this
module saw — nothing complete came back in N s — never why. A run that printed its answer and exited while
something it started held its output open reads the same as one killed at the limit. Either way the call is
failed, nothing is cached, and the section is due again at the next Refresh."*

**The `SIG_IGN` bound on the non-zero-exit rule stays, moved.** `if p.returncode != 0:` (`:498`, R1-CX-M2) does
carry behaviour: it decides title or failure. It is not part of the thrash (`fix_induced: false`) and is not
changed. Its blind spot under `SIG_IGN`, now written in the handler's comment, moves next to that line. Whether
S2's parent restores `SIG_DFL` before it starts a pass child is still S2's to decide.

**Measured on a scratch copy** (`git archive HEAD scripts docs/explainers`, the handler replaced as above, the
suite run once): the cases that turn red on the call are exactly four, 2.11, 2.12, 2.13 and 2.14, each with
`got 'raised TitleFailed: no answer in 1 s'`. ⚠ The copy has no `node_modules`, so eight jsdom render and search
cases read CANNOT RUN there; treat those eight as NOT RUN in the copy. They are green in the worktree (87/87 at
`f91214fd5`, run for this review) and the change does not reach them. `scripts/transcript_browser.py` goes from
1800 to 1784 lines before any case is removed.

**Scope of the fold.**

| What | Change |
|---|---|
| `call_model` handler | as above: 16 lines fewer; `exited`, `blind` and two raises gone |
| `call_model` docstring | the r1 "said to have done that" clause becomes the bound; the `SIG_IGN` bound moves to `:498` |
| Case 2.12 (poll/kill race), 2.13 (own signal before the poll), 2.14 (`SIG_IGN`) | **deleted** — each asserts only which sentence is chosen |
| Case 2.11 (held output) | **kept, re-pointed**: it is the only case where something holds the call's output open, so it is the only one that shows the call still ends and is `TitleFailed` when the pipe never closes. It expects `no answer in 1 s`. Its `exited_first` seam and its returncode assertion go: with one sentence the order no longer matters, and the code may be 0 or `-9` |
| Case 2.3 | unchanged (`no answer in 1 s`, `-SIGKILL`) |
| Suite | 87 → 84 cases; the self-test declaration and `check-test-counts` follow |
| Mutations **deleted** (6) | `exited = False` (r1, expects 2.13); the r2 line deleted (2.12); `>= 0` dropped (2.3); `blind = False` (2.14); `if blind and not exited:` (2.14); the `is not SIG_IGN` inversion (2.3) |
| Mutation **re-bound** (1) | "only a timeout kills and reaps the title call" — its anchor includes the `exited = p.poll() is not None` line; the new anchor is `except BaseException as exc:` plus the `p.kill()` line. Still expects 2.9 |
| Mutation unchanged | "a non-timeout exception … reported as no answer" (anchor `if not isinstance(exc, subprocess.TimeoutExpired):` survives; expects 2.9) |
| Ledgers | the pin in `expected_mutations.py` 84 → 78; `sweep-costs.json` re-priced from three timed runs; the `titles-s1-core` growth row re-stated (it goes down) |

No new mutation is proposed for 2.11. One that drains the pipe after the kill would hang for the grandchild's
life, and a mutant that hangs is paid for in sweep seconds; the case is kept as a case.

**Not recommended: keep as is.** To keep the handler, this review would have to say why the next fold will not
thrash. It cannot: the fourth finding above was produced in one run.

## The stop condition

After this fold the handler reads no process state to choose its words, so the class has nothing left to be
wrong about. The fold's review is past the round cap (`review-method.md` §0 Q4c), so its findings are FILED unless
a BLOCKER in any case. On top of that:

> **The observation.** The round that reviews this fold carries a finding in `titles-call` that its header marks
> `fix_induced: true`.
>
> **What happens then.** Folding stops for this component. The finding is filed as a backlog row. The sentence
> stays `no answer in N s` and the bound stays as written. In particular, no fix is taken that puts a read of
> `p.poll()`, `p.returncode` or signal state back between `except BaseException` and the timeout's `raise`.

**What would make this verdict wrong.** A consumer that branches on the reason: a retry policy, a count per
reason, a different mark on the page. None exists and the plan builds none (the table above). If one is ever
wanted, the distinction belongs in a typed field made from an observation that can be trusted, and it is a spec
change, not a fold.

## What was decided here that was not written down

- A failure reason on the transcript page is DISPLAY ONLY. Nothing may come to depend on its wording without a
  spec change. The plan implies this (Decision 8) and no line says it.
- In this slice a reviewer's "optional; or state it as a BOUND" was twice answered with code. For a finding whose
  only effect is a sentence, the bound is the default answer and code is the exception that needs a reason.

Neither is turned into a rule by this document. Both are for the coordinator to file or drop.
