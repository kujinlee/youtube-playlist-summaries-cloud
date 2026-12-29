Reviewed head: 20b53950ffc2c4a8231a4becab8b7eaf4bbabb8b

# Adversarial review, round 3 — compaction warning and one capture place (backlog #1105, backlog #1106)

Under review: `git diff 7dc29b2d4..HEAD` (the fold of round 2); context `git diff 50c6b6c2b..HEAD`. Everything below was run in
a clone with `CLAUDE_PROJECT_DIR` set to it, on macOS (APFS), bash 3.2, Python 3.14, unless it says "read".

## Findings

### CL3-1 — MINOR — two calls of one agent at once can both tell ONE mark: `unlink` is not exclusive on APFS

**Caused by:** round 2's fold. It replaced the claim by rename with a bare `os.unlink` (`scripts/compaction-state.py:783`).

The code and the docstring (lines 86-87) rest on "the one whose unlink succeeds tells". On APFS two `unlink` calls that
overlap on one name can BOTH return success. Measured:

| What ran | Both succeeded or both told |
|---|---|
| bare `os.unlink`, two threads, one file | 4308 of 5000 |
| bare `os.rename` to two different names, the same way | 0 of 5000 |
| `take_mark`, two threads, one mark, this head | 239 of 3000 |
| `take_mark`, the same test, at 7dc29b2d4 (before this fold) | 0 of 3000 |
| two real hooks started together through `run-hook.sh`, one mark, this head | 42 of 120 |

None of these runs lost the warning. The effect is the same warning told twice when an agent's tool calls end together, so it is
MINOR by the brief's scale (no wrong agent, no missing warning).

The case "of two calls of one agent at once exactly ONE tells" stays green, because it interleaves the calls BETWEEN steps in one
process, never two `unlink` calls that overlap. It does go red for its manifest entries (run); it cannot see this defect.

**Exact fix**, in `remove_marks`, in place of `os.unlink(name, dir_fd=dfd)`:

```python
            gone = name
            if not name.startswith("."):   # a rename has ONE winner; on APFS two unlinks of one name can both succeed
                gone = f".taken-{os.urandom(8).hex()}"
                os.replace(name, gone, src_dir_fd=dfd, dst_dir_fd=dfd)
            os.unlink(gone, dir_fd=dfd)
```

A process killed between the two leaves a dot file, which the existing 30 minute rule removes. Use `os.replace`, not `os.rename`:
the cases' `stepped` counts `replace`, and with `rename` two cases go red. With it (and the fixes of CL3-2 and CL3-3): 198/198,
0 of 3000 and 0 of 120. Also:
- lines 86-87: "the one whose unlink succeeds" becomes "the one whose rename succeeds", and "between unlink and answer" becomes
  "between rename and answer";
- add a case with real overlap: two threads behind a barrier, a few hundred rounds, at most one tells. Its red is a matter of
  chance (8 % a round here, and possibly never on CI's Linux), so also add a case that makes `os.unlink` succeed for a name
  already gone, which is deterministic;
- the manifest entry "#1106: a told mark is not removed, so every later call tells again" is anchored on the replaced line.

### CL3-2 — MINOR — of two overlapping captures the older can replace the newer, and the stated bound does not cover it

**Caused by:** round 1's fold (`set_aside`, `put_snapshot`).

Order: hook A begins, hook B begins (the receipt is B's), B publishes a whole capture, A publishes a whole capture, a restore reads.
Run result:
1. after A: `snapshot.md` is A, `whole.md` is B;
2. the restore calls `set_aside` first, which copies A over `whole.md`. B is gone from the disk;
3. the restore says "field `nonce` differs" and shows A as the EARLIER WHOLE CAPTURE.

B was whole, newest and the one the receipt vouches for. The bound (line 75) names only a capture "written between the other's
copy and its write"; B was written before A's copy. A is shown with its own time under the EARLIER heading, so it does not pass for
the newest. It needs two compactions of one agent whose captures overlap, which is not ordinary use, hence MINOR.

**Exact fix**, in `put_snapshot`, after `set_aside(dfd)`:

```python
    vouched = (parse_receipt(*read_in(dfd, "receipt.json"))[0] or {}).get("nonce")
    held = _keys(read_in(dfd, "snapshot.md")[0] or "") or {}
    mine = (_keys(text) or {}).get("nonce")
    if mine and held.get("whole") is True and held.get("nonce") == vouched != mine:
        return   # a hook that began later has published already
```

Run with it: the restore shows B as the newest capture; 198/198. `mine and` is needed: without it the failure of a receipt that
cannot be written is no longer said (one case went red). Add the order above as a case, and re-bind the manifest entry "#1105 r1:
what replaces a whole capture does not set it aside first". If it is not fixed, line 75 must say instead: "two hooks of one agent
at once can still lose a whole capture, the newest one included".

### CL3-3 — MINOR — one mark with a huge number, or deeply nested JSON, stops every warning AND every automatic capture

**Caused by:** round 1's fold, which made every agent read every mark. The missing exceptions are older.

`live_since` catches `ValueError` and `AttributeError`. A mark `{"epoch": 1000…}` (401 digits) raises OverflowError in
`now - at`, and 200,000 `[` raise RecursionError. Run through the real hooks, with such a mark of ANOTHER session present:
- PreCompact `auto`: "NOT CAPTURED — CANNOT RUN — OverflowError"; `snapshot.md` holds only that line;
- the warning hook: exit 0, nothing told, the same text on stderr;
- the file is never removed, so it stays so for every session, against "unreadable is removed" (line 84).

No code here writes such a mark, so only a hand-made or damaged file does it. Nothing is blocked. Hence MINOR.

**Exact fix:** move the `return at if …` line of `live_since` into the `try`, and catch
`(ValueError, AttributeError, OverflowError, RecursionError)`. Run: both files are removed and the agent's own mark is told. Add
the two texts to the case of the unreadable marks, and re-bind the manifest entry "#1106 r1: another agent's unreadable mark is
live".

## Held

**Marks**
- 1,500 rounds of real threads: one agent calling twice, another agent calling, and a new mark being left, all at once. No mark
  lost, no other agent told, the dead mark always removed.
- `CLOCK_SLACK`: marks 0, 14 and 59 s ahead are kept by another agent and told to their owner; 61 s ahead is removed.
- Empty, `[]`, NaN, Infinity, `true` and text times are removed; the older form with no `+` is told and removed.
- The eight manifest entries named "#1106 r2", with `one-mutant.py` on a staged tree: control 198/198, all eight ATTRIBUTED.

**Shell filter**, through `/bin/bash` 3.2 and `run-hook.sh`
- A session id that begins another's, either way round, and the same for agent ids: never told to the wrong one, never lost.
- Main agent against subagent; blank and unusable `agent_id`; an id spelled with a JSON escape; NUL first and in the middle;
  invalid UTF-8 under C, en_US.UTF-8, ja_JP.SJIS and an unknown locale: as the comments say. Exit 0 every time, and stdout empty or
  valid JSON.
- Cost: with no mark the payload is not read. With a mark, 200 kB takes 0.2-0.4 s and 1 MB about 1 s. 3 MB meets the 2 s limit,
  and the mark stays, as stated.
- The 200 kB case under load: with 48 and 96 busy processes on 12 cores the hook took 2.4 s and 4.8 s at most, and still told in
  each of 10 runs.

**Launcher**
- The hooks run from the project folder when the session is in a newer worktree, an older one, or a subfolder of either.
- The capture names the worktree of the payload's `cwd` and is written in the main checkout only: manual, and `auto` through the
  boundary hook from the older worktree. A `cwd` that is gone, foreign or absent falls back to the project's checkout.
- Variable unset, empty or relative: the old walk, with a line on stderr. Project folder missing or not a checkout: exit 1, NOT RUN,
  which does not block.
- With the project itself an older worktree, that worktree's own code runs and writes there. This is the old code's behaviour and
  ends when that checkout is updated.
- Every other hook takes the unchanged path (read), and `check-run-hook.py --self-test` is 282/282.

**Whole capture kept:** a failure after a whole capture, once or twice, keeps it, and it is shown below the failure with its own time.

**Tests**
- `compaction-state.py --self-test`: 198/198 in the clone. In the harness's environment it is 196/196; the two fewer are the
  real-time cases that file skips there by design (backlog #407).
- The shell clauses have no manifest entry because the harness mutates only a script with its own self-test. Their cases weaken a
  copy of the hook, and give None, a red, if the clause is not in it exactly once. That is honest.
- The cases build their own temporary checkouts, and the clone stayed clean after the self-test.
- Clean: `check-plan-code.py --anchors .`, `check-hook-commands.py`, `check-fixture-variation.py`, `check-sweep-growth.py` (274.8 s
  against 275 s allowed, base 50c6b6c2b). ⚠ That leaves 0.2 s: any manifest entry added for the findings above needs a larger
  allowance row.

**Text:** the changed sentences of the docstring, the hook's comments, `CLAUDE.md` and the two backlog rows are true, except lines
75, 84 and 86-87 of `compaction-state.py`, named above. "PR #NNN" is the known blank.

## Not checked

- A real compaction by the harness, and whether the harness starts the hooks of parallel tool calls together. CL3-1's 42 of 120
  comes from two hooks started together by hand.
- CI, Linux, and file systems other than APFS.
- Manifest entries other than the eight named; the full mutation sweep.
- The payload of a named teammate, which the docstring itself says was not observed.

VERDICT: CONVERGED
