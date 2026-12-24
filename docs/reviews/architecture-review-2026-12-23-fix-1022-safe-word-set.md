# Architecture review (Phase 6) — the safe word set of the CI capacity hook (backlog #1022; branch `fix-1022-capacity-word`)

Convened 2026-12-23 by round 4 of `fix-1022` (`docs/reviews/coordinator/fix-1022-r4-coordinator.md`): rounds 3 and
4 each carry a finding caused by the fold before it, in the component `safe-word-set`. Subject:
`scripts/ci-capacity.py` at `d205e7260` (merge base `beb286137`, `origin/master` at `122b38170`) — `_Word.safe`,
`_SAFE`, `_FD_VAR`, `_Lexer._flush`, `_git_data`, `_scratch_file`, `_writes_reach_nothing`, `_proven`, `_starts`.
Nothing in `scripts/` was edited by this review. No ADR is reopened: of the 16 decisions in `docs/adr/`, none
names this hook; ADR-0014 (a guard's `main` is driven by its self-test) is kept by every proposal below.
`CONTEXT.md` has no term for the hook (its one use of "capacity" is the daily dollar cap).

`python3 scripts/check-review-decision.py --subject fix-1022` at this head:

```
ARCHITECTURE_REVIEW — thrashing: 'safe-word-set' carried fix-induced findings in r3 and r4
```

The ranker ties `safe-word-set` and `write-target-rule` at 2 appearances each, so both are read below.

## Verdict

**Route (a): land the branch as it is. The redesign of the brace rule stays filed as backlog #1025 — but the fix
text in that row is WRONG and must be replaced before anyone builds it (Finding 2). One new finding is filed
alongside it (Finding 4, the quoted tilde).**

| Question | Answer |
|---|---|
| 1a. Brace handling: mechanism or coverage? | Neither thrash nor floor in the usual sense: a deliberately coarse fail-closed rule whose two findings are both FALSE REFUSALS. A three-line narrowing removes the whole reported class (Finding 1). |
| 1b. Does the brace rule fail open in any direction? | **None found.** 0 fail-open lines in 5 fuzz corpora against real `bash` 3.2.57 and 5.2.21. The bound is stated under *What I could not verify*. |
| 2. Route | (a), with the backlog #1025 row corrected. |
| 3. A composition defect across the four rounds? | **Yes, one** — Finding 4: a QUOTED leading `~` in a write target makes round 1's allow-list and round 2's file checks examine a different file from the one `bash` writes. It starts no CI by itself, so by the round-2 grading it is not a blocker. |

## What was measured, and how

Every probe ran in-process: `classify(cmd, cwd, [], [], no_call, resolve=False)` from a copy of
`origin/master:scripts/ci-capacity.py` and a copy of the branch's file, side by side. Probe commands were kept in
files, because the hook under review refuses a Bash command that mentions a CI-starting word while a heavy run is
in flight (it refused one of mine — the defect of backlog #1022, live).

**Where can the branch fail open at all?** In `_starts`, a segment is first read by `_read`; only when `_read`
returns `None` may `rule and _proven(s)` make it data. Every reader that existed on master (`_read_push`,
`_read_git`, `_gh_skip`, `_positionals`, `_option`, `_read_api`, `_read_gh_argv`, `_proof_a`, `_proof_d`,
`_git_read`, `_awk_inert`, `_next_cwd`, the `timeout` arm of `_skip`) only gained a `safe` requirement: each is
STRICTER than on master. So a fail-open relative to master can live only in the three shapes the branch ADDS:
`_git_data` (`git [-C dir] commit|add`), a write to a scratch file (`_writes_reach_nothing` + `_scratch_file`),
and a quoted heredoc body. The hunt was aimed there.

**Differential fuzz of the lexer against the shell.** For each generated line, `_parse` gave the words and their
`safe` flags, and real `bash` gave the argv (`eval "f $line"`). A line is FAIL-OPEN when every word is `safe` and
`bash`'s argv differs from the lexer's literals.

| Corpus | Lines compared | All-safe lines | Fail-open, bash 3.2.57 | Fail-open, bash 5.2.21 |
|---|---|---|---|---|
| every word of 5 chars or fewer over `{ } , . a b - ' " \ / 1` | 129,497 | 103,927 | 0 | not run |
| random | 61,171 | 44,918 | 0 | 0 |
| random, brace-dense | 53,528 | 35,661 | 0 | 0 |

Zero in about 184,000 all-safe lines per shell is a bound, not a proof: by the rule of three, a fail-open rate
above roughly 1 in 60,000 over THIS alphabet would have shown.

**The population the hook really sees.** 160,595 Bash calls from 1,737 session transcripts (138,679 distinct);
9,202 distinct commands (12,150 calls) carry a trigger word. Classified with the main checkout as cwd, against
today's filesystem:

| master | branch | distinct | calls |
|---|---|---|---|
| allows | allows | 2,213 | 2,721 |
| counts | counts | 6,954 | 9,389 |
| counts | allows — the branch's benefit | 30 | 33 |
| allows | counts — new false refusals | 5 | 7 |

All 30 opened commands were read segment by segment: each is a `git add`/`git commit` beside commands master
already read, or a `cat > <scratchpad>/….txt <<'EOF'` prompt or message file. None starts CI through a shape the
branch added. Two of them hold a `python3 - <<'EOF'` body; see Finding 5 for why that is not the branch's doing.

## Finding 1 — the brace rule is coarse on purpose, and both findings against it are false refusals

`_Lexer._flush` marks a word unsafe by

```python
expands = self.brace and ("," in bare or ".." in bare)
```

where `bare` is the word's unquoted characters. "A brace anywhere, and a separator anywhere" is wider than
`bash`'s rule, so it can only refuse too much. Round 3's C3-1 (`gh api repos/{owner}/{repo}/...` refused) was the
previous rule being wider still; round 4's R4-1 is this one:

```
gh api repos/{owner}/{repo}/compare/main...HEAD      master []   branch [('unread', True)]
```

The `..` sits after the last `}`, where no brace expansion can reach it. Quoting the word makes it `[]` on both.

**Can a redesign remove it? Yes — and the redesign is three lines, not a model of `bash`.** Replace the one
`expands =` line with the span rule: a separator counts only between the FIRST unquoted `{` and the LAST unquoted
`}`.

```python
_a, _b = bare.find("{"), bare.rfind("}")
_in = bare[_a + 1:_b] if 0 <= _a < _b else ""
expands = "," in _in or ".." in _in
```

Measured on a patched copy: 0 fail-open over five corpora on bash 3.2.57 (129,497 + 56,349 + 150,000 + 200,000 +
84,560 lines compared) and the same five on bash 5.2.21. Literal lines refused fall from 24,862 to 95 on the
exhaustive corpus (16,464 → 239, 80,693 → 2,910, 103,069 → 3,887, 31,109 → 1,887 on the others). R4-1 becomes `[]`;
every real expansion probed still counts (`repos/{a,--method=POST}/x`, `repos/x{a}/{b,--method=POST}`,
`{a}{b},-XPOST}`, `git commit {-e,-m} …`).

**Why this does not block landing.** Over the 9,202 triggered commands of the transcript corpus, the patched
copy differed from the branch on **0**. 179 of them hold `{owner}` or `{repo}`; exactly one is a new refusal, and
its cause is an unquoted `?`, not a brace. The R4-1 class is real and has never occurred here.

## Finding 2 — the fix written into backlog #1025 fails OPEN

The row's fix text is "match the separator inside a matching brace pair, nesting counted". `bash` does not count
nesting that way. On both 3.2.57 and 5.2.21:

```
echo {a},}      →  a}  and an empty word
echo {a},b}     →  a} b
```

A nest-counting model reads `{a}` as a closed pair and the `,` as outside any pair, so it calls these words
literal while `bash` expands them. Measured against bash 3.2.57: 14 fail-open words in the exhaustive corpus, 81
in the brace-dense one, 880 in a third. In the hook that is `git commit -m x {a},-e}` read as data.

**Can a redesign remove it? It is the redesign that is at fault.** The class "re-implement `bash`'s brace
grammar" cannot be made safe by review; the span rule never asks where a pair closes, so it has no such case.
**Action: replace the fix text of backlog #1025 with the specification below.** Building the row as written would
turn a false refusal into a fail-open.

### Specification for backlog #1025 (to build after landing)

- **Function:** `_Lexer._flush` in `scripts/ci-capacity.py` — the one `expands =` line, replaced by the three
  lines above. Nothing else moves; `_FD_VAR` and `_SAFE` are untouched.
- **Cases** (each in the self-test, each at two inputs in one case):
  1. `gh api repos/{owner}/{repo}/compare/main...HEAD` reads `[]`, and `gh api repos/{owner,x}/y...z` counts.
  2. `a,b{c}` and `{c}a..b` are safe; `{a,b}` and `{1..3}` are not.
  3. The pair that defeats nest counting: `git commit -m x {a},-e}` and `git commit -m x {a}{b},-e}` both count.
  4. A quoted brace or separator is not seen: `'{'a,b}` safe, `{a','b}` safe, `{a,b}` not.
- **Mutations:** (i) `bare.rfind("}")` → `bare.find("}")` must go red via case 3; (ii) `"," in _in` → `"," in
  bare` must go red via case 1; (iii) dropping the `".." in _in` clause must go red via case 2.
- **A differential case, not only literals:** the self-test runs the exhaustive ≤4-character corpus over
  `{ } , . a -` against the `bash` on the machine and asserts no all-safe word whose argv differs. Without a
  shell it reports CANNOT RUN and fails. This is the case that would have caught the nest-counting text.

## Finding 3 — the fd-variable rule (`_FD_VAR`) is sound

A wholly unquoted `{v}` directly before `<`, `>` or `&>` sets `self.bad`, so the whole command is unread. Probed:
`{v}>`, `{v}<&0`, `{v}>&-`, `{v}<<<x`, `{v[0]}>`, `{v}&>` all count; `{1}>/tmp/o.txt`, `"{v}">` and `x{v}>` are
literal words to `bash` and read as data. No fail-open, no false refusal found. **Redesign test: nothing to
remove.**

## Finding 4 — composition: a quoted `~` sends the write-target rule to the wrong file (new; file it)

This is the defect per-round review could not see: round 1 built the scratch allow-list, round 2 added the checks
on the existing file, and both read `_Word.lit`, which has already erased quoting. `_scratch_file` then expands a
leading `~` itself (`if t == "~" or t.startswith("~/")`). `bash` expands `~` only when it is UNQUOTED. So for

```
cat > '~'/.claude-tmp/p6probe/x.txt <<'EOF'
git push origin HEAD
EOF
```

(and the same with `\~/…`, `'~/…'` or `"~/…"`; also `echo 'git push' > "~/.claude-tmp/p6probe/x.txt"`)

| | master | branch |
|---|---|---|
| the command above, cwd outside every scratch root | `[('unread', True)]` | `[]` |
| control: `cat > rel/.claude-tmp/p6probe/x.txt <<'EOF' …` | `[('unread', True)]` | `[('unread', True)]` |

the hook checks `$HOME/.claude-tmp/p6probe/x.txt` — scratch root, no dot-directory, no project marker, regular
file, one link, no exec bit — while `bash` writes `./~/.claude-tmp/p6probe/x.txt` under the cwd. Shown end to
end: with a directory literally named `~` in the cwd and an EXECUTABLE `x.txt` inside it, the write went into
that executable file, which then ran the new text. That is round 2's R2-1 (an existing executable target) with
round 1's allow-list bypassed in the same stroke.

**Grade.** It needs a directory named `~` in the cwd (none exists in the main checkout or any worktree today),
and the command starts no CI: something else must later run the file, and the hook judges that command on its
own. That is the reasoning that graded R2-1 MAJOR, not BLOCKER, and it holds here. **It does not block landing.**

**Can a redesign remove it? Yes.** The class is "a consumer re-parses shell syntax out of `lit`". The lexer
already knows whether the leading `~` was quoted; `_Word.safe` allows it only unquoted. The fix is for
`_scratch_file` to expand `~` only when the word carries that fact (a `tilde` flag set in `_flush`, or refusing a
write target whose first character is a quoted `~`). One function, one case at two inputs (`~/…` data, `'~'/…`
counts), one mutation (drop the flag test). `git -C '~/x' commit -m …` has the same re-reading but is harmless:
it is a commit in either directory.

## Finding 5 — things that look like a fail-open and are not the branch's

- `python3 - <<'EOF'` / `import os; os.system("git push origin HEAD")` / `EOF` followed by `git commit -q -m x`:
  master counts, branch reads data, and it WOULD push. But the same body alone is `[]` on master too, and with
  `git status --short` after it master also says `[]`. An interpreter's body is not read — the stated bound of
  row 22 ("an interpreter's body that reaches no shell is still not read"). Master's count here was an accident
  of the unread `git commit` beside it, not a reading of the push. The branch adds no way to start CI that
  master lacked. Worth one sentence in the PR body so nobody reads the old refusal as protection.
- Quoted reserved words (`'}'`, `'fi'`, `"for"`) are read as shell words on master and branch alike.

## Finding 6 — the false-refusal class is wider than braces (coverage, not thrash)

Master `[]`, branch counts, none involving the brace rule — all from `_SAFE` reaching `_git_read` and `_proof_a`:
`git log --oneline HEAD~3..HEAD; gh pr view 7` (`~`), `git diff HEAD^ --stat; gh pr view 7` (`^`),
`git log @{u}..HEAD --oneline; gh pr checks 7`, `gh api repos/{owner}/{repo}/pulls?per_page=5` (`?`),
`gh pr list … -q .[0].body` (`[`). These are the 5 distinct commands (7 calls) of the corpus table. **Can a
redesign remove it? No — this is an allow-list, and each character is its own decision** (`?` and `[` are globs;
`~` mid-word and `^` are inert in `bash`). It is a prose floor for `_SAFE`: widen per character with a fuzz run,
or leave it. Net effect on history: 33 calls opened, 7 newly refused — the branch is a gain as it stands.

## The route

**(a) Land as is.** No fail-open blocks it; the brace findings are refusals with a one-word workaround
(quoting) and zero occurrences in 12,150 triggered calls; a fifth round on this branch would be the round cap's
case of polishing a fail-closed rule.

Owed with the landing, none of it code on this branch:

1. Rewrite the fix text of backlog #1025 to the specification in Finding 2 (the present text fails open).
2. File Finding 4 (quoted `~` in a write target) as a new backlog row, MAJOR, with its one-function fix.
3. Add Finding 6's character list to backlog #1025 or a sibling row, as coverage.

**The observation that would make this verdict FAIL:** one command for which master's `classify` returns a
counting start, the branch returns `[]`, the cause is `_git_data`, `_scratch_file` or a heredoc body, and running
it starts a workflow run. I did not find one; Finding 4 is the nearest, and it is one step short.

## What I could NOT verify

- **zsh.** The Bash tool runs `/bin/bash` 3.2.57; zsh 5.9 is on the machine and its brace rules differ
  (`{a-z}` under an option, `{a}` forms). Not tested.
- **Other `bash` versions** than 3.2.57 and 5.2.21. The exhaustive corpus ran on 3.2.57 only.
- **The fuzz alphabet.** No `$`, backtick, glob, redirection, `~`, whitespace inside quotes or non-ASCII. `~`
  was analysed by hand (Finding 4), the rest relies on `_SAFE` refusing them, which I read but did not fuzz.
- **`resolve=True`.** Every probe passed `resolve=False`; the paths that ask `gh` or `git` were not exercised.
- **The corpus is history replayed against today's filesystem**, with one cwd. A scratch file that existed, or
  was executable, when a command really ran is not reproduced. The corpus is this project's agents; it holds no
  adversarial command.
- **The suite.** I did not run `ci-capacity.py --self-test` or the mutation sweep at this head; the patched
  copy of Finding 1 was fuzzed and probed, not run through the self-test.
- **Linux.** Scratch roots, `nlink` and the exec bit were looked at on macOS only.
- **Finding 4 end to end through the hook.** The lexer verdict and the `bash` write were each shown; I did not
  run the hook script itself on that command.
