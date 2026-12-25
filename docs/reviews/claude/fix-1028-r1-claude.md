Reviewed head: aefa4e4f2c520f0db8b77b3f52ac035419ad1d4c

Round 1, Claude half, of `git diff d45095a5d HEAD` (backlog #1028 and backlog #1025). Every shell result below is from `/bin/bash` 3.2.57, the only bash on this machine. Commands that would start a run were only given to the reader; bash ran harmless stand-ins (`echo`).

One bash fact is behind CL-1 and CL-2. Bash 3.2 expands the target word of `>&` and `1>&` TWICE: after the quotes are removed, a leading `~`, `$X`, `$(…)` and backticks in what is left are expanded again. `>`, `>>`, `>|`, `&>`, `2>` and `<>` do not do this. So quoting does not make a `>&` target literal.

## Findings

### CL-1 — MAJOR — `>&` with a quoted `~` writes under HOME, and the reader now places it under the cwd

- **Where:** `scripts/ci-capacity.py:2256` (`_scratch_file` trusts `_Word.tilde`), and the `>&` branch of `_flush` at `scripts/ci-capacity.py:1273-1275`.
- **Existed at d45095a5d?** No. This change introduces it: d45095a5d and origin/master both count the inputs.
- **Input,** with the cwd under a scratch root (for example `/tmp/x`): `echo 'git push origin HEAD' >& '~'/bin/tool.txt`. Also with `1>&`, and with the targets `'~/bin/tool.txt'`, `"~/bin/tool.txt"` and `\~/bin/tool.txt`. The heredoc form `cat >& '~'/x.txt <<'EOF'` does the same.
- **What happens:** bash writes `~/bin/tool.txt` in the home directory. This was checked with a temporary HOME and an existing executable target, which received the text. The reader resolves `./~/bin/tool.txt`, finds it in scratch and returns `[]`.
- **What should happen:** the command counts, `[('unread', True)]`. The command does not start a run itself; it plants the text in a file outside scratch, which is the consequence backlog #1028 was filed for.
- The reverse is a needless refusal: `cat >& '~'/.claude-tmp/x.txt` writes to a scratch root and now counts.
- **Proposed fix:** in the `>&` branch, append `w if w.safe and not quoted else None`. Tried on a copy: every input above counts, and the full self-test still passes. Add a case, and a mutation that drops `not quoted`. The cost is that a quoted `>&` target in scratch counts.

### CL-2 — MAJOR — a quoted `$(…)` in a `>&` target runs, and the reader calls it data

- **Where:** the same branch, `scripts/ci-capacity.py:1273-1275`.
- **Existed at d45095a5d?** Yes. It is not on origin/master, which counts it, so it comes from the backlog #1022 branch below this change. The same one-line fix closes it.
- **Input:** `echo hi >& '/tmp/a$(git push origin HEAD).txt'`, from any cwd. Also with backticks in the single quotes, with `"/tmp/a\$(…).txt"`, with `a\$\(…\).txt`, and with `1>&`.
- **What happens:** bash runs the substitution (checked with an `echo` stand-in). The reader returns `[]`. Here the command itself starts the run.
- Also `echo 'git push origin HEAD' >& '$HOME/bin/tool.txt'`: bash writes to the expanded name, the reader returns `[]`.
- **What should happen:** all of these count.
- **Proposed fix:** the CL-1 fix. On the copy, all the substitution forms count.

### CL-3 — MAJOR — a line continuation between `$` and `(` inside double quotes hides a substitution

- **Where:** `scripts/ci-capacity.py:1301` (`_dollar`), which falls through to a literal `$` at line 1324 when the next character is a backslash.
- **Existed at d45095a5d?** Yes, and on origin/master. This change did not cause it. The check of claim 2 found it.
- **Input:** `echo "$\` + newline + `(git push origin HEAD)"`. Also `echo "a$\` + newline + `(git push origin HEAD)b" x`.
- **What happens:** bash removes the backslash and newline first, then runs the substitution (checked with a stand-in). The reader returns `[]`. The unquoted form counts.
- The same cause makes `$\` + newline + `X` a `safe` word although bash expands it.
- **What should happen:** it counts.
- **Proposed fix:** in `_dollar`, when the two characters after `$` are a backslash and a newline, set `self.bad`, or skip the pair before reading on. The `self.bad` form was tried on the same copy as CL-1: the inputs count and the self-test passes. It can be filed separately if this round stays with the two rows.

### CL-4 — MINOR — no case checks that an unsafe `>&` target is refused

- **Where:** `scripts/ci-capacity.py:1275`.
- **Existed at d45095a5d?** Not measured there. The line had the same `if w.safe else None` form; this change edited it.
- **Input:** on a copy, replace `w if w.safe else None` with `w` in the `>&` branch only.
- **What happens:** the self-test passes with exit code 0 and no red case. The same break in the `>` branch goes red.
- **What should happen:** one case goes red. The CL-1 case and mutation would cover this branch if they also include an unquoted expanding target such as `>& /tmp/$X.txt`.

### CL-5 — NIT — the `_scratch_file` docstring is false for `>&`

- **Where:** `scripts/ci-capacity.py:2250`: "`'~'/x` is relative, under a directory named `~`".
- **Existed at d45095a5d?** No.
- **What happens:** true for `>`, false for `>&` in bash 3.2. If CL-1 is fixed as proposed, the text needs only a note that a quoted `>&` target never reaches this function.

## Held

- **Claim 1, except `>&`.** 2,730 commands (26 prefixes, 7 suffixes, 5 operators, 3 spacings) were run with a temporary cwd and HOME, and the file bash wrote was compared with the file the reader names. There were 105 mismatches; every one printed was `>&` with a quoted or escaped tilde. With HOME unset, empty, relative or `/`: 182 words each, 0 mismatches.
- **Claim 2, except CL-3.** Words went only to `printf '%s\n'` as arguments. The two random runs without the `$`-continuation pair covered 3,887,883 words, 1,978,209 of them called safe and 321,395 newly safe: 0 that bash changes. Exhaustive sets over small alphabets covered 2,606,442 more words: 0. With the pair included, two random runs of about 3 million words each gave 635 and 565 mismatches; all those printed were CL-3.
- **Claim 3, except CL-1.** 28 templates gave 233,032 whole commands. 9,525 are newly data, and in each the word is literal and the fully quoted form reads the same. 1,299 others changed only their kind and still count. No shell ran these commands, and this comparison cannot see the `>&` double expansion.
- **Claim 4.** By reading: `_writes_reach_nothing` passes `targets` to `_scratch_file`, the only reader, and None makes it return False, so the command counts. Nothing reads `self.brace` any more.
- **Claim 5.** Each of the seven new or re-bound mutations goes red and its `expect` names exactly one failing case. Some also turn other cases red. Every anchor resolves exactly once (`check-plan-code.py --anchors .`: 122 manifests, 9,863 entries). `{a}.b,c` moved to the backlog #1025 case at line 5550, so no coverage is lost, and nothing found by `git grep` still names the old titles. The new cases do pin something: seven of my eight breaks of the new clauses went red in a case. The eighth is CL-4.
- **Claim 6, except CL-5.** The self-test gives 1082/1082, the manifest and its expected count are 435, and `check-sweep-growth.py --base origin/master` passes with growth equal to the allowance (2,415 s).

## Not checked

- Any bash newer than 3.2, and zsh: none was used. Whether bash 4 or 5 also expands a `>&` target twice is unknown. `&>>` wrote nothing under 3.2.
- One of my exhaustive word sets (bare quotes and line continuations mixed with braces) was not run. The random runs included those characters.
- In the parallel mutation run, three of my own breaks also reported that self-test part t11 crashed after 26 of 27 cases. I rerun one of them alone (the CL-4 break) and it passed with no crash. The cause was not found; the machine was short of disk space and running three self-tests at once. The other two breaks went red in named cases as well.
- The proposed fixes were run against the self-test and the inputs above, not against the word and command sweeps.
- The full mutation sweep, the backlog #1022 branch itself, and the Codex half.

VERDICT: NOT CONVERGED
