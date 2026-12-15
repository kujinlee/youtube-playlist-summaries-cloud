Reviewed head: 2d4b43c2d1be3c0cd6a33882ec64279ad4579346

# Round 3 — `status-s1-classify` (backlog #471 slice S1) — Claude half

Scope: `scripts/backlog_status.py`, `scripts/mutations/backlog_status.json`, `scripts/mutations/expected_mutations.py`,
with the focus on what the two folds (`ede584e7a`, `2d4b43c2d`) changed: the `--owner-list` refusals and the
`+dirty` label.

## Runs

| Check | Result |
|---|---|
| `python3 scripts/backlog_status.py --self-test` | 33/33 passed |
| `python3 scripts/backlog_status.py --owner-list --root .` | rc 0, `Measured at 2d4b43c2d: 920 rows read. Settled by the rule: open 521, parked 3, needs-you 0, done 304. Left to you, by first reason: unmapped 56, contradicted-by-tick 25, done-word-reads-open 2, needs-you-candidate 0, item-tick-without-severity 9.` (bare HEAD: the working file equals HEAD's bytes) |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/backlog_status.py` | rc 0 — 30 mutations, 30 killed, 30 attributed to the case each names, 0 survivors (a diagnostic slice over this one script, not the gate) |
| Own mutation, on a copy of `scripts/` under the scratchpad: `if not rows or sorted(…)` → `if sorted(…)` | red, 32/33 — `the owner list refuses a backlog it cannot read whole` fails on `empty` and `no table` (rc 0, "rows read"). The `not rows` clause is load-bearing and pinned, though no registered mutation removes it alone. |

## Did each new case fail for the reason its name claims?

Traced each input of `the owner list refuses a backlog it cannot read whole` against `owner_list_main`
(`backlog_status.py`, lines 343–369). Each input reaches exactly one refusal, and no later refusal would catch it if
that one were removed — so the case cannot stay green over a missing refusal:

- `unread` (`| **3** |`): `_ROW` does not match it, so `row_lines` gives {1, 2} = the parsed rows; ONLY the `unread`
  refusal catches it. The registered mutation is killed by this input.
- `not utf-8`: the bad bytes sit inside a 6-cell row, so with `errors="replace"` the row parses and the count is
  3 rows, rc 0. ONLY the decode refusal catches it.
- `short row`: `ShapeError`; removing the handler gives a traceback, which `case` records as RAISED (red).
- `empty` / `no table`: only `not rows` (shown above by my own mutation).
- `no git` / `no commit`: only the `rev-parse` refusal; without it `git show` fails and the label is `+dirty`, rc 0.
- `drops a row`: only the reconciliation; the stubbed parser drops the last row and reports nothing unread.

The two label cases: the `+dirty` mutation (`commit = r.stdout.strip()`) is killed by the edited input, and the
`h.returncode != 0 or` mutation by the untracked/ignored inputs. The `h.returncode == 0 and` clause is equivalent
under every input that reaches it (a failed `git show` has empty stdout, and an empty backlog is refused earlier) —
not a defect, noted so nobody spends a mutation on it.

## Findings

### LOW-1 — a clean checkout under an `eol=crlf` (or any smudge) attribute is labelled `+dirty`

The label compares the working file's bytes with `git show HEAD:./docs/backlog.md`, which prints the BLOB — before
eol conversion and smudge filters. Reproduced in a scratch repository: `.gitattributes` = `docs/backlog.md text
eol=crlf`, committed, file re-checked out (`file` reports CRLF line terminators), `git status --porcelain` empty —
and `--owner-list` printed `Measured at b660cc2+dirty: 2 rows read …`, rc 0. The direction is safe (a false
`+dirty`, never a false clean label), and this repository has no `.gitattributes`, so today it cannot fire here. The
docstring's claim "`+dirty` when that file's bytes differ from HEAD's copy" is accurate to the code; it is the label's
MEANING ("the file counted is not the commit's") that is wrong for this input. Fix if wanted: compare with the
checked-out form (`git diff --quiet HEAD -- docs/backlog.md` plus `git ls-files --error-unmatch` for presence), or
state the bound in the docstring.

### LOW-2 — `--root` at a directory with no repository of its own is counted under an ENCLOSING repository's commit

`git -C <root> rev-parse` walks up. Reproduced: `outer/` a repository with one commit, `outer/sub/docs/backlog.md`
untracked, no `outer/sub/.git` — `--owner-list --root outer/sub` printed `Measured at 0bc3f95+dirty: 2 rows read …`,
rc 0, where `0bc3f95` is `outer`'s HEAD. Likewise a `GIT_DIR` in the caller's environment overrides `-C`:
`GIT_DIR=outer/.git … --root bom` labelled `bom`'s count with `0bc3f95+dirty`. The self-test's `no git` input proves
only "no repository anywhere above" (its temp directory has none), not "no `.git` in root", which is how the round-1
disposition and the coordinator summarise it. Again the `+dirty` keeps the label from claiming a clean commit, so no
false clean count; but the commit named belongs to another repository. Fix if wanted: refuse when
`git rev-parse --show-toplevel` is not `root` (resolved), and/or run git with `GIT_DIR`/`GIT_WORK_TREE` removed from
the environment.

### LOW-3 — `expected_mutations.py`'s history comment skips the round-1 fold (15 → 28)

At `ede584e7a~1` the expected count and the manifest were both 15; at `ede584e7a` both 28; at HEAD both 30. The
comment reads "Task 2 adds 7 (15)" and then "⟳ 28 -> 30 in the round-2 fold" — the 13 mutations the round-1 fold
registered have no line saying what they are. The count itself is right (30 = 30 manifest entries); only the record
of where 13 of them came from is missing.

## No defect found in

- Refusing a healthy backlog: the real backlog (920 rows) reconciles; a UTF-8 BOM backlog is counted (rc 0, bare
  HEAD); `row_lines` and `parse` share the number regex, so the only way they disagree is a numbered line the parser
  does not read (no live header) — which is exactly the case to refuse.
- Passing an unhealthy one: a numbered line outside any header, a decorated row, a short row, invalid UTF-8, a dropped
  row, no rows, and a duplicated number all refuse (rc 2, `CANNOT RUN … NOT CHECKED`). A row that is decorated AND
  outside any header is seen by neither side and is not refused — beyond what the slice claims, and not reachable
  without two independent malformations.

VERDICT: CONVERGED
