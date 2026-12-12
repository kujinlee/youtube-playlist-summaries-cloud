# Round 2 — `subject-backlinks-plan` — coordinator — ❌ NOT CONVERGED (Codex)

REVIEW GAP: claude — alternation (round 2 is Codex's turn; round 3 goes to Claude).

```yaml
round: 2
fixes_nontrivial: true
subject: subject-backlinks-plan
halves:
  codex: ran
  claude: gap
findings: [R2-CX-H1, R2-CX-M1, R2-CX-M2]
```

Codex on be5073bc5 (round 1's fold): one High, two Medium.

**Fold-induced:** R2-CX-H1 and R2-CX-M1 hit what round 1's fold ADDED: the HEAD-built checks and the whole-page
identity cases. R2-CX-M2 is pre-existing (the reader as first written). One fold-induced round is not THRASHING;
the arming condition is two in a row in one component, so round 3 is watched for it.

## Rulings (all ACCEPTED)

| Finding | Ruling |
|---|---|
| R2-CX-H1 | **Accept.** Each task commits its implementation BEFORE its HEAD-built check, and the check runs against that commit. A correction is a further commit, followed by a re-run. Task 4's combined check runs after both S2 tasks are committed. |
| R2-CX-M1 | **Accept.** The identity cases compare against an output captured from the PRE-change generator: a golden file, or a build of the fork-point script at fixed inputs and stamp. A self-comparison is not a baseline. |
| R2-CX-M2 | **Accept: refuse.** `brief-compose` refuses a topic fragment whose subject meta sits after the first `</style>` (outside what becomes the head). Add a case with the subject after `</style>` that goes red without the refusal. |

## Fold of round 2

Plan: `docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md` (line refs are to the folded plan).

| Finding | Ruling applied | Plan lines |
|---|---|---|
| R2-CX-H1 | Applied as written. Task 4's real-page check moved out of Step 3 into a new **Step 6**, after Step 5's commit, with checked preconditions: a clean tree AND both S2 commit subjects in `origin/master..HEAD` (the coordinator runs it after landing the second task when 3 and 4 ran in parallel); `mkdir -p` added so the `--out` paths exist. Task 5's real-repository check likewise moved to a new **Step 6** after its commit (preconditions: clean tree, HEAD is Step 5's commit or a correction). A correction is a further commit, then the step re-runs from its preconditions (Task 5: after re-running Step 3 and, if a manifested line moved, Step 4's sweep). Every cross-reference to "Step 3's recipe" now says Step 6. | 13, 102, 489–490, 496–508 (Task 4 Step 6), 571 (5.14), 577–578, 585–597 (Task 5 Step 6), 603, 630 |
| R2-CX-M1 | Applied as the ruling's **golden-file** option. Each generator task gets a **Step 0** that captures, BEFORE the generator's behaviour is edited, `build` at fixed inputs and stamp into `scripts/fixtures/<generator>.no-subject.golden.html`, with a literal command, a second-run `cmp`, and its own commit. Cases 3.1 and 4.1 now compare the post-change whole page against that golden and name their red observation. Both capture commands were RUN at `bf0be7152` into the scratchpad: deterministic (53,932 and 16,374 bytes, no `explained`). Global constraints says "today's" means the golden. No mutation added: the existing "rule emitted unconditionally" mutations still name 3.1 and 4.1, so pins stay `gen-backlog-page.py` 90, `gen-goals-page.py` 47. | 133–136, 386–390, 405, 416–425 (Task 3 Step 0, Step 1), 446–452, 467, 476–488 (Task 4 Step 0, Step 1) |
| R2-CX-M2 | Applied as written (refuse). `compose_kind`'s topic arm refuses a subject that `subject(content)` finds but `subject(content.split("</style>", 1)[0])` does not — the split `compose` itself uses. New case **2.12** (subject meta moved after `</style>` in the composing topic fixture) with its red observation; added to Step 1's write list and expected FAILs; a 5th mutation (the head-placement check removed → 2.12); `compose_kind` now refuses four more inputs; pin `brief-compose.py` 195 → **196**, so Task 2b's pin 199 → **200**; FAILS IF names the placement. | 267, 271–277, 298, 300–302, 311–318, 369 |

**Adapted:** (1) M1 — case 4.1 previously said "the suite's records", which no module-level name holds (`_busy` is local to the self-test), so Step 0 lifts the `_busy` literal unchanged to a module-level `GOLDEN_RECORDS` (added to Task 4's Produces) so the capture command and the case read one input. (2) M1 — Step 1 of Tasks 3 and 4 previously said 3.1/4.1 "pass before and after", which could not hold (`attach_explainers` does not exist before Step 2); it now says they fail only on that missing name. Neither changes scope.
