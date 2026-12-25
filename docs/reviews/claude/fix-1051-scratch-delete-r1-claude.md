Reviewed head: fd3115b648622b2db6cd37c3e8a07719e34af10a

# fix-1051-scratch-delete, round 1, Claude half

Subject: `git diff c210a6cb2 HEAD` at `fd3115b64`. "Old" is `git show c210a6cb2:scripts/check-rm-backup.py`.

The suite ran, with HOME in a temporary folder: `152/152 self-test cases passed`.

Method: each command went through `plan()` of the old and the new file, on a temporary tree. `S` is this session's
scratch folder in that tree (`…/s/642214957085/scratchpad`), `W` a folder outside it, `S/link` a link to `W/dir`. No
delete was executed. To learn what the shell and `find` really reach, `-delete` was replaced by `-print` and run in
`/bin/bash` 3.2 with macOS `find`; "reaches" below means a file under `W` was printed.

## Findings

### CL-1 — BLOCKER — a `find` with a relative start deletes outside when the hook has the working directory wrong

`rm_calls` (the `find` and `cd` branches), `expand`, `plan`.

A relative start is joined to the directory the hook believes the shell is in. If that belief is wrong and lies in
the scratch folder, `in_scratch` says yes. Old: every row was refused. New: every row is allowed, with no backup.
All of them reach files under `W`:

| Payload `cwd` | Command | Why the hook is wrong |
|---|---|---|
| W | `cd S/ && find ~-/dir -delete` | `expand` knows only `~` and `~/`; `~-` is read as a name inside S |
| W | `cd S/ && cd ~- && find . -delete` | the same, in `cd` |
| W | `cd S/l* && find . -delete` (also `S/[l]ink`) | the glob in a `cd` is not expanded, so the link leading out is not seen |
| W | `cd S/none/..; find . -delete` (also `S/s.txt/..`) | bash refuses this `cd` and stays in W; `normpath` makes it S |
| W | `set -P; cd S/link/..; find . -delete` | `cd` is physical, `normpath` is logical |
| S | `CDPATH=W; cd dir && find . -delete` (also `CDPATH=W cd sub && …`) | `cd` goes to `W/dir` |
| S | `env -C W find . -delete` (also `env -C W find dir -delete`) | the option's directory is not read |
| S | `Y=$(echo cd); $Y W; find . -delete` | the `cd` is not seen |

`cd S/ && find ~user/x -delete` has the same cause: it is allowed, and bash looks in that user's home folder.

End to end, `--hook` with the first row on stdin: old prints a deny; new exits 0, silent, and makes no backup folder.

The old file made the same misreadings, and already allowed the four of these I tried with the OLDER folder form
(`~-`, `cd l*`, `none/..`, `env -C`). That form is no longer in use, so in today's folder they were refused. This
change makes them live.

Should happen: refused. **Suggested fix (not tried on past commands):** exempt a `find` only if every start, after
expansion, is an ABSOLUTE path. That removes the whole class instead of listing ways to move a shell. Cost:
`cd S/x && find . -delete` stays refused, as it is today, and the case that pins `. -delete` as allowed must change.

### CL-2 — BLOCKER — a brace list with a quoted or escaped `}` hides a start path or an `-exec`

`BRACE`, `expand`, `_plain_find`. The lexer drops the quotes, so `{"}",W/dir}` arrives as `{},W/dir}`. `BRACE`
(`\{[^}]*(,|\.\.)[^}]*\}`) stops at the first `}` and finds no comma. Bash still expands it.

| Payload `cwd` | Command | Old | New | Real |
|---|---|---|---|---|
| S | `find {"}",W/dir} -delete` (also `{\},W/dir}`) | refused | allowed | reaches `W/dir` |
| W | `find S/1/2/3/4/{"}",../../../../../../999} -delete` | refused | allowed | reaches another session's folder |
| W | `find S/ -delete -name {"}",-exec} rm -rf W/dir \;` | refused | allowed | not run; bash's words are `-name } -exec rm -rf W/dir ;` |

The second row has an absolute start, so the CL-1 fix alone does not close this. **Suggested fix:** refuse any start
holding `{`, and any test word holding `{` other than exactly `{}`.

### CL-3 — MINOR — three GNU `find` forms act outside the folder; macOS `find` rejects them

`_plain_find`, `PLAIN_RM`. Old refused all three; new allows them.

- `find S/ -ok rm -rf {} + W/dir \;` (and `-okdir`). In GNU `find`, `+` ends only `-exec` and `-execdir`, so `W/dir`
  becomes an operand of `rm`, after a prompt.
- `find S/ -delete -fprint W/file` and `-fls W/file` empty `W/file`.

GNU behaviour is from my knowledge of its source and manual: no GNU `find` is installed here. On macOS I ran harmless
versions: `-fprint: unknown primary or operator`, and the word after `{} +` is rejected the same way. MINOR for that
reason; it would be a BLOCKER on a Linux machine. Fix: allow `+` only after `-exec`/`-execdir`, and refuse
`-fprint`, `-fprint0`, `-fprintf` and `-fls`.

### CL-4 — MINOR — harmless commands that were allowed are now refused

`_quoted_rm`, `runs_rm`. Old allowed each; new refuses each:

- `find S/ -exec cp {} S/rm/ \;` (a folder named `rm`)
- `find S/ -name '*.sh' -exec sh -c 'grep -c rm "$1"' _ {} \;`
- `echo "$(find W/ -exec sh -c 'echo rm' \;)"`: this one is OUTSIDE the scratch folder. `runs_rm` treats any returned
  call as an `rm`, and `rm_calls` now returns a `FIND_TEXT` call.

The third contradicts the intent that outside the folder nothing changes, and backlog #1068's "is allowed" for form
(1), which is no longer true inside a double-quoted `$(…)`. It errs on the safe side. Either say so or have `runs_rm`
ignore `FIND_TEXT`.

### CL-5 — MINOR — text that is not true of the code

- `_plain_find`: "it deletes only what it finds under the start paths written", and the docstring's "exempt only when
  it can delete nothing but what it finds there". False while CL-1 and CL-2 stand.
- Docstring: "Any other `find` that names an `rm` there is refused, a quoted one … included".
  `find S/ -exec grep 'rm x' {} \;` is allowed, and a self-test case pins that.
- The refusal message says a literal start path and only `-delete` is accepted. `find S/ \( -name x -o -name k \)
  -delete` satisfies that and is refused with that message: the start loop compares with `(`, but a quoted one is a
  placeholder, so it is taken as a start path. `-name '*.t$'` and `2>/dev/null` before `-delete` are refused with the
  same message. All three were refused before too, so this is only a misleading message.
- The backlog #1051 row still says `PR #NNN`; fill it in when the pull request exists.

### CL-6 — MINOR — older gaps, unchanged by this diff

Allowed with no backup in both versions, and not in backlog #1068:

- `rm` with the CL-1 misreadings: `cd S/ && rm -rf ~-/dir`, `cd S/none/..; rm -rf dir`, `env -C W rm -rf dir` (cwd S),
  `CDPATH=W; cd dir && rm PRECIOUS` (cwd S). The hook looks in the wrong folder, finds nothing and says nothing.
- `echo W/ | xargs -I% find % -delete`: the `xargs` branch looks only for `rm`.

Worth a backlog row: the CL-1 fix does not touch them.

## Held

- **A, for `rm`:** no newly exempt outside path found. `S/link/`, `S/link/PRECIOUS`, `S/*/`, `S/l*/PRECIOUS`, `S/..`,
  `S/sub/../…/repo/dir` and `$T/../../../..` after a scratch `mktemp` are all backed up at their real path. `S/link`
  itself is exempt (only the link goes).
- **A, for `find` with an absolute, brace-free start:** `S/link`, `S/link/`, `-H S/link`, `S/link/.`, `S/link/..`,
  `S/..`, a start holding a newline, a variable holding two paths, a variable reassigned later or in a function, and a
  second start outside are all refused. `pushd`, `(cd W && …)`, `(cd W); …`, `cd W; …`, `time cd W; …`, and
  `cd S || true; …` are refused.
- **B:** session ids `""`, None, 7, `[]`, `{}`, True, upper-case, with a newline, and with `../` exempt nothing and do
  not crash. The same holds for a temp folder that is empty, relative, `../x`, missing on disk, `/`, or a NUL. An
  assignment or `env` in the command does not move the folder.
- **C:** a second clause, `/bin/rm`, `env rm`, `sudo find`, `$X` as `find`, `/usr/bin/find`, a nested `find`,
  `unlink`, and `xargs rm` inside `-exec` are refused when they name an outside path or are not the plain form. `-f`
  or `-files0-from` after the start is allowed, but macOS `find` rejects both.
- **E:** the formula gives `122838950331` for my own session id, which is my real scratch folder: a sixth measured
  match. The older form needs this session's full id directly under one folder of the user's temp folder, so another
  session's or project's path does not match.
- **F:** I ran the 34 new or changed mutations myself on scratch copies; each turns its named case red. Four of the 24
  new cases are named by no mutation. Two of those (the size cap, the `mktemp` template) went red under other mutations.
  For the other two (the folder replaced by a link; a variable set in the command) I broke the behaviour by hand, and
  each went red for its own reason. No case covers CL-1 or CL-2.

## Not checked

- GNU `find` was not run (see CL-3).
- How often past commands use a relative start in the scratch folder, which is the real cost of the CL-1 fix.
- Unicode forms were not run. One upper-case path was tried and no exemption resulted, but that input was also malformed
  by my probe. The comparison is exact text, so I expect a mismatch to protect more, not less.
- `sweep-growth.jsonl` timings, `expected_mutations.py`, and `check-plan-code.py --mutate` (forbidden here).
- The docstring's "5 of 5 sessions" and "884 scratch deletes" were not recounted.

VERDICT: NOT CONVERGED
