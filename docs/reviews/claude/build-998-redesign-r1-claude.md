Reviewed head: 179a36ab132570d6d84cec96d69cbbbd52cecc01

# Claude review — build-998 redesign, round 1

Head `179a36ab132570d6d84cec96d69cbbbd52cecc01`; base `origin/master` `122b38170`. Subject: `git diff origin/master...HEAD`
outside `docs/reviews/` and the plan. The Codex half's output was not read.

## What I ran

All on `git archive` copies of the head and of master in a new scratch directory, with a temporary `HOME`.

- `check-inventory.py --self-test`: 383/383. Live run: exit 0. `check-plan-code.py --anchors .`: exit 0.
- `check-docs.py`, `check-fixture-variation.py`, `check-main-drivable.py`, `check-ratchet-contract.py`: exit 0.
  `check-sweep-growth.py --base origin/master` (in the worktree, read only): exit 0, growth 36.0 s, allowance 37 s.
- The shell text of `check-inventory (live)`, extracted from `.github/workflows/ci.yml` and run with
  `bash --noprofile --norc -eo pipefail`, beside a direct run of the script, over 22 worlds made from the REAL tree:
  the live inventory, `checkpoint_answer: null`, and an answer over a different checkpoint, each with several ask stores;
  and five broken copies of `check-ask-store.py`.
- Master against head, same tree through `--root`, 13 worlds, comparing exit code, stdout and stderr.
- 19 of 19 #998 manifest entries (18 new, 1 re-anchored) applied by hand, one suite run each, and 15 mutations of my own,
  beside an unedited control that passed.
- The edge pin, recomputed over both copies with `edge_pairs`.

## Findings

### CL1-1 (MINOR) — an answered ask that chose neither bar gets a remedy that cannot be followed

`scripts/check-inventory.py:927` (the `answer is None` branch). MEASURED.

- **Input:** the live inventory with `checkpoint_answer: null`, and `docs/asks/2026-12-23-marketplace-d1-checkpoint.md`
  whose answer reads "Neither: re-price the rows first."
- **Observed:** exit 4, "… IS answered and inventory.json records no answer: record it, exactly as answered." That is
  the only remedy printed. Recording it as answered (`bar: "neither"`) is exit 2: `.checkpoint_answer.bar` must be one of
  `the public bar`, `my next project`. So the one instruction turns 4 into 2, and the only recording that turns the gate
  green is one that writes a bar the owner did not choose.
- **The same line is also too strong** when a row has moved since the ask was written and the answer was never recorded.
  `.agents/skills/needs-you/SKILL.md` says a stop over something that changed needs a new ask; this line does not. (An
  honest record of the OLD `fired_over` self-corrects: the next run takes the "different checkpoint" branch.)
- **Expected:** a remedy that exists for each answer the owner can give. The exit code is right; only the line is wrong.
- **Proposed fix:** words only. After "record it, exactly as answered", add the new-ask remedy the other branch already
  prints: "if it chose no bar, or this checkpoint has changed since, ask again in a NEW ask, {new}". Extend the existing
  case "an ANSWERED ask is not open …" to look for it. The gate need not read the answer's text.

### CL1-2 (NIT) — six behaviours at the new site are held by no case

`scripts/check-inventory.py:835`, `:914-934`. MEASURED: each edit below leaves the suite at 383/383. None changes an exit
code in a state that can plausibly occur.

| Edit | Effect if it happened |
|---|---|
| `file=status` dropped from the `Its ask is open` line | under `--render`, the line lands in the Markdown on stdout |
| the same, on the stop site's `CANNOT RUN` line | the same |
| the same, on the "records no answer" line | the same |
| the same, on the "different checkpoint" line | the same |
| `max(was)` → `min(was)` in the "different checkpoint" line | the older answered ask is named |
| `(-[0-9]+)?` → `(-[0-9])?` | an open `-10` is refused (exit 4) |

The manifest pins the stream for one of the five verdict lines and `max(was)` for one of its two uses. **Proposed fix:**
let the `--render` case loop over the five states and assert none of the text is on stdout; give "ask-moved" two answered
asks. Two more edits survive and are equivalent, so write nothing for them: dropping `re.escape` (the slug has no
metacharacter) and loosening the date part of the pattern (the store already refuses an undated name).

### CL1-3 (NIT) — `inventory.json` still says a re-fire is rc 3

`docs/marketplace/inventory.json:21`, `checkpoint_answer.note`: "check-inventory.py asks again (rc 3) if a phase-1 row
joins or leaves, or crosses the 3x line". MEASURED on that inventory: removing `agent-watchdog` from both `fired_over`
lists exits **4** with the store as committed, and 3 only once an open ask is named for the stop. This is the record a
person reads at the moment of the re-fire. **Proposed fix:** "stops again (rc 4 until an ask is open, then rc 3)".

### CL1-4 (NIT) — a `SystemExit` while the ask store loads passes the net

`scripts/check-inventory.py:848` with `:914`. MEASURED: with `check-ask-store.py` replaced by `import sys; sys.exit(0)`,
a fired, unanswered stop prints `Stop: Human step H4.` and exits **0**; the CI step exits 0 too. `main`'s net is
`except Exception`, which does not catch `SystemExit`, and this branch is what first makes the gate execute another
script's module body at that point. NOT reachable today: `check-ask-store.py` exits only under its `__main__` guard. The
other four broken copies (missing file, syntax error, a reader renamed, a reader returning one value) are all exit 2.
**Proposed fix:** `except (Exception, SystemExit)` in `main`'s net, or decline it as unreachable.

## Held

- **Exit 0 or 3 with no open ask:** not produced by `main`, `--root`, `--render` or the CI step's text, CL1-4 aside. No
  ask: 4 and a red step. Only answered asks: 4 and red. Open: 3 and the warning. `.DS_Store` in the store, or an
  unlistable store: 2 and red.
- **Honest states:** the live tree is 0, also with junk in the store or with `check-ask-store.py` missing, so the store
  is not read there. An answered ask with an open `-2` is 3. An older open ask beside a newer answered one is 3. The
  record restored while its ask is answered is 0.
- **Other verdicts unchanged:** 11 worlds with verdicts 0, 1 and 2 give the same exit code, stdout and stderr on master
  and head, `--render` included. The only two that differ are the fired, unrecorded ones (3 on master, 4 here).
- **`max`:** right across dates and for up to nine asks in one day. With `-9` and `-10` it names `-9`; that is round 2's
  CL2-3, declined, and the exit code does not depend on it.
- **Printed remedies:** "write an open ask" turns 4 into 3. Recording a chosen bar turns 4 into 0. CL1-1 is the exception.
- **Mutations:** all 19 were killed by the case each names. Of mine, every one that changes a verdict was killed, the
  `-10` row of CL1-2 aside: the root
  replaced by the repository, the two lists swapped, `CannotRun` returning 3 or 4, the store read before the answer check.
- **Pins:** the edge set is master's 461 plus `check-inventory.py -> check-ask-store.py` and nothing lost: 462, hash
  `6e8abe8530ceea56`, as pinned.
- **Leftovers:** no live file outside `docs/reviews/` and the plan names `check-owner-stop` or `OWNER_STOP`.
- **The design:** I looked for a simpler one and did not find it. The rule needs the checkpoint's verdict and the ask
  store together, and this reads each through its one owner. Calling the reader twice parses the store twice; that is a
  few files and not worth a new interface.
- **The bet (decision log, last row): holds in this half.** No BLOCKER, no MAJOR, and no fix that needs a second reader, a
  child process or a declaration read from source. Of its four failure observations, only the first was produced, and
  only by replacing the ask-store script (CL1-4).

Not run: `check-shipping-sets.py --self-test` (its pin was recomputed directly instead), the full `--mutate`, a real
GitHub Actions run. Not a finding: `docs/backlog.md` row 998 still reads `open`; the tick is due before the PR opens.

VERDICT: CONVERGED
