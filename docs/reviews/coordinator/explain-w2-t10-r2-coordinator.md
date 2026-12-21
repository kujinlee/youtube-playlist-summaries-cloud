# Round 2 — `explain-w2-t10` — coordinator — NOT CONVERGED (Codex half); folded

Subject: explain-plugin wave 2, Task 10, cut F (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`).
The Codex half (`docs/reviews/codex/explain-w2-t10-r2-codex.md`) reviewed head `4201370c2`, the round-1 fold. It
reported NOT CONVERGED with 1 MEDIUM. The hook it names predates this task's fold, so the finding is not
fix-induced. Claude sat this round out.

REVIEW GAP: claude — alternation (round 1 ran both halves; rounds 2+ alternate)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w2-t10
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX2-M1, severity: Medium, aim: deliverable, fix_induced: false, component: regen-backlog-hook, disposition: fixed}
```

## Rulings

Every code fix was written test-first. Each case was seen red on the head's code, and its failure is quoted below.

### R1 — CX2-M1: docs/backlog-page.json is a source of the page, and the hook treats it as one

**FIXED.** This is the hook's own PM-3 lesson ("THE GENERATOR IS A SOURCE OF THE PAGE TOO") again. Task 10 moved
the groups, the framing and the dependency map out of the generator into `docs/backlog-page.json`. The hook still
named only `docs/backlog.md` and the generator, both in its `file_path` case arm and in `sources_sig`.

`.claude/hooks/regen-backlog-page.sh` now does four things:

- **(a)** The case arm fires on `*/docs/backlog-page.json|docs/backlog-page.json`.
- **(b)** `sources_sig`, and so `stale` and the failure marker, include the data file's mtime **when it exists** (or
  is a symlink, which the generator refuses when it dangles). An absent data file adds no mtime. This follows spec
  Q2-A, "absent means empty": the page builds without the file, so a missing file is no reason to call the page
  stale. The file list is built before `stat` runs. BSD `stat -f` on a missing file prints the others and then exits
  nonzero, which would fall into the GNU branch.
- **(c)** An edit that makes the data file invalid now reaches the hook's existing validation path. That path exits
  2 and relays the generator's refusal on stderr (`tail -4` of its output).
- **(d)** The header, the PM-3 block and the `sources_sig` comment name the data file as the third source.

**(c) — the absent-file note is NOT relayed, on purpose.** The r1 note ("no docs/backlog-page.json — the page was
built without its groups and dependencies (absent means empty)") is a plain stdout line, and the generator exits 0
with it. There are three reasons not to relay it:

- The hook's relay channel at exit 0 is stdout, and PostToolUse stdout at exit 0 reaches nobody. That was measured
  2026-09-11 and is the reason for backlog #493. Relaying the note there would deliver nothing.
- Promoting it to stderr with exit 2 would turn a state the spec calls legitimate into a failure on every triggered
  tool call.
- A deletion is not seen by the mtime arm at all, because removing a file leaves no newer mtime. The hook comment
  now states this bound. The next edit to any source validates the tree without the data file.

**The tests.** The hook is shell, and it is tested where the other three regen hooks are: `scripts/regen-pages.py
--self-test`, the backlog #493 block. That block copies a hook into a scratch repository with a fake generator and a
fake publisher, and uses a scratch `$HOME`, so no case touches `~/explainers`. A new helper, `run_backlog_hook_t10`,
sets every mtime explicitly. backlog.md and the generator are at T0 and the page is at T1. The data file is at T2 if
it is newer than the page, else at T0. The fake generator records that it ran, refuses a non-JSON data file with
rc 2 and one line, and prints the absent-file note.

| Case | At f64cd4603 (red) | Now |
|---|---|---|
| an invalid data file written while the page is newer than backlog.md and the generator is validated: exit 2, refusal relayed on stderr | `got: (0, (False,), False, False)`: rc 0, the generator never ran, silent. This is Codex's reproduction. | green |
| a valid edit naming the data file regenerates when no source is newer (the case arm alone) | `got: (0, (False,), False, '')` | green |
| a data file newer than the page makes any tool call regenerate (the mtime arm alone) | `got: (0, (False,), False, '')` | green |
| an absent data file: page newer → nothing runs; backlog.md newer → it regenerates | green before and after (a guard against a fix that breaks the stat call or reads absent as stale) | green |

`regen-pages.py --self-test`: 151/155 at the head with the four new hook-run cases (the goals case is below), and
156/156 now.

**Mutations.** The hook has no mutation manifest, and none can be written: `load_manifests` pins an entry's `file`
to `scripts/<manifest stem>.py` and runs the mutated file as a Python suite (`check-plan-code.py`'s own note, at the
regen-features-hook entry). So the hook's mutations were applied by hand. Each one edited a copy of the hook in
place, ran `regen-pages.py --self-test`, and restored the file (checked with `cmp`):

| Hand mutation | Result |
|---|---|
| the case arm without the data file | 154/155, red only on the case-arm case |
| `sources_sig` without the data file | 154/155, red only on the mtime-arm case |
| the goals hook's arm without the data file | 154/155, red only on the goals case |
| the data file always passed to `stat`, with no existence check | **survives**, 155/155. On macOS, BSD `stat` prints the files that exist before failing, and the GNU fallback fails too, so the signature is unchanged. The fall-through the existence check prevents is GNU-side and cannot be seen on this machine. This is a stated bound, not a pass. |

## The class search

The question was: what else decides whether the backlog page is stale, or lists its sources, and still names only
backlog.md and the generator?

| Where | Hit? | What was done |
|---|---|---|
| `.claude/hooks/regen-backlog-page.sh` | yes (the finding) | R1 |
| `.claude/hooks/regen-goals-page.sh` | **yes** | Its arm fired on `scripts/gen-backlog-page.py` "for ROOTS/DEPENDS", which Task 9 moved to the data file, and it did not fire on the data file. An arm for the data file was added and the header comment fixed. A new case (an edit naming the data file rebuilds /goals) was red at the head, `got: (0, False)`. |
| `scripts/regen-pages.py` `PAGE_SOURCES` (the `/_stale` banner's source table) | **yes** | `backlog-table` listed only `docs/backlog.md`, and `goals` did not list the data file. Both now list `docs/backlog-page.json`. The server's `watchable` skips a missing file, so an absent data file is neither a crash nor a banner. A new fixture case gives both pages a data file newer than the page (stale, and the banner names it), older (fresh) and absent (fresh). Two new mutations drop the data file from each list, and four existing entries were re-anchored onto the two changed lines with the same intent. Pin 82 → 84. |
| `scripts/check-backlog-closure.py` | no | It reads row closedness from `docs/backlog.md` through `gen-backlog-page.parse` and decides nothing about staleness. |
| `scripts/session-state.py`, `scripts/check-stalled-work.py` | no | Neither names backlog.md, the generator, the data file or the backlog page. |
| `.claude/hooks/regen-pages.sh` / `regen-pages.py --hook` | no | The merge-time rebuild fires on a substring of the command and rebuilds every page; it lists no sources. |
| `.claude/hooks/regen-features-page.sh` | no | The features page reads `docs/backlog.md`, not the data file (no `backlog-page.json` in `gen-features-page.py`). |
| CI path filters | no | `ci.yml` and `schema-gates.yml` have no `paths:` filter. `strace-measure.yml`'s filter is unrelated. |

**The new mutations' run** was a diagnostic slice in a copy of this tree: the 6 regen-pages entries this fold added
or re-anchored. Its result (`check-plan-code.py --mutate . --only scripts/regen-pages.py`, rc 0): `6 mutation(s), 6 killed, 6
attributed to the case each names, 0 survivor(s) — measured over ONLY scripts/regen-pages.py — a DIAGNOSTIC slice,
not the gate`.

## Codex's LOOSENING-CHECK lines

| ids | Codex's reading | Ruling and evidence |
|---|---|---|
| `b1c16995751e`, `3f5c61496a9a`, `312fb7bc294c`, `5ec2341bac7e`, `7bb7e27c1958`, `f783f70a8ef6`, `7048a7da2d98`, `9104ee29472e` | finding: G3 runs when the generator file is missing, which master refused | **not a loosening.** This is the same reading as round 1, with the same ruling. G3 takes its roots and depends from `docs/backlog-page.json` (Task 9, cut F′), not from the generator. Its refusal moved with the dependency. **Re-measured in this fold**, in a copy of this tree: with both the data file and the generator removed, `check-anchors.py` gives rc 2, `CANNOT RUN — …/docs/backlog-page.json is missing, so G3 cannot be checked. Treat this as NOT RUN.` With only the generator removed, it gives rc 0 and checks G3 in full (`87 headers name 18 nodes of docs/features.md; … floor 22 held`). That run is the purpose of the change: the generator is no longer a source of G3. |
| `2858d2aa1d5d`, `7f1806d39239`, `067631180d39`, `34b3f326750b`, `3ffa5d8b55cd`, `58f293218d49`, `60e25a2f09e3`, `a9dfa9aa68d2`, `c5f5d65cf6d9`, `6ec0c5d7e752`, `7a86e578bae1`, `2d719cac2686`, `ae23a47a618f`, `06eaeada174d`, `980d4acc0705`, `78ec327b097c`, `fba86a06e8d2`, `09d0115a7ed4`, `ba4cc6db6381`, `6df4cf4d41d6`, `d3cf08eda2ef`, `ed2197b34ac3`, `029f1cb20b95`, `b794b648ab30`, `c00fab252e3d`, `95f57d638914`, `6e3784e9f7da`, `029715cb7912`, `8651d3e0b47d`, `4d43d6ce2373`, `3c94523e2e60`, `e60231dc4b5f`, `8632682e6fcc`, `352db7112988`, `0b831788de95`, `5d21ec0a80a1`, `32a708bcc6d8`, `611c928472e9`, `690467360d57`, `3ea5ffe2e258`, `8d8ed4130108`, `53ff4d812729`, `2b2db24fd3bd`, `2ebbadedd350`, `1e14aeb76b0d`, `00601de61451`, `5b44b0c6412d`, `4eebde43e199`, `f2ec69452553`, `dbc7d98a966a`, `6c09bcc0cbb0`, `91aa557fc1b6`, `f1831576e421`, `90def6e58990`, `9ce3ad305472`, `386b38e7339c`, `184f829dfb68`, `b829857d7833`, `6c924eba2c61`, `4e053f3e9039`, `c5b5da3516fa`, `53763efe134c`, `201c4cf3d5ad`, `3b954ae862de`, `2299f01d0be2`, `edc42864913f`, `18502b0cb46c`, `285dcb39a991`, `bbd6b5997523`, `775350e6e9dd`, `db90bfda0feb`, `af36e0e9e679`, `3e70045dceef`, `fa15df2a88a1`, `3912e39310c5`, `d64f5b8ac91d`, `cc58ecfff4a9`, `bdb5ef1c16c8`, `5ef4a7079957`, `e057b7b96fff`, `0aac4bd9ff70`, `d99731cbfc22`, `b59eb9765e06` | not a loosening | **agreed: not a loosening.** The first ten are the check-group-claims ids that round 1 ruled "not a loosening". Codex now reads them the same way: check-group-claims refuses without the data file (r1 measured rc 2, `CANNOT RUN: …/docs/backlog-page.json not found`). The rest are Task 10's own moves. Content left the generator for the data file, each read now goes through the one strict loader, and a malformed file is a one-line rc 2 refusal. The guards `w2-g3-still-reads`, `w2-group-claims-still-reads` and `w2-goals-refuses-missing` are MET in this fold's `--wave 2 --run` (below). |

**Two counts moved with the new cases.** `check-selftest-counts` flagged regen-pages' docstring count, which said
150 while the suite ran 156; it now says 156. `check-shipping-sets`' edge pin moved 457 → 458. The one gained edge is
`regen-pages.py` -> `.claude/hooks/regen-goals-page.sh`, from the class-search case that runs the goals hook. No
edge was lost.

## Wave 2 run

`check-explain-waves.py --wave 2 --run` with CI's `--require` list: `9 met, 4 not met, 0 not run`, rc 0. These are
the same counts as round 1. The 4 NOT MET guards are the wave's unbuilt Tasks; none is in `--require`.

## Sweep growth

At f64cd4603, `check-sweep-growth --base origin/master` already refused the branch by 44 s. Round 1 added 2
gen-backlog-page mutations (CL-M2, 2 × 22.2 s) and appended no row. That is now row `explain-w2-t10-r1` (45 s). This
fold's 2 regen-pages mutations are row `explain-w2-t10-r2` (2 × 11.7 s = 23.4 s, recorded as 24).

## Route and bet

**ACCRETE.** These are a case arm, a guarded mtime list, comments, one arm in the goals hook, one source in each of
two `/_stale` lists, and their cases. None came from an earlier fold: the hook's two-source shape predates Task 10.
This round's decision-log row, carrying the bet for round 3, is appended to
`docs/reviews/decision-scheme/decision-log.jsonl`.
