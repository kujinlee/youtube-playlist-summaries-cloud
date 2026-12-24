Reviewed head: b16b4508f5ad78fd5bdf3d1de3fe7e3cfb4bf1c2

# fix-1028 round 3, Claude half

Subject: `scripts/ci-capacity.py`, `git diff d45095a5d HEAD -- scripts/`, closest reading on `48d3b3b08..HEAD`.
Bash is macOS `/bin/bash` 3.2.57. `MK` stands for the trigger text: bash was given a harmless marker in its place (temporary
HOME and cwd), the reader was given a real trigger. "Data" means `classify` returned `[]`; "counts" means anything else.

`python3 scripts/ci-capacity.py --self-test`: `1099/1099 self-test cases passed`.

No command was found that HEAD calls data, that bash misuses, and that an earlier version counted. The one blocker to
convergence that this branch caused is a mutation that no longer dies (CL3-1).

## Findings

### CL3-1 MAJOR: a mutation in the manifest now survives, so the sweep goes red
- **Where:** `scripts/mutations/ci-capacity.json`, "b1022 sec -- the git-data proof ignores an expanding heredoc body"; the
  code is `_git_data` (`any(_EXPANDS.search(b) for b in bodies)`) and the new `_RUNS` line at the top of `_rule_holds`.
- **What happens:** the mutation drops the `_EXPANDS` test from `_git_data`. It names the case "backlog #1022 security S1
  expanding body (first command): still counts", whose body is `fix: $(gh pr create --fill)`. The new `_RUNS` line in
  `_rule_holds` refuses that body first, so the case stays green with the guard removed.
- **Evidence** (parts t3a-t3e on a scratch copy; the named case is in them):

  | script | cases | mutation | red cases |
  |---|---|---|---|
  | HEAD, unmutated | 607 | - | 0 |
  | HEAD | 607 | survives | 0 |
  | 48d3b3b08, unmutated | 603 | - | 0 |
  | 48d3b3b08 (control) | 603 | dies | 2 |

- **Caused by an earlier round's fix:** yes, the r1 fold's `d83932246`.
- **Not a security hole:** the inputs still count at HEAD. What is lost is proof that the `_git_data` clause does anything.
- **What the clause still decides alone:** a body with an expansion `_RUNS` does not match, such as
  `git commit -F - <<EOF⏎fix: MK $X⏎EOF`. It counts at HEAD, origin/master and d45095a5d; no case was red for it. Either add a
  case with that body and point the mutation at it, or remove the clause and its mutation (bash only substitutes `$X` there).

### CL3-2 MAJOR, PRE-EXISTING: a `for` variable evaluated as arithmetic runs a command
- **Where:** `_dollar` (it passes `${a[X]}` and `${V:X}`), with `for` accepted as inert (`_INERT`).
- **Input:** `for X in 'a[$(MK)]'; do echo ${a[X]}; done`
- **Bash:** a subscript or substring offset is arithmetic, which evaluates the VALUE of `X` again, so `$(MK)` runs.
- **Reader:** data at HEAD, origin/master, d45095a5d, d0270c5f7 and 48d3b3b08.
- **Same result:** `"${a[X]}"`, `${a[X+1]}`, `${HOME:X}`, `${HOME:0:X}`, `${!X}`, `cat < ${a[X]}`, the backtick form with
  `${a[$X]}`, and one segment running another's data: `for X in 'a[$(sh)]'; do echo 'MK' | echo ${a[X]}; done`.
- **Controls:** `$X`, `${X}`, `${X%x}`, `${a[1]}`, `${HOME:0:2}` in the same loop run nothing and are data. `$((X))` and
  `$[X]` in the same loop count at HEAD (`$[X]` was data on origin/master and d45095a5d, so this branch closed it).
- **Caused by an earlier round's fix:** no. Nobody writes this by accident, so filing it is reasonable if the branch is to
  stay at its present scope.

### CL3-3 MINOR, PRE-EXISTING: `for PATH in ...` is not seen as an assignment
- **Where:** `_assigns_ahead`.
- **Input:** `for PATH in /tmp/evil; do grep -c 'MK'; done`, with a program named `grep` already in that directory.
- **Bash:** runs the planted `grep` with the text. **Reader:** data at all five versions.
- **Control:** `PATH=/tmp/evil; grep -c 'MK'` counts at all five.
- **Caused by an earlier round's fix:** no. It needs a program planted beforehand.

### CL3-4 MINOR: a plain `${HOME}` in a heredoc body is refused
- **Where:** `_RUNS`, which matches every `${`.
- **Input:** `echo 'MK'; cat <<EOF⏎${HOME}⏎EOF`. Also `gh pr view 7 && cat <<EOF⏎${HOME}⏎EOF`, an ordinary read.
- **Bash:** prints the directory and runs nothing.
- **Reader:** counts at HEAD; data at origin/master, d45095a5d, d0270c5f7 and 48d3b3b08.
- **Controls:** `$HOME` in the same body is data at HEAD, and so is `"${HOME}"` as an argument, where the lexer applies the
  narrower `_PARAM_HIDES`. The two places use different rules for the same text.
- **Caused by an earlier round's fix:** yes, `d83932246`. It is the safe direction. Any narrowing has to keep `${a[X]}` in a
  body counting, as it does today.

## Held

- **Hand-written probes (101).** Delimiters `'EOF'`, `"EOF"`, `E'O'F`, `\EOF`, `$'EOF'`, `$"EOF"`, `''EOF`, `<<-`, two
  heredocs on a line, heredocs in `$( )` and in backticks, `<<<`, `<&`, `<`, process substitution, `. /dev/stdin`, `source`,
  `xargs`, `eval`, `trap`, functions, `read`, `case`, `[[ ]]`, `(sh)`: the only holes were CL3-2's.
- **Backslash parity.** 7,084 heredoc bodies built from `\`, `$(sh)`, `` `sh` ``, `$` and a newline, under `<<EOF` and
  `<<-EOF`; the 2,320 called data were run in bash: 0 holes.
- **Generated commands, general grammar.** Three seeds, 41,200 data-called commands run in bash: no hole. What it flagged
  spelled no trigger once the real text was put back.
- **Generated commands, pipes and heredocs.** Three seeds, 36,200 data-called commands run: 0 holes. Control: the same
  generator on d45095a5d found 91 holes in 3,000, so it does see this class.
- **Mutations.** All 24 whose name starts `b1028` or whose edit touches `_EXPANDS`, `open_bodies` or `_RUNS`, plus the other
  `b845`, `b1022` and `b1025` ones, against parts t3a-t3e. Each turned its named case red, except CL3-1 and "reading B is dropped",
  which also names cases outside those parts (its t3 case went red; the others were not run).
- **The four mutations added or re-bound since 48d3b3b08** each turn the named case red. Two are not exclusive: removing the
  `_RUNS` test also reddens the "even run of backslashes" case, which is expected; the other two redden only their own.
- **The new cases input by input.** Every input of the "runs a program", "even run" and "escaped" cases, and the `>&` one, was
  read alone under the mutations. Each flips under the removal of its own rule, so none passes for an unrelated reason.
- **Wordless redirection.** `>2 | echo 'MK'` is data although `2` is not scratch. Bash only creates an empty file there; the
  text is not written to it, so this is not a harmful miss.
- **Ordinary commands (36 tried).** 33 were data at d0270c5f7 and 23 are at HEAD. The new refusals are CL3-4, a body with
  `$(date)` or `$[1+1]`, a body with a line ending in a backslash, and `${X:-"d"}`-like forms (declined in round 2 as CX-2).
- **A command word joined to an expansion.** `$X'gh' pr create` runs `gh` when `X` is unset and is data at all five versions.
  `has_trigger` states this bound (a command word built by an expansion is not seen), so it is not raised as a finding.

## Not checked

- The full mutation sweep, and any mutation outside the groups above.
- Whether the PR's CI is red from CL3-1; it was measured on a scratch copy only.
- Bash versions other than 3.2.57, and zsh.
- 298 harmless backslash bodies that were refused: a sample was syntax errors, `$$(sh)` and a trailing backslash; the rest
  were not read.
- `for` loops combined with every other arithmetic context; CL3-2 lists the ones run.

VERDICT: NOT CONVERGED
