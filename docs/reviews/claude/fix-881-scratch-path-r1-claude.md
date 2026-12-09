Reviewed head: cf78c59ee20228da0fecd23fb02d460cbdb73dc7

# fix-881-scratch-path, round 1, Claude half

Subject: `git diff 21cc64a0..cf78c59e`: backlog #881 (R4-CL-M1 short scratchpad, R4-CL-L1, R4-CL-L2), in
`scripts/check-stalled-work.py`, `scripts/mutations/check-stalled-work.json` and `scripts/mutations/expected_mutations.py`.
I tried to show the change is wrong or incomplete. One required gate fails. One case builds a world that does not
match a real session, so a plausible regression of the M1 fix is not caught. Everything else held.

## What was checked, and the result

| Check | Command | Result |
|---|---|---|
| Short id, known pair | `python3 -c` sha256(lower(id))[:8] big-endian % 10**12, zfill(12) on `24da9b92-6597-4350-af08-f7b090df154a` | `001930516083`, the real `claude-501/s/001930516083/scratchpad` (this session's own scratchpad) ✅ |
| Derivation against the harness itself | read Claude Code 2.1.336's binary (`~/.local/share/claude/versions/2.1.336`): `function e5t(e){let r=l("sha256").update(e.toLowerCase()).digest();return String(r.readBigUInt64BE()%10n**12n).padStart(12,"0")}`, `var tzn="s"`, `function Zun(e){return c(_g(),tzn,e5t(e))}` | same algorithm as `short_scratch_for` ✅ |
| Selection order against the harness | same binary, `function Oa(e,r)`: returns legacy `r` unless `po(r)==="nothing"`; then the short path if it is a folder, or if nothing is there and the short mode is "on" | matches `pick_scratch` for this machine's settings (see R1-CL-L1 for where it does not) ✅ |
| Self-test, python3 (3.14.4) | `python3 scripts/check-stalled-work.py --self-test` | `333/333`, rc 0 ✅ |
| Self-test, 3.12 | `/usr/local/bin/python3.12 scripts/check-stalled-work.py --self-test` | `333/333`, rc 0 ✅ |
| Sweep growth (required CI gate) | `python3 scripts/check-sweep-growth.py --base 21cc64a0` | **REFUSED, rc 1**: +81.8 s, allowance 0 s ❌ (R1-CL-B1) |
| Docs | `python3 scripts/check-docs.py` | `Documentation integrity OK` ✅ |
| Ratchet contract | `python3 scripts/check-ratchet-contract.py` | `ratchet contract OK` ✅ |
| Self-test count pin | `python3 scripts/check-selftest-counts.py --only scripts/check-stalled-work.py` | verified, rc 0 ✅ |
| Manifest anchors | each `edits[i][0]` counted in the file (216 entries) | every anchor occurs exactly once ✅ |
| Manifest expects | every `#881`-named entry applied to a `git archive` copy, the self-test run, each `expect` looked for as a `[FAIL] <name>:` line | 8/8 entries red; every expect names a case that went red (all expects 1/1 or 2/2) ✅ |
| Neither directory exists | a constructed world with an empty `CLAUDE_CODE_TMPDIR` and session `neither-1`, passed through the real `resolve_scratch`, then `note_lines` and `hook_block` | resolves to `.../claude-501/s/657526116631/scratchpad`, `is_dir False` → `review halves in the scratchpad NOT CHECKED: … is not a directory`; hook summary `the scratchpad review-half check NOT RUN` ✅ |
| Other constructed worlds | legacy-only dir; legacy path a FILE; legacy a dangling symlink; upper-cased session id | legacy chosen in the first three (the harness also keeps `r` whenever `po(r)` is not "nothing"); upper and lower case resolve to the same path ✅ |

Copies, scripts and worlds: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r881/` (`tree/`, `mut.py`,
`mut2.py`, `mine.json`, `mine2.json`, `neither.py`).

### The re-bound #811 T12 mutation, L1 and L2: do they do what their names say?

- **T12 re-bound** ("a recent-unread note code is not recognised by note_lines … now prints only as an unnamed check"):
  the edit renames the `recent-unread:` prefix, so the code falls to the new unknown branch. Applied, it turns red
  `811 T12 wiring: a recent query that cannot answer is ONE NOT RUN note naming why…` and `…the hook prints that note
  even when nothing is stalled, naming the check`. The name is accurate. ✅
- **L1** (`null`/`""` worktree): the mutation `if not e.get("worktree")` turns the new case red (`got []`). ✅
- **L2** (unknown note code): restoring the old filter turns both named cases red. The ⭐ case goes red through an
  `IndexError`, because `_u881[0]` is read inside the thunk, and `check` reports that as a failure. That is fine. ✅

### Mutations of my own (not in the manifest), hand-applied on the copy

| # | Mutation | Result |
|---|---|---|
| A | `resolve_scratch` uses only the short path, with no `pick_scratch` | red: `--hook derives the session scratchpad…`, `hook_output derives the scratchpad…` ✅ |
| B | an unknown code is printed under `SCRATCH_UNREAD`, not `UNKNOWN_UNREAD` | red: both L2 cases ✅ |
| C | `int.from_bytes(…, "little")` | red: both `short_scratch_for` cases ✅ |
| D | `% 10 ** 13` | red: both `short_scratch_for` cases ✅ |
| E | `os.path.isdir` in place of `os.path.lexists` | **survives** (R1-CL-L2) |
| F | the unknown branch prints `{c}` unshaped | **survives** (R1-CL-L3) |
| G | `.strip()` before hashing | survives. This is equivalent for every real session id (a UUID has no whitespace), so it is not a finding |
| H | legacy chosen when its SESSION directory exists (`lexists(p.parent)`), not its scratchpad | **survives** (R1-CL-M1) |

## Findings

### R1-CL-B1 (BLOCKER): the required sweep-growth gate refuses this branch

`python3 scripts/check-sweep-growth.py --base 21cc64a0` →
`REFUSED — this branch raises the sweep's predicted cost by 81.8 s, 82 s past its allowance. … + 81.8 s scripts/check-stalled-work.py`,
rc 1. The branch adds 6 mutations (`expected_mutations.py:2587`, 210 → 216) and appends no row to
`scripts/sweep-growth.jsonl`. This gate runs on every PR and is required, so CI will go red. **Fix:** append the row the
gate prints, with a real reason. The fix-849 row above it is the model:
`{"date": "2026-12-08", "subject": "fix-881-scratch-path", "seconds": 82, "reason": "backlog #881 …: check-stalled-work.py goes from 210 to 216 mutations …"}`.
Re-run the gate to rc 0. Sizing note: this alone stops the merge, and the fix is mechanical.

### R1-CL-M1 (MEDIUM): the ⭐ short-layout `--hook` case builds a world no real session has, so the M1 regression this branch exists to fix can come back unseen

`scripts/check-stalled-work.py:2658-2673` (the `hs2` case) creates only `<T>/claude-<uid>/s/<id>/scratchpad`. A real
session ALWAYS also has the project-slug **session** directory, because the harness writes `tasks/` and `started/` there.
This session shows it:
`ls /Users/kujinlee/.claude-tmp/claude-501/-Users-kujinlee-code-agentic-ai-docs-youtube-playlist-summaries-cloud/24da9b92-6597-4350-af08-f7b090df154a`
→ `started tasks`, and there is no `scratchpad`. Production is right, because `pick_scratch` is handed the leaf
`…/scratchpad`. But mutation H (`exists = lambda p: os.path.lexists(p.parent)`) passes all 333 cases (rc 0, 0 fails). A
"tidy" rewrite that tests "does the legacy session dir exist" would send every real session back to the legacy path,
which is the R4-CL-M1 defect itself, and the suite would stay green. **Fix:** in the `hs2` world, also create
`scratch_for(str(tmp / "T"), os.getuid(), "/p/q", "sess-2").parent / "tasks"` (the real shape). Then add mutation H to the
manifest with that case as its expect. Checked by hand: H is the mutation that this world change would kill.

### R1-CL-L1 (LOW): `pick_scratch` models only one branch of the harness's choice; the row and the docstring state it as the whole rule

The harness's `Oa(e,r)` (2.1.336) uses the short path only when `$ho()` is not `"off"`, and, when nothing exists yet,
only when that mode is `"on"` and `Vu()` holds. Otherwise it keeps the legacy path even when nothing is there. A
`CLAUDE_CODE_SCRATCHPAD_DIR` override (`Lqa`) wins over both. `pick_scratch` (`scripts/check-stalled-work.py:1006-1009`)
always falls back to short. The effect is bounded, because a session with neither directory reads NOT CHECKED either
way, which is still never a pass. The real cost is cosmetic: a session whose host has short scratchpads OFF gets a note
and a suggested `--scratch` naming a short path the harness will never create, until the legacy one appears. **Fix:**
reword the docstring and the backlog row from "the harness keeps … else uses the short one" to "on hosts with short
scratchpads on (the default here)". Optionally note the `CLAUDE_CODE_SCRATCHPAD_DIR` override as unread. Code change
optional.

### R1-CL-L2 (LOW): `lexists` vs `isdir` is unpinned

Mutation E (`os.path.isdir`) survives. The two differ only when the legacy leaf is a file or a dangling symlink. The
harness keeps legacy there (`po(r)!=="nothing"`), and so does the branch, which I checked in a constructed world
(`legacy-file -> True`, `legacy-dangling-link -> True`). Under E the hook would read a short path that the harness is not
using, and that path almost surely does not exist, so the outcome is still NOT CHECKED. Close to equivalent. File it, or
pin it with one `pick_scratch` call on a real file if it is cheap.

### R1-CL-L3 (LOW): the shaping of an unknown note code is unpinned

Mutation F (`{UNKNOWN_UNREAD}: {c}`, no `shape`) survives, because the only unknown codes tested are `zz` and
`tips-unread:git failed`, and both are already safe. Today an unknown code comes only from this script's own producers,
so the risk is low. But the branch exists to stop exactly that: a producer added later whose text carries an error
message. `scripts/check-stalled-work.py:992-993`. **Fix:** give the L2 case a code with an unsafe character or more than
200 characters, and assert that it is shaped.

## Not findings (refutation attempts that failed)

- Case folding: JS `toLowerCase` and Python `str.lower` differ only outside ASCII. Session ids are UUIDs, so they agree.
- The docstring cites "Claude Code 2.1.333", and the installed version is 2.1.336. `e5t` and `Oa` read the same as the
  docstring says, so the citation is still true.
- The new `note_lines` chain: every code `text` knows still maps first. Every known prefix still has its own branch,
  checked by mutations B and the T12 re-bind. Only a code that no branch knows reaches the new `else`.

VERDICT: NOT CONVERGED
