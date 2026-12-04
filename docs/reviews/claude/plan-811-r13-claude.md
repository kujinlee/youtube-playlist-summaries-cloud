Reviewed head: 393eef19dd1e3746e8120daf2d5faf3679721836

# Plan 811 round 13, Claude half (adversarial)

Subject: `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` (commit be0910d7, reviewed at 393eef19).
Focus per the brief: (a) a bash quoting or word-building rule OUTSIDE row 45's enumeration and row 44's generators
that builds a git/gh command word the trigger misses; (b) whether rows 44/45's fenced code runs and asserts what the
plan claims; (c) an at-limit unread command admitted. Every input below was RUN in real bash 3.2.57 (macOS) with stub
`gh`/`git` first on PATH, and through `has_trigger` extracted verbatim from the plan's second fenced Python block.

## Findings

### F1. BLOCKER: a backtick substitution halves `\\` before its body is parsed, so a doubled-backslash ANSI-C spelling inside backticks runs gh while `has_trigger` is false

- fix_induced: no. P21's pre-step (round 11) states "**No other character is removed before tokenising:** man bash
  3.2 (QUOTING) names only this one" (the backslash-newline). That is false for a backtick body: man bash, *Command
  Substitution*, "When the old-style backquote form of substitution is used, backslash retains its literal meaning
  except when followed by `$`, `` ` ``, or `\`." So inside backticks bash removes one backslash of each `\\`, `` \` ``
  and `\$` before the body is parsed. Neither reading models that. The gap has been there since round 10's
  pairing-free readings, and the round-11 claim made it explicit. It is not a regression from round 12's NUL fold.
- Where: plan *Interfaces* `has_trigger` / `_reading_a` / `_reading_b`; P21 ("No other character is removed before
  tokenising"); Task 3 step 3. Row 44's generators never put a start inside backticks. Row 45 compares only top-level
  `$'g<esc>h'`.
- Why it is in scope: it is a LITERAL spelling typed as the outer command. It is not an expansion, glob, alias or
  wrapper (P20's bound). Task 3 step 2 names backticks as a substitution whose body "is read as a command of its own".
  Row 11 expects `` `git push` `` to count. P4's early return IS `has_trigger(command)`, so a false trigger means the
  hook prints nothing and the command is admitted at the limit.
- Constructed inputs and observed output (`scratchpad/r13/bt.py`, rc 0):

| command (as bash receives it) | stub logged a start | `has_trigger` |
|---|---|---|
| `` `g$'\\x68' pr create` `` | yes (gh) | False |
| `` `g$'\\150' pr create` `` | yes (gh) | False |
| `` `$'\\x67\\x68' pr create` `` | yes (gh) | False |
| `` `g$'\\c@junk'h pr create` `` (round 12's NUL, one level down) | yes (gh) | False |
| `` `gi$'\\x74' push origin feat` `` | yes (git push) | False |
| `` echo `echo \`g$'\\\\x68' pr create\`` `` (depth 2) | yes (gh) | False |
| `` x="`g$'\\x68' pr create`" `` (backticks inside double quotes) | yes (gh) | False |
| control: `g$'\x68' pr create` | yes (gh) | True |

  Reading A turns `\\x68` into `x68` and reading B into `\x68` as literal text. In both, `g` and `x68` are separate
  words.
- Fix (validated): take the readings once more for each backtick level, after collapsing `\\`, `` \` `` and `\$` to
  their second character. This is pairing-free (each pair is replaced where it sits) and bounded by step 2's nesting
  cap of six:
  ```python
  _BT = re.compile(r"\\([\\`$])")
  def has_trigger(text):                 # current body renamed _has_trigger1
      for _ in range(7):
          if _has_trigger1(text): return True
          nxt = _BT.sub(r"\1", text)
          if nxt == text: return False
          text = nxt
      return False
  ```
  Measured on a copy (`scratchpad/r13/fix.py`): all seven inputs above trigger. Row 45 is unchanged: 1,907 forms,
  182 mismatches, 0 losses. Collapsing can only add readings, so it cannot remove a trigger the current code has.
  Extend the falsifiers to the class as well. Row 44's extended generator should wrap a start in 1–2 levels of
  backticks with each backslash doubled per level. Row 45 should add a `` printf %s `printf %s $'g<esc'>h'` `` pass
  with the escape's backslashes doubled. Also correct P21's "No other character is removed" sentence. Re-measure the
  corpus `unread` share: a collapse can only add triggers, and only where `\\`, `` \` `` or `\$` occurs.

### F2. High: `git -c help.autocorrect=immediate psh origin feat` pushes; the trigger never sees the word `push`

- fix_induced: no
- Observed (real git 2.49.0, local bare origin, `scratchpad/r13`): git printed "You called a Git command named 'psh',
  which does not exist. Continuing under the assumption that you meant 'push'." The branch `feat2` was created on
  origin, rc 0. `has_trigger` is False for that command. It is also False for the env form
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=help.autocorrect GIT_CONFIG_VALUE_0=immediate git psh origin feat`.
  (`pus` is ambiguous between push and pull and did not run.) On this machine `git config --get help.autocorrect` is
  unset, so a bare typo such as `git psh` does NOT push today.
- Severity: High, not BLOCKER. This is git's own configured command-name resolution, the same mechanism family as
  `alias.*`, which spec §4.2/§5.1 ("an alias is not seen") and P20 bound out. The coordinator should decide whether
  P20's alias class covers it. If it does not, raise it to BLOCKER.
- Fix: in `_spells`, also trigger on a word `git` with a later word `autocorrect` (any case, either reading). Cost: a
  text holding both words. State in *Bounds* that a GLOBALLY configured `help.autocorrect` turns any near-miss of
  `push` into a push the trigger cannot see. That is durable state, like a global alias.

### F3. Low: `${x:-gh} pr create` style defaults are expansion-class (P20) but the plan does not list them in row 41/*Bounds*

- fix_induced: no. `has_trigger('${x:-gh} pr create')` is False because `-gh` is one `_WORD`, while bash runs `gh`.
  P20 places a parameter expansion out of scope, so this is a documentation gap only: add it beside `G=gi; ${G}t push`
  in Task 3 step 3's "Not seen" list so that a later reviewer does not re-report it. `$1gh` (an empty positional
  followed by a literal) is the same class.

### Checked, no finding

- (b) Rows 44/45's fenced code runs and reproduces the plan's numbers exactly (table below). Mutation check: making
  `_nul_spans` return nothing turns row 45 to "12 could lose a start letter", which is the claimed before-fold count,
  so `differential()` returns False. Note that the row-45 loss criterion only covers a start word spelled `g<one
  escape>h` at top level. F1 is outside it by construction.
- (c) An at-limit `unread` is refused (Task 5 row 30). The only admitted-over-limit path found for an unread command
  is P19's stated bound (two concurrent unread starts below the limit, no reservation), already in *Bounds*. No new
  finding.
- Not re-reported (filed): `git exec-path git-push`, `git send-pack`, `xargs git`, bash 5 unmeasured.

## Commands run

| command | rc | result |
|---|---|---|
| `python3 fuzz.py trig.py diff` (row 45, extracted code) | 0 | 1907 forms, 182 mismatches, 0 could lose, 182 extra-only |
| `python3 fuzz.py trig.py base 2000 811` (row 44) | 0 | 2000 commands, 1077 started, 0 misses |
| `python3 fuzz.py trig.py ext 3000 1111` (row 44) | 0 | 3003 commands, 1072 started, 3 excluded (xargs), 0 misses |
| `python3 fuzz.py mut1.py diff` (`_nul_spans` emptied) | 0 (read through a pipe; the printed line was "12 could lose", so the script's own rc is 1) | 194 mismatches, 12 losses |
| `python3 bt.py trig.py` (F1) | 0 | 7 of 7 backtick spellings started, `has_trigger` False on all 7 |
| `python3 bt.py fix.py` + `fuzz.py fix.py diff` (F1 fix) | 0 / 0 | 7 of 7 trigger; row 45 unchanged |
| `git -c help.autocorrect=immediate psh origin HEAD:refs/heads/feat2` (F2, local bare origin) | 0 | pushed `feat2` |
| `python3 probe.py trig.py` (F2, F3) | 0 | autocorrect forms False, `${x:-gh}` False |

## NOT RUN

- Row 44 extended with seed 2 (not re-run; seeds 811 and 1111 were).
- Linux bash 5 (CI's shell): not available here. bash 5 has the same backtick rule, so F1 is expected to hold there.
  NOT MEASURED.
- F1's fix against the 40,051-command corpus (the corpus is not in this worktree): the `unread` share is not
  re-measured.
- No live `gh`, no network, no GitHub calls (per brief). S1b's probe and Tasks 4–13 were not re-examined this round
  beyond (c).

VERDICT: NOT CONVERGED
