# Architecture review (Phase 6) — the owner-stop guard, `scripts/check-owner-stop.py` (backlog #998; branch `build-998-owner-stop`)

Convened 2026-12-23 by round 3 of `build-998` (`docs/reviews/coordinator/build-998-r3-coordinator.md`): rounds 2 and
3 each carry findings caused by the fold before them, in the component `check-owner-stop`. Subject:
`scripts/check-owner-stop.py` at `6f5765ab5` (438 lines, 26 cases, 34 mutations), its manifest
`scripts/mutations/check-owner-stop.json`, the one stop it registers (`scripts/check-inventory.py`, `OWNER_STOP`) and
the two `ci.yml` steps that run it. Nothing in `scripts/` was edited by this review; every prototype ran on a
`git archive` copy of the head in a scratch directory. No ADR is reopened: no file in `docs/adr/` names this guard or
the ask store, and ADR-0014 (a guard's `main` is drivable) holds for the proposal (`check-main-drivable.py`, exit 0 on
the prototype). `CONTEXT.md` has no term for an owner stop.

`python3 scripts/check-review-decision.py --subject build-998` at this head (exit 0):

```
ARCHITECTURE_REVIEW — thrashing: 'check-owner-stop' carried fix-induced findings in r2 and r3
```

## Verdict

**REPLACE. Delete `check-owner-stop.py` and put the rule where the stop is decided: `check-inventory.py`'s one stop
site.** When the D1 checkpoint fires with no answer that holds, the gate itself reads the ask store. An OPEN ask whose
file name carries the slug: exit 3, as today, and CI's warning. None: exit 4, which CI's existing wrapper does not
pass. An ask store with any problem: exit 2.

| Question | Answer |
|---|---|
| 1. Thrashing or prose floor? | **Thrashing, of the mechanism kind.** 10 of the 14 findings of rounds 1-3, and 5 of the 6 that a fold caused, come from three jobs the guard has only because it stands OUTSIDE the gate: running the gate, learning the gate's exit code and slug, and relaying what the gate said (Finding 1). None of the three is the rule. Severity fell each round (Major, then Minor and Nit, then Minor) and no reviewer showed a fired stop with no ask exiting 0, so the branch is safe as it stands; the class is not closed. |
| 2. Can a redesign remove the class? | **Yes, measured.** Inside the gate there is no child process, no declaration to read and no output to quote. The prototype is about 33 lines of code in `check-inventory.py` (E4); it gives the same verdict as the branch on all five states of round 2's table (E2). |
| 3. Route | **REPLACE.** 438 lines, 26 cases and 34 mutations removed with the guard and its manifest; 64 lines, 4 cases (net) and an estimated 9 mutations (net) added to `check-inventory.py` (E4). The edge pin goes to `(462, "6e8abe8530ceea56")`, measured. |
| 4. What does it lose? | The registry (a second gate that stops for the owner gets nothing for free), the independence of a second CI step, and the meaning of the gate's rc 3 for anyone who runs it on a tree with no `docs/asks/` (E3). |

## What was measured, and how

Two copies of the head made with `git archive HEAD`: `head` (untouched) and `proto`. In `proto`,
`scripts/check-owner-stop.py` and its manifest are deleted, the six files that only register it are put back to
`origin/master` (`check-plan-code.py`, `check-selftest-counts.py`, `check-fixture-variation.py`, `sweep-costs.json`,
`sweep-growth.jsonl`, `docs/marketplace/shipping-sets.json`; the merge base IS `origin/master`, `122b38170`), and
`check-inventory.py` carries the prototype below. The machine's load average was 75 to 112 throughout.

The prototype, whole (the code, not the cases):

```python
OWNER_ASK = "marketplace-d1-checkpoint"      # replaces the OWNER_STOP dict: nothing outside this file reads it now


def stop_asks(root: Path, slug: str) -> tuple[list[str], list[str]]:
    """(open, answered) stems of the asks under `root` whose name is `<YYYY-MM-DD>-<slug>` or `...-<n>`, `<n>` digits
    only, through the ask store's one reader. ANY problem in the store is CannotRun: the unreadable file may be the ask."""
    spec = importlib.util.spec_from_file_location("check_ask_store", Path(__file__).resolve().parent / "check-ask-store.py")
    store = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(store)
    opened, problems = store.read_asks(root / store.ASKS_REL)
    was, more = store.read_answered_asks(root / store.ASKS_REL)
    problems = problems + [p for p in more if p not in problems]
    if problems:
        raise CannotRun(f"the D1 checkpoint fired and the ask store has {len(problems)} problem(s), any of which may "
                        f"be its ask: {'; '.join(problems)}")
    fits = re.compile(rf"[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}-{re.escape(slug)}(-[0-9]+)?").fullmatch
    return [a["stem"] for a in opened if fits(a["stem"])], [a["stem"] for a in was if fits(a["stem"])]
```

and, at the one stop site in `_main`, in place of the `Its ask:` print and `return 3`:

```python
        print(f"{head}. Stop: Human step H4.", file=status)
        try:
            asked, was = stop_asks(root, OWNER_ASK)
        except CannotRun as e:
            print(f"CANNOT RUN: {e}. Treat this check as NOT RUN.", file=status)
            return 2
        if asked:
            print(f"Its ask is open: docs/asks/{asked[-1]}.md", file=status)
            return 3
        new = (f"docs/asks/<YYYY-MM-DD>-{OWNER_ASK}.md, or ...-2.md, then -3, when that day's name is taken (write it "
               "with /needs-you)")
        if not was:
            print(f"FAIL: the stop has NO open ask: nobody has asked the owner. Its ask: an OPEN {new}.", file=status)
        elif answer is None:
            print(f"FAIL: the stop's ask docs/asks/{max(was)}.md IS answered and inventory.json records no answer: "
                  "record it, exactly as answered.", file=status)
        else:
            print(f"FAIL: the stop's ask docs/asks/{max(was)}.md IS answered, and the recorded answer is over a "
                  "different checkpoint (above). If that ask answers THIS checkpoint, record it, exactly as answered; if "
                  f"not, the owner has not answered this stop: ask again in a NEW ask, {new}. Never edit the record to "
                  "fit an old answer.", file=status)
        return 4
```

The suite's fixture `tree()` gains one parameter, `asks`, whose default is one open ask named for the stop, so the 12
older cases that expect rc 3 still build a world in which rc 3 is true. That default is load-bearing and was checked:
with the slug constant changed, 14 cases go red.

## Findings

### 1. Ten of fourteen findings come from the guard standing outside the gate

Every finding of rounds 1-3, by the mechanism that produced it. "Dissolves" means the code the finding is about does
not exist in the prototype.

| Round | Id | Severity | Mechanism | Caused by a fold? | Under REPLACE |
|---|---|---|---|---|---|
| 1 | CX-1 | Major | running the stop script: a hang hangs the guard | no (first round) | dissolves: no child process |
| 1 | CL-4 | Minor | the same | no | dissolves |
| 1 | CX-2 | Major | matching asks: a file so named about something else passes | no | **survives**, as the stated bound it became |
| 1 | CL-1 | Major | wording: a false cause on a re-fired stop; the guard cannot see why the gate stopped | no | half dissolves: the gate knows whether an answer is recorded, and says so (E2) |
| 1 | CL-2 | Minor | the table: an empty `STOPS` is a silent 0 | no | dissolves: no table |
| 1 | CL-3 | Minor | matching asks: the printed name is taken on the same day | no | **survives**: the numeric tail is kept |
| 1 | CL-5 | Minor | the table: two stops, one slug | no | dissolves |
| 1 | CL-6 | Nit | the table: `codes[-1]` against `max` | no | dissolves: one stop, one code |
| 2 | CL2-1 | Minor | reading the declaration (by import) outside the time bound | yes, in part: r1's CX-1 fix wrote the sentence | dissolves |
| 2 | CL2-2 | Nit | running the stop script: a held pipe reported as "not finished" | yes: r1's CX-1 fix | dissolves |
| 2 | CL2-3 | Nit | matching asks: `max` names `-9` past ten asks a day | yes: r1's `max` | **survives**, declined as before |
| 2 | CL2-4 | Nit | quoting: output neither escaped nor bounded | yes: r1's CL-1 fix added the quote | dissolves: nothing is quoted |
| 3 | CX3-1 | Minor | reading the declaration (from source): a rebinding is accepted | yes: r2's CL2-1 fix | dissolves: no declaration is read |
| 3 | CX3-2 | Minor | quoting: the last line does not say lines were cut | yes: r2's CL2-4 fix | dissolves |

Counted from that table: 14 findings; 10 dissolve, 1 half, 3 survive. Of the 6 a fold caused, 5 dissolve.

The two chains that armed the gate are each three links long, and each fix was reasonable where it stood:

- **Running and reading.** CX-1 (a hang) → a time bound → CL2-1 (the import is outside the bound) → a source reader
  → CX3-1 (the reader misses binding forms).
- **Relaying.** CL-1 (a false cause) → the gate's output quoted → CL2-4 (unbounded, unescaped) → `quoted()` → CX3-2
  (one call site drops the notice).

Applying the method's one test, *can a redesign remove it?*: yes for both chains. So this is the mechanism kind, not
a prose floor: none of the six fold-caused findings is a sentence that outlived a decision.

### 2. Patching CX3-1 cannot terminate, measured

Thirteen ways to bind or change `OWNER_STOP` after its literal, fed to `read_declaration` at the head:

| Accepted (10) | Refused (3, controls) |
|---|---|
| `import sys as OWNER_STOP`; `from os import path as OWNER_STOP`; `def OWNER_STOP()`; `class OWNER_STOP`; `except … as OWNER_STOP`; `match … case OWNER_STOP` — six a wider AST walk could find | a second `OWNER_STOP = …`; `with … as OWNER_STOP`; `for OWNER_STOP in …` |
| `globals()['OWNER_STOP'] = …`; `OWNER_STOP['ask'] = …`; `OWNER_STOP.update(…)`; `exec('OWNER_STOP = 1')` — four no reader of source can find | |

So the PATCH route enumerates Python's binding forms (six today, more with each language version) and still needs a
sentence for the other four. The docstring already has that sentence ("a script that changes it as it runs … is not
noticed"); what is false is the round 2 ruling's "a name bound twice … is refused". The honest patch is therefore one
of words, and it leaves the reader, and round 4, in place.

### 3. The real asks for this stop do not carry the slug

`docs/asks/` on this head holds two asks about the D1 checkpoint, both answered:
`2026-12-18-marketplace-d1-public-bar.md` and `2026-12-19-d1-answer-over-backlog-vocab.md`. Neither is named
`…-marketplace-d1-checkpoint`. Had the stop fired with either still open, the branch's guard and the prototype would
both have refused it. This is a bound of the RULE (the file name is all that is read), not of either design, and it is
why the needs-you skill's sentence about the slug must survive the replacement.

### 4. The backlog row asked for less than the branch built

The row: "an owner-stop exit names its ask file; a guard fails when such an exit fires and no open ask with that name
exists." It names one gate and asks for no registry. The plan's `STOPS` table generalised to stops that do not exist,
and three round 1 findings (CL-2, CL-5, CL-6) are about that table alone. The row's acceptance line ("a synthetic
owner-stop with no matching ask passes the guard") is met by the prototype's first case: a fixture world whose
checkpoint fires, with an empty ask store, exits 4.

## E1. Why the gate fired

Round 2: four findings, all fold-caused (one in part). Round 3: two, both fold-caused. That is two consecutive rounds
with fold-caused findings in one component, which is the arming condition whatever the severity.

## E2. The designs on the reviewers' inputs

Round 2's table of states, on the REAL scripts: `agent-watchdog` removed from both `fired_over` lists of the live
`inventory.json`, so the answered checkpoint re-fires.

| State | Branch (round 2, as recorded) | Prototype (run here) |
|---|---|---|
| live tree, as shipped | 0 | 0 |
| re-fired, no ask | 1 | **4**, "the stop has NO open ask" |
| the ask added, open | 0 | **3**, "Its ask is open: docs/asks/2026-12-23-marketplace-d1-checkpoint.md" |
| that ask answered, nothing recorded | 1, both causes | **4**, the answered ask named, both remedies |
| `-2.md` added the same day, open | 0 | **3**, naming `-2.md` |
| `-2.md` answered and the record restored | 0 | 0 |
| re-fired, `Not An Ask.md` in the store | (rc 2 by its case) | **2**, CANNOT RUN naming the file |

CI's own wrapper (`if [ "$rc" -eq 3 ] … exit 0; fi; exit "$rc"`), run as shell over the re-fired tree: step exit 4 with
no ask, 0 with the warning once the ask is open. So the wrapper needs no change.

The reviewers' other inputs have nothing to run against: a stop script that sleeps (CX-1, CL2-1), one that leaves a
child on its pipe (CL2-2), 200,000 output lines (CL2-4), a rebinding (CX3-1) and 50 lines before rc 4 (CX3-2) are all
inputs to code the prototype does not have. CX3-2 was reproduced at the head first: rc 2, `Its last line: 49`, no
notice.

Fifteen mutations applied by hand to the prototype, one suite run each:

| Result | Mutations |
|---|---|
| 12 killed by a #998 case | no open ask returns 3; answered read as open; an unanchored match; any tail; no tail; problems ignored; `CannotRun` not caught at the site; the no-answer branch always; never; the verdict printed to stdout under `--render`; the slug changed; the store read before the fired check |
| 2 survive, equivalent today | the answered reader's problems dropped; the open reader's problems dropped. Both readers run one `_judge_asks`, which appends problems before it filters on open or answered, so the two lists are equal. Write no mutation for the union |
| 1 survives, unpinned | `asked[-1]` for `asked[0]`: no case has two open asks. Wording only; the exit code does not depend on it |

## E3. What each route loses

| Route | Dissolves | Admits | Size |
|---|---|---|---|
| (a) KEEP and patch CX3-1, CX3-2 | nothing | the next binding form (Finding 2); a round 4, past the cap, on a fold | about +15 lines, +2 cases, +2 to 4 mutations at 8 s each. ESTIMATE, not prototyped |
| (b) rc, step and slug held in `STOPS` | CL2-1, CX3-1 (no reader) | the same fact in two files, held equal by a case in each; running and quoting stay, so CL2-2, CL2-4 and CX3-2's class stay | about −35 lines, −5 cases, −8 mutations. ESTIMATE from the line ranges of `read_declaration` and its cases |
| (c) drop the quoting | CL2-4, CX3-2 | CL-1's remedy leans on "see the step above", which a local run does not have | about −15 lines, −2 cases, −4 mutations. ESTIMATE |
| (b) + (c) | 4 of the 6 fold-caused | the child process and its bound stay (CX-1, CL2-2), and so does the table | about −50 lines |
| (d) the rule in `check-ask-store.py` | — | that script would have to run the gate: the child process again | not sized |
| **(d) the rule in the gate, recommended** | 10 of 14, 5 of 6 fold-caused | see below | **measured**, E4 |

What the recommendation loses, plainly:

1. **The registry.** A second gate that stops for the owner gets nothing from this one. It must call `stop_asks`
   itself, and at that point the function moves to `check-ask-store.py`, the reader's owner. The branch's bound
   ("a new gate that is not registered is invisible") becomes "a gate that does not call it is invisible": the same
   hole, no larger.
2. **An independent second step.** Today the guard runs the gate again, so the rule does not depend on the wrapper.
   After, CI's enforcement is the wrapper passing rc 3 and nothing else. An edit of `-eq 3` to `-ge 3` would pass
   rc 4 as a warning, and no self-test or mutation reads `ci.yml`. Deleting today's step is the comparable edit, and
   `check-ratchet-contract.py` would notice that one (a guard with no caller). This is a real loss.
3. **The meaning of rc 3.** It now says "the stop fired AND an open ask is named for it".
   - *Refused where it was accepted:* a fired stop run on a tree with no `docs/asks/` (a partial copy), or with any
     malformed file in the store, exits 2 where it exited 3. The branch's guard refuses the same states, but in its
     own step; now the gate does. No script calls the gate (`grep` over `scripts/`, `.claude/hooks/`: only `ci.yml`
     runs it), so no caller breaks. NOT VERIFIED for a person's own habit of running it on a copy.
   - *`--render`:* the table is printed before the stop site, so it is on stdout under rc 4 and under this rc 2 as
     well as rc 0 and 3. The docstring's "on rc 0 or 3" must change.
4. **Passing wrongly.** Nothing new found. The two the branch states remain: a file so named about something else,
   and an untracked ask that satisfies a local run and not CI.
5. **Bounds that go with their subjects:** the 60 s bound, the 40-line and 2,000-character quote bounds, and the
   validation of a declared rc, step and slug. The slug is one literal in the gate, pinned by an independent literal
   in a case.

What it gains that was not asked for: on an answered ask with NO recorded answer the gate states the fact
("inventory.json records no answer") instead of offering two causes. With a recorded answer over a different
checkpoint it still offers both remedies, because a later answered ask may or may not be about this checkpoint.

## E4. The cost, both ways

| | Head `6f5765ab5` | Prototype | Source |
|---|---|---|---|
| `check-owner-stop.py` | 438 lines, 26 cases | deleted | `wc -l`; its suite, 26/26 in 5.0 s |
| its manifest | 384 lines, 34 mutations | deleted | `wc -l`; `len()` of the JSON list |
| `check-inventory.py` | 2,157 lines (master: 2,131), 376 cases | 2,221 lines, 380 cases | `wc -l`; suite 380/380 in 16.2 s against 376/376 in 14.9 s |
| of the +64 lines | | about 33 code, 31 suite | 93 added, 29 removed (`diff`) |
| `check-inventory` mutations | 178 (3 for #998) | about 187: the 3 replaced by the 12 killed in E2. ESTIMATE; the manifest was not written | `expected_mutations.py` |
| edge pin | `(464, "11ce20f739583f25")` | `(462, "6e8abe8530ceea56")` | `edge_pairs` over every `.py` of each copy; the head copy reproduces the pinned pair, which checks the method |
| edges moved | | gained `check-inventory.py -> check-ask-store.py`; lost `check-owner-stop.py -> check-ask-store.py`, `-> fixture_git.py`, and `check-selftest-counts.py -> check-owner-stop.py` | `diff` of the two edge lists |
| sweep growth | one row, 419 s | about 9 mutations at the cost table's 2.0 s for this target: of the order of 20 s. ESTIMATE; `check-sweep-growth.py` was not run | `sweep-costs.json` |

On the prototype tree: `check-inventory.py` live exit 0; `check-fixture-variation.py` exit 0;
`check-main-drivable.py` exit 0; `check-ratchet-contract.py` exit 0.

`check-inventory.py` is not in a shipping set (`shipping-sets.json` lists only its manifest, in an exclusion), and
`check-ask-store.py` is, so the new edge pulls nothing unshipped into a package.

## Recommended shape

For a fresh builder, on this branch, on top of `6f5765ab5`.

**Remove.** `scripts/check-owner-stop.py` and `scripts/mutations/check-owner-stop.json`, whole: `STOPS`,
`STOP_TIMEOUT_S`, `QUOTE_LINES`, `QUOTE_CHARS`, `ask_fits`, `declaration_problem`, `judge`, `quoted`,
`read_declaration`, `read_store`, `run_stop`, `_check`, `main` and all 26 cases. In `check-inventory.py`: the
`OWNER_STOP` dict, the `Its ask:` print, and the branch's five #998 cases.

**Put back to `origin/master`** (the branch changed them only to register the guard): `scripts/check-plan-code.py`,
`scripts/check-selftest-counts.py`, `scripts/check-fixture-variation.py`, `scripts/sweep-costs.json`,
`docs/marketplace/shipping-sets.json` (`expected_count` 124 → 123). In `scripts/mutations/expected_mutations.py`
remove the `check-owner-stop.py` pin and set `check-inventory.py`'s count to what the manifest then holds.

**Add to `check-inventory.py`**, as in the prototype above: `OWNER_ASK`, `stop_asks`, the stop site, `import
importlib.util`, and the `asks` parameter of the suite's `tree()` (default: one open ask named for the stop; `None`
builds no `docs/asks/`). Exit codes: 3 fired and asked; 4 fired and no open ask; 2 the ask store has a problem while
the stop fired. The ask store is read ONLY at the stop site.

**Cases that must exist** (nine in the prototype, each seen red under a mutation in E2 unless marked):

1. A fired stop with an empty store exits 4 naming the file to write; the open ask makes it 3 naming that file. One
   case, both halves (the backlog row's acceptance).
2. An open `-2.md` satisfies it beside the answered ask of the same day.
3. Adjacent names do not: `<slug>x`, `x-<slug>`, another slug, `<slug>-b`, a prefix of the slug.
4. Answered and no recorded answer: exit 4, the answered ask named, "records no answer".
5. Answered and a recorded answer over a different checkpoint: exit 4, both remedies, the free name, "Never edit".
6. A store problem while fired is exit 2 and never "no open ask": no directory, a fitting name that is not UTF-8, an
   undated name, an unrelated malformed name.
7. The store is not read when the stop does not fire, or fires and is answered: exit 0 with no `docs/asks/`.
8. `--render` with no open ask: exit 4, the verdict off stdout.
9. `OWNER_ASK` equals an independent literal.
10. NOT PROTOTYPED: the gate run as a process exits 4 (the suite's existing `child` helper), so a dropped
    `sys.exit` is seen; and, if the line naming the open ask should name the LATEST, a case with two open asks.

**Mutations:** the 12 killed in E2, re-anchored in `scripts/mutations/check-inventory.json` in place of the 3 that
anchor to the removed `Its ask:` line. None for the union of the two readers' problems (equivalent, E2).

**Pins.** `check-shipping-sets.py`: `pinned = (462, "6e8abe8530ceea56")`, with one comment line replacing the
branch's three: 461 + 1, gained `check-inventory.py -> check-ask-store.py`, lost none against master. Recompute it
with the script's own `edges_at` before writing it. `scripts/sweep-growth.jsonl`: keep the branch's ONE row and amend
it, seconds and reason, to what `check-sweep-growth.py --base origin/master` then charges.

**Sentences that become false.**

- `.github/workflows/ci.yml`: the comment line "`check-owner-stop`, just below, is what fails …"; the whole comment
  block and both steps `check-owner-stop self-test` and `check-owner-stop`; and in the `check-inventory (live)`
  comment, "Only rc 1 … and rc 2 … fail the job" (rc 4 does too) and the warning's text (rc 3 now means asked).
- `docs/dev-process.md`: the `scripts/check-owner-stop.py` row. Remove it; the rule is `check-inventory.py`'s.
- `docs/process-checklists.md`: the `scripts/check-owner-stop.py` row. Rewrite it as the gate's own exit codes.
- `.agents/skills/needs-you/SKILL.md`: "`check-owner-stop.py` matches the file name" → `check-inventory.py`. Keep
  the rest of that paragraph (Finding 3).
- `scripts/check-inventory.py`: the exit-code paragraph of the docstring ("its last line, `Its ask: …` … which
  `check-owner-stop.py` reads"), the paragraph about `ci.yml` passing rc 3, "on rc 0 or 3" for `--render`, the
  case count (376 → the new count), and the comment above `OWNER_STOP`.
- `scripts/check-shipping-sets.py`: the three #998 pin comments.
- The plan (`docs/superpowers/plans/2026-12-22-status-followups-997-999.md`, Tasks 5 and 6) is not edited; the
  coordinator's next document records that Task 5's guard was replaced.

**Review.** By `docs/review-method.md` (*A redesign restarts the count*), the replacement is new material: its next
round is round 1 with both halves, review id `build-998-redesign-r1-*`, and
`docs/reviews/coordinator/build-998-r3-coordinator.md` gains a `REDESIGNED → build-998-redesign-r1` line. CX3-1 and
CX3-2 are disposed as removed with the code that carried them. CL2-3 stays declined.

## What I could not verify

- **The full mutation sweep, `check-selftest-counts.py`, `check-shipping-sets.py --self-test`, `check-plan-code.py
  --anchors` and `check-sweep-growth.py`:** not run (machine load, and the rules of this review). The edge pin was
  computed with `edge_pairs` directly, not through the suite's pinned case.
- **The mutation count (about 187) and the sweep-growth figure (about 20 s):** estimates. The manifest was not written
  and the cost table's 2.0 s per mutation for `check-inventory.py` was read, not re-timed.
- **Routes (a), (b) and (c):** sized from line ranges, not prototyped.
- **Case 10** (the process-level exit code; two open asks): specified, not prototyped.
- **CI:** nothing was pushed. The wrapper was run as shell on a copy, not in a workflow.
- **Who runs the gate by hand on a partial tree:** no script does; a person's habit cannot be read from the repository.
- **Round 1 and round 2 results in E2's "Branch" column** are as those rounds recorded them, not re-run here.

The prototype, its patch script and the mutation runner are in
`/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/p6-998.yK9p3G/` (`patch.py`, `mut.py`, `edges.py`,
`proto/`, `head/`); a scratch directory, which a reboot may clear. The code above is complete without it.
