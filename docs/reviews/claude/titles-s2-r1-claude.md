Reviewed head: 4e4fe77ec0221d8ab7bee0da7641bbae8392c6e8

# titles-s2 — round 1 — Claude half (backlog #967 S2, plan Tasks 4–5)

Reviewed: `git diff 1961b5b2b..4e4fe77ec` on branch `titles-s2-page` (3 commits). I read it against plan Task 4
(line 1035) and Task 5 (line 1984) of `docs/superpowers/plans/2026-12-15-transcript-titles.md`. The mandate was to
REFUTE that the branch is correct. I traced the code rather than its comments.

**What I ran.** EXECUTED marks a result that was run. Everything else is reasoning.

- `python3 scripts/transcript_browser.py --self-test`: **130/130 passed, rc 0**, 69 s real. EXECUTED.
- `check-plan-code.py --anchors`: every anchor resolves exactly once (118 manifests, 9174 entries). EXECUTED.
- Manifest `scripts/mutations/transcript_browser.json` has 125 entries, and the pin in `expected_mutations.py` is
  also 125. EXECUTED.
- A scratch probe (outside the repository) with `SIGCHLD = SIG_IGN` set before a `start_new_session` Popen.
  `os.waitid(P_PID, pid, WEXITED|WNOHANG|WNOWAIT)` after the child exited **raised `ChildProcessError`**. This is
  the call `_exited` makes. EXECUTED (macOS).
- I ran no mutants and no full sweep. I called no real model. I read nothing under `~/.claude/projects`, and I
  touched nothing on port 7391.

## What I tried to refute and could not

- **Paid boundary.** `run_pass` and `start_pass` have only two production callers:
  - `refresh_response` (`scripts/transcript_browser.py:1127`), reached only from the POST route
    (`scripts/explainer-serve.py:4025`);
  - `title_rounds`, reached only from `main` under `--title-rounds`.

  `build` and `page_response` have no route to a pass. Importing the module starts nothing. `--title-pass` refuses
  unless it is its own group leader AND `titles.on` exists. Inside the suite, `call_model` refuses any binary that
  is not an absolute path under `td`. Every pass child gets `--suite-bin`, and every self-test `run_pass` names
  fixture projects. `CONFIG["projects"]` is set to `proj` before `refresh_response` runs (`:2453`).
- **Escaping.** The title, the gist, the failure `why`, the header note and `titles_how` all go through
  `html.escape`. The gist never reaches `md()`. The busy label is one of two fixed strings. Case 5.8 runs a hostile
  title and gist under jsdom.
- **Report reading.** The read is bounded three ways: by time (`select` with the remaining time), by size
  (`REPORT_MAX`), and by the EOF grace before the kill. Each of these failures reads as broken: a nonzero exit, a
  report that does not parse, and a report that is not a dict. The group is killed before the reap, so the pgid
  still names the pass. stderr goes to DEVNULL.
- **Cache.**
  - One writer: the flock on the directory is held for the child's whole life. `os.open` is non-inheritable, so the
    call grandchildren do not hold it.
  - Writes are atomic through `write_private`.
  - A torn or foreign file is refused with a note, and the next save replaces it.
  - Retention compares times, not strings.

## Findings

| # | Sev | Where | Finding |
|---|---|---|---|
| L1 | Low | `scripts/transcript_browser.py:795-803`, `:699-710`, `:488-490` | S1 handed the inherited-`SIGCHLD = SIG_IGN` question to S2. S2 never answers it. |
| L2 | Low | `scripts/transcript_browser.py:416`, `:658-696`, `:589` | `TITLE_PASS_LIMIT` leaves no margin for the child's startup or its final save. The mutant that names the property dies only on a literal. |
| L3 | Low | `scripts/transcript_browser.py:982`, `:904` | After a pass that ran past its limit, or broke, the header says "0 new" even when that pass saved titles. |
| L4 | Low | `scripts/transcript_browser.py:2650-2652` | `--title-rounds N` throws away a finished round's report and builds no page when a LATER round reads `busy`. |
| I1 | Info | `scripts/transcript_browser.py:592-609` | Two pages in one `.cache/transcripts/` share `titles.json` and `titles.on`. |
| I2 | Info | `scripts/transcript_browser.py:477-486`, `:699-710` | If the server dies mid-pass, a timed-out call's descendants are orphaned. |

### L1 (Low): the inherited `SIGCHLD = SIG_IGN` question is still open

S1 left this question to S2. The comment at `:488-490` says so: "Whether the pass's parent restores SIG_DFL before
it starts a pass child is slice S2's to decide". Nothing in S2 decides it.

`start_pass` does not reset the disposition. `Popen`'s `restore_signals` covers SIGPIPE, SIGXFZ and SIGXFSZ, not
SIGCHLD. `pass_main` does not reset it either.

**Failure scenario.** The explainer server, or the shell that runs `--title-rounds`, was started with SIGCHLD
ignored.
- In the PARENT, the kernel auto-reaps the pass child. `_exited` then raises `ChildProcessError` (measured), from
  inside `read_pass`'s `try`. Every Refresh that reaches EOF becomes a 500 "ChildProcessError". The failure is loud,
  but every Refresh is broken.
- In the CHILD, the disposition is inherited across exec. `call_model`'s `p.returncode != 0` rule goes blind, which
  is S1's stated bound. A model run that printed a success and exited nonzero is then cached as a title.

**Fix.**
1. Set `signal.signal(signal.SIGCHLD, signal.SIG_DFL)` as the first line of `pass_main`. This closes the
   child-side hole for every call.
2. In `start_pass`, pass `preexec_fn`/`process_group`, or document that the parent's own disposition is the
   caller's.
3. Catch `ChildProcessError` in `_exited` and read it as "exited, status unknown", so the report is classified as
   broken and does not raise.
4. Replace the comment at `:488` with the decision.

### L2 (Low): `TITLE_PASS_LIMIT` has no margin, and its mutant dies only on a literal

The parent's clock starts at `Popen`. The child's `began` starts after interpreter startup, imports and argparse.
The child's last call may start at `began + 90 - ε`. `communicate` times out at `+45`. `p.wait(KILL_DRAIN)` can
then take up to 5 s when the killed binary is stuck in the kernel. The final `save_titles` (two `git check-ignore`
subprocesses plus a write) and the `print` come after all of that.

The worst case therefore ends at `startup + 140 + save` on the parent's clock, which is past
`TITLE_PASS_LIMIT = 140`. In practice the KILL_DRAIN wait is milliseconds, and the margin is about 4-5 s.

**Failure scenario.** A call hangs at the deadline edge, and the killed binary is slow to reap. The parent returns
`{"limit": True}` and kills the child mid-save.
- The pass's `why` reasons are lost, so the sections read "not yet titled" instead of "title FAILED (no answer in
  45 s)".
- An `os.replace` interrupted by SIGKILL leaves a `.titles.json.*.tmp` in the cache directory. The
  `except BaseException` cleanup cannot run under SIGKILL.

The mutation "the parent's limit leaves out the call timeout" is killed only by P7's literal
`"past its 140 s limit" in pass_note(r7)`. It dies because the printed number changed, not because a pass whose
last call ran its full timeout was cut short.

**Fix.**
1. Hand the child a wall-clock end. The parent computes `time.time() + limit - REPORT_GRACE - KILL_DRAIN - margin`.
   The child derives `deadline` from it, so the child's deadline is measured on the parent's clock.
2. Or add an explicit startup-and-save margin to `TITLE_PASS_LIMIT`.
3. Add a case with small knobs (`deadline=1`, `timeout=2`) and a fake that answers just inside its timeout on the
   last call. Assert that the report, not `limit`, comes back under the formula's limit. Re-bind the mutant to that
   case.

### L3 (Low): "0 new" after a pass that saved titles

`build` takes `new` from `r.get("new", 0)`. A pass that ends as `{"limit": True}` or `{"broken": rc}` carries no
`new`, but it has saved every `TITLE_SAVE_EVERY` titles along the way.

**Failure scenario.** A pass saves 10 titles and is then killed at its limit. The header reads
"N titled · 0 new · … · ⚠ the title pass ran past its 140 s limit … the titles it saved are shown". The "0 new" is
false.

**Fix.** Omit the `new` part when the report has no `new` ("new: unknown"). Or count new titles as the cached keys
before the pass subtracted from the keys after it.

### L4 (Low): a later busy round aborts `--title-rounds`

`title_rounds` stops on any report whose `stop` is not `calls` or `deadline`. A busy report therefore ends the loop,
and it returns `{**busy_rep, **totals}`. `main` then raises `CannotRun("a title pass is already running")`, returns
rc 2, and builds no page.

**Failure scenario.** `--title-rounds 5`. Round 1 titles 60 sections. Between rounds, a Refresh from the browser
takes the lock, so round 2 reads busy. The CLI exits 2, says CANNOT RUN, and writes no page. Round 1's titles are on
disk, but its report is discarded, and the operator is told nothing ran.

**Fix.** Raise only when the FIRST round is busy. Otherwise stop the loop and build with the totals so far, and add
a note that a pass was already running.

### I1 (Info): pages in one directory share the cache

`titles_path` and `titles_switch` are both `out.parent / …`. Keys are content hashes, so a shared title is the same
title, and no wrong text is shown. Turning titling on for one page turns it on for every page in that directory.
Fix, if this matters: state the scope in `titles_how`.

### I2 (Info): orphans when the server dies mid-pass

`call_model` kills only its direct child on a timeout. `end_pass` is what kills the rest of the group. If the
server process dies while `read_pass` is waiting, `end_pass` never runs. The pass child still ends by itself (its
deadline plus the call timeouts), but the descendants of a timed-out call stay alive in the orphaned group.

This bound is close to the stated `setsid`/`setpgid` one. Fix: as the pass child's last act, `os.killpg(0, SIGKILL)`
the group, excluding itself, or document the bound.

## Mutations

I checked a sample of the manifest entries by reading them, and ran none.
- "a page load starts a pass" and "a build starts a pass" are named by 4.14, and by 4.3/4.11. Those cases count
  fake starts, and `CONFIG["title_bin"]` points at the counted fake, so the mutants die for the reason their names
  claim.
- "the busy label always promises titles" dies by 5.9 under titling off. That is sound.
- "the parent's limit leaves out the call timeout" is the one mutant that dies only on a literal. See L2.

VERDICT: CONVERGED
