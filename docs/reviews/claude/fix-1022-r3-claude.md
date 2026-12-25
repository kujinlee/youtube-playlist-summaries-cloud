Reviewed head: 8577cd473835857dcc6041598ccd969c1b6175c2

# Round 3 — `fix-1022` — Claude half — NOT CONVERGED (one MAJOR, reverse direction)

Head `8577cd473` (branch `fix-1022-capacity-word`). The answers below come from calling `classify(command, "/tmp", [], [], no_call, resolve=False)`
on two copies: `git show origin/master:scripts/ci-capacity.py` and the branch file. The fixtures sit under `/tmp/r3p`:
`real/exe.txt` (mode 0755), `linkdir -> real`, and `plain.txt` (mode 0644). The probe driver and the three case files are in
the reviewer's session scratchpad, which is not committed. A row reading `[]` means no start. `unread` means the command counts.

## Findings

### C3-1 — MAJOR (reverse direction, fix-induced by the r1 security fold) — `scripts/ci-capacity.py:2032` (with `:1113`, `:1452`)

`_proof_a` now refuses any word that is not `safe`, and `_SAFE` makes every unquoted `{` or `}` unsafe. gh's own
placeholder syntax, `gh api repos/{owner}/{repo}/…`, is a common read, and agents often run it while CI is in progress. The
branch now counts it, so it is refused at the moment the hook is busy. Bash does NOT brace-expand `{owner}`, because a
brace group without an unquoted top-level `,` or a `..` sequence is passed through literally. So the word is the literal
bash passes, and master was right to admit it.

| probe | master | branch |
|---|---|---|
| `gh api repos/{owner}/{repo}/pulls/762 --jq .title` | `[]` | `[('unread', True)]` |
| `gh api repos/{owner}/{repo}/actions/runs --jq '.workflow_runs[0].status'` | `[]` | `[('unread', True)]` |
| `gh pr view feat~1` (rare; the same rule) | `[]` | `[('unread', True)]` |
| control: `gh api repos/{a,--method=POST}/x` (a real expansion) | `[]` | `[('unread', True)]` (correct to refuse) |
| control: `gh api repos/{owner}/{repo}/pulls -f title=x` (a POST) | `[('api', True)]` | `[('api', True)]` |

None of the other 18 common reads I probed changed: `gh pr view/checks/list`, `gh run view/list/watch`,
`--json a,b`, quoted `--jq`, `--template '{{…}}'`, `grep 'gh pr create' ~/notes.txt`, `git log …; gh pr view N`.

**Fix:** in the lexer, mark a `{`…`}` group unsafe only when it holds an unquoted top-level `,` or `..`, which is bash's
own rule for when a brace group expands. A lone `{name}` stays safe. Add a case that a `gh api repos/{owner}/{repo}/…`
read reads `[]`, plus the control above that `{a,--method=POST}` still counts. A narrower alternative: in `_proof_a`,
accept an unsafe word whose first character is a safe literal other than `-`. Every expansion of such a word keeps that
prefix, so none of them can become an option. The lexer fix is the better one, because it also covers the other readers
that trust `safe`.

### Forward claim — NOT refuted

I tried to refute *"no single command that master counts is now read as data by the branch and can start CI"*, and every
probe held. In each row below master and the branch both count, unless the row says otherwise:

- **A write and then a run in the same command.** `cat > /tmp/r3p/x.txt <<'EOF' … EOF` followed by any of
  `sh x.txt`, `. x.txt`, `source x.txt`, `bash < x.txt`, `python3 x.txt`, `xargs -a x.txt git`, `exec sh x.txt`,
  `time sh …`, `nohup sh …`, `if …; then sh …; fi`, `&& { sh …; }`, a function `f() { sh …; }; …; f`, or
  `trap 'sh x.txt' EXIT; …`. All count, because every non-writing segment must be `_inert`
  (`_writes_reach_nothing`, `:2295`), and none of these is.
- **chmod / cp / mv / install / ln beside the write.** All count. None of them is in `_INERT`.
- **`tee` and `tee -a`.** Both count. `tee` is not inert, so it fails `_rule_holds` while the text holds a trigger.
- **`>>` against `>`.** They behave the same. A new or 0644 scratch `.txt` is data under both operators. An executable
  target counts under both.
- **The mode check through a symlinked directory.** `cat > /tmp/r3p/linkdir/exe.txt` (with `>` or `>>`), and
  `cd /tmp/r3p/linkdir && cat > exe.txt`, both count. `realpath` resolves the directory, and `lstat` reads the real
  file's mode. `cd linkdir && cat > ../plain.txt` counts too: the target resolves physically to `/tmp/r3p/plain.txt`,
  but the relative path means the reader cannot vouch for it.
- **A commit-message file that is also a write target.** `cat > m.txt <<'EOF' (gh pr create) EOF; git commit -F m.txt`
  counts on both, because `git commit` is not `_inert`, so `writes_ok` is False. `git commit -F m.txt > m.txt` has no
  trigger. `git commit -m 'gh pr create' > o.txt` and `git commit -F - <<'EOF' … EOF > o.txt` are new data on the branch,
  and correctly so: git runs neither message. A commit hook is the existing bound.
- **The interpreter-heredoc exemption beside a write.** `python3 <<'EOF' (subprocess git push) EOF` plus
  `echo hi > /tmp/r3p/o.txt`, and the `node` variant, both count on the branch. `python3` is not inert, so `writes_ok` is
  False and the `_INTERPRETERS` exemption in `classify` (`:2517`) is not reached for the writer. A `python3 <<'EOF' >
  o.txt` counts. The plain `python3 <<'EOF' …` reads `[]` on both, which is master's §5.4 bound and not new.
- **The `git_data` edges.** `-F <(gh pr create)`, `-m "$(gh pr create)"` and `-am … && git push` all count
  (`pr-create`/`push`). `--template=` and `add --pathspec-from-file` count, because they are unlisted options.
  `git -C /tmp/r3p commit -m 'gh pr create'` is new data on the branch. It is consistent with `_GIT_DATA`, and the hooks
  of that repository are the bound.
- **Other forms.** `cat … <<'EOF' | sh` counts. `cat … <<'EOF' &` is data, and correctly so: nothing runs it. Two
  targets, one of them executable, count.

## Gates run

- `python3 scripts/ci-capacity.py --self-test`: **1066/1066 passed** (62 s).
- `python3 scripts/check-plan-code.py --anchors .`: every anchor resolves exactly once (122 manifests, 9759 entries).
- **Hand-kill of the r2 mutation** (`b1022 r2 -- an existing executable scratch target is read as data`), on a
  `git archive HEAD scripts` copy in my scratchpad, outside the repository:
  - mutant: the named case `backlog #1022 r2: a write onto an existing executable scratch file counts` → **FAIL**
    (705/715);
  - control (the same copy, unmutated): that case passes (706/715).
  - The other 9 failures are in both runs and are environmental: the archive holds no `.claude/hooks/`, so the T5 wrapper
    parts crash. **Killed.** I did not use `--allow-long-local` and did not run the full `--mutate`.

## Verdict

**NOT CONVERGED.** The forward claim held against every probe. C3-1 is a new false refusal that the branch itself
introduced (the r1 security fold's `_SAFE`), on a common read that runs exactly when the hook is busy, and the branch's
purpose is to remove false refusals. The fix is narrow and well specified.

## What I could NOT verify

- I ran no real push and no real gh call. Every answer is `classify(..., resolve=False)`. I did not drive the
  `resolve=True` path of `decide`. The `{owner}` refusal sits in `_proof_a`, which does not depend on `resolve`, so I
  expect the same answer there, but I did not run it.
- I did not test Linux or a case-sensitive filesystem.
- I did not audit what, if anything, watches `.txt`/`.log` files under `~/.claude-tmp` or `$TMPDIR`. A watcher that obeys
  such a file is the documented one-command bound, the same as the Write tool.
- I did not scan the other `safe`-trusting readers (`_read_push`, the `-C` dir, `_option`) for further brace false
  refusals beyond `gh pr view feat~1`.

VERDICT: NOT CONVERGED
