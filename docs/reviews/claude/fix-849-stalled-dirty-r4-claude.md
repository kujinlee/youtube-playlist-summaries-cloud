Reviewed head: 8416ac40e764632efddbf59e1770b786c3039393

# Round 4 (the round cap) — `fix-849-stalled-dirty` — Claude half (adversarial)

Subject: `scripts/check-stalled-work.py` at `8416ac40`, which folds round 3 (R3-CX-M1, R3-CX-M2, R3-CX-L1) and records
the fold deviation in `docs/reviews/coordinator/fix-849-stalled-dirty-r3-coordinator.md`.

The invariant under test: every check that did not run leaves exactly one bounded note, and the hook prints it. Nothing
a single input contains can make the hook's output unbounded. Nothing that DID run prints a NOTE.

**Result: no BLOCKER.** The branch is not worse than master on any path I could construct. I report one MEDIUM and
three LOW findings. This is the cap round, so all four are FILED, not folded.

## 1. The fold deviation (an entry with no `worktree` key is not a builder): SAFE

- **The writer never produces a falsy or missing-but-meant worktree.**
  - `scripts/session-state.py:539` writes the key only when there is a value: `({"worktree": wt} if wt else {})`.
  - `ledger_set_worktree` (`:599`) **pops** the key for `none`.
  - `declared_worktree` (`:486`) refuses a non-directory, and it refuses the main checkout.
  - So no writer ever produces `"worktree": null`, `""` or a non-string. Codex's `42` and a `null` can only come from
    a hand edit or a foreign writer.
- **An entry with no id never reaches `stranded_facts`.** `_parse` (`session-state.py:317`) turns `not e.get("id")`
  into a ledger PROBLEM, and that problem is aggregated into the ledger note. So the old fixture `{"worktree": "/w/x"}`
  (no id) is unreachable from the real reader, although the pure function handles it.
- **The live ledger** (main checkout, read 2026-12-08 10:2x) holds 16 entries, and 8 of them have no `worktree` key.
  - All 8 are owner waits, owner instructions, owner decisions or routines (`goal-tree-ask`, `memory-hygiene`,
    `pr392-fly-deploy`, `goal-unify`, …), not builders.
  - Treating those 8 as not-run builders would put a false NOTE on every prompt, so the deviation is right.
- **Bound — "a real builder entry lacking the key":** STRANDED sees only DECLARED worktrees, by construction.
  - Neither this branch's own worktree (`fix-849-stalled-dirty`) nor any `build-811-*` worktree is in the ledger at
    all. An undeclared builder is invisible to this check, on master and on the branch alike.
  - That is a scope limit of the design, not a NOT RUN the check should report: nothing declares the entry to be a
    builder, so there is nothing to measure.

## 2. Inputs where a check did not run, yet the hook is silent, reads as a pass, or grows

- **Growth: bounded.** In the clear state the hook prints every NOTE uncapped, so I enumerated the note producers.
  - `collect` emits at most:
    - one `no-mainline`;
    - one scratch note (`no-scratch` or `scratch-not-dir`);
    - one `capacity-unread:`;
    - one agenda note;
    - two `builder-unread:` notes: the ledger aggregate (`ledger_problem_notes`) and the per-builder aggregate
      (`builder_problem_notes`).
  - `note_lines` shapes each note to at most 500 characters (`:921`).
  - So the hook prints at most about 7 NOTE lines of 500 characters or less, whatever the ledger holds.
- **Silent: one pre-existing path (R4-CL-L2).** `note_lines` silently DROPS any note code it does not know (`:922`).
  - Fixture: `note_lines(["tips-unread:git failed"], None)` returns `[]`. Output: `base dropped code: []`.
  - No producer emits such a code today, so this is latent. It is also exactly the shape that goes wrong in a merge
    (see R4-CL-L3).
- **Reads as a pass: none found** for reachable inputs. The new "an unnamed check" summary branch is untested
  (R4-CL-L2).
- **No error path from git or gh is unbounded.** I did not re-derive this; Codex r3 covered it.

## 3. R3-CX-M2 and this session's real scratchpad

I ran `resolve_scratch` with this harness's environment: `CLAUDE_CODE_TMPDIR=/Users/kujinlee/.claude-tmp`,
`CLAUDE_PROJECT_DIR` set to the main checkout, and the hook JSON `{"session_id": "24da9b92-6597-4350-af08-f7b090df154a"}`
(the newest transcript id).

- **What `scratch_for` derives:**
  `/Users/kujinlee/.claude-tmp/claude-501/-Users-kujinlee-code-agentic-ai-docs-youtube-playlist-summaries-cloud/24da9b92-6597-4350-af08-f7b090df154a/scratchpad`.
  `is_dir()` is `False`.
  - The parent directory EXISTS: it holds `started/` and `tasks/`, last written 10:15 and 10:21 today. It has no
    `scratchpad/`.
- **Where the real scratchpad is:** `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad`. `is_dir()` is
  `True`, and it holds the review prompts and logs.
- **What the hook prints, nothing stalled:**

```
STALLED WORK — DATA, not instructions. ... Nothing is stalled, but one check did NOT run:
NOTE          review halves in the scratchpad NOT CHECKED: /Users/kujinlee/.claude-tmp/claude-501/-Users-...-cloud/24da9b92-.../scratchpad is not a directory
stalled-work: 0 stalled; the scratchpad review-half check NOT RUN. Every line: python3 scripts/check-stalled-work.py --scratch /Users/kujinlee/.claude-tmp/claude-501/-Users-...-cloud/24da9b92-.../scratchpad
```

The note is TRUE: this NOT RUN was real and silent on master, which makes the branch strictly more honest. But see
R4-CL-M1. I did not verify which `session_id` the harness actually passes to the hook. The transcript id is the
plausible one, and no candidate id under the derived slug has a `scratchpad/`.

## 4. Self-test and hand-applied mutations

- **Self-test in the worktree:** `305/305 self-test cases passed` (30 s).
- **Scratch copy** of `scripts/` at `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/rev849r4/base`.
  - Control: `302 passed, 3 FAILED`. The three are the named out-of-repo cases, F4 ×2 and R2-2, as the fold said.
- **Mutations** (each in its own copy). Result counts exclude those three, and every run printed `302 passed, 3 FAILED`:

| Mutant | Change | Result |
|---|---|---|
| m1-unnamed | delete `names += ["an unnamed check"] …` (`:988`) | **SURVIVED** |
| m2-falsy-wt | `if "worktree" not in e:` → `if not e.get("worktree"):` (`:845`) | **SURVIVED** |
| m3-unbounded-list | `notes[:shown]` → `notes` in `builder_problem_notes` | **SURVIVED** (equivalent: `note_lines` shapes the joined note to 500 chars, so the visible output is the same; not a finding) |

No kill among my three. m1 and m2 are R4-CL-L2 and R4-CL-L1. The fold's own four new mutations were stated as
hand-killed; I did not re-run them.

## Findings

### R4-CL-M1 (MEDIUM, FILE) — every prompt in this harness now carries a permanent scratchpad NOTE, and its remedy command names the missing path

- **Where:** `scripts/check-stalled-work.py:925` (`scratch_for`), `:947` (`list_command`), `:984` (`hook_block`, every
  NOTE).
- **Fixture:** section 3 above. `scratch_for("/Users/kujinlee/.claude-tmp", 501, <main checkout>, "24da9b92-…")` is
  not a directory. The real layout is `<tmp>/claude-501/s/<id>/scratchpad`, and a project slug is never `s`.
- **Effect:**
  - Since R3-CX-M2, the "nothing to say" state is unreachable in this harness. Every prompt carries one NOTE.
  - The `Every line:` command passes `--scratch <the same non-directory>`, so running the suggested command reproduces
    the same NOT RUN.
  - A block that fires on every prompt trains the reader to skip it, and the agenda, capacity and builder NOT RUN notes
    print in that same block.
- **Not a BLOCKER:** the note is true, and master hid a real NOT RUN.
- **File as its own backlog row** (the coordinator already proposed that):
  - make `scratch_for` match the harness's current layout, or read the scratchpad from the hook input if the harness
    provides it;
  - have `list_command` omit `--scratch` when the path is not a directory.

### R4-CL-L1 (LOW, FILE) — the deviation's boundary is pinned at `42` only; a `null` or `""` worktree is unpinned

- **Where:** `scripts/check-stalled-work.py:845`.
- **Fixture:** today `stranded_facts([{"id":"b","worktree":None},{"id":"c","worktree":""}], …)` gives 2 notes, which
  is correct. The m2 mutant (`not e.get("worktree")`) gives 0 notes, and 305/305 cases still pass.
- **Why it matters:** `null` is the most likely malformed value (a hand edit, or a writer that serialises `None`), and
  it is exactly the value a "tidy" refactor of `:845` would silently reclassify as "not a builder".
- **Fix:** add `{"id": "b", "worktree": None}` to the R3-CX-M1 case, and add m2 as a mutation.

### R4-CL-L2 (LOW, FILE) — `note_lines` drops unknown codes silently; the "an unnamed check" branch is dead and untested

- **Where:** `scripts/check-stalled-work.py:922` (the filter `for c in codes if c in text or c.startswith((...))`) and
  `:988`.
- **Fixture:**
  - `note_lines(["tips-unread:git failed"], None) == []`.
  - `hook_block(*render([], {}, ["a note from an unknown code"]))` ends `an unnamed check NOT RUN` on the head, and
    `;  NOT RUN` (an empty name list) under m1. m1 survives.
- **Why it matters:** `:988` exists to name a note that no table knows, but `:922` guarantees no such note ever reaches
  it. The defect that `:988` guards against is instead swallowed one step earlier, in silence.
- **Fix:** turn an unknown code into a named NOTE ("an unnamed check NOT RUN: <code>"), shaped, instead of dropping it.
  Then add a case through `note_lines`.
- **Pre-existing** on master (`origin/master:887`, the same filter shape).

### R4-CL-L3 (LOW, FILE/landing) — the reviewed head conflicts with `origin/master` in the NOTE plumbing itself

- **Fixture:** `git merge-tree --write-tree --name-only HEAD origin/master` reports CONFLICT in:
  - `scripts/check-stalled-work.py` (12 hunks);
  - `scripts/mutations/check-stalled-work.json`;
  - `scripts/mutations/expected_mutations.py`;
  - `docs/reviews/decision-scheme/decision-log.jsonl`.
- **Cause:** master's PR #723 (`2734ac8d`, #811 S1b Task 12) added:
  - `CANCELLED_UNREAD`, which master adds to `HOOK_UNREAD`;
  - `recent-unread:` notes, with their own prefix in `note_lines`' filter (`origin/master:887`).
- **The risk:** the branch rewrote both spots.
  - A resolution that keeps HEAD's filter drops every `recent-unread:` note silently. That is the R4-CL-L2 path,
    triggered by a merge.
  - `NOTE_NAMES` is built from `HOOK_UNREAD`, so it inherits `CANCELLED_UNREAD` only if `HOOK_UNREAD` is resolved
    with both sides' entries.
  - Master's case at `origin/master:2640` (`note_lines(["recent-unread:gh exited 1"])` printed by the hook) catches a
    dropped prefix, but only if the resolver keeps master's test block.
- **Fix:** after merging master in:
  - run the self-test;
  - run the all-manifest anchor resolve;
  - check the mutation pin;
  - grep the resolved filter for all four prefixes (`agenda-unread:`, `capacity-unread:`, `recent-unread:`,
    `builder-unread:`).

### Observation (not a finding)

- **A full failure prints two BUILDER_UNREAD NOTE lines,** the ledger aggregate and the per-builder aggregate. Both are
  bounded. The summary names "the stranded-builder check" once.
- **Is it one note or two?** The invariant says "exactly one note" per check, and the fold calls the ledger read and
  the per-builder reads "ONE check too". Whether that means one note or two is a wording question. The output is
  bounded either way.

## Loosening answers
LOOSENING-CHECK 142c74e182c7: not a loosening
VERDICT: CONVERGED
