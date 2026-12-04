Reviewed head: 7902edb32301a0e7baba409690178396653d4097

# Plan 811 (concurrency capacity gate, S1 + S1b), round 9, Claude half

Subject: `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` at 7902edb3. Focus taken from the
brief's round-9 context: (a) a LITERALLY spelled CI start that `has_trigger` misses, (b) an at-limit `unread`
command that is admitted, (c) whether P20's normalisation breaks an earlier case. The *Interfaces* code block
(`_SPLICE`, `_WORD`, `has_trigger`, `run_all`) was extracted verbatim with `awk` and RUN.

## Findings

### B1 — BLOCKER — ANSI-C quoting (`$'\x67h'`) is a literal spelling and leaves `has_trigger` false — fix_induced: yes (r8 fold / P20)

**Where:** *Interfaces* `_SPLICE` / `has_trigger` (plan ~line 260-272); Task 3 step 3, the "Not seen, by the
spec's bound" list (plan ~line 495-496), which files `$'\x67h'` under "a parameter or command expansion".

**Evidence (constructed input, observed output).** A command file with three lines, run by `/bin/bash`
with stand-in `gh` and `git` executables first on `PATH` (each prints `RAN <name> <args>`):

```
$'\x67h' pr create --fill        ->  RAN gh pr create --fill
$'\147h' pr create               ->  RAN gh pr create
$'\x67it' pu$'\x73'h origin feat ->  RAN git push origin feat
```

The plan's extracted `has_trigger` on the same three lines (read from that file): `False`, `False`, `False`.
So all three reach P4's early return and are admitted at the limit with nothing printed.

**Why this is not P20's bound.** P20 puts out of scope "a command word BUILT at run time by expansion, glob
or alias". `$'…'` is not an expansion: bash's manual lists it under QUOTING ("ANSI-C Quoting": "Words of the
form `$'string'` are treated specially … backslash-escaped characters replaced as specified by the ANSI C
standard"), the token is decoded when the line is parsed, and nothing is built at run time. P20 itself
treats `$'…'` as a quoting form (it deletes the `$` of `$'…'` precisely so that `$'gh'` triggers). Step 3's
listing of `$'\x67h'` beside `${G}t` and `$(printf gh)` is therefore a mislabel, and it contradicts the
spec's §5.4 FAILS IF: "any command in §5.1's 'refused at the limit' rows, typed as the outer command, starts
a run while the count in flight is at the limit and no refusal was printed". `$'\x67h' pr create` is typed as
the outer command; no script, alias or `python -c` is involved (§5.1's named bound).

**Fix (cheap; no measured-price change expected).** In `has_trigger`, before `_SPLICE`, replace each
`$'…'` body by its bash ANSI-C decoding (`\xHH`, `\NNN` octal, `\uHHHH`, `\UHHHHHHHH`, `\cX`, and
`\a \b \e \E \f \n \r \t \v \\ \' \" \?`; an unknown escape keeps its backslash, which `_SPLICE` then
deletes, an over-approximation that only costs `unread`). Add to Task 3 row 43 the three commands above as
cases of their own (each `has_trigger` true and `counts=True`); add a mutation "the `$'…'` decode is
removed" naming one of them; strike `$'\x67h'` from step 3's not-seen list. Re-measure P18/P20's `unread`
count on the prototype (expected unchanged: a `$'\` escape in a command word is rare).

### M1 — Medium — `git-push` via git's exec path is a literal `git push` that does not trigger — fix_induced: no

**Where:** Task 3 step 3 (the word `git` with a later word `push`).

**Evidence.** `/usr/local/opt/git/libexec/git-core/git-push -h` prints `usage: git push [<options>] …` (rc 0)
on this machine: the exec-path binary is git dispatching on argv[0]. `has_trigger('/usr/local/opt/git/libexec/git-core/git-push origin feat')`
returned `False` (the word is `git-push`, whose basename is neither `gh` nor `git`). Typed as the outer
command, it pushes.

**Fix.** Treat a word whose basename is `git-push` (and, for `gh`, nothing extra is needed) as a trigger;
add it to row 43. Or, if the coordinator holds this is a different command from §5.1's `git push`, name it
in *Bounds* beside the alias/expansion class so the soundness claim of P20 is not stated wider than tested.

### L1 — Low — `git send-pack` starts the same `synchronize` and is not named in *Bounds* — fix_induced: no

**Evidence.** `has_trigger('git send-pack origin refs/heads/feat')` returned `False`;
`$(git --exec-path)/git-send-pack` exists. §5.1's table names `git push`, so this is outside the FAILS IF,
but it is a literal outer command that updates a pull request's head.

**Fix.** One line in *Bounds*: plumbing pushes (`git send-pack`, `git-push` if M1 is not fixed) are not
read. Optionally add `send-pack` beside `push` in the trigger's second word (cost: near zero).

## Checked and not refuted

- (b) An at-limit `unread` start: traced `answer` step 5's mapping and Task 4's in-order sibling rule. An
  `unread` start has `counts=True` and empty `replaces`, so `decide` refuses it at the limit whether it sits
  before or after an admitted sibling push (the push exception requires every heavy run in flight to be in
  `replaces` of THAT start). Override admits it with no reservation (P19, decided). No at-limit admission
  found. Below the limit, `sudo gh pr create && gh pr create --head x` admits both (P19's stated cost: an
  unread start is not a provisional reservation), so not a finding.
- (c) P20's normalisation against earlier cases: row 43's eight spellings all `True`; row 41's
  `hub pull-request`, `ls -la`, `G=gi; ${G}t push origin feat` all `False` as the plan says;
  `git -c alias.p=push p origin feat` `True`. `git remote set-url --push` stays trigger-free (`--push` is one
  word under `_WORD`). No earlier case changed its answer in what I ran.

## What I ran

| Command | rc | Result |
|---|---|---|
| `awk` extract of the *Interfaces* block to scratch `ht.py`; `python3 -I t.py` over 19 spellings | 0 | row 43's eight `True`; the three `$'\…'` spellings, `git-push` path, `git send-pack` `False` |
| `PATH=<stub bin>:$PATH /bin/bash cmds.sh` (three ANSI-C lines) | 0 | `RAN gh pr create --fill`, `RAN gh pr create`, `RAN git push origin feat` |
| `has_trigger` over the same `cmds.sh` lines | 0 | `False` ×3 |
| `/usr/local/opt/git/libexec/git-core/git-push -h` | 0 | `usage: git push …` |
| `python3 scripts/record-review-verdict.py --help` | 0 | usage read |

## NOT RUN

- No case of the built reader (Tasks 3-5 are a plan; only the *Interfaces* code exists to run).
- No `gh`/network call (brief); no live S1b probe; the S1b concurrency-group questions (6) were not
  re-examined this round beyond rounds 1-8's folds.
- The P18/P20 corpus prototype was not re-run, so B1's fix's effect on the `unread` price is unmeasured.
- Questions (2), (4), (5), (7) beyond the round-9 focus were not re-audited.

VERDICT: NOT CONVERGED
