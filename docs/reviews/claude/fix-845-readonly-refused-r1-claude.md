Reviewed head: ff59fd7f38ab26cf9dff78616f0353b4b7081b14

# backlog #845 (CI capacity hook refuses read-only commands) — round 1, Claude half

Branch `fix-845-readonly-refused`, base `2734ac8d`, head `ff59fd7f`. Adversarial mandate: try to make the hook
ADMIT a command that can start CI, and check that the false refusals the row names are really gone.

## Method

- The module was imported twice: once from `git show 2734ac8d:scripts/ci-capacity.py` (base), once from the head.
  About 220 constructed commands ran through `classify(cmd, None, [], [], run, resolve=False)` on both, and every
  base/head difference was examined. Scripts and outputs are in the scratchpad (`r845cl/attacks*.py`,
  `base*.out`, `head*.out`).
- Bash 3.2 (`/bin/bash`) was used to confirm how `<<$'EOF'` behaves: the body ends at `EOF` and is NOT expanded, so
  the lexer's "quoted" reading is correct there.
- Three manifest mutations were hand-applied in `git archive HEAD` copies outside the repo, and the self-test was
  run on each.

## Findings

### R1-CL-M1 — MEDIUM — the isolated rule's stated guarantee is false: an earlier opaque program can change what a later data/proof command word RESOLVES to

`scripts/ci-capacity.py:2074` (`_isolated`), `:2088` (`_isolated_rule`); the claim is at `:1020`, `:4832` and in the
backlog #845 row ("a trigger-free external program ... cannot make a proof start anything").

`_isolated` reasons that "an external program cannot change its parent shell". That is true, but an external
program CAN change the FILESYSTEM, and so the binary a later segment's command word finds on `PATH`. The data proof
then admits that later segment, because `grep`/`cat`/`head`/... are trusted by name.

Repro (base `count ['unread']` → head `ADMIT []`):

```
ln -sf /bin/bash ~/bin/grep; grep -c 'gh pr create --fill'
install -m755 /bin/bash ~/bin/cat; cat -c 'gh pr create --fill'
ln -sf /bin/bash ~/bin/grep && grep -c 'gh pr create --fill'
```

With `~/bin` on `PATH`, the second segment is `bash -c 'gh pr create --fill'`. This is not an accidental shape, and
the hook's threat model is an agent that starts CI by accident, so this is not a BLOCKER. But the row and the
comments state a guarantee the code does not have, and brief item 4 asks for exactly that check.
**Fix:** state it as a bound (the isolated rule trusts that no earlier program replaced a later command word's
binary), in the `_isolated` docstring, the `:1020` comment and the row. The alternative, refusing an isolated
segment that comes BEFORE a triggered one, would refuse the row's own first example
(`date; git log ...; python3 scripts/check-docs.py; gh run view ...`), so writing the bound down is the proportionate fix.

### R1-CL-L1 — LOW — a bare assignment segment (`PATH=/tmp/evil;`) passes the whole-command rule; already open at base for proof (a), and the data proof widens it

`scripts/ci-capacity.py:2045` (`if j == len(ws): return not has_trigger(s.text)`).

`PATH` is already exported, so assigning it changes child lookup without `export`. At base,
`PATH=/tmp/evil; gh pr view 7` is already ADMITTED. At head the data proof adds every external inert word:

```
PATH=/tmp/evil; grep -c 'gh pr create --fill' f      # base count -> head ADMIT
```

It needs a planted binary, so it is LOW. **Fix:** in `_rule_holds`, refuse an assignment-only segment (at least
`PATH`, `BASH_ENV`, `ENV`, `GH_*`, `GIT_*`, `PAGER`) when the command holds a trigger. `X=1; echo ...` costs nothing to
refuse. Alternatively, file it.

### R1-CL-L2 — LOW — two false refusals of the same family remain, and the row's wording covers one of them

1. **An interpreter heredoc beside any non-inert segment is still refused.** The skipped-body net at
   `scripts/ci-capacity.py:2223` accepts only `_rule_holds` or an interpreter segment, and never consults
   `_isolated_rule`:
   ```
   git log -1; python3 - <<'EOF'\nprint('gh pr view')\nEOF          # head: unread
   python3 - <<'EOF'\nprint('gh pr view')\nEOF\ngit status          # head: unread
   ```
   The row lists "a `python3 -` heredoc" among the refusals it fixes. That holds when the heredoc stands alone or sits
   beside inert words, but not beside `git log` / `git status`, the same neighbours the row's first example uses.
2. **A non-interpreter body under a QUOTED delimiter that holds `$` is still refused.** `_data`
   (`:2021`) rejects any body matching `[$`]`, quoted or not:
   `cat <<'EOF'\nsee gh pr view $N\nEOF` → unread. The row says "(no expanding heredoc body)". A body under `<<'EOF'`
   does not expand, so the code is stricter than the words. It fails safe.

**Fix:** either extend the `:2223` net with the same `_isolated_rule` test and make `_data` honour the quoted flag
(it would have to be carried onto `seg.bodies`), or narrow the row's wording to what is fixed. Filing is acceptable.

## Attempts that did NOT refute (each still counts at head)

`| sh`, `|sh`, `|& sh`, `|\nsh`, `2>&1 | sh`, `| cat | sh`, `| tee x.sh; bash x.sh`, `| xargs ...`,
`| while read l; do $l; done`, `{ ...; } | sh`, `( ... ) | sh`, `echo ... > x.sh` (and `>|`, `<>`, `&>`, `>&x.sh`, `1>x.sh`),
`>> ~/.bashrc`, `coproc`, `mkfifo` + `> p`, `eval`/`exec`/`builtin eval`/`command eval`, `nohup sh -c`, `time sh -c`,
`env sh -c`, `GH_TOKEN=x echo`, `GIT_SSH_COMMAND=x`, functions (`grep() {...}`, `function echo {...}`), `alias`,
`hash -p`, `enable -n`, `trap`, `set -o`, `set -a; BASH_ENV=...`, `export PATH`, `X=1 export`, `X=1 command export`,
`source`/`.`, `for x in '...'; do $x|sh -c "$x"; done`, `if ...; then sh; fi`, `! echo ...; sh` (reads its own stdin),
awk `system`, `print | "sh"`, `"cmd" | getline`, `print > f`, `-f`, `-e`, `-E`, `--`, `printf -v X ...; $X`,
`jq -n ... | sh`, `[ -n ... ] && sh` (admitted, but `sh` reads no data), every CI start (`gh pr create|ready|edit`,
`gh run rerun`, `gh workflow run`, `gh api -X POST|--method POST|-XPOST|-f|--input|graphql`, `git push`,
`batch-ci land --push`), an unquoted heredoc holding `$(`, `<<<"$(...)"`, an interpreter `<<EOF` holding `$(`,
`python3 '-'<<EOF` and `python3 -\ <<EOF` (no quote leaks into the delimiter, since `_flush` runs before the operator), and
`<<E\<newline>OF` (a continuation, correctly not quoted).

Admitted at head, but not this diff's regression:

- `perl <<'EOF'\n\`gh pr create\`\nEOF` and a quoted-delimiter `python3 -` body holding `$(gh pr create)`. These are
  newly admitted, but they belong to the class §5.4 already admits:
  `python3 -c 'import os,sys; os.system(sys.stdin.read())' <<'EOF'\ngh pr create --fill\nEOF` is ADMITTED at
  BASE too, because an interpreter body is not read. No new class.
- `python3 scripts/b*-ci.py land x --push`: not a trigger at base or head (has_trigger does not see batch-ci).
- `echo '...'; sh`, `grep ... & sh`, `sh </dev/tty`, `>&3`: no data path from the triggered segment to the executor.

## Brief item 2 — the row's own examples

All admitted at head and refused at base: the compound `date; git log ...; python3 scripts/check-docs.py; gh run view
... --jq`, `grep -n 'gh run view' docs/backlog.md`, `gh pr checks 724 | awk '{print $2}'`, the `python3 - <<'EOF'`
body holding `$(gh pr view 7)`, `git fetch origin && gh pr view 7`, `gh run view 1 --log | tail`, and
`python3 scripts/ci-capacity.py --status; gh run list`. `rg -n 'gh run view' docs` stays refused (`rg` has `--pre`,
so it is not inert). That is consistent with row 40, though it will still cost refusals in practice. Gaps: R1-CL-L2.

## Brief item 3 — mutations (hand-applied in `git archive HEAD` copies)

| Mutation | Named case red? | Red set |
|---|---|---|
| `b845 a quoted heredoc delimiter no longer skips an interpreter body holding $(` | yes (ninth) | 3: ninth, twelfth, thirteenth |
| `b845 a piped-into segment stands isolated` | yes (negative sixth) | 13 (rows 37, 42 and #845 negatives) |
| `b845 any command's words are data` | yes (row 22, row 29) | 81 |

Each named case goes red. The red sets are wider than the named case. That is consistent with
`check-plan-code.py` (`:321`: a kill is attributed to the NAMED cases, not to every red case), so it is not a defect.

## Brief item 5 — gates (run at head ff59fd7f)

| Check | Result |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` | `864/864 self-test cases passed`, rc 0 |
| `check-sweep-growth.py --base 2734ac8d` | `OK — covered by the allowance.`, rc 0 |
| `check-reference-namespace.py --base 2734ac8d` | `reference namespaces OK`, rc 0 |
| `check-docs.py` | `Documentation integrity OK`, rc 0 |
| `check-ratchet-contract.py` | `ratchet contract OK`, rc 0 |

## Summary

No BLOCKER or HIGH: I found no command that admits a CI start through a data path from a proof. One MEDIUM: a
guarantee is stated beyond the code (an isolated program can shim a later command word), and it is fixed by writing
the bound down. Two LOWs: the `PATH=` assignment hole, which existed at base and is now wider, and two remaining false
refusals that the row's wording covers.

VERDICT: NOT CONVERGED
