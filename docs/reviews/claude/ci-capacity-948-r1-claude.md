Reviewed head: b3f7272e801b8f4bbd36e48f720d296c6e96b76b

Subject: `git diff 0049b1342..HEAD`, backlog #948, `scripts/ci-capacity.py`. Method: both versions of the script loaded
from scratch copies, and `classify(text, "/tmp/x", [], [], <run that raises>, resolve=False)` asked about command text.
No such command was run.

## Findings

**CL1-1 (MINOR). The list "REFUSED WITHOUT NEED" leaves out the commonest false refusal: `-R` / `--repo` after the
subcommand.** Place: the docstring's list, and `_proof_a` / `_READ_GH` (`-R` is in no pair's closed set; `_gh_skip` reads
it only before the subcommand). Refused at 0049b1342 and still refused: `gh pr view 7 -R o/r`, `gh pr view -R o/r 7`,
`gh pr view 7 --repo o/r --json state`, `gh pr checks 7 -R o/r`, `gh run view 1 -R o/r --log`, `gh run list -R o/r`,
`gh run cancel 1 -R o/r` (each answers `unread`), while `gh -R o/r pr view 7` and `gh pr --repo o/r view 7` pass.
`gh` takes the flag in either place. Also refused and not in the list: `gh workflow list`, `gh auth status`,
`gh release view`, `gh run list | sort --reverse`. Nothing starts; this costs a round trip, which is what row 948 is
about. Smallest fix: skip `-R X` / `--repo X` / `--repo=X` in `_proof_a`'s option loop, with a case; or add the line to
the list.

**CL1-2 (MINOR). `_known` costs time that grows with variables times text.** Each leading assignment runs two regular
expressions over the whole command. One `classify` call, old against new, with N leading `ab1=1;` assignments: 1000:
0.09 s / 0.9 s; 2000: 0.11 s / 2.53 s; 6000 (41 kB): 0.22 s / 6.81 s. The hook parses a command more than once and its
time limit is 60 s (`.claude/settings.json`), so a command with some tens of thousands of assignments would pass that
limit. Nobody writes that, and ordinary sizes are fine (100 variables and 200 kB of text: 2.06 s). NOT run: the hook
itself past 60 s; that part is an estimate. Smallest fix: stop `_known` after, say, 64 names.

## Held

- **A.** About 190 hand-written commands, each holding a start or something that may run one, over every hiding place the
  brief names: none is let through by the new version. Then 335,446 random compositions (one of 60 runners, such as
  `$x pr create`, `. file`, `xargs git`, `trap`, `sort -o`, in 13 wrappers, beside the newly allowed pieces): 10
  kinds (runner and wrapper) were newly let through, and all 10 are a bare `PATH=/x` or `IFS=/` inside a substitution
  or as the last part, where it reaches no later program. None starts a run.
- **B.** A scratch `.txt` written and then run in the same command (`bash`, `.`, `source`, `sh <`, `xargs git <`,
  `$(cat …)`), with its path in a variable or not, is refused. Writes to `.git/hooks/…`, `.githooks/…`, `~/.bashrc`,
  `.zshrc` and `.profile`, also through `S=…; cat > $S/…`, are refused.
- **C.** Read against `--help` of the installed gh 2.88.1. `gh api` with `-X GET` and fields is a query string; a second
  method, `--input`, a cluster (`-iX`) and `$X` are refused. `--watch`, `--log`, `-j1`, `-L5`, `-dL5` and `--hostname`
  pass. `-R` after the subcommand: CL1-1.
- **D.** The row's shapes pass (a `while` loop round `gh pr checks`, `gh run view --log | grep`, `git commit` followed by
  `gh run cancel`); they passed at 0049b1342 in the plain forms tried. Each line of the "refused without need" list
  that was tried is refused, as stated. `gh api -iX GET a` passed before and is refused now: stricter, and stated.
- **E.** 198 kB heredoc body 0.2 s; 4,000 parts 0.24 s; 60 nested substitutions answered at once, refused. See CL1-2.
- **F.** `check-plan-code.py --anchors .`: every anchor resolves once and the counts equal the pins. Each of the 22 changed
  entries (12 new, 10 re-bound) was applied to a scratch copy and its case part run: all 22 go red through the case they
  name. The renamed entry is right: `-X GET` is wanted now, and `--input` in its place dies in the same row 38 case.
  `check-sweep-growth.py`: growth 1,380.0 s, allowance 1,380 s, OK.
- **G.** `check-merge-ready.py --flagged-block` at this head prints nothing (rc 0): no line of this diff is flagged, and the
  prompt holds no id, so there is no id to answer. The change is a loosening all the same. What each place lets through:
  - `_api_reads`: `gh api` with GET only. `_proof_a`: an expansion as an operand, after a literal read subcommand.
  - `_INERT_MORE`, `_filter_inert`: `break continue exit : seq tr mkdir`; `sort`, `uniq`, `sed -n Np` that write no file.
  - `_LOCAL`, `_known`: assignments to short names; a `$S` whose value the command spells once.
  - `_gh_reads` with a write: a read sent to a scratch document. `_all_in_segments`: start words split over two harmless parts.
  I found no command through any of them that starts a run.

## Not checked

- The full self-test in one run: only the parts t3a to t3e, t5a and t5b (719 cases, all pass) were run, in a scratch copy.
- The hook run end to end with a command past its 60 s limit (CL1-2 is measured on `classify` alone).
- zsh reading the same text; bash later than 3.2; gh other than 2.88.1.

VERDICT: CONVERGED
