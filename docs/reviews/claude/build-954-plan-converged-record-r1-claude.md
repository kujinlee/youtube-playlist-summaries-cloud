Reviewed head: 01af0a351e4cb7e39cc92b2bb68c5e79b87d64ea

# build-954-plan-converged-record r1, Claude half

Subject: `git diff ab5a8ba71 HEAD`, backlog #954. The suite was run: `check-plan-gate-marker.py --self-test`, 90 of 90
passed, 13.1 s, with a temporary HOME. All worlds below are small git repositories in scratch, removed afterwards. A
Codex half appeared in the tree during this review; it was not opened.

No BLOCKER. One MAJOR: five one-clause weakenings of the rule keep the suite green, and each was shown to open the gate.

## Findings

### CL-1 MAJOR: five weakenings that open the gate stay green at 90/90
- FIX-INDUCED: no
- Where: `scripts/check-plan-gate-marker.py`, the cases for `on_master`, `lacks`, `read_head`, `read_round`.
- What happens: each edit below was made alone on a scratch copy. The suite passed 90/90. The mutated `report` was then
  run on the world named; the shipped code answers exit 1 there, the mutant answers exit 0.

| Edit | Suite | World where it wrongly passes |
|---|---|---|
| `on_master`: `text = None` becomes `continue` (an undecodable round is skipped) | 90/90 | record in r2; r3 on origin/master is not UTF-8 |
| `lacks`: `round_blocker(r.head, r.number, r.number)`, second argument `r.number + 1` | 90/90 | record in r3 with a High `filed` |
| the same call, third argument 99 | 90/90 | record in r2 with a `filed` Medium aimed at the deliverable |
| `read_head`: `_crd._norm_key(m["k"])` becomes `m["k"]` | 90/90 | header with `fixes_nontrivial: false`, then `"fixes_nontrivial": true` |
| `read_round`: `exc.candidates` becomes `exc.candidates[:1]` | 90/90 | subject `demo-r4-plan`; its r3 file cannot be placed and the plan's subject is the second candidate |

- The builder's list (missing marker file, missing plan file, undecodable round: a case but no mutation) is therefore
  not complete, and is wrong for the third. The two missing-file clauses do go red. The undecodable round has a case
  only for the pure `read_round(None)`; nothing drives a non-UTF-8 file through `on_master`, where the skip would be.
- What should happen: a world for each through `on_master` and `report`, plus a mutation in the manifest. The shipped
  code is right in all five; the finding is about the tests of a gate that this branch loosens on purpose.
- Siblings searched: 35 own mutants. The other green ones are listed under Held, with the reason.

### CL-2 MINOR: a newer round whose file name is off the pattern is passed over, though its header names the subject
- FIX-INDUCED: no
- Where: `read_round` (`owner is None` gives a Round with no subject), rule (c) in the docstring.
- Input: a good record in `demo-plan-r2-coordinator.md`; beside it a file whose header says `subject: demo-plan`,
  `round: 3`, named `demo-plan-R3-coordinator.md`, `demo-plan-r3.md`, `demo-plan-round3-coordinator.md`,
  `demo-plan-r3-ruling.md`, `demo-plan-phase6-coordinator.md` or `demo-plan-r3-coordinator-addendum.md`.
- What happens: FINISHED, exit 0. Rule (c) says "no other coordinator round of the same subject ... is as new or newer".
- What should happen: a file with no owner whose header declares a subject counts as unplaceable for that subject; or
  the docstring's bounds say that a file not named `<subject>-rN-coordinator.md` is not a round.
- Why not higher: 98 of 1,656 files in the folder have no subject today. One declares one
  (`status-s2a-ask-p6-fold.md`), and it states no round number. The recorded bytes did converge.
- Siblings searched: r3b, r3-b, r2-phase6 with round 3, a subfolder, a disagreeing name and `Subject:` are all seen.

### CL-3 MINOR: a `git replace` ref supplies a record that origin/master does not hold
- FIX-INDUCED: no
- Where: `git()`, which removes `GIT_*` variables but does not set `GIT_NO_REPLACE_OBJECTS`.
- Input: origin/master's round has no record: exit 1, dispatch 2. After `git replace <round blob> <blob with a record>`,
  or a replaced commit: exit 0, dispatch 0. The ref itself did not move.
- What should happen: `GIT_NO_REPLACE_OBJECTS=1` in `git()`'s environment. That change keeps the suite at 90/90.
- Severity, stated openly: the literal BLOCKER sentence of the brief is met. I give MINOR because it takes a deliberate
  local ref: a plain fetch does not bring `refs/replace`, this repository has none, and whoever can write one can as easily
  move `refs/remotes/origin/master` or delete the marker. The coordinator may rule otherwise; the fix is one entry.
- Siblings searched: a graft file, a local branch named `origin/master` and a tag of that name do not open the gate.

### CL-4 MINOR: the written "NO at round 3, FILE the rest, PROCEED" route cannot be recorded
- FIX-INDUCED: no
- Where: `docs/process-checklists.md`, Post-Plan Gate; the hook's refusal text.
- Input: the record in r3, with a `filed` High or a `filed` Medium aimed at the deliverable.
- What happens: "records it and leaves work open: r3's High is still open (disposition 'filed')", dispatch 2.
  `round_blocker` takes filing as an answer only from hunt 4. The checklist tells the reader to PROCEED at round 3, and
  its next item asks for a record in the round "that converges the plan", which on this route does not exist.
- What should happen: the checklist and refusal text say what to do here (a round 4, or the by-hand line deletion). Now the
  text offers by-hand deletion only for a plan that converged before the rule or was edited since its record.

### CL-5 MINOR: an IndexError escapes `on_master`
- FIX-INDUCED: no
- Where: `on_master`, `size = int(data[at:end].split()[2])`, line 196.
- Input: a submodule entry under `docs/reviews/coordinator/`, or a round whose blob is missing from the clone.
- What happens: a traceback, exit 1; the dispatch is refused (2), so it is safe. The reader gets a traceback, not a reason.
- What should happen: `Unknown`, naming the object git calls missing.

### CL-6 MINOR: a plan armed from a worktree that was removed refuses for good
- FIX-INDUCED: no
- Where: `disk_id`, refusal text.
- Input: a plan recorded and merged on origin/master, armed by its path in a worktree that has since been removed.
- What happens: "the file on disk cannot be read (FileNotFoundError)", dispatch 2, at every later dispatch.
- What should happen: this is the docstring's second FAILS IF (every plan is recorded, and the marker refuses). Refusing
  is defensible; then the refusal text should name the case and its exit, deleting that `plan: ` line.

### CL-7 MINOR: a contradictory or quoted record still counts in some YAML spellings
- FIX-INDUCED: no
- Where: `RECORD_LIKE`, `read_head`.
- Input, each beside one good record: a second record spelled `"converged\x5fplan"`, `? converged_plan`,
  `{converged_plan: ...}`, `Converged_plan` or `!!str converged_plan`. All answer FINISHED, though "repeated" should count
  for nothing. A record line at column 0 inside a multi-line quoted value, or a header inside an HTML comment, also counts.
- What should happen: a sentence in the bounds is enough: the header is read line by line, not as YAML. In every case the
  accepted line is the exact record of the present bytes, written in a coordinator round.

### CL-8 MINOR: clauses in `plan_rel` that no wrong pass depends on
- FIX-INDUCED: no
- Where: `plan_rel`: `not rest`, the `..` test, and the `Cc`/`Zl`/`Zp` test, with their four cases.
- Evidence: with all three removed, a marker naming the bare folder, `plans/../plans/x.md`, `plans/../../../etc/x.md`,
  or a path ending in a tab, CR or U+2028 still answers exit 1, because no such path is a plan on origin/master.
- What should happen: delete them with their cases, or keep them for the clearer message and say that is their purpose.
  The three separator and control-character cases test one expression and could be one case.

## Held

- **A.** CR, trailing blank, tab separator, blank before the colon, indentation, a comment, a CRLF header, a repeated key
  and an NBSP are refused. No tested form finished a plan whose present id was not in a record (CL-3 apart).
- **B.** r10 against r9, an equal number, suffixes, a subfolder and a non-UTF-8 round are seen. Subjects that share a
  prefix do not block each other. On the real origin/master no file with a subject is unplaceable, so no unrelated round
  blocks a plan for good.
- **C.** No origin/master, bare without the ref, shallow, linked worktree, symlinks and empty files answer correctly. The
  real folder (112 plans, 1,656 rounds) reads in about 1 s.
- **D.** Empty, CRLF, leading space, `plan: ` alone, NUL and unreadable markers refuse; no final newline is read. 80
  arming hooks on 40 threads left 80 plans. Backslashes, NFC/NFD and case pairs are armed exactly.
- **E.** Before this branch every implementation dispatch with a marker file present was refused (2). Now a missing script,
  a crash after FINISHED, CR, trailing output, and a kill after printing still give 2. Trailing blank lines after FINISHED
  give 0, harmless. Unchanged from before, both 0: python3 missing, and a directory in the marker's place.
- **F.** Run end to end with the refusal text at each state: written, recorded on the branch, status note added after the
  record, id written again, `git merge --squash`, not fetched: all 2, with a true reason. Fetched: 0. Edited later: 2.
  The id can be right after a squash because it is a blob id, not a commit id.
- **G.** 35 own mutants. Green without a wrong pass, by reading: decoding with `replace` (the round keeps its number),
  `[^/]+` for `.+` (refuses more), a record not ending in `.md` (never a named plan), a 7-digit id comparison (needs a
  collision), a third `round_blocker` argument of 0 (only stricter), `--full-tree`, the tree-path decoder, the stat test, git's error text, and stripping only `GIT_DIR`.
- **I.** The bound "the round NUMBER stands in for the count of bug hunts" goes against `round_blocker`'s own docstring
  ("Hunts, never the round's NUMBER"), but its size is small: of 394 readable rounds numbered 4 or more, the number
  decides 20; `subject_kinds` confirms 14, cannot decide 6, and shows none to be wrong. The sweep rows' arithmetic
  (78 mutations, 1,440 s) is consistent; 13.1 s measured here against the stated 12.3 s on a quiet machine.

## Not checked

- The dispatch hook's own time limit. `settings.json` sets none, so the harness default applies; each git call may take
  10 s and there is one `hash-object` per plan. What the harness does when a hook runs out of time was not tested.
- A linked worktree with another `.claude` was read, not run: `run-hook.sh` runs that checkout's own copy.
- A round-trip through GitHub; the squash was a local `git merge --squash`.
- The mutation manifest was not run with `check-plan-code.py --mutate`, as the brief says.

VERDICT: NOT CONVERGED
