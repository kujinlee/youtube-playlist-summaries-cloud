Reviewed head: 87e3f6c0f02fa3d85ff2e93948ffe1468ef6f4cf

# Backlog #1028 "open body" redesign: review round 1, Claude half

Diff read: `git diff 37c0172b5 87e3f6c0f -- scripts/`, with the whole branch from `d45095a5d` for item 8.

The whole suite ran once at this head: `1105/1105 self-test cases passed`, exit 0, 2 min 12 s, load average about 77 to 117.

In every shape below, bash 3.2.57 ran a harmless marker-writing stand-in where the reader was given the trigger spelling. "Ran" means the marker file was written.

**Neither stop condition of the design review was met.** I found no unquoted body without `$` or a backtick from which bash runs something, and no `${...}` accepted by `_PARAM` that runs a program. The two MAJOR findings are outside those two rules' text. Both give the same verdict at `d45095a5d`, so this branch did not introduce them.

## Findings

### CL-1 MAJOR: a `for` over `OPTIND` or `HISTCMD` runs a command the reader calls data

- **Where:** `scripts/ci-capacity.py`, `_inert` (`if w in _INERT or w == "for": return True`) and `_assigns_ahead`, which does not see the assignment a `for` makes.
- **Input:** `for OPTIND in 'a[$(gh pr create)]'; do echo; done`
- **What happens:** bash runs the command. `OPTIND` is evaluated as arithmetic when it is assigned, and the subscript is expanded there. The reader returns `[]` (data).
- **What should happen:** it counts.
- **Evidence:** marker written; reader `data` at this head and at `d45095a5d`. The same holds for `HISTCMD`, for a backtick value, inside `$( )`, and through a second loop (`for X in '...'; do for OPTIND in $X; ...`). I scanned 279 variable names (from `strings /bin/bash` plus extras) in three frames; only these two do it.
- **Why no BOUND covers it:** the bound about `for PATH in <dir>` needs a program planted earlier. This needs nothing planted. The text of the one command is enough.
- **Possible fix (not tested):** refuse a `for` whose name is `OPTIND` or `HISTCMD`, or whose name is any shell-special variable.

### CL-2 MAJOR: the body rule is not applied to a push the reader has resolved

- **Where:** `scripts/ci-capacity.py`, `_starts`. The body rule sits in `_rule_holds`, which is consulted only when `_read` returned nothing (`if got is None and trig and not (rule and _proven(s))`).
- **Input:** `git push --delete origin feat <<EOF`, body `$(gh pr create)`, `EOF`
- **What happens:** bash runs the body's command before `git` starts. The reader returns one start, `push`, with `counts=False`, so the command is admitted.
- **What should happen:** the body adds a counting `unread` start.
- **Evidence:** in a scratch repository with a local origin, all four of these returned only `push` with `counts=False`, and bash ran the body each time: a branch with no pull request (`git push origin feat`), the default branch (`git push origin master`), `git push --dry-run origin feat`, and `--delete`. `git push origin :feat`, a backtick body and `${X:-$(...)}` behave the same. `d45095a5d` gives the same verdict.
- **Controls:** a quoted delimiter is handled correctly. `<<<"$(...)"` counts. A trigger in another segment, or the body on a separate `cat`, counts.
- **By reading only:** a tag push and a pull request on an unlisted base also return `counts=False` in `_push_start`, so they should behave alike. I did not run those two.
- **Possible fix (not tested):** in `_starts`, add `_unread()` for any segment whose `open_bodies` holds `$` or a backtick and a trigger, whatever `_read` returned.

### CL-3 MINOR: the interpreter exemption in `classify` ignores `open_bodies`

- **Where:** `scripts/ci-capacity.py`, the last clause of `classify` (`_rule_holds(...) or (s.words[0].lit in _INTERPRETERS and not s.writes)`), with the skip test in `_bodies` (`"$(" not in body`).
- **Input:** `python3 - <<EOF`, body `${X:=a[\$${E}(gh pr create)]}${a[X]}`, `EOF`
- **What happens:** bash itself runs the command while expanding the body. The body never spells `$(`, so it is skipped as another language, and the exemption then admits it. The reader says data.
- **What should happen:** under rule A it counts.
- **Evidence:** marker written; reader `data` at both commits. `python3 scripts/batch-ci.py plan <<EOF` with the same body is also data, so the new case "an unquoted body fed to a proven `batch-ci.py plan` is expanded too" does not cover a trigger held only in the body.
- **Why MINOR:** the spelling is contrived, and section 5.4 already lets a python body start a run through its own code. It adds almost no capability, but it contradicts the rule as stated.

### CL-4 MINOR: three clauses of the new rules can be broken with the suite still green

I applied each change to a scratch copy and ran part `t3b` (499 cases, which holds every #1028 case). All three left it at 499/499.

| Change that survives | A command it lets through (marker written; data under the mutant, counted at this head) |
|---|---|
| `_rule_holds` checks only the first body: `s.open_bodies[:1]` | `cat <<A <<B`, `x`, `A`, `$(gh pr create)`, `B` |
| `_PARAM` allows `'` after an operator | `echo ${X:-'}'}; gh pr create; echo ' # '` |
| `_PARAM` allows `"` after an operator | `echo ${X:-"}"}; gh pr create; echo " # "` |

- **Cause for the two quotes:** the shipped mutation admits the quote, backslash, `(` and `{` together, and its case goes red for the others. No row depends on either quote alone.
- **Should be:** one row for each command above.
- **Also green, without a hole found:** allowing a backslash after an operator, and removing the operators `/`, `^` and `,` (that one only makes the reader refuse more).

### CL-5 MINOR: ordinary positional parameters are newly refused, and the BOUND does not name them

- **Where:** `scripts/ci-capacity.py`, `_PARAM`, last alternative `[0-9@*#?$!-]`, and the BOUND in `_Lexer._dollar`.
- **Input:** `echo "${1:-x} git push origin feat"`; also `${1%/}`, `${10}` and `${@:2}`.
- **What happens:** data at `d45095a5d`, counts now. `${X:-x}` and `${X%/}` are still accepted.
- **What should happen:** `${1:-x}`, `${1%/}` and `${10}` are as safe as the named forms the list reads. Either accept them, or name them in the BOUND. They are common inside shell functions.
- **Note:** `${@:2}` is a substring form, so refusing it follows the rule.

## Held

- **Item 1, bodies with neither character:** nothing ran. I tried delimiters `$'EOF'`, `$"EOF"`, `E"O"F`, `\EOF`, `''EOF`, `EOF''` and `<<''`; `<<-` with tabs; two heredocs; a missing terminator; bodies inside `$( )`, backticks, `{ }`, `( )`, `if` and a pipe; and a carriage return or trailing space after the terminator. The reader agreed with bash or refused.
- **Item 2, other placements:** nested bodies, a redirection with no command word, `git commit -F -`, `git add` and `gh pr view` all count. The exceptions are CL-2 and CL-3.
- **Item 3, `_PARAM`:** 10,979 sampled shapes of 86,163, in 11 frames: 9,481 data, 1,498 refused, and none that ran was called data.
- **Item 4, second evaluation:** `$(( ))`, `(( ))`, `[[ ]]`, `let`, `declare`, `typeset -i`, `read`, `unset`, `printf -v`, `test -v`, a case word, `a[X]=1`, redirection targets, `$[X]` and `<<<${a[X]}` counted wherever they ran. The exception is CL-1.
- **Item 5, the `for PATH in <dir>` sentence:** I found no counterexample. Writing the trigger into the searched directory in the same command counts. What remains needs a program planted by an earlier command, and that program could be run without any trigger text. This rests on reasoning plus four shapes.
- **Item 6, removed assertions:** the `${...}` line taken from "ordinary spellings" is covered by the new "plain `${...}` spellings stay data" case. The `$HOME` body is now in the bound case. Three bodies from the deleted r2 case are not repeated (`\\\$(sh)`, `$\$(sh)`, `\$[1] \${X}`). The body is not lexed, so the same one-line rule answers them, and I count that as no loss.
- **Item 7, shipped mutations:** all nine new or changed ones (list positions 438 and 446 to 453) were applied to a scratch copy, and each turned its `expect` case red with the values its name describes. Eight turned only that case red. Position 446 (the body rule switched off) turned eleven red, its own included, because older cases rely on the same rule.
- **Item 7, my own mutations:** 13 more. Eight went red. Five stayed green, all listed in CL-4.
- **Item 8, ordinary commands:** 41 compared between the two commits. Quoted-delimiter commits and file writes, plain unquoted bodies, `grep ... | tail`, and loops using `${f}`, `${f%.md}`, `${f##*/}` or `${f//x/y}` are unchanged. The newly refused ones fall under the stated BOUNDs (such as `${SHA:0:7}`, `${a[$i]}`, `${X:-'none'}`, `${X:-${Y}}`, `${!X}`, `${f%%[0-9]*}`, a `$HOME` body), except CL-5.

### Item 9, self-test stability

I did not reproduce the 1104/1105 run and cannot name its case. The whole suite passed once under heavy load. Part `t12` then passed 5 of 5, and `t4a` to `t4e`, `t5a`, `t5b` and `t11` passed once each, at a load average falling from about 23 to 10.

Cases whose result depends on time or load, by reading:

| Case | What it depends on |
|---|---|
| T2 row 4, "ONE deadline for every call" | A `sleep 0.7` must start and finish inside a 1 s deadline: 0.3 s of slack, the tightest I found. It passed 120 of 120 at load 23 to 27 (slowest 0.741 s), so this is a suspect, not a cause. |
| T2 row 4, "returned within a few seconds" and "the sleeping grandchild is dead" | Under 5 s; 3 s for the process to be reaped |
| T2 row 16, six queries at once | A 5 s barrier |
| T5 carry-over L3, grandchild ended | 3 s |
| T4, R2-CX-M1, group cleanup | 5 s |
| T4 rows 3 and 17, and fold CX-M2 | Two racing processes, or a held lock, with their own time limits |
| T11 row 34 | A 0.3 s lock wait that must end within 3 s |
| T11 row 24 | `--post-hook` must exit within 8 s, including interpreter start |

Outside its own temporary folder, the suite reads and writes the shared cache `$TMPDIR/ci-capacity-bash-cache`, used by the bash comparison cases (the brace corpus, rows 44 and 45). The write is atomic and the key covers the inputs. It also reads the checkout's `.claude/settings.json` and hook scripts.

## Not checked

- `_PARAM` was sampled, about 13 percent of the generated shapes, not exhausted.
- CL-2 for a tag push and for a pull request on an unlisted base.
- The mutations were run against part `t3b` only, not the whole suite. The rest of the manifest was not run.
- Item 8 used commands I wrote, not real commands from transcripts.
- The cause of the 1104/1105 run.
- Any bash other than `/bin/bash` 3.2.57.
- None of the proposed fixes was built or tested.

VERDICT: NOT CONVERGED
