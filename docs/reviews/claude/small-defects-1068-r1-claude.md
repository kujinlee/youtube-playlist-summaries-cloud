Reviewed head: 7f66cd75e1cb69d4ca728efd33afd5d1f2dedcf9

Method: the scripts of `origin/master` (e3186da90) and of this head were loaded side by side in one scratch folder, and `plan()` of both was asked for a verdict on the same command. No delete was run. W is a folder outside the scratch folder, S the scratch folder, O another folder outside it. `[]` means allowed with no backup.

## Findings

### CL1-1 (MINOR): `env -C $(…)` and `sudo -i` still back up the wrong folder, and no bound says so
Place: `scripts/check-rm-backup.py`, `_moves` and the module docstring's bounds.
Claim: row 1068, part (3): a relative target after an option such as `env -C` is refused.
Evidence, old and new alike:
```
env -C $(echo O) rm -rf dir    old=['/repo/dir'] new=['/repo/dir']
env -C "$(echo O)" rm -rf dir  old=['/repo/dir'] new=REFUSED
sudo -i rm -rf dir             old=['/repo/dir'] new=['/repo/dir']
```
An unquoted substitution cuts the command, so the `rm` after the `)` is read as a command of its own, with no `-C` before it. The hook copies `W/dir`, and the shell deletes `O/dir`. `sudo -i` starts in the home folder of the other user. Master passed both, so neither is a Blocker.
Smallest fix: one sentence in the bounds. Or treat an `rm` whose command begins right after a `)` that closed a substitution as having an unknown directory.

### CL1-2 (MINOR): a shell outside the five names is not read, and neither the module docstring nor the row says so
Place: `SHELLS`, `_shell_deletes`.
Evidence, all `old=[] new=[]`: `find W -exec X 'rm x' \;` with X = `tcsh -c`, `csh -c`, `fish -c`, `rbash -c`, `su root -c`, `env -S`, `$SHELL -c`; also `xargs fish -c 'rm x'`. `csh` and `tcsh` ship with macOS. The written bound names a shell's text that comes from a variable or a script file, and another language's text. It does not name another shell, nor a shell whose own name is a variable.
Smallest fix: add `csh`, `tcsh` and `fish` to `SHELLS`, and name the rest in the bound.

### CL1-3 (MINOR): a search for text is refused when a shell's name stands before it
Place: `_shell_deletes`, called on every word of an `xargs`.
Evidence, `old=[] new=REFUSED`:
```
ls | xargs grep -n bash -e 'rm -rf'
git ls-files | xargs grep -ln -e sh -e '-delete'
find . -name '*.sh' -exec sh -c 'echo "$1"; grep -n "rm " "$1"' _ {} \;
```
In the first two no shell runs. The everyday forms (`xargs grep -n 'rm '`, `xargs grep -lE 'bash|rm '`, `-exec grep -n 'rm ' {} \;`, `xargs -n1 bash -n`) still pass, so this is not a Major.
Smallest fix: when the program `xargs` or `-exec` runs is in `NOT_RUNNERS`, do not look for a shell after it.

### CL1-4 (MINOR): the refusal after `env -C`, `sudo -D` or `CDPATH` blames a `cd` the hook cannot follow
Place: `plan`, the message `the relative target … follows a cd the hook cannot follow`; `rm_calls`, `moved`.
Evidence: `env -C O rm a.tmp` gives "the relative target `a.tmp` follows a `cd` the hook cannot follow". There is no `cd` in it. `_moves` also matches any program's option, so `timeout 60 git -C O rm a.tmp` and `/usr/bin/git -C O rm a.tmp` (each backed up the unrelated `W/a.tmp` before) and `pnpm -C web rm lodash` (allowed before) are refused with the same sentence. Plain `git -C O rm a.tmp` still passes. The advice that follows, a literal path, is right and passes.
Smallest fix: "follows a `cd`, or an option such as `env -C`, that the hook cannot follow".

### CL1-5 (MINOR): a `find` is not read past a substitution that holds a `case`
Place: `_after_substitution`.
Evidence: `find W/$(case a in a) echo x;; esac) -delete` gives `old=[] new=[]`. The `)` of the pattern closes the count early and the `;;` ends the read. No person is likely to meet it.
Smallest fix: a clause in that function's docstring.

## Held

- **A.** Every command row 1068 quotes is refused now and was not before. Refused now: in part 1, `/bin/sh`, `bash -lc`, `-execdir`, `-ok`, `env`, `nice`, `timeout`, `sudo`, `command find`, `find --`, a subshell, a line continuation; in part 2, an outside target, a glob, a relative start, `-fprint`; in part 3, `CDPATH` set, exported or declared, `sudo -D` and `--chdir`, `nice env -C`; in part 4, `-0`, `-I{} sh -c`, `-J`, `env find`, a here-document as input; in part 5, two substitutions, `$((…))`, backquotes, `<(…)`, `>(…)`, a here-document or a comment inside. `pushd`, `cd -`, `cd -P`, and a `cd` in a group, subshell or condition were refused before and still are. What still passes (CL1-1, CL1-2, CL1-5, and the written bounds) passed on master too.
- **B.** 100,000 generated commands (seeds 1 and 7): 76,903 same, 19,542 allowed before and refused now, 3,555 backed up before and refused now, none refused before and allowed now, and none with a different list of copies. Over the verdicts asked by both self-tests: 383 same and 36 stricter for the new suite, 360 same and 4 stricter for the old one, none looser.
- **C.** The everyday forms in the claim pass: a printing `find`, `grep`, `echo` and commit text, `cd dir && rm S/file`, a loop, `xargs grep`, `$(…)` beside a harmless `find`, `-exec grep … \;`. CL1-3 is the exception found.
- **D.** The forms the refusals advise pass or are backed up: `find S -newer W/a.tmp -delete`, `find <backup folder>/x -type f -delete`, `-exec rm -f {} \;`, `rm -rf W/dir` on the literal path, a last `2>/dev/null`.
- **E.** With git 2.49.0 and real pushes to a local bare repository from `.git`, `.git/refs` and a linked worktree's git directory: with no `GIT_DIR` the git-dir check refuses with "top none"; with `GIT_DIR=.` or the absolute path the toplevel check refuses with "names none". The comment is true for each, and the diff of `.githooks/pre-push` has comment lines only.
- **F.** `177/177` here and in an exported folder with no `.git`. All 165 mutations of the manifest were run: each goes red through every case its `expect` names, 0 not ok. `check-plan-code.py --anchors .` passes over 126 manifests. All 36 inputs the new cases expect to be refused were not refused by the old script, so none is green for an older reason. The new cases judge text and folders they create; none has a time limit.
- **G.** 177 cases and the pin of 165 are right. `check-sweep-growth.py`: growth 2.5 s, allowance 3 s, OK. `check-docs.py` OK, `gen-backlog-page.py --self-test` 356/356. The rows state what was done; the gaps in the written bounds are CL1-1 and CL1-2.
- **H.** By place, in the changed lines of `scripts/check-rm-backup.py`:
  - `expand`, the `~` clause: not a loosening (a new refusal).
  - `_shell_deletes` and its two callers: not a loosening (new refusals, placed after the older `xargs rm` refusal).
  - `_after_substitution` and `cut`: not a loosening (it only adds words; a deleting `find` that was cut is always refused).
  - `_moves` and `moved`: not a loosening (the directory becomes unknown, so a relative target is refused; an absolute one is still backed up).
  - `cd`, the `CDPATH` clause: not a loosening (unknown directory).
  - `cd`, `isdir(dest)` in place of `isdir(here)`: not a loosening (when the path as written is a directory, the collapsed one exists; no looser verdict in B).
  - `plan`, `FIND_ODD` refused first: not a loosening. The term `targets[0] == FIND and` left `in_scratch`, but every `FIND_ODD` is refused before it is reached.
  - The manifest: five older mutations were changed to fit the new lines, none was removed, and each still dies. Not a loosening.

## Not checked

- F on Linux and as root: the Docker daemon is not running on this Mac. By reading only, the new cases use no path, tool or permission of one system.
- G, the count over 11,545 past commands: it rests on the hook's own log and session transcripts, which are not mine to open.
- The live hook was not exercised through a real tool call; verdicts came from `plan()`.

VERDICT: CONVERGED
