Reviewed head: 93aef3257d5baf7012eebe4984ff634053437ad0

Round 3 of backlog #948, the only half of this round. Both versions were read from `git archive` copies outside the
repository ("old" is 0049b1342, "new" is the head). Command text was only parsed, never run. Unless a row says "whole
hook", an answer is `classify(text, "/tmp/x", [], [], <run that raises>, resolve=False)`: `[]` lets the command through.

## Findings

**CL3-1 (MINOR). Claim D does not hold: `_writes_reach_nothing` can outrun the hook's 60 seconds, on input the old
version answers in 2.4 s.** Place: `_writes_reach_nothing` and `_scratch_file`, reached through the second reading in
`classify`. Each write target is resolved (`realpath`, `lstat`, `lexists` for every directory) under every directory the
command may stand in, up to 64. In the old version a target `$S.txt` is no literal, so the first one ends the walk. The
new second reading puts the value in place, and the whole walk runs. Whole hook, scratch HOME, stub `gh`, on a loaded Mac:

| Command | Size | Old | New |
|---|---|---|---|
| `S=x;`, 62 times `cd /tmp/ci948/dN;`, 1,000 lines `echo gh>$S.txt`, `bash -c "gh pr create"` | 16 kB | 0.9 s | 12.3 s |
| the same with 5,600 lines | 85 kB | 2.4 s | **70.5 s** |
| `S=/tmp/ci948/a/a/…` (50 deep), 8,500 lines `echo gh>$S/a.txt`, the same end; no `cd` | 145 kB | 2.2 s | 33.9 s |

At 190 kB, one `classify` alone passed 25 s (old: 1.1 to 1.4 s) with `echo gh>$S.txt`, `gh pr view 7>$S.txt` and
`cat >$S.txt <<'E'`. The first two rows need a session directory that is itself scratch and in no repository, since a
relative target is also read under the session's directory; the third row does not.
SEVERITY: this is the class of CX1-1, a Blocker in round 1. I rate it Minor only by the rule of this round's brief:
nobody would write it, and it needs intent. One fact supports that: the old version is already this slow when the target
is a literal (`echo gh>x.txt`, 62 `cd`, 1,000 lines: old 12.7 s, new 23.3 s), so the hole was there without the
variable. Without that rule it is a Major. Not observed: a refusal lost in the live harness. The stub reported no heavy
run, and that the harness lets a command go on after 60 s is round 1's statement.
Smallest fix: in `_writes_reach_nothing`, return False (it counts) when (number of targets) x (number of directories)
passes a small bound, before any path is resolved. That closes the literal form too. Not tried.

**CL3-2 (MINOR). Claim B is wrong as worded, and so is "unknown is the strict answer" (`_known`'s docstring).** An unknown
word is not always the stricter reading: `_proof_a` takes one as an operand, and `[ $Z = 1 ]` accepts one. With
`S=/tmp/ci948; <n names>; Z=--web; cat > $S/n.txt <<'EOF' (a push) EOF; gh pr view 7 $Z`, new answers
`['unread', 'unread']` when `Z` is the 63rd or 64th name and `[]` when it is the 65th or 66th. The growth bound does the
same (`Z=--web` and 300 letters, `$S` read 10 times: refused; 4,000 times: `[]`), as do `gh pr list $Z` with `Z=--frob` and
`[ $Z = 1 ]` with `Z=-v`. No start was found that passes this way: 18 command ends with 6 values each, past either bound,
let through only `gh pr view`, `gh pr checks` and `gh run cancel` with an unknown last word, and those pass below the
bound too. Smallest fix: the wording, or let either bound end the second reading (`return {}`).

**CL3-3 (MINOR). The docstring's "a name longer than a few letters" leaves out short names with a capital.** `PR=7; gh pr
view $PR`, `ID=7;` and `BR=x;` are refused, while `pr=7;`, `id=7;`, `N=7;` pass: `_LOCAL` takes two or three letters only when
all are small. Smallest fix: add "or of two or more letters with a capital (`PR=7;`)" to the entry.

**CL3-4 (MINOR). `_proof_a`'s docstring says the repository value "starts with no `-`"; one beginning `--repo=` passes.**
`gh pr view 7 -R --repo=x` and `--repo --repo=x`: old `['unread']`, new `[]`. The test strips the first `--repo=` from the
VALUE word too. By reading, `gh` takes that word as the flag's value, so nothing starts. Smallest fix: strip the prefix
only when `after == i + 1`.

## Held

- **A.** 26 values in 5 spellings of the flag at 19 places (before, between, after, twice, after `--`, beside `--web`, on
  `pr checks --watch` and `run view --log`, in a pipe and in a substitution). Nothing newly passing is a create, a
  `--web`, or a pipe into `sh`. `_gh_skip` gives the old answer in all 1,627,232 calls, on word lists of up to 5 words.
- **B.** No start found that passes because of a bound (see CL3-2 for the wording).
- **C.** 250,000 random texts from pieces of shell grammar (comments, heredocs, continuations, quoted separators, empty and
  repeated parts, substitutions, groups, `case`): 217,751 parsed, 116,869 answered True, and the old form and the new one
  never differed. 27 hand-made texts: what newly passes only prints or searches its words.
- **D, apart from CL3-1.** Of the other shapes of about 190 kB tried (one `classify`), none passed 25 s in the new version
  alone; the slowest was 4.2 s. `S=x; echo $S` with `a\<newline>` repeated passes 25 s in both.
- **E.** Part `t3b` is green unmutated (541 of 541). Each of the five mutations, applied to a copy, turns the case it names
  red; the three new ones turn only that case red. The "starts nothing" inputs for the two bounds, and `gh pr view 7`
  with the flag after it, are refused by the old version, so those cases can fail.
- **F.** Every entry of the list was refused when tried (29 commands, and the bounds), and `sort -r` passes. See CL3-3.
- **G, by place.** 64,680 commands that plant 22 kinds of start in over 50 places, beside 24 harmless shapes that include
  the newly admitted ones: none passes.
  - `_known`, second reading: lets through writes to a named scratch file. `.git`, `.sh`, `$$S`, `${S%8}` and a name built
    in arithmetic are still refused.
  - `_api_reads`: only `GET`. `-H 'X-HTTP-Method-Override: POST'` beside `-X GET` newly passes; it needs intent, and whether
    GitHub obeys the header was not tried.
  - `_proof_a`, unread operand and repository flag: reads and `run cancel` only.
  - `_INERT_MORE`, `sort`, `uniq`, `sed`, `_gh_reads` with a write, `_local_only`: no start in any place tried.
  - `_all_in_segments`: words split between two harmless parts, as data. `exec push`, `. push`, `./push`, `$x push` and
    `alias git=x; echo push` are still refused.
  - `_new_948`: a Python body that spells a start, with 26 heads before and after it: nothing newly passes, the
    repository flag after the subcommand included.
  - `[ $x ]` with `x='-v a[$(gh pr create)]'` passes, and passed at 0049b1342 too.

## Not checked

- The whole self-test (only part `t3b`), `check-plan-code.py --mutate`, and CI.
- The predicted seconds in `scripts/sweep-growth.jsonl` and the count in `expected_mutations.py`.
- Behaviour of a real shell or a real `gh`: every claim about them is by reading.
- The hook when `gh` reports a heavy run in flight; the live harness at its 60 s limit.
- The shape `a\<newline>` past 25 s, so whether the new version is over three times slower there.
- zsh, where it reads a text differently from bash.

VERDICT: CONVERGED
