Reviewed head: 49269c091bf24378920847e10f94a4c223669e9d

# Plan #811 — round 7 — Claude half (adversarial)

Subject: `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` at `49269c09` (round-6 fold `e1200722`).
Focus as briefed: the r6 fold of Task 3 step 5 (every proof entry now a closed option set), and whether `gh_query`'s
redesign holds.

## Summary

The r6 fold narrowed each proof's OPTIONS. Still, a proof can be beaten without any executing option. In
the two reproductions below, every option is inside the closed sets the r6 fold wrote. **Two commands whose text
spells `git push` are admitted by proof (b) and run the push.** Both reproductions completed: a real bare
`origin` gained a branch. This is the second firing of the second Phase 6's failure (1) through the proof list. Its
**stop condition is met**: cut the proofs to `gh`'s own allowlist and `batch-ci.py` alone.

`gh_query`: no disagreement found. `gh_in_flight` is the only completeness source (plan lines 274–282). `gh_recent`
never certifies (286–293). Task 8 asks only the five status queries. The failed/full rules are one rule.

## Findings

### F1 — BLOCKER — proof (b) `git commit` stores the text, and a trigger-free later segment executes it (fix_induced: no; r6 id: R6-1's class, the proof list)

**Where:** Task 3 step 5, proof (b) (`commit` `-a --all --amend --no-edit -q -m -F --message --file`). The
"Nothing executes the output" condition covers only "every LATER segment of the same pipeline". Step 3 (a segment with
no trigger "is NOT a start and nothing more is asked of it").

**Reproduction (RUN, git 2.49.0, scratch repo with a local bare `origin`):**

```
git commit -a -m 'git push origin HEAD:refs/heads/feat2' && git log -1 --format=%s | sh
```

Result: `To ../origin.git  * [new branch] HEAD -> feat2`, rc 0; `origin` lists `feat2` after, not before.

**How the plan's classifier reads it:**

- Segment 1 holds the trigger. Step 4 reads no start (`git commit`). Proof (b) applies: `-a` and `-m` are in the
  closed set, no global option, no redirect, no `${NAME:=}`. The segment is PROVEN.
- "Nothing executes the output" asks only about later segments of the SAME PIPELINE. `&&` ends that pipeline.
- Segment 2 (`git log -1 --format=%s`) and segment 3 (`sh`) hold no `gh` and no `git … push`, so step 3 says they are
  not starts and nothing more is asked.

Result: no `Start`, and the push is admitted at the limit. The text SPELLS the start, so this is not §5.4's
textual bound.

**Why the r6 narrowing could not catch it:** the round-6 audit asked one question of each entry: *does an
OPTION execute what it is given?* The "no file is written" condition asks the same of a redirect. Neither
asks whether the proven command stores the given text in DURABLE STATE that a later segment can read without
spelling a trigger. These commands do:

- `git commit -m` and `-F` store it in a commit message.
- `git stash push -m` stores it in a stash message.
- Proof (a)'s `gh issue create --body` stores it on GitHub. `gh issue view N --json body -q .body | sh` holds `gh`,
  but proof (a) checks output execution only "when the words after `gh` hold a trigger of their own". This
  variant is NOT RUN (no network).

### F2 — BLOCKER — proof (b) `git commit --amend` (in the closed set) opens the editor, and `GIT_EDITOR` is a skipped word (fix_induced: yes — R6-1's fold kept `--amend` and its audit excluded `-e` "an editor" but not `--amend`)

**Where:** Task 3 step 5 (b), and the round-6 audit line "`git commit`: `-e`/`--edit` … open an editor … KEPT,
NARROWED". The closed set keeps `--amend`. With no `-m`/`-F`, `--amend` opens the editor exactly as `-e` does. A
`git commit -a` with no message does the same. The skipped-words condition refuses only skipped words that hold
a trigger, and `GIT_EDITOR=sh` holds none.

**Reproduction (RUN, same fixture):**

```
git commit -a -m 'git push origin HEAD:refs/heads/feat' && GIT_EDITOR=sh git commit --amend
```

Result: `To ../origin.git  * [new branch] HEAD -> feat`, rc 0. The editor `sh` executed `COMMIT_EDITMSG`, which
holds the first segment's message. The editor runs although stdin is not a terminal (`</dev/null`).

The plan reads it as follows. Segment 1 is proven by (b), as in F1. Segment 2 holds no trigger. Even with a
trigger (say `-- push` appended), (b) proves it: `--amend` is in the set, and `GIT_EDITOR=sh` is a skipped
word with no trigger. **A listed proof executes what it is given, which is failure (1)'s second clause.**

The same applies through the other environment routes that skipped `NAME=value` words reach:

- `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_0`/`GIT_CONFIG_VALUE_0` can set `core.editor`, `core.hooksPath` or a textconv
  driver without spelling a trigger.
- `GIT_PAGER`/`PAGER` are inert here only because the Bash tool's stdout is not a TTY. That was judged, not run.

**Fix for F1 and F2:** the stop condition the second Phase 6 wrote. The proof list is the wrong tool. Cut the
proofs to `gh`'s own allowlist (proof a, restricted to subcommands that store no text a later segment reads:
drop `issue`, `gist`, `label` and anything with `--body`) and `batch-ci.py` (proof d). Drop (b), (c), (e) and the
`for` header. P18's price rises; that is a false refusal, the price P18 states.

If a narrower patch is preferred, it must close BOTH routes, and it is the eleventh patch to an open set:

- No skipped `NAME=value` word before a proof.
- Drop `--amend`, and require `-m`/`-F` on `commit`.
- A proven segment that stores text (commit, stash, issue, gist) makes EVERY later segment of the whole command a
  required shape, not only the later segments of its pipeline.

**Rows to add:** row 42 gets both reproductions above, as literal commands, each ONE case. Two mutations are
added: "the output-execution condition looks only at the pipeline" (names the F1 case) and "`--amend` stays in
(b)'s set" (names the F2 case).

### F3 — Low — the round-6 audit's method cannot falsify what it claims (fix_induced: yes, R6-1)

The audit lines say "an executing option was looked for in each". Both F1 and F2 pass that question.
The method audits options. The failure lives in state and environment. Any future entry added "only for a
command that executes nothing it is given" will be judged by the same blind question. **Fix:** if any proof
survives, state the audit question as *can anything this segment is given reach an exec, through its options,
its environment, its hooks or editor, or durable state a later segment reads?* Add a row per route.

## Questions (1)–(7), briefly

- (2) fail-loud, (4) race, (5) hook channel, (6) S1b: not re-examined beyond the rows already folded; nothing new
  found in the sections read (Task 3 in full, *Interfaces* lines 232–308, the r6 coordinator note, the second
  Phase 6).
- (3) classification: F1 and F2 are misses. A merge stays not gated (rows 19, 29).
- (7) test-first: rows 36–42 are literal lists, which is correct. The mutations would not go red on F1 or F2, since
  no row holds them.

## Commands run

| Command | rc | What it showed |
|---|---|---|
| `bash r7probe.sh <world> r7cmd2.txt` (F1 command) | 0 | the push ran: `origin` gained `feat2` |
| `bash r7probe.sh <world> r7cmd1.txt` (F2 command) | 0 | the push ran via `GIT_EDITOR=sh git commit --amend`: `origin` gained `feat` |
| `git --version` | 0 | 2.49.0 (the audit's version) |
| `python3 scripts/record-review-verdict.py --help` | 0 | usage read |

Scripts: scratchpad `r7probe.sh`, `r7cmd1.txt`, `r7cmd2.txt` (outside the repository).

## NOT RUN

- `gh issue create --body … && gh issue view … | sh` (no network, per the brief).
- The `GIT_CONFIG_*` routes (core.hooksPath, textconv): judged, not run.
- `GIT_PAGER`/`PAGER` under a TTY: judged, not run.
- The plan's fenced code (`run_all`, `has_trigger`) was not re-extracted this round. Phase 6 ran it.
- The prototype classifier the coordinator measured with: not available to this half. Its verdict on F1 and F2 was
  derived by hand from step 3–5's text, not executed.

VERDICT: NOT CONVERGED
