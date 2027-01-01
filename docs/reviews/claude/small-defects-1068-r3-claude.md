Reviewed head: 401e039bf719331c06e65f976eced8af067d70ea

Four versions of `scripts/check-rm-backup.py` were asked for their verdict through `plan`: origin/master, the heads of rounds 1 and 2, and this head. No delete was run. Where a shell had to be seen to run, the same command was run with a harmless `echo` in place of the `rm`. macOS, Python 3.14.

## Findings

### CL3-1 (Minor): a program name that the shell or the command itself changes is taken as certain

- **Place:** `scripts/check-rm-backup.py`, `_unsure`, `_xargs_program`, `_exec_words`; the docstring and the BOUND of `_shell_deletes`.
- **Claim:** no shell is looked for only where "the hook is certain of that program and of where its words end".
- **True instead:** four forms pass where the hook is not certain. Each: origin/master allow, round 1 REFUSED, round 2 allow, this head allow.
  - `HOME=-exec; find W -exec cat {} \; ~ sh -c 'rm x' \;`. The shell turns `~` into `-exec`, and `_unsure` does not count `~`. The harmless twin printed `SHELL-RAN`.
  - `xargs() { shift; "$@"; }; xargs cat sh -c 'rm x'`. The twin printed `SHELL-RAN`. A `find` function passes in the same way.
  - `PATH=W:$PATH; ls | xargs cat sh -c 'rm x'`, with another `cat` in W. The twin printed `SHELL-RAN`.
  - `HOME=cat; ls | xargs -I ~ cat sh -c 'rm x'`. On macOS this is harmless: its `xargs` does not replace the program's own word, and the twin ran `cat`. GNU `xargs` should replace it, by its documentation; that was not run here.
- **Severity, and a conflict in the brief:** the brief says a command that round 1 refused and that now passes although it deletes is "a Major at least". It also says an input no person will meet is "a Minor at most, unless a check now passes what origin/master refused". Both rules fit these forms. I followed the second: master allowed all four, and each needs a `HOME`, a function or a `PATH` built for the purpose. A coordinator who ranks the first rule higher must read this as a Major.
- **Smallest fix:** count a leading `~` in `_unsure`, and add to the written bound "a program's name that the command defines as a function or finds through a `PATH` it sets".

### CL3-2 (Minor): a quoted `*`, `?`, `[` or `$` in the pattern of a `find -exec grep` refuses a harmless search that master allowed

- **Place:** `_exec_words`, `any(_unsure(w) or w in FIND_EXEC for w in rest[1:end])`.
- **Claim:** C, no everyday harmless command is refused that passed on master.
- **True instead:** `find . -type f -exec grep -l -e bash -e 'rm .*' {} \;` and `find . -type f -exec grep -ln -e sh -e 'rm -rf $' {} +` are allowed on master and REFUSED on rounds 1, 2 and 3. The same pattern after `xargs grep` passes, and so does `'rm x'` after `find -exec grep`. The quotes are gone when `_unsure` reads the word. It takes three things together: a shell's name as a word of its own, `rm` text, and such a character. The row's "only where the hook is certain" covers it in general words, so this is a cost, not an untrue statement.
- **Smallest fix:** none needed for this branch; or name it in the row ("a quoted `*` or `$` in the pattern of a `find -exec grep` counts as uncertain").

## Held

- **A.** Apart from CL3-1. Generated `xargs` and `find` commands (18,000: option spellings, marks, clause ends, `-execdir`, `-ok`, wrappers, variables) gave forms that round 1 refused and this head allows; 2,897 of them were run as harmless twins and a shell ran in none. Control: of 800 twins of commands that this head refuses, a shell ran in 101, so the instrument sees a shell. By hand: every `-I`, `-i`, `--replace` and `-J` spelling with `cat` as its value, `--arg-file`, `--delim`, `--max-lines`, `-a` and every clause-end form are refused. `xargs --max-a 5 cat`, `-p`, `--`, `-files0-from sh`, `printf -v`, `tail --pid` and `test` pass and start no shell.
- **B.** 40,000 generated delete commands (directory changes, wrappers, shells, substitutions, loops, functions, joins): every change from master is to a refusal (3,059 from allow, 617 from a backup); none from a refusal or a backup to less. Also the 18,000 commands of A: none looser than master. Both self-tests' own calls of `plan` were judged by the other version in the same world: the only three that looked looser come from master's case that lowers the cap in its own module; the limits are equal in both versions, and this head's own self-test still refuses targets over the cap.
- **C.** Apart from CL3-2. Also refused and allowed on master, all known or stated: `xargs rg -n bash -e 'rm -rf'` (the row says `rg` is not in the list), `find -exec sh -c 'grep -c "rm " "$1"'`, and `docker --context prod rm box` and `pnpm -C web rm lodash` (round 1).
- **D.** `sh`, `bash`, `dash`, `ksh`, `zsh`, `csh`, `tcsh` and `fish` are refused on deleting text. The bounds are true: another shell (`rbash`), a shell named by a variable, `su -c`, `env -S`, `env -C $(…)`, `sudo -i` and a `case` in a substitution behave as written.
- **E.** The refusal of a relative target names `cd`, `env -C`, `sudo -D` and `CDPATH`. The literal path it leads to is backed up, `cd ./dir` with `CDPATH` set is backed up, and the plain `find` forms pass.
- **F.** Self-test 193/193 in the worktree, and 193/193 in an exported folder with no `.git`, an empty environment and `LC_ALL=C`. All 66 mutations of backlog #1068, the 20 new or changed in this round among them, die through every case they name, by the whole name (`selected 66, measured 66, not ok 0`). `check-plan-code.py --anchors .`: every anchor resolves once, 126 manifests, every count equals its pin. The new cases ask only for verdicts on text: nothing in them depends on a clock, on the user or on which `xargs` is installed (by reading).
- **G.** 193 cases and the pin 204 are right. `check-sweep-growth.py`: growth 6.2 s, allowance 7 s, rc 0. `check-docs.py`: OK. Row 1068 says what was done and what was left open, apart from the forms in CL3-1. Row 1059: with no `GIT_DIR` git names no top, and with `GIT_DIR=.` it names the git directory, as the comment now says; only comment lines of the hook changed.
- **H.** No loosening found: the 14 lines add a refusal, make a directory unknown (which refuses a relative target) or change words, and B's comparison agrees.

## Not checked

- **A.** GNU `xargs` and GNU `find` are not installed here; what is said of them is from their documentation.
- **C.** Past commands were not counted again: the brief forbids the hook's log and past transcripts, so the row's "11,545 past commands" and "one is newly refused" are not confirmed.
- **F.** The self-test was not run on Linux, nor as root. Mutations other than the 66 were checked for their anchors only.
- **B, D, E, G, H.** Nothing left open that I know of.

## Loosening answers
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: not a loosening
VERDICT: CONVERGED
