# Process Checklists

The lists you work *through*, not the ones you read to understand the workflow. Kept out of
`docs/dev-process.md` because their read-trigger is different: the spine is read at session start,
these are opened at the moment a gate applies.

**Rule for all of them:** a step is not done until it is marked done. If a step is skipped or
deferred, it stays open — do not mark it complete.

---

## Post-Plan Gate Checklist

Immediately after saving the plan document, create these items with `TaskCreate`. Do not dispatch any implementation subagent until the gate is satisfied.

```
[ ] Run the dual adversarial review of the plan (Codex + Claude, independent)
[ ] Save each round to docs/reviews/plan-<feature>-*.md; iterate to convergence or the
      round cap (review-method.md §0 Q4c — from the 4th bug hunt findings are FILED unless a BLOCKER)
[ ] Address all Blocking/High; record Medium/Low dispositions in the review doc
[ ] Convergence reached — a full re-review round with no new Blocking/High?
      YES → notify the human (PushNotification) and PROCEED to implementation.
      NO at round 3 → FILE the rest per §0 Q4c, notify, and PROCEED.
      A goal-affecting ambiguity surfaced → notify the human and WAIT for a decision.
[ ] Record it, in the coordinator round (the ruling) that converges the plan, about the plan's final text and merged with
      it: one header line `converged_plan: docs/superpowers/plans/<file>.md <id>`, the id from `git hash-object <file>`
      (round-header-template.md). After a git fetch the sentinel stops blocking once EVERY plan it names is finished
      and the check (scripts/check-plan-gate-marker.py) knows all its lines, until a plan is next edited; record the new id
      then. One that names no plan keeps blocking. A plan that PROCEEDS at round 3
      with filed findings has no such round: check it by hand, then delete ITS `plan: ` line from .claude/plan-gate-pending, and
      the file only when no line is left but empty, `armed: ` and `clears when: ` ones (the hook's refusal text lists every case)
```

**Rule (Conditional AFK):** the plan gate is **convergence or the round cap** (`review-method.md` §0 Q4c), not a human ack. When the dual review converges with no unresolved Blocking/High and no goal-affecting ambiguity, notify the human and proceed to implementation without waiting for a reply. Stop and wait for the human only when: a BLOCKER needs a decision (§0 Q4c), an ambiguity would change the goal (spec), or the next step is outward-facing/irreversible (deploy, or a merge that `check-merge-ready.py` HOLDs — the house rule of 2026-10-25: merge when READY). Never mark a "wait for human" step complete speculatively.

**Why both hook and task list?** The hook (PreToolUse on Agent) is a machine-enforceable backstop — it blocks subagent dispatch while the sentinel file names a plan that no coordinator round on origin/master records in its present bytes (backlog #954); take a plan's line out by hand only once the gate is satisfied (convergence, or a human decision when one was actually needed). The task list is the human-readable contract for what must happen first. Neither is sufficient alone.

---

## Per-Task Checklist

At the start of every implementation task, create the following items with `TaskCreate` before writing any code. Mark each `completed` with `TaskUpdate` as you finish it — do not batch.

```
[ ] Enumerate all behaviors + edge cases in plan file (table: behavior, trigger, expected)
[ ] (If complex — see "Behaviors adversarial review" below) Codex adversarial review of behaviors table — wrong, missing, or underspecified?
[ ] Write failing tests (RED)
[ ] Run tests — confirm failure for the right reason
[ ] Implement (GREEN)
[ ] Run tests — confirm all pass
[ ] Run full suite — confirm no regressions
[ ] Mutation-check every new guard: remove it → tests MUST go red → restore (see below)
[ ] Run every mutation row the SPEC nominated for this task; each stays PROVISIONAL until seen red
[ ] Claude code review (superpowers:requesting-code-review)
[ ] Write docs/reviews/task-N-<name>-review.md
[ ] Codex adversarial review (codex:rescue)
[ ] Write docs/reviews/task-N-<name>-codex.md
[ ] Address all High/P1 and Important findings
[ ] Re-run tests — confirm still green
[ ] Commit
```

**Rule:** a step is not done until it is marked done. If a step is skipped or deferred, it stays open — do not mark it complete.

**Enumerate step:** Write the behaviors table in the task's plan file **before writing any test code**. For each behavior also ask: what if the input is missing or invalid? what if each external call fails? what if it fails mid-chain? Every answer that isn't "impossible" becomes a row in the table and a test case.

**Plan file format — required section:** Each task plan must include an **Enumerated Behaviors** table before any implementation design. Columns: `# | Behavior | Trigger | Expected`. Must include edge cases. This table is the contract tests are written against and that code reviewers check for coverage gaps. Surviving context compression is a key reason to write it in the plan file rather than in conversation.

**Mandatory behavior categories** — check these before writing any rows:
- **URL-generating components:** One row per link, Expected = exact href with every query param named (e.g. `/api/pdf/[id]?outputFolder=…&type=summary`). A row that names the route but omits params is incomplete.
- **Modal/overlay/status-bar components:** One row per dismissal mechanism (backdrop click, Escape, close button, auto-close on done). Zero dismissal rows = incomplete.
- **Optional-prop rendering:** One row for the null/absent state and one for the non-null/present state of each nullable prop. Happy-path-only = incomplete.
- **Cross-module nullable/union values:** for every `T | null` / union crossing a module boundary, one
  row: `Value | Variants | Produced by | Consumer can distinguish?`. If any row answers **No**, make the
  type honest (`{ok:true,…} | {ok:false, reason:'absent'|'unreadable'}`) — do not add a side-channel
  flag. Make the new member **required, not optional**: an optional one does not propagate, and callers
  keep silently inheriting the ambiguous original. Same row names, per boundary, which faults abort versus which are swallowed and reported.

If a task touches URL-generating components, overlays, optional props, or a nullable/union value
crossing a module boundary, and the behaviors table has zero rows in the relevant category, the
Enumerate step is not done.

*(Why: 4 Blocking/High from one `| null` that passed 6 plan rounds — `docs/process-rationale.md`.)*

**Mutation-check step:** for each guard the task adds, delete it → re-run the covering tests → they
MUST go red → restore. A test that passes in both the buggy and fixed world is documentation, not a
guard. **Commit the fix before mutating** (`git checkout` also reverts an uncommitted fix). Note
`as any` / `as never` on a test double opts OUT of compiler enforcement — tsc cannot flag a missing
member behind a cast, so behavioural tests are the only net there.
*(Why: found a defence layer with zero coverage behind 40 green tests — `docs/process-rationale.md`.)*

**The plan-leak push gate (backlog #393, 2026-10-29).** Plans under `.claude/plans/` stay private and
the repo is public (backlog #194), so git's own pre-push hook (`.githooks/pre-push` →
`scripts/check-plan-leak.py --pre-push`) refuses a push when any commit it sends adds eight consecutive words
of a checkout's plan objective or list item, consecutive added lines joined, unless those eight words are
already on the remote. It reads what git says is sent (every ref, every commit in the range), so the
command's form does not matter. CI has no plans (a zero over nothing), so CI runs only its `--self-test`.
- **Commit messages, annotated tags (peeled, a tag of a tag included) and ADDED file names (empty files too)
  are pushed text**, and are scanned the same way.
- **Enabled per clone** by `scripts/install-git-hooks.sh` (sets `core.hooksPath` to the MAIN checkout's
  `.githooks` as an ABSOLUTE path, so every worktree and `git --git-dir=… push` from any directory runs the
  same hook — a relative path resolved from the caller's directory and pushed unchecked, PR #443 r2; refuses
  to replace another hooks path), which the SessionStart hook `.claude/hooks/ensure-plan-leak-hook.sh` runs
  when the path is unset or relative — and when it points ELSEWHERE, warns LOUDLY that the gate is OFF and
  changes nothing. `--status` says whether it is active — a MAIN checkout on a branch older than
  `.githooks/pre-push` leaves the whole clone unchecked, and a moved clone's stale path reads as ELSEWHERE.
- **The agent push hook refuses the off-switches** it can see: a push command whose raw text mentions
  `hookspath` or `ALLOW_PLAN_LEAK` anywhere (casefolded, quotes and backslashes deleted — deliberately not a
  parser) is denied without the owner's `ALLOW_DANGEROUS_PUSH=1`. It reads command text, so it is defence in
  depth only; the pre-push hook owns the decision. Its filter is `if: Bash(*push*)` (a `git push*` filter
  cannot match `git -c … push`); verified empirically on Claude Code 2.1.309 to fire on every push form
  tried and not on `ls`/`pwd`, so a non-push Bash call costs **0 ms**. A command containing `push` pays the
  hook's own run: median **31 ms** (50 runs through `run-hook.sh`, p90 39 ms, on a loaded machine). Known, OUT-OF-SCOPE evasions (a fourth security pass, declined deliberately): shell expansions (`$'…'`, `${…}`), config includes (`include.path`, `includeIf`) and `GIT_CONFIG_*` set outside the command reach `core.hooksPath` without the word appearing; they are deliberate, never accidental, and the pre-push hook plus the SessionStart status check own the decision.
- ⛔ **The gate prevents ACCIDENTAL publication. It is not a boundary against a determined agent:** anything
  with a shell can bypass git hooks (`--no-verify`, another clone, plumbing such as `git send-pack`).
- **hits → the push is refused**, naming `path:line`, the commit and the plan FILE, never the words, in every
  channel. The owner sees the words with `python3 scripts/check-plan-leak.py --show` in a terminal (it
  refuses a non-terminal stdout). Reword the commit; a judged coincidence is pushed with
  `ALLOW_PLAN_LEAK=1 git push …` (the environment, not the command text).
- **no plan files (a fresh clone) → allowed, with a NOT RUN warning. Any other CANNOT RUN (git, the remote
  or plan discovery failed) or a crashed checker → refused.**
- Bounds: ⛔ **a plan fragment shorter than 8 consecutive words is not caught** (the owner's window,
  2026-10-29); a plan's headings and paragraphs are not plan text. By hand:
  `python3 scripts/check-plan-leak.py --base B --head H` (exit 0/1/2/3).
**Local gates are SCOPED; the full runs are CI's (backlog #402, the split backlog #208 made for the
mutation sweep).** Before a push, run `python3 scripts/check-selftest-counts.py --changed` (against
`origin/master` by default), not the bare command: it runs only the pinned suites the branch can have
moved, and prints `nothing to check` when there are none. The unscoped run stays in `ci.yml` on every
PR. Measured 2026-10-30 — the bare run was made locally 366 times in eight days.

**Behaviors adversarial review (conditional):** After enumerating behaviors and before writing tests, run Codex adversarial review of the behaviors table when the task has any of: >8 behaviors, SSE/async state machine, multiple error paths, or concurrent interactions. Skip for simple rendering, pure data transforms, or single-function tasks.

---

---

## Who writes a review fold (added 2026-10-22)

**The Phase 3 default holds for folds too: a fresh implementer subagent writes the fix.** A fold
is implementation, and nothing exempted it — the exemption below exists because one was being
taken without being written down.

**Why it happened, and why it is now a rule rather than a drift.** On PR #384 (`work-lines`), all
four review folds were made by the coordinator, not by a subagent, and nobody had decided that.
Asked about it, the owner ruled: write the exception down with its conditions. Both choices cost
something, and the table is the reason this is a condition and not a preference:

| | Coordinator writes the fold | Implementer subagent writes it |
|---|---|---|
| Context | every edit and retry accumulates in the one context that must judge later rounds | stays small |
| Independence | the author of the fix also checks it | a separate writer |
| Hand-off | none — the coordinator already knows the finding and the repo's traps | the brief must carry them, or the subagent rediscovers them |
| Measured on PR #384 | the r2 fold **orphaned two r1 mutation anchors**; caught only by re-applying every entry | — (not run) |

### The exception — ALL five must hold, or a subagent writes it

1. **The findings ARE the spec.** Every finding being folded names its fix, and the fold makes no
   design choice the review did not make. A finding that asks *which* behaviour is right (round-3 finding 6 on
   PR #384: "which name is canonical?") is a decision, and is outside this exception.
2. **Scope is what the findings name** — those files, plus their tests, mutation manifests and
   declared counts. Anything else found while folding is a side job (named first) or a new finding.
3. **It is DECLARED before the next round is dispatched**, in that round's coordinator document,
   on a line that starts `FOLD: coordinator —` followed by the reason.
4. **Every mutation anchor in every manifest is re-resolved after the fold.** This is the failure
   the exception was measured to cause. **Run `python3 scripts/check-plan-code.py --anchors`** after
   the fold and before the next round is dispatched (backlog #790): it resolves every anchor in every
   manifest in seconds, runs no suite, and exits 1 naming the manifest and entry of any anchor
   that matches 0 or 2+ times, and any target or replacement text that hardcodes a home path
   (backlog #1065), and any manifest whose count differs from its pin (backlog #1041); it exits 2,
   CANNOT RUN, when it reads no manifest or cannot read the pins. `.githooks/pre-push` runs it
   over the checkout being pushed, and CI's `verify` job runs it on every push. ⚠ The hook reads the
   working tree, not the pushed commits; CI reads the commit. Both directions: an uncommitted fix can
   hide a committed unbound anchor (CI catches it), and an uncommitted manifest or target edit that does
   not resolve yet BLOCKS a push of commits that are clean. Remedy: commit the work in progress (or set it
   aside as a temporary WIP commit on another branch), push, then restore it. `ALLOW_PLAN_LEAK=1` does
   NOT skip this step. A tree with no `scripts/mutations/` is REFUSED, never stepped around.
5. **The next round goes to Codex**, the half that did not author the fold — the coordinator IS
   the Claude side, so a Claude half reviewing a coordinator fold is not the independent reader
   the alternation rule exists to supply.

**What makes it FAIL — the observation:** a round whose preceding fold commit was authored by the
coordinator, and whose coordinator document has no `FOLD: coordinator —` line. ⚠ **Enforced by
nothing.** It is a convention, and a convention catches only what someone reads — the drift it
replaces was invisible for four rounds for exactly that reason.

---

## Agent lifetime: what spends the usage limit (added 2026-10-30)

**A "fresh" subagent means a NEW one: never send a finished implementer the next slice, fold or review round, and never park an agent waiting for a "go".** Brief a new agent with the files and the decision instead.

**When spawning a builder, start `scripts/agent-watchdog.py` as a background job** (`python3 scripts/agent-watchdog.py 30 <name>=<worktree>[:<transcript>]`, backlog #657): it wakes the orchestrator when the builder goes quiet. The transcript (`~/.claude/projects/<slug>/<session>/subagents/agent-<name>-<hash>.jsonl`, known after the spawn) makes a builder that only reads count as active. What counts as activity, the exit codes and the bounds are in its docstring.

**Why, measured.** For several weeks the weekly usage limit has stopped all work for about a day. Over the 24 hours before the 2026-10-29 halt, weighted by token type (cache read 0.1×, 1-hour cache write 2×, output 5×; API list prices as a proxy, because the plan's own weighting is not documented):

| Where | Share of weighted usage | What it was made of |
|---|---|---|
| five long-lived, reused teammates | **69.5%** | mostly cache WRITES: 65 full-context rebuilds of 100k tokens or more, after the agent idled past its cache lifetime and was woken |
| the coordinator | 25.9% | mostly cheap reads; its 1-hour cache rarely expired (3 rebuilds) |
| fresh subagents | 4.3% | about a 65k-token build each, then they finish |

A reused agent's context only grows, and every wake-up after an idle wait re-writes all of it at the expensive rate. A fresh agent pays one small build. The owner chose this rule on 2026-10-30 (selection card).

**The coordinator** is NOT reset per PR. Re-reading its context is cheap, and a reset costs a rebuild, about ten turns of re-orientation, and lost nuance while the compaction restore is broken (backlog #396). It restarts (handoff, then `/clear`) only at a natural pause when the owner is present, such as the start of a day.

**Mechanical half:** the statusline caches the weekly percentage in `~/.claude/.rate-limits.json`, and the pacing hook (backlog #399) reads it. At **80%** weekly every prompt carries a one-line WARN with the reset time, shown to the owner too; at **the stop** (its formula, cap and last-day rule are in the module docstring of `scripts/check-usage-pace.py`) — a NEW subagent spawn is denied, and so is a `SendMessage` the main session sends to wake an agent (one a subagent sends, a report, is allowed: the hook reads the caller's `agent_id`, never the recipient's name; work in flight continues). The owner's override is `ALLOW_SPAWN_OVER_LIMIT=1` at launch, or an EXPIRY epoch in the main checkout's `.claude/allow-spawn-over-limit` (gitignored); the deny's user-facing message prints the two-hour one-liner, and the agent is never told it. A stale or malformed cache is a loud CANNOT RUN on every prompt, naming the file; an absent one is said once per session; neither blocks anything. The rules live once, in `scripts/check-usage-pace.py`.

**Every optimization adopted for token usage or speed has a row in [`docs/optimization-register.md`](optimization-register.md) BEFORE adoption** (benefit, realistic risk, the signal that it is materialising, the revert path, when to re-evaluate; owner, 2026-11-01).

## Dispatched work must report in-turn (added 2026-10-30, backlog #410)

**Why, measured.** On 2026-10-30 three pieces of work stalled for hours unseen: PR #442's fold was committed and not pushed for about 10 h, PR #443 had 8 commits unpushed for about 5 h, and PR #440's round-3 review was written at 07:15 and never folded. Each agent's last message promised a report "when my background job finishes"; none came.

1. **An agent never ends its turn waiting on a background job.** It waits within the turn: a job under about 270 s runs in the FOREGROUND; a longer one writes to a log file, and foreground calls under 270 s each poll it (one longer call lets the agent's 5-minute prompt cache expire). It never waits on CI: it reports, and the coordinator waits. It gives ONE final report when everything is done.
2. **The coordinator's "Waiting" line comes from `scripts/check-stalled-work.py`, with ages** — never from an agent's promise. The UserPromptSubmit hook `.claude/hooks/stalled-work.sh` adds its STALLED lines to the coordinator's context when there are any.
3. **A dispatched agent's final message IS its report; it does not use `SendMessage` for it** (owner, 2026-11-01; until then this rule said the opposite). Measured: 325 of 326 idle notifications carried the report, and the second channel cost 278 extra coordinator turns. If a notification comes without one, read the agent's transcript. Put this line in every brief.

**What makes it FAIL — the observation:** a "Waiting on …" line for an item the check reports STALLED, with no age quoted. Rule 1 is enforced by nothing; rule 2's check is a script, the quoting is a convention.

## TDD Policy

### Is TDD a good fit?

**Yes:** core business logic, parsing/transformation, external API boundaries,
data integrity (file I/O, atomic writes), error handling with branching paths,
security validation, complex orchestration.

**No:** config/scaffold, TypeScript types (compiler validates), thin wrappers
(one smoke test after instead), simple UI layouts and rendering,
UI wiring/integration (E2E covers this), exploratory spikes or prototypes.

If No: implement first → spot-test any non-trivial logic after → review.

### Which TDD skill?

See `docs/plugins.md` — TDD conflict resolution.

### Test layers

Unit (jest + ts-jest) → Component (@testing-library/react) → E2E (Playwright)

Mock external API calls at the lib boundary. No real API calls in unit/component tests.

### Fast feedback loop

Run the narrowest test that covers the changed code first — full suite only before commit.

| Changed file | Run first |
|---|---|
| `components/Foo.tsx` | `npx jest Foo` |
| `lib/bar.ts` | `npx jest bar` |
| Visual / interaction bug | `npx playwright test --grep "keyword" --headed` |
| Cross-component wiring, SSE, routing | `npx playwright test` |

**Watch mode** eliminates manual re-runs during active work:
```bash
npm test -- --watch   # hit p to filter by file, t to filter by test name
```

**Rule:** targeted test green → full `npm test` once → commit. Never skip the full suite before committing, but never wait for it during iteration.

**Known-red suites: quarantine or fix, never normalise.** A permanently-red suite makes "confirm no
regressions" unfalsifiable. Whenever a suite is red for a reason **not** caused by the current work:
1. **Prove it** — stash the working changes and re-run. Same failure on a clean tree ⇒ pre-existing.
2. **Record it** in `docs/roadmap-to-launch.md` → *Dev-infrastructure debt*, with the proof.
3. **Name it in the commit** that ships alongside it — "suite X red on a clean tree, unrelated".
4. The full-suite step is only satisfiable while the set of known-red suites is **explicitly named**.
   If you cannot name why each red suite is red, the gate is not met.

Currently known-red: **none** — the list is empty as of 2026-07-19 (`reservation-release` fixed in
`c8be696`; the full integration suite is idempotent across back-to-back runs). See
*Dev-infrastructure debt* in the roadmap for the live list and the proof. **The list is meant to be
empty.** An entry appearing is the signal to stop adding features and fix the harness — and a green
suite that is only green on its FIRST run counts as red, so verify by running it twice without a DB
reset, not once.

### E2E quality rules

Violating any rule below means the E2E step is not done.

- **Link assertions — assert ALL params, not just one.** Wrong: `expect(url.searchParams.get('type')).toBe('summary')`. Right: one `expect` per param listed in the URL Contracts table (`type`, `outputFolder`, etc.).
- **Status bar / overlay dismissal — test ALL dismissal paths.** For each mechanism (✕ button, Escape, auto-close on done), write one test block that exercises that specific path.
- **Conditional rendering — fixtures must cover null and non-null.** For any nullable prop (e.g. `summaryPdf`, `deepDiveMd`), the E2E fixture set must include at least one video where the prop is `null` and one where it is set.

---

---

## PRIOR ART is a required spec section (added 2026-08-15)

**Measured cost of not having it: thirteen review rounds and a design review, rediscovering a decision
that was already on disk in three places.**

The model blob was originally keyed by `id` (`2026-07-02-stage-1c-supabase-adapters-design.md:160`).
The address drifted to `base`. A reviewer **caught the drift** and filed it Minor, under a
*"Carry-forward → Task 7"* heading (`task-1f-a-6-materialize-helper.md:19`), where nothing carried it.
The correct destination was then independently re-derived in full
(`2026-08-03-stable-blob-addressing-design.md:179-184`) and parked. Backlog #36 then spent rounds
1–13 arriving at the same place, and paid for it with a High on a money path.

**Nobody searched. Three references, all present the whole time.**

### The rule

> **Before designing against any identifier, run `python3 scripts/prior-art.py <identifiers>` and put
> what it returns — including "searched X, found nothing" — in the spec's `## Prior art` section.**

Give it the names the design will touch: the key constructors, the schema fields, the functions whose
contract you are changing. The output is ranked by document class, because a decision in an ADR or a
spec outranks the same word in a test transcript.

- **`--self-test`** asserts it still finds all three #36 references, and that a nonsense term returns
  nothing (so the matcher cannot pass vacuously).
- **It shows every hit by default.** Its first version defaulted to decision-vocabulary lines only and
  answered *"No hits"* for `MODEL_KEY` — a **false negative from the tool built to prevent false
  negatives.** Narrowing is opt-in via `--decisions`.

### And the reason it went wrong in the first place

> **A "carry-forward" that names no destination is not a carry-forward. It is a note.**

`task-1f-a-6`'s item said *"Task 7 must ensure `base` derives from `videoId`"* — no task id, no backlog
id, nothing that would surface it again. When you defer something, give it an id in
`docs/backlog.md` or the task list **in the same turn**, exactly as
[`dev-process.md`](dev-process.md) already requires for discovered work. A heading called
*Carry-forward* creates the belief that something is carrying it.

*(Why that finding looked Minor is worth keeping too: its own sentence says **"In tests
`base===videoId`"**. A fixture that sets two distinct values equal cannot observe them diverging —
the same defect class as round-11 M3, "right for the input it was tested on".)*

---

## Spec content requirements (Phase 1 gate)

The spec is the human gate, so these are what "the spec is complete" means. Each was added because
its absence was discovered *after* implementation.

   - **For projects with a frontend:** brainstorming includes wireframe + design tokens. `docs/design-spec.md` must contain a `## UI Design` section (ASCII wireframe, token table, badge/component specs) before any Tailwind or styling code is written. The gate is unchanged — user approves the full spec, which now includes the UI section.
   - **For projects that write files:** `docs/design-spec.md` must contain a `## Output File Format` section with: filename convention (with example), required frontmatter/header fields, and an annotated sample file body. No pipeline or file-writing task begins until this section is approved.
   - **For projects with a list/table UI:** `docs/design-spec.md` must enumerate every sort, filter, and grouping operation the user needs — column, direction semantics, and what undefined/missing values do. Discovering missing operations after implementation counts as a spec gap.
   - **For any UI component that triggers an async operation (fetch, ingest, AI generation):** The spec must answer before any component task begins: (1) Blocking or non-blocking? (overlay vs. status bar vs. inline indicator) — default to non-blocking unless the user cannot do anything useful during the operation. (2) What does the user need to see/do while the operation runs? (3) What triggers dismissal? A full-screen blocking overlay requires explicit justification in the spec; "simpler to build" is not justification. Use the brainstorming Visual Companion to show a non-blocking alternative before deciding.
   - **For tasks that include UI components generating URLs or containing modals/overlays:** `docs/design-spec.md` must contain a `## URL Contracts` table (`Component | Link text | Full URL with all params`) — one row per distinct link — and a `## Overlay Dismissal` table (`Component | Mechanism | Expected result`) — one row per dismissal path. Gate: user approves both tables before any component task begins.
   - **Recording the owner's approval (comprehensibility suite Task 9; ⟳ 2026-12-09 one token, S3 Phase 6 redesign; ⟳ the same day, an exact grammar, r4 fold):** approval is ONE token in ONE place — the value on the `**Status:**` line itself BEGINS with `<state> APPROVED by the owner YYYY-MM-DD[ HH:MM]`: `**Status:** ✅ APPROVED by the owner 2026-11-09 …`, `**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:44 …`. **The grammar is stated in full, once, in the docstring of `approval` in `scripts/page_markup.py`; this is how to write it.** Start the value with the state: the marker alone (`✅`, `⏸`, `⛔`), or the marker, its own word and a dash (`✅ shipped —`, `🟠 current —`, `🟠 needs-you —`, `⏸ parked —`, `⛔ obsolete —`; the word is required after 🟠, in any letter case). Then `APPROVED by the owner` in exactly that case, then a real date in ASCII digits, then optionally a real 24-hour time. Every gap is one space. After the token write nothing, or a space, `,`, `;`, `(`, `—` or a sentence's `.`, and then any commentary; ⚠ do not start that commentary with a digit right after the date (`2026-12-03 3 reviewers`): a space and a digit there must be the time. The walkthrough page's banner and its send gate read it with `page_markup.approval`. Anything else is NOT approval, because it is not that shape — there is no rule about negation, quotes or retraction words: any text between the state and the token (`— not APPROVED …`, `— SPEC, APPROVED …`, `— "APPROVED …"`, a backtick, `~~`, `**APPROVED …**`, `was APPROVED …`), the token on any line after the `**Status:**` line, `**Status: APPROVED …**` (bold not closed after the colon), `APPROVED <date> by the owner`, a lower-case `approved`, a date or time that does not exist (`2026-13-45`, `25:99`), and a token run into more text (`2026-12-03.5`, `2026-12-03/04`, `12:345`) all read as not approved — the page then says the document is open, or that its state could not be read. **To RETRACT an approval, replace the token at that position** (`**Status:** 🟠 current — approval WITHDRAWN by the owner 2026-12-10 (was APPROVED by the owner 2026-12-03)`); ⚠ a retraction written after an intact token is commentary and the document still reads approved.

2. **Writing Plans** → `docs/implementation-plan.md`

## Spec contents — the coherence section (added 2026-08-09)

Two fields, both cheap, both bought with twelve review rounds. They belong in every spec that adds a
mechanism, before Phase 1's approval.

### 1. The concern → mechanism table

| Concern | Mechanism | Evidence |
|---|---|---|

**Every concern has exactly ONE mechanism. Every mechanism serves exactly ONE concern.** A cell with
two entries is a duplicate protocol; a mechanism appearing twice is a conflation. Both are the smell,
and this table is the only place either becomes visible at a glance — no per-item check can see
"two mechanisms, one job".

Filled in by the same person who designed it, so it is weak by construction. Its value is that the
omission becomes visible **to a reviewer**, not that it prevents the omission.

### 2. "What already does this?"

For each new mechanism: **which existing mechanism serves this concern, and why is it insufficient?**
Answered with a `file:line`. *"Nothing does"* is a fine answer; a vague answer is the finding.

Measured cost of skipping it: a 2800-line spec that never mentions `jobs`, which already had
exclusivity, idempotency, leases and a durable money guard — and six review rounds spent in the seam
between the two protocols.

---

## Writing a GATE (added 2026-08-11)

A gate is a claim that something about the world is true. Everything here exists because
`m1.4-finishup-checklist.md` B5 — *"`npm run check:confinement` passes against the **real deployed
environment**"* — named a **static** script that has no env, no fetch and no network. It emits
identical output everywhere, so it could only ever pass. Run it, see `OK`, tick the box, and now
believe production was verified. A guard that passes in both worlds, except the guard was a sentence.

Enforced by `scripts/check-gate-falsifiability.py` (CI ratchet; `--staleness` for the version half).

**1. `FAILS IF:` — name the observation, not the activity.**
Not *"verify downloads work"* but *"FAILS IF an owner MD download returns non-200, zero bytes, or HTML
when `format=md` was requested."* The clause cannot tell you whether your instrument can observe its
subject — that is judgment — but writing it forces you to look. Writing B5's clause is what exposed
that the command takes no URL.

**2. `VERIFIED AGAINST: vN` on every manual gate.** A tick records *that* something was verified and
never *what against*. Measured 2026-08-11: A1 and A2 were ticked on 2026-07-22/23 (the **v3/v4** era)
while the app ran **v6** — claims about code that had not run in two releases, and nothing knew.
A machine cannot know whether you looked; it can know whether the thing you looked at still runs.

**3. A gate phrased as a question is a MISSING DECISION, not a gate.** B4 — *"check whether a
rendering share starts returning 503"* — has no pass condition because nobody decided what version
skew *should* do. Tolerate / refuse / heal are all coherent, and **the same observation is a pass
under one and a failure under another**. Do not run the experiment; it yields a fact nobody can grade.
Decide, then the gate is one line.

**4. A DECISION filed as a gate cannot fail — convert it to a drift assertion.** *"We chose 5000¢"*
has no falsifier. *"FAILS IF prod `daily_cap_cents` ≠ 5000 and no newer decision is recorded"* does,
and it is the version that would have caught the 500→5000 change made by direct SQL while this repo
said 500¢ for days.

**5. Code-enforced acceptance points do not go stale on deploy; manual ones do.** A2 has three points,
two held by tests. Only the human-checked one was reopened. Reopen the part that rots, not the item.

## Running a gate AS EVIDENCE (added 2026-09-22)

⛔ **A gate run over an uncommitted working tree is not evidence about what CI will read.** Several
gates compare the **committed** diff against a base — `check-ask-store.py`,
`check-review-recorded.py`, `check-backlog-closure.py`. Run before committing, they answer about a
tree that does not exist yet, and the answer is usually a cheerful pass.

MEASURED 2026-09-22, **twice in one session, an hour apart**: a merge resolution that fused two
dashboard entries under one header, and a roadmap edit — both reported *ok* locally and **REFUSED**
in CI. The second happened after the first had been diagnosed and written down, which is the
argument for a line here rather than a remembered lesson.

**Do this:** commit first, then run the gate with the arguments CI uses — `--base origin/master`,
and `--pr-body-file` where the gate reads the PR body. A pass over `git status`-dirty work is a
statement about your editor, not about the branch.

⚠ **And capture the exit code on its own line.** `cmd >out 2>&1; echo "rc=$?"` reports the
redirect's status, not the command's — it produced a false `rc=0` over a red gate and a false
"exit code 0" over a mutation sweep whose log said `NOT MEASURED` on the same day.

## Writing a RATCHET (added 2026-08-11)

**There are EIGHT**, and each invented these independently, differently:
`check-arch-findings.py`, `check-guard-coverage.py`, `check-sentinel-meanings.py`,
`check-vocabulary-collisions.py`, `check-gate-falsifiability.py`, `check-ratchet-contract.py`,
`check-storage-grant-pin.py`, `check-test-counts.py`.
**Do not maintain this list by hand — `python3 scripts/check-ratchet-contract.py` prints it**, from
two independent sources, and is the reason the count below was ever corrected.

*This paragraph originally said "three", written from memory — it undercounted by half, and
`scripts/check-ratchet-contract.py` is what caught it before this document merged. Which is the
argument for the whole section: a convention described from recollection is already wrong.*

**Enforced, not merely written.** `check-ratchet-contract.py` discovers ratchets from two independent
sources — CI step names containing *"ratchet"*, and any `scripts/check-*.py` whose docstring declares
itself one — so neither a forgotten registry entry nor an unwired script can evade it. It enforces the
two rules that are statically decidable (**1** and **4** below) and **says so explicitly** rather than
implying it covers all six. Currently 4 violations, all rule 4, all pre-dating the contract.

**1. "Cannot run" is a FAILURE, never a pass.** The single most important line here. If the tool
cannot reach what it measures, it must exit non-zero and say *treat this as NOT RUN*. Measured
precedents: Codex reviewing by reading because it was sandboxed out of the Docker socket and reporting
success anyway; the integration suite running green against the wrong schema. `check-gate-falsifiability
--staleness` exits 1 when it cannot read the deployed release, verified by running with `fly` off `PATH`.

**2. Exit semantics, all three directions:** at baseline → **0**; above → **1**; below → **0 plus a
nudge to lower it**. Test all three. The first revision of the newest ratchet returned **1 at
baseline**, which would have broken CI the moment it merged.

**3. The baseline is a named constant with a dated comment.** Lowering locks in a gain; raising must
appear in a diff where someone can ask why. A ratchet exists because a big-bang failure over existing
debt gets switched off — the point is to stop the *next* one, not to punish the backlog.

**4. `--self-test`, and mutation-verify the discriminators.** Stub the detector and confirm cases go
red. Expect roughly half your cases to pass against a stub — those are the "expect no findings" ones,
necessary against false positives and useless as proof of life. Then mutate each discriminator
separately and confirm each kills at least one case.

**5. Declare the scope, because an unstated one is assumed total.** `check-guard-coverage.py` reads
`pg_catalog` for the blob-addressing tables only, so migration-defined guards are invisible to it and
its output is byte-identical with and without migration `0024` (backlog #29). Say what is covered in
the file, and prefer failing over silently covering less.

**6. Never mutate repo-tracked files.** Mutate a temp copy. A harness that edits the working tree
corrupted a concurrent reviewer's run: 23/44 vs 44/44 on the same commit.

## A NOMINATED FALSIFIER is provisional until it has been run red (added 2026-08-14)

A spec's mutation table nominates falsifiers: *"mutation M must turn behavior N red."* That is a
**prediction**, and this project has shipped it as a fact repeatedly — the #36 spec alone reached a
**third** vacuous falsifier before anyone counted (task #96, *"fix the injectivity overclaim and the
third vacuous falsifier"*), and each was written by someone who believed the row was load-bearing.

A nominated falsifier fails in exactly two ways, and you must check for both **per row**:

1. **The mutation survives** — the named observable does not actually depend on the named mechanism.
   The row then reads as coverage while proving nothing.
2. **The input is unconstructible** — no caller can reach the state the mutation would corrupt. The
   test can never run, so it can never go red.

**The rule: a mutation row is `PROVISIONAL` until the mutation has been applied and the named
behavior observed RED.** Mark it so in the spec. This is not a Phase 1 obligation and cannot be —
**at spec time there are no tests to mutate.** It is a Phase 3 obligation, and it extends the existing
Mutation-check step from *guards the task adds* to *falsifiers the spec nominated*. A spec may state
its table; it may not state that its table is verified.

**Name an observable, not a mechanism.** *"Behavior 17 admits `℀.md`"* can go red. *"The NFKC pass is
skipped"* restates the mutation and cannot.

*(Why this is not a ratchet: a script can find mutation tables, but deciding whether a named input is
constructible requires reading the callers. `check-gate-falsifiability.py` covers the gate half of
this shape; the mutation half stays human.)*

---

## Qualify every number in prose (added 2026-08-27)

**A bare `#39` is not a reference. Write `backlog #39` or `task #39`.**

Same for every other scarce namespace this project reuses across documents:

| Write | Not |
|---|---|
| `backlog #39`, `task #39` | `#39` |
| `PR #155`, `migration 0027` | `#155`, `0027` |
| `spine M4`, `roadmap M2` | `M4`, `M2` |
| `ADR-0011`, `round 11` | `0011`, `11` |

**Applies to** chat, commit messages, PR bodies, review documents, and newly written doc prose.
**Does not apply** inside the document that owns the namespace — `docs/backlog.md` citing its own
rows as `#31` is unambiguous, and rewriting the 1,556 historical bare references would be churn
with no reader on the other end.

### ⟳ 2026-10-15 — IT IS NOW A RATCHET TOO, AND THE 2026-08-27 VERDICT BELOW IS NOT RETRACTED

**`scripts/check-reference-namespace.py` refuses a bare reference ADDED to reader-facing prose.**
The verdict below was right about the predicate it tested; this is a different predicate, and the
difference is the whole reason it can be mechanical.

**What forced it.** Two sequences share one visual space — GitHub PR numbers and this file's own
backlog row ids — and **PR numbers grow monotonically and have overtaken the backlog**, so every
backlog id below the current PR ceiling is ambiguous written bare. Measured 2026-10-15: `` `#291` ``
names backlog row 291 *and* a PR merged five weeks earlier about something else. The reader followed
it to the wrong one, which is how this surfaced.

**How the predicate narrows, each axis chosen by measurement over 40 commits of `origin/master`:**

| axis | effect |
|---|---|
| ADDED LINES only | nothing migrates; the corpus is not the subject |
| an ADJACENT QUALIFIER passes (an ordinal may sit between, for `Phase 6 #1`) | 239 of 397 in-scope bare references already passed |
| READER-FACING surfaces only | **the axis that decided it** — with `scripts/` in scope the rule fired 158 times; **137 of those (87%) were in `scripts/`**, code commentary read from inside the guard |

⭐ **Result, dated because this document is INSIDE the population it describes:** 20 firings over
those 40 commits, **0.50 per commit** (0.21 over 120). Against the *"fires 1,556 times and is
disabled the same day"* figure below, that is the difference between a gate and a nuisance.

⭐ **One exemption, and the firings asked for it rather than the author.** Hand-classifying all 21
found exactly one false positive: a bare reference inside backticks, quoted *as the wrong form*, in
this very section. **A reference inside inline code is a quotation, not a reference**, and that is
why every example in this section is backticked — the guard's scope includes this file, so the
document documenting the rule would otherwise trip it. ⚠ The bound is "no false positive in the 21
firings of the last 40 commits", not "none exists"; the next counter-example is a finding.

⚠ **AND THE QUALIFIER LIST IS THE RISK THE VERDICT BELOW NAMED, ARRIVING ON SCHEDULE.** It already
needed widening once — `Phase 6 #1` puts an ordinal between the word and the number, caught by the
guard's own first self-test run. It is tolerable for one reason, and only while that reason holds:
**an omission fails toward a FIRING** — a false positive a human sees and fixes — never toward a
silent pass. The moment that direction inverts, the list stops being safe to grow.

⛔⛔ **AND IT WOULD NOT HAVE CAUGHT THE INCIDENT THAT PROMPTED IT. Stated first, because a gate
that looks like it closed the reported hole is worse than no gate.** The reference a reader followed
to the wrong PR was written in **chat**, with copies in commit messages. Both are out of scope and
will stay out: no gate reaches a chat message, and a commit message cannot be amended afterwards.
⭐ Measured against the two branches live when this was built: it would have fired **2** times
(`docs/process-rationale.md`, both reader-facing) and **0** on the other. So it buys a real subset —
future reader-facing prose — and the habit is still the only thing covering the surface where this
actually went wrong. Judge it on that, not on the story that produced it.

⛔ **Out of scope by construction, not by an exemption list:** this file's sibling `backlog.md`
(it owns the namespace), `docs/reviews/**` (frozen testimony), `dashboard-entries.md` (dated
records), `scripts/**` (measured above), and **commit messages and PR bodies** — GitHub autolinks
`#N` there usefully, and a commit message cannot be amended afterwards. The habit still applies
there; the gate does not.

### Why this is a rule and not a ratchet — MEASURED 2026-08-27, three scopes

⟳ **Superseded in part by the entry above, and kept because its reasoning is still the reason the
gate is narrow.** What follows was measured against a predicate that flagged EVERY bare reference.

Before writing this, the obvious script was tried on paper at every scope that could carry it:

| Scope | Bare `#N` found | Verdict |
|---|---|---|
| all of `docs/` | **1,556** of 2,130 | a gate firing 1,556 times is disabled the same day |
| added lines on one branch | **24** | ~90% false positives |

The 24 were `Phase 6 #1`, `Architecture Review #2`, `#54(a)` — **titles and ordinals, not
references into a namespace.** Making the check usable means adding `Phase`, `Review`, `Section`…
i.e. asking *"what did the last counter-example have that a real reference does not?"*, which is a
question about SYNTAX with an unbounded supply of answers. `scripts/run-schema-assertions.sh`
records that exact sequence costing four review rounds in this repo. **A syntactic proxy for
"is this reference resolvable?" is the wrong instrument; the property is semantic.**

### What it actually costs when skipped — two measured instances, same day

- **A wrong turn.** Searching `#26` in `docs/backlog.md` returns nothing, because that file uses
  bare `| 26 |` in a table. The item had to be found by grepping the *concept* instead.
- **A reader had to ask.** Four bare `#39`s were written in one message — in an argument that bare
  numbers are ambiguous — while `task #39` and `backlog #39` are unrelated items. The ambiguity was
  invisible until the reader asked "backlog or task?".

⚠ **Neither is expensive. That is the point:** the cost is a few minutes each time and it is paid
by the *reader*, which is why nothing surfaces it and why it needs to be a habit rather than a gate.

⟳ Related: **backlog #39** — *roadmap items have no permanent identity* — states the general
principle (*separate the label from the identity in any document that other files cite*). Its
`files` column names only the roadmap, so doing it as written would not reach the two collisions
above. Widen the scope there rather than filing a second row.

---

## Reduce defect INJECTION, not just detection (added 2026-09-24)

**Read when:** writing a commit message, a **code comment**, a review document, a PR body, or a
claim about what a change does. Not when reviewing — this is about what the AUTHOR puts on the page
for a reviewer to find.

⟳ **`code comment` restored in r1 (Low).** The proposal's scope was *"a commit message, comment or
doc"* and the first adopted draft silently dropped comments — the surface where a stale count is
hardest to notice, because nothing re-reads a comment.

**The measurement that produced it (backlog #177, [`docs/velocity-evidence-2026-09-24.md`](velocity-evidence-2026-09-24.md) §6).** Over the
session that merged PR #342 and implemented backlog #176, a large share of review findings were not
defects in the code at all. They were **the author's own unverified claims**, and each one cost a
full review round to surface:

| Finding | What it actually was |
|---|---|
| PR #342 r5 H1 | a correction **appended below** a false paragraph; the commit message said it was fixed |
| backlog #176 r1 L1 | commit message said `1858 → 1755` lines; measured `1858 → 1869` — the file **GREW** |
| PR #342 r5 M1 + r5 Codex Medium | *"the class is closed"* — asserted twice, both times an instance fix |
| backlog #176 r1 M3 | `183 verdicts` — wrong (184), and copied into three further places |

⭐ **These are the cheapest findings in the repo to prevent and the most expensive to catch.** A
defect in code needs a reviewer who understands the code; an invented number needs only a reviewer
who checks, which is why they survive to round 5. Every rule below costs nothing to follow. ⚠ **They are numbered 1, 1b, 2, 3 and 4 — listed, not counted, and that is deliberate.** Two earlier versions carried a count here: *"all four"* went stale the moment 1b was added (r3, Low), and the repair **re-pinned** it as *"five of them"* (r5, Medium) — the precise move the shape below exists to prevent, made inside the section that states it. **A list cannot disagree with its own contents.**

### 1 · No number unless it was measured in THIS session

Not recalled, not carried from a previous document, not inferred from a diff you did not run. If you
did not produce it with a command in this session, either **derive it now** or write what you
actually know without the number.

⚠ **This is NOT the rule at *Qualify every number in prose*** above. That one is about
**resolvability** — `backlog #39`, not a bare `#39`. This one is about **provenance** — whether the
number is true. A number can be perfectly qualified and entirely invented, and `backlog #176 r1 M3`
was exactly that.

⛔ **The corrections fail too.** Re-deriving a remembered number from memory a second time is the
same act. Cite the **symbol or the command**, not the recollection.

### 1b · Say WHAT YOU COUNTED, not just that you counted

⟳ **Added 2026-09-24, then REDESIGNED in the same slice's round 3.** A number can be honestly
measured and still be false, because the label names a different population from the command.

⛔ **THIS RULE QUOTES NO LIVE FIGURE, AND THAT IS THE RULE'S OWN DESIGN — NOT AN OVERSIGHT.**
Three consecutive review rounds found a wrong number *inside this rule*, each introduced by the
previous round's fix, and every one of them was a figure the text had to keep in sync with the
repository. Rule 3, below, had already solved this — *"the survivor COUNT is
deliberately not quoted here"* — and this rule was written doing the opposite. So: **the examples
below are SHAPES. Where a count would go, they say `N`.** A rule that must be re-measured whenever
the repo changes is a rule that goes stale silently, which is the defect it was written to prevent.

| Written | What the command actually answered | The gap |
|---|---|---|
| *"N gates named"* | distinct `scripts/check-*.py` matched in one workflow | the regex excluded `.sh`, and *gates* could equally mean `run:` steps, all invoked scripts, or workflows |
| *"the draft PR caught that Blocking"* | nothing — the cited review states it rested on a different measurement | the claim named a cause its own source disclaims |
| *"derive from `ci.yml`"* | one required workflow, not all of them | the scope was the hand-written part |
| *"N distinct scripts invoked by `ci.yml`"* | a `grep` over the file's **text**, not what it runs | a script mentioned only in a comment is counted |

**So a number carries its population, or it is not a measurement.** Write *"N distinct scripts
**invoked by** `ci.yml`, counted by parsing its `run:` blocks"* — the population and the method —
never *"N gates"*.

⚠ **AND THE POPULATION SLIP IS NOT ONE MISTAKE REPEATED.** Rows 1 and 4 are the same shape: a
command answered a question that *sounded* identical to the intended one. Row 3 is a **scope**
error — the right question asked of too few files. Row 2 is neither; it is a claim with no
measurement behind it at all, and rule 1 already catches that one. **The table is kept whole
because the differences are the point**: only rows 1 and 4 support *"the slip is in how measuring
works"*, and r3 (Medium) found the first version of this paragraph generalising from all four. Two
rows are enough to justify the clause; claiming four was the same defect one level up.

### 2 · Fix the sentence IN PLACE

An appended correction is not a fix. The reader meets the wrong sentence first and may stop there.
Edit the claim where it stands; if the history matters, keep the original **as a marked strikethrough
or a ⟳ note attached to the corrected sentence**, never as a later paragraph that argues with an
earlier one.

⚠ The exception is an **append-only record** — an ask file in `docs/asks/`, where a correction is
appended below the answer, because `check-ask-store.py` (F1) refuses an ask edited in place. Everywhere
else, in place. (⟳ 2026-11-25: `docs/dashboard-entries.md` was the append-only store until it was frozen.)

### 3 · A class claim requires a class SWEEP

*"The class is closed"* means every member was **enumerated and tested**. It does not mean the named
instance was fixed and the others look fine. If you cannot state how the members were enumerated,
you do not have a class claim — you have an instance fix, and saying so costs nothing.

**Worked example from the source session:** perturbing **every** module-level constant in both
touched files, then re-running until none survived. That is an enumeration. Reading the file and
concluding it looks complete is not.

⚠ **The survivor COUNT is deliberately not quoted here.** It was carried into an earlier draft from
the rationale document and r1 found the underlying measurement disagreed with it. The method is
what this rule teaches; the number belongs to the measurement that produced it, where it can be
checked. Quoting it here would break rule 1 inside the section that argues for rule 1.

⟳ **This is the AUTHOR-side twin of `review-method.md` §0 Q2 step 5** (*every finding names a
sample, not a scope*). That step binds the reviewer; nothing bound the author, and the two findings
above are what that gap produced.

⚠ **"Do not restate" applies to THAT step, not to this rule** — r1 Low. The paragraphs above state
the author rule in full on purpose, because this is where it governs. What must not be copied here
is the reviewer's step; read that one at its own site.

### 4 · Derive gate lists from the WORKFLOWS, never from memory — and never from one workflow

Before claiming the gates pass, read what `.github/workflows/` actually invokes and run that. A
hand-written list of five gates cost a full CI round-trip in the source session.

⛔ **NOT `ci.yml` ALONE.** `scripts/check-merge-ready.py` already carries this defect and its
correction, in the comment above its `WORKFLOW` constant: *"EVERY WORKFLOW, NOT `ci.yml` ALONE … The first version parsed one
file and claimed the pull-request-only list was 'derived, never hand-written'; the FILE SCOPE was
the hand-written part."* `schema-gates` is the other required context on every PR, so a derivation
that reads `ci.yml` only omits **the schema gates** entirely — while congratulating itself on being
immune to exactly that. (⟳ r4 Blocking: this said *"the fifteen schema gates"*. A count spelled as a
word is still a count, and the check that had just removed the digits looked only for digits.)

⚠ **AND SAY WHICH POPULATION YOU COUNTED** — see rule 1b. *"The gates"* can mean at least four
different sets, and they are different sizes: the workflows' `run:` **steps**; the distinct
**scripts** those steps invoke; the **`check-*`** subset of those; and the **workflows** themselves.
Name which, and name the method — **parse `run:` blocks, do not grep the file.**

⛔ **NO COUNT IS QUOTED HERE, BY AN EXISTING DECISION THIS RULE WAS WRITTEN IN VIOLATION OF.**
`CONTEXT.md` → *Verification Stack* settled it on **2026-09-21** (`5ffe6017`), after that glossary
said one number while the live guard printed another: *"the number is removed rather than corrected
— it had no owner, and this file is inside the corpus it describes, so any figure here is stale at
the commit that writes it."* A process document is inside that corpus too. **Re-derive, or run the
producer; do not read a count out of prose.**

⛔ **AND A GREP OVER THE WORKFLOW IS THE WRONG POPULATION — this rule shipped with its own proof.**
Its first version counted with `grep -oE 'scripts/…' ci.yml | sort -u` and was one too high. The
extra entry was `scripts/check-schema-gates.sh`, which `ci.yml` **mentions only inside comments** —
the exact fact this rule's own correction rests on. A text match counts what a file MENTIONS; the
question is what it RUNS. Three consecutive review rounds corrected a figure in this section before
the decision above was found; that history is why the figures are gone rather than fixed.

**Prefer running `scripts/check-merge-ready.py` over assembling a list at all** — it derives its
own, and it reaches the pull-request-only gates a local run cannot.

### ⛔ The shape THIS SECTION keeps, and why it is a SHAPE and not a pattern

> **Scope: this section — its preamble and the bodies of rules 1, 1b, 2, 3 and 4.** Within it, three
> forms are refused:
>
> 1. a **count of anything in this repository**, in digits or in words — including a count of this
>    section's own contents;
> 2. a **`file:line` locator** where the name of the symbol, constant or comment would serve;
> 3. a **document-relative position** — *"twenty lines below"*, *"the section above"*.
>
> Everything else stays, including quotations of code and cross-references by name.

⚠ **THE ENUMERATION IS THE TEST. The sentence that follows is its reason, not its criterion** —
r5 (Medium). An earlier version led with *"makes no claim about the repository's contents"*, and
that clause, read as the test, forbids three load-bearing expressions these rules need: rule 4's
verbatim quotation of `check-merge-ready.py`'s `WORKFLOW` comment, its observation that `ci.yml`
mentions `check-schema-gates.sh` only inside comments, and rule 3's cross-reference to
`review-method.md` §0 Q2 step 5. All three are true, all three are the rules' best evidence, and
`review-method.md` itself makes quoting-with-a-locator a **requirement** rather than a hazard. A
criterion that condemns the repo's own standing rule is the wrong criterion.

⚠ **AND THE SCOPE IS THIS SECTION, NOT THE REPOSITORY** — r5 (High). The first version said *"a
governing rule's body"*, which reads either as this section (no reach beyond it) or as every rule in
the repo — and the wide reading condemns `docs/review-method.md`, which carries many bare `:NNN`
locators in governing rule bodies and, at *"must paste the relevant lines, with a `file:line`"*,
**mandates the form**. Widening this invariant is a real question and it needs an audit of what it
would condemn; that audit is **backlog #181's** work, not a sentence written here. Claiming
repo-wide reach without it would be the over-claim this section is about. Those belong in review and rationale documents, which are dated and expected to
> go stale.

⟳ **FIVE consecutive attempts narrowed to the form just seen** — bolded digits, then any digits,
then number-words, then locators. Each fix was correct and none terminated, because each was a
*pattern* and the next instance wore a different spelling.

⛔ **And a wider pattern is already refuted, twice.** *Qualify every number in prose* above records
the syntactic hunt being measured and rejected at three scopes. Re-run over this section while
writing this paragraph: a numeric sweep flags **most of it** — dates, PR ids, rule numbers, row
references, and the word *one* used as a pronoun — while the genuinely repo-tracking expressions
were a handful. That is the same false-positive result one more time.

**So the terminating move is the invariant above, checked by reading, not by matching** — the shape
`check-merge-ready`'s own soundness check argues for: *a hand-rolled parser cannot be made correct;
it can be made unable to be silently wrong.* Here the equivalent is that there is nothing to parse:
the rule simply does not make claims that can rot.

---

## Presenting a DECISION to the human (added 2026-09-04)

**Read when:** you are about to ask the human to choose. Not when you are discussing a design —
prose is better there — and not when one option is obviously superior, where you should just decide.

The point of this format is that the human can **review the rationale and the trade-offs**, not just
pick a label. A menu of bare labels moves the decision to them while keeping the reasoning with you,
which is the worst split of the two.

### The format

Every option gets, in this order:

1. **A letter** — `A —`, `B —`, `C —`. So the choice can be referred to later ("we took B") and
   discussed without re-quoting the whole label.
2. **A short label** — what the option *is*.
3. **The rationale** — why someone would pick it.
4. **The trade-off** — what it costs, or what it gives up. An option with no stated cost is either
   obviously correct (so do not ask) or under-analysed (so analyse it).
5. **A recommendation on exactly one option**, marked `(Recommended)`, with the reason in its body.
   Withholding a recommendation is not neutrality — it is handing over an unfinished analysis.

Plus, always:

* **The last option is `D — I have a question about these`.** Without it, the only way to say *"these
  options look wrong"* is to fight the form.
* **State in the question text what the options actually differ on** — "A/B differ in whether X goes
  live now". That names the axis, which is the thing being chosen.

### ⛔ The check that this format does not do for you

**Every option must produce DIFFERENT WORK.** Verify before presenting.

MEASURED 2026-09-04: a four-option menu about merging two PRs shipped with A and D as the *same
action* — "merge both in order" and "merge both, review after". The ordering in A was a mechanical
constraint (the second PR was stacked on the first, so it *had* to follow), not a choice at all. The
human's reply was *"What is the difference between first and last choices?"* — the only way they
could raise it, because the menu had no question-shaped exit.

**A menu whose entries collapse is worse than prose**, because it asserts a distinction that is not
there and invites a decision that does not exist.

### When NOT to use this

* **During design** — use prose. Options force a fork before the shape is clear.
* **When one option is obviously superior** — decide, say what you decided and why, and move on.
* **For a mechanical constraint** — an ordering forced by the code is not a decision. Say it is
  forced.

---

## Closing a job: the CHECK / RESULT table (added 2026-09-04)

**Read when:** you are about to report that a unit of work is done.

Do not close with a paragraph. Close with a table, one row per claim, evidence in the row:

```
| check                  | result                                            |
|------------------------|---------------------------------------------------|
| Rows 92, 93, 94 exist  | ✅ all three                                       |
| Old wording gone       | ✅ absent — checked for absence, not just new text  |
| Commit                 | `896f6ef5`                                        |
| Pushed                 | ✅ same SHA on origin                              |
```

**Why the format and not prose.** MEASURED 2026-09-04: a correct prose report of three filings plus
a pointer repair drew the reply *"Have you done this too?"* — because a paragraph asserting the work
is indistinguishable from a paragraph asserting it wrongly. The same content as a table ended the
question. The user's framing: *"this kind of visible marker is important for comprehensibility."*

### Three rules

1. **One row per claim.** Bundling four assertions into a sentence means a reader who doubts one
   must re-check all four.
2. **Evidence in the row.** A SHA, a count, a command's output. Not *"successfully"*.
3. ⛔ **Every row must be a check that could have come back ❌.** A table whose rows can only say ✅
   is a decorated assertion — worse than the paragraph, because the format implies verification that
   did not happen. Ask each row: *what would have made this fail, and did I run that?*

### Two traps, both measured the same day

* **Presence is not absence.** Confirming the NEW text is there passes even if an edit appended
  instead of replacing, leaving the broken version in the file too. Assert the old text is **gone**.
* **The mislabelled row.** An agent printed *"(none listed = nothing left open)"* under a list
  containing one item. Right data, wrong label — worse than no label, because the label is what the
  reader keeps.

### Where this sits

Three affordances, three moments: the **step banner** (`## ▶ STEP n of N`) for *what is happening
now*; the **option list** with rationale and trade-offs for *what you must decide*; this table for
*what was actually verified*. See *Presenting a DECISION to the human* above, and
`docs/portable-practices.md` §19–§20.

---

## Architecture review: re-examine the review topology (added 2026-09-13)

The round topology — concurrent r1, alternating r2+ — is written in
[`review-method.md`](review-method.md) → *Round topology*, and it carries **two observations that
would retire it**. They are read HERE, at the architecture review, because they need a judgement no script can make:
whether two findings are *the same finding*.

| Ask | Retire / revisit if |
|---|---|
| Did any round's **fix delta** contain a finding? | **no** for five consecutive rounds → alternating buys nothing; go back to concurrent-only |
| Did the two halves of one round report the **same finding**? | **twice in five rounds** → the independence premise has weakened; concurrent-plus-dedup is cheaper |

**Derive the evidence, do not remember it.** `docs/reviews/verdicts/*.json` names every Codex round
and the commit it was handed; the halves are under `docs/reviews/<writer>/`. A hand-maintained tally
is stale at commit time, structurally — this project has measured that on a document counting itself.

⚠ **Only step 5 of the protocol has a machine behind it** (`check-review-recorded.py` refuses a
branch where guarded code was committed after every round). Steps 1–4 are convention, so this
re-examination is the only thing that ever observes whether they are being followed.

---

## Architecture review: read the pages (added 2026-12-10)

`check-page-types.py` gates what a script can read about the comprehensibility suite's pages. These three need a
reader, so the architecture review does them and its record answers each one (backlog #479, backlog #813).
"The spec" is [`2026-12-02-comprehensibility-suite-design.md`](superpowers/specs/2026-12-02-comprehensibility-suite-design.md).

1. **The page types, and the legacy pages still in use.** Read every page TYPE against its row in the spec's §2,
   the *Must NOT show* cell included. Read every legacy page that a live page links to. A legacy page is a line of
   `scripts/legacy-explainer-pages.txt`, the two archives (`dashboard-archive.html`, `work-lines-archive.html`)
   included; a live page is a generated page or a typed hand-written one. The record names the linked legacy
   pages, or says none were linked.
2. **Borrowed numbers.** For every number one page shows that another page owns, record which function computes
   it. A number not computed by the owner page's own function is a finding **even when the two agree**: two
   functions can agree on every input seen so far. Two numbers that differ are a separate finding. The gate checks
   one such number, the open rows `/goal-tree` shows per node; look for any other.
3. **Overlapping questions.** Read the question column of the spec's §2 for two questions that one reader could
   take as the same. The gate refuses only identical wording.

**FAILS IF** a review record written after 2026-12-10 names neither the linked legacy pages nor that there were
none. No script reads the record for this.

---

## A SIDE JOB gets a name before it gets work (added 2026-09-22)

**Read when:** something arrives mid-session that is not the thread you are on — a user complaint,
a defect you tripped over, a blocker, a review finding you want to fix now.

**The failure this prevents, measured twice in one session (2026-09-22).** A user-reported Stop-hook
defect was diagnosed, fixed across three guards, given nine mutations and three suites — about
forty tool calls — **with no plan armed, no branch name in any message, and no banner emitted**.
The user could not tell which of two live threads any line belonged to, and said so. Earlier the
same day the same thing happened at smaller scale. Neither was a judgement call that went wrong;
in both cases the work simply started and the naming never happened.

### The rule: SIZE IT FIRST, in one question

> **Will this take more than about five tool calls, or touch a tracked file?**

**No → do it inline.** No plan, no branch, no row. Say in one clause what you are doing. Re-reading
a file, answering a question, a one-line correction: naming these costs more than it returns.

**Yes → it gets a NAME before the first edit**, and the name means three things that must agree:

| | what | why this one |
|---|---|---|
| 1 | a **plan slug** — `scripts/begin-plan.py <slug> …` | banners derive their thread name from the slug. With nothing armed there is no name to print, and the measured outcome is that bannering stops altogether rather than the gap being noticed |
| 2 | a **branch** | `dev-process.md` Phase 5 already requires branch + PR for any `lib/ app/ scripts/ tests/` or config change. A side job is not an exception to it |
| 3 | a **backlog row** — ONLY if you are deferring it | filing what you are about to do in the next ten minutes is bookkeeping. Filing what you are NOT going to do is the point. ⟳ **REVERSED 2026-09-28 — FILE IT, do not ask.** The user: *"why wait for approval? The human gate should not become a barrier to correct something … I cannot read all your chat log and I don't want to accumulate necessary actions to be delayed because of my inaction."* **The gate is ALIGNMENT, not permission** — aligned on the goal, act and report so they can ask for a revert; wait ONLY when the goal itself, or the *nature* of the finding, is still in question. ⚠ That residue is the 2026-07-31 incident this rule was born from: three defects filed while we were still establishing what the issue WAS, several framings corrected in the discussion that followed. The error was never *filed without approval*, it was *filed before we agreed what the thing was*. |

### ⛔ A side job inherits NO design approval from the slice it arrived in (added 2026-09-24)

The name gets it a thread. It does **not** get it the review the parent work had.

**Measured, one branch, same reviewers, same gates — the only variable was whether the work had a
design** — ⛔ **the round counts below were WITHDRAWN 2026-09-26; the argument after the table does not depend on them** (backlog #177, [`docs/velocity-evidence-2026-09-24.md`](velocity-evidence-2026-09-24.md) §4 — the controlled experiment):

| Work on PR #342 | Had a design? | Outcome |
|---|---|---|
| observer-log record | ✅ an architecture review filed beforehand | ~~CONVERGED by round 3~~ ⛔ WITHDRAWN 2026-09-26 — the round documents contradict it ([`velocity-evidence-2026-09-24.md`](velocity-evidence-2026-09-24.md) §4): it reached r5 NOT CONVERGED |
| verdict path | ❌ opportunistic side job, entered mid-round-3 | ~~thrashed 3 rounds~~ — untraceable (no review stem); it did need its own architecture review |

⚠ **The fix is NOT more upfront review.** The verdict path was out of scope and untouched when the
first review ran, so no amount of reviewing at the start would have covered it — and reviewing
everything upfront to catch what you might stumble into is waterfall. **The gap is that work
entering AFTER the review inherits none of it**, while arriving on a branch that already looks
approved.

So when a side job is sized YES, ask of the side job itself: *does this move a seam — change an EXISTING
boundary (ownership, a contract between components, a second name or mechanism for an existing thing) — or
is it logic inside one?* (the definition is `review-method.md` §0 Q0's; a new module that only calls existing
contracts is logic)
Seam work wants its design settled before it is built, on a branch of its own.

⟳ **Backlog #177's Q0 is in `review-method.md` §0 (landed 2026-11-03), and this is the moment that re-asks it** —
decided 2026-09-24 with the user, form recorded in that row. Until then the question above is asked
by hand, and the four signals that say *seam* are in [`docs/superpowers/specs/2026-09-25-development-velocity-RECONSTRUCTED-design.md`](superpowers/specs/2026-09-25-development-velocity-RECONSTRUCTED-design.md) §2 — ⟳ *moved there 2026-09-25 when the spec became their single owner; they are unchanged* — **which are
OBSERVATIONS, usable now** — *not built* meant **not mechanised**, never *not applicable*, and r1 (Low)
found that misreading available. ⟳ *2026-09-26 (r3, High): this sentence used to begin "That document's
banner marks §3 not built". The antecedent moved to the spec in an earlier fold and the pronoun did not,
so it came to point at a document with no such banner — and because the sentence contains no filename, a
repo-wide grep for `development-velocity` could not see it. The status is stated directly now instead of
being read out of another document's banner.*

### Switching, and what is actually supervised

⟳ **CORRECTED 2026-09-22, HOURS AFTER THIS RULE WAS WRITTEN.** The first version said
*"`.claude/executing-plan` supervises ONE plan; two threads cannot both be armed."* **False, and
measured false the same afternoon** — with both threads live, the main tree's sentinel held one
plan and a worktree's held the other, simultaneously. `begin-plan.py` resolves `ROOT` from its own
path, so **every tree gets a private sentinel**. The constraint was written from one observation
(the two threads happened to share a tree) instead of from the mechanism.

⛔ **THE REAL LIMIT IS NARROWER AND WORSE: one plan per tree, but only ONE TREE IS SUPERVISED.**
`.claude/hooks/block-idle-stop.sh` derives `REPO_ROOT` from its own path, and the session runs the
hook belonging to the session's cwd. Observed: while work happened in a worktree, the Stop hook
kept reporting the MAIN tree's plan. So a worktree plan **gives banners a name and has no guard
behind it** — premature-stop protection is not running for that thread.

**Same tree as the current thread** (the common case):

1. `--pause` the current thread with a reason that says **how to get back** — name the plan file,
   because the next turn will not remember it.
2. Arm the side job; `--finish` it; re-arm the original with `--plan .claude/plans/<slug>.md`,
   which preserves its ticks.

**A separate worktree** (isolation from an in-flight sweep or a live agent): arm its own plan
directly — no pause/resume dance — **and know its Stop guard is not firing.** That is a reason to
prefer the same tree unless isolation is actually needed, not a free upgrade.

**Either way, mark the switch in the banner:** `⤳ SWITCHED from <old> (state) → <new>` and
`↳ RESUMED <old>`. The glyph is what makes it scannable; the parenthetical state is what makes it
recoverable. This is the half that does not depend on which tree anything is in.

### What is mechanically enforced, and what is not

**Enforced:** a turn that does substantial work with nothing armed and no banner is exactly
`check-banner-armed.py`'s `unheralded` class. That guard is the mechanical half of this rule — do
not restate its threshold here, and read it rather than recalling it.

⚠ **NOT enforced, and stated rather than implied:** nothing checks that the slug, the branch and
the row describe the same job, and nothing can — three names agreeing is a judgement. Nothing
detects a side job that stays under the size question's bar and then grows past it; the honest
mitigation is to ask the question again when it does, not to lower the bar.

---

## The six rules from the 2026-10-06 round-cost survey (added 2026-10-07)

**Read when:** starting a PR that will go through review rounds. These six came out of measuring
why PR #366 ran to **eight** rounds and PR #365 to **eleven**; the survey is
`docs/explainers/2026-10-06-brief-dev-process-speed.html` §§8–9.

⛔ **THEY ARE HERE AND NOT IN `dev-process.md` BECAUSE THE SPINE HAD ZERO LINES OF HEADROOM** —
220 of 220 against `check-docs.py`'s budget on the day they were adopted. That is not an accident
of timing; it is the spine's own instruction working: *"Before adding a rule here, ask whether it
can be a script. If it can, write the script and add a pointer row. If it cannot, it belongs in the
checklists, method, or rationale doc — not the spine."* Four of the six can be scripts and are filed
as such (below). The spine's existing pointer row names this section instead of growing.

⚠ **EACH IS WRITTEN SO A READER CAN TELL WHEN IT HAS BEEN BROKEN.** A rule with no such sentence is
a decision wearing a checkbox — the gate policy in `dev-process.md` refuses those, and the four §8
levers that could not be written this way deliberately became no rule at all.

### 1 · The filing rule — *exercised*

A finding aimed at the **instrument** and **below High** is recorded as a backlog row, not fixed in
the PR that found it. Only **Blocking or High in the deliverable** is folded mid-review.

**Fails if:** a round produces a sub-High instrument finding and the same PR fixes it.
⤳ Exercised: rounds 9–11 of #366 produced seven findings under this rule and folded none.
⤳ **Scriptable half filed as backlog #250** — a commit claiming `FILED` that adds no row. Measured:
#364's round-3 fold claimed *"FILED, NOT FOLDED"* for seven deferrals and filed **zero**.

### 2 · The freeze rule — *exercised twice*

Every PR declares a **freeze point**. After it, findings are filed rather than fixed unless Blocking
or High in the deliverable — because *"non-trivial fixes → CONTINUE"* means fixing and converging
cannot happen at the same time.

**Fails if:** a PR reaches round 3 with no freeze declared, or a post-freeze round folds a sub-High.
⤳ #366 converged two rounds after its freeze; #365 converged in one.
⭐ **And the freeze buys a free speedup:** under it the two review halves may run **concurrently**
rather than alternating. `review-method.md` requires alternation *"because a concurrent pair never
reviews the fixes"* — under a freeze there are no fixes, so the reason does not apply and the round
costs one wall-clock half instead of two. **Permission, not obligation**, so there is nothing to
violate and it is not a seventh rule.

### 3 · The comment rule — *cost at least three rounds*

A comment may describe what the code **does**. It may not assert a universal — *every*,
*impossible*, *only N* — unless a **case pins that claim**.

**Fails if:** a comment asserts a universal and no case fails when that universal is broken.
⤳ An unpinned universal is a finding waiting for the next reviewer: a fresh instance was live in the
file **after eight rounds of fixing that exact pattern**.

### 4 · The provenance rule — *new*

A number that informs a decision names **where it was measured** — a ref, a worktree, a commit, a
run. A bare count is read as coming from the obvious place, and three times in one session it was not.

**Fails if:** a decision card or a backlog row carries a count with no ref beside it.
⤳ See also *Qualify every number in prose* above, which this sharpens from "say what it counts" to
"say where it came from".
⤳ **Filed as backlog #256.** ⛔ And it was broken THREE TIMES on the day it was written — `1,414`
anchors quoted as the delivered count when the tree held 1,416, `437 ms` for a pass measured
elsewhere at 63 ms and 289 ms, `3 unbound` where the number was 2. Each caught by a reviewer, none
by a machine.

### 5 · The withdrawal rule — *new*

When a claim is withdrawn, **enumerate every site it reached before correcting any of them**, and
record the withdrawal rather than silently editing.

**Fails if:** a corrected figure appears in one document while its original still stands in another.
⛔ **A right conclusion resting on a withdrawn reason looks healthy from every direction** — which is
why the enumeration comes first. Measured 2026-10-07: a withdrawn sentence about a model cache stood
in **three** documents as the stated reason for softening a claim, and the softening was itself wrong.
⤳ **Filed as backlog #257**, and of the six this is the most mechanical — its `Fails if` IS a grep,
which is exactly how a reviewer caught it. ⛔ Broken WITHIN AN HOUR of being written: a vendor-meaning
claim was corrected in this directory's rationale doc and left standing in `plugins.md`.

### 6 · The second-spelling rule — *new*

Before introducing a name for a mechanism, **grep the concept** across `scripts/` and every
worktree — not the name you are about to use, which by construction finds nothing.

**Fails if:** two names for one coordination concern are live at the same commit.
⤳ 17 instances measured; `scripts/check-vocabulary-collisions.py` exists for this and is the
mechanism to extend rather than duplicate.

### What is NOT here, and why

⛔ The survey's **C3** — flagging a stated percentage the adjacent code computes differently — is
recorded in the page as **recommended against** and is deliberately not a rule and not a backlog
row. It would be expected to false-fire more than it catches, and backlog #56's measured verdict is
that a gate red without cause gets switched off. Writing it down as work would outlive the paragraph
explaining why not.

### ⛔ How much of this file is actually CHECKED — measured, because it was asked

**Measured 2026-10-07, prompted by the owner asking whether checklist items are *"really checked
faithfully"*: 3 of this file's 16 sections have a named enforcing script.** Post-Plan Gate
(`check-plan-gate.sh`, `check-plan-task-order.py`), *Writing a RATCHET*
(`check-ratchet-contract.py`), and *Closing a job: the CHECK / RESULT table*
(`check-closing-table.py`). The other thirteen are prose, and nothing reads them.

⛔ **SO BEING WRITTEN HERE IS NOT THE SAME AS BEING ENFORCED, AND THE EVIDENCE IS IN THIS VERY
SECTION.** *Qualify every number in prose* has been above since 2026-08-27, unenforced, and was
violated three times in one night by an author who had read it. Rules 4 and 5 below were broken the
same day they were written. ⚠ This file also has **no line budget**, unlike
[`dev-process.md`](dev-process.md) (220) and [`plugins.md`](plugins.md) (260) — and the spine carries
a budget precisely because it once grew to 576 lines and became unread. This file is longer than
that.

⤳ **Five of the six are therefore filed as rows rather than trusted as prose:** **#250** (rule 1's
filing direction), **#251** (rule 1's coverage half — a changed behavioural line with no mutation
entry reaching it; the survey's highest-value candidate), **#252** (an anchor that no longer binds,
or an `expect` naming no case), **#256** (rule 4), **#257** (rule 5). Where each lands, the rule text
here shrinks to a pointer.

⚠ **That leaves rules 2 and 3 as the only genuinely prose-resident ones**, and they are the two with
the weakest mechanical shape: *declare a freeze* is a per-PR judgement, and *no unpinned universals
in comments* is partly checkable and partly not. Treat them as what they are — advice with a
measured cost attached — not as gates.


---

## Mechanically enforced checks — the full rows

*Moved verbatim from the always-loaded `docs/dev-process.md` on 2026-10-31 to cut the text re-sent on every turn. The rule itself still stands there as one line; this is its full account. Edit the rule there and the account here — never restate the account back into the spine.* The spine's table under *What is mechanically enforced* keeps one line per row and points here.

| Check | Enforces |
|---|---|
| `.claude/hooks/block-default-branch-push.sh` | TWO push rules, one hook (THREE since 2026-10-29, below) — the filename is now narrower than the content and is kept only because five MERGED review docs cite it. (1) no push to the default branch (escape: `ALLOW_DEFAULT_BRANCH_PUSH=1`). (2) ⟳ 2026-09-05: no bare `--force`/`-f` and no `--no-verify` on ANY branch (escape: `ALLOW_DANGEROUS_PUSH=1`, deliberately a SEPARATE flag — authorising a force-push is not the same decision as authorising a push to master). `--force-with-lease` is ALLOWED: denying the safe form would drive people to the dangerous one. Gating every feature-branch push was considered and REJECTED — a prefix everyone types past is worse than none. `--self-test`: 9 cases at its first (25 with rule 3), all four mutations killed via the case each names ⟳ 2026-10-29: plan leaks are git's own `.githooks/pre-push` → `scripts/check-plan-leak.py --pre-push` (backlog #393), not a hook here — no pushed commit may add 8 consecutive words of a gitignored plan, ⚠ a shorter fragment is not caught; enabled per clone by `scripts/install-git-hooks.sh`, which a SessionStart hook runs (or warns LOUDLY); CI has no plans. RULE 3 here refuses an agent push whose text mentions `hookspath` or `ALLOW_PLAN_LEAK` without `ALLOW_DANGEROUS_PUSH=1` (defence in depth; filter `if: Bash(*push*)`, verified to match every push form, 0 ms on other calls); detail in [`process-checklists.md`](process-checklists.md) → *The plan-leak push gate* |
| `.claude/hooks/ci-capacity.sh` + `scripts/ci-capacity.py` | **The CI capacity gate** (backlog #811 slice S1). ⛔ **This row restates NO rule of the gate** (Phase 6, `docs/reviews/architecture-review-2026-12-06-build-811-capacity-docs.md`): what a heavy run is, the limit, reservations, CANNOT RUN, `--repair`, `unread` and the BOUND are stated ONCE, in the module docstring of `scripts/ci-capacity.py`; which commands count is its code; the design is spec `docs/superpowers/specs/2026-12-03-concurrency-control-design.md` §5.1, §5.4. What follows is only what to DO, and what no script says about itself. **Override:** prefix the command with `ALLOW_CI_OVER_CAPACITY=1` (the hook reads the command, `--ask` the environment). **Draft pull request:** open one only when `python3 scripts/ci-capacity.py --status` shows no heavy run (it counts GitHub's runs only, so a reservation can still refuse it). **When it is NOT gating:** a main checkout without the hook is NOT gated (`run-hook.sh` prints one NOT RUN line on stderr); a hook killed at its 60 s timeout is NOT gated and nothing of ours prints. The lagging check is layer 4: `scripts/check-stalled-work.py --hook` prints a line beginning `OVER-CAPACITY ci … heavy CI runs in flight, limit N:`. `--self-test` shows the routes §5.1 lists are gated, not that no other route exists |
| `.claude/hooks/enforce-selection-card.sh` + `scripts/check-selection-card.py` | an option list follows `portable-practices` §19 — letters, ONE leading `(Recommended)` placed first, a question-shaped last option — refused at the point the card is offered. ⟳ 2026-09-10: the rule was written in §19 and two memory files and still went **1-for-3 in one session**, because it was recalled rather than read. ⚠ SHAPE ONLY: it cannot see two options that are the SAME WORK, which is the defect §19 exists for, and the block message says so |
| `.claude/hooks/check-plan-gate.sh` | the Post-Plan Gate before dispatching subagents |
| `.claude/hooks/regen-goals-page.sh` | the goals view is rebuilt whenever one of its FIVE sources changes — it is derived, so it is never edited by hand (`/goals`; ADR-0010) |
| `.claude/hooks/check-schema-gates.sh` | after editing schema, the gates must run before reporting done |
| `.claude/hooks/enforce-handoff-path.sh` + `scripts/check-handoff-path.py` | a session handoff is written where the SessionStart hook reads it — blocks `/handoff` if a vendor update reverted the skill's save path (`--self-test`: 10 cases) |
| `scripts/check-schema-gates.sh` | **one command for all THIRTEEN schema gates** — run this, not the pieces |
| `scripts/check-guard-coverage.py` | every guard classified SHAPE/SEQUENCE; every SEQUENCE guard reconciles and is mutated. ⟳ 2026-09-04 (architecture review #7, finding 4): this row claimed enforcement while `ci.yml` referenced it **zero** times. ⟳⟳ CORRECTED SAME DAY, by CI going red: I then claimed the guard "never uses" the Postgres it was gated behind. **False** — it imports `read_catalog`, and my evidence was taken on a machine with the container running. Its `--self-test` (pure rules) now runs in CI; the catalog-reading run stays in `check-schema-gates.sh` |
| `scripts/check-sentinel-meanings.py` | every nullable column means exactly ONE thing (a conjunction in the meaning is the tell) |
| `scripts/check-vocabulary-collisions.py` | one mechanism per concern — duplicate coordination vocabulary is the shadow of a duplicate protocol. ⟳ 2026-09-04: same finding, and the sharper half — *one mechanism per concern* IS architecture review #7's findings 1 and 2, so the guard for that class was the one CI could not see. ⟳⟳ Its **rules** are pure (`:125`) and now run in CI as a `--self-test`; its **entry point** needs the catalog, which the first attempt at this row got backwards |
| `scripts/check-producer-enumeration.py` | every guarded value's producer count matches its **defining expression** (`--self-test`: 11 cases) |
| `scripts/check-ratchet-contract.py` | every guard ON DISK has a `--self-test`, no fail-open handler, and **a caller** — or a written `NO-CALLER:` reason. ⟳ 2026-08-30: the population is the FILESYSTEM; CI-step discovery saw 14 of 24 and missed all three guards that nothing ran, one of them listed in THIS table (`--self-test`: 21 cases) |
| `scripts/check-paid-caller-arrival.py` | backlog 26's trigger: fires when a non-test caller reaches `record_artifact`; refuses if the symbol was renamed away (`--self-test`: 32 cases). ⟳ r12: this row said 9 and, worse, listed the script as *mechanically enforced* while **nothing executed it** — it is now gate 15 of `scripts/check-schema-gates.sh` |
| `scripts/check-function-revokes.py` | every newly created `public` function revokes PUBLIC in its own migration — **`alter default privileges` CANNOT do this** (measured 2026-08-28: stored entries are additive to PostgreSQL's built-in `PUBLIC` EXECUTE), so the per-function revoke is the only mechanism that works (`--self-test`: 16 cases) |
| `scripts/check-python-pin.py` | ⟳ 2026-09-17: **every CI job pins the Python interpreter, the pins agree, and in CI the pin TOOK EFFECT** — `ci.yml` ran bare `python3` **45 times** in the required check and never called `setup-python`, so a runner-image bump could change every guard's behaviour with no commit. ⚠ The rule is *every job pins or is exempt with a reason*, NOT *jobs that run python*: the `schema-gates` job invokes the gates through a shell script and contains no literal `python3`. Locally a mismatch is ADVISORY (a gate red from birth gets switched off — backlog #56); in CI it FAILS. Found by CI and a dev machine disagreeing about the same commit (`Path.is_file()` raises ENAMETOOLONG below 3.13, returns False above) |
| `scripts/check-docs.py` | documentation integrity |
| `scripts/check-memory-index-budget.py` | ⭐ **the always-loaded memory index FITS the harness's injection budget — the one quantity that decides whether a row ARRIVES, and nothing measured it.** Measured 2026-10-19: `MEMORY.md` stood at **26,930 characters against a 24,985-character limit**, so **8 of its 145 rows were silently dropped on every load** while `check-memory-link.py`, `recall-llm.corpus_verdict` and `check-docs.py`'s line budget were ALL green — the link guard asks whether the corpus is REACHABLE, this asks whether the index ARRIVES. Fails over budget, WARNS at 90%, and names the remedy (move history rows to the triggered `slice-history.md` entry) in the message. ⛔ **CHARACTERS, not bytes, and that took two rounds** — the harness's reported `26.3KB` is chars/1024 (26.30), not bytes/1024 (27.15), and r1 CLAUDE read the cut point out of its OWN injected context at char 24,958 / byte 25,771. Counting bytes could only ever fire EARLY, never produce a false green, but the suite and the manifest had pinned the wrong unit as the invariant — a mutation entry whose job was to forbid the right answer. ⚠ The UNIT is measured; the ALGORITHM (strict prefix vs row-wise) is **NOT VERIFIED** and the docstring says so. ⚠ Row LENGTH is deliberately not enforced: 35 of 145 rows exceed the harness's own ~200-char suggestion, and a gate red from birth on a quarter of its subject gets switched off (backlog #56). ⚠ NO COUNTS QUOTED HERE ON PURPOSE — this row shipped saying "42 cases, 12 mutations" and both were stale within twenty minutes. The script declares its own case count and `check-selftest-counts` verifies it by running it; `EXPECTED_MUTATIONS` pins the manifest |
| `scripts/check-backlog-closure.py` | ⭐ **the INVERTED direction (backlog #98)** — every other backlog rule compares a row to ITSELF (marker vs status), so a stale row agrees with itself and disagrees only with **git**; five shipped that way, none caught by a machine. Reads merged subjects, warns when a row they close has a status that is not `done` (a pending row of backlog #471: one that does not read closed by the old rule). **WARN-ONLY** by backlog #56's measured verdict (a blocking gate on a docs-only mismatch gets switched off); exits **2** only on CANNOT RUN — shallow clone, no git, or ZERO closing tokens. ⚠ Keys on `(backlog #N)` at the **subject TAIL**: measured, ANY-occurrence matched 18 ids and would have fired on **10**, the tail rule 7 and fired on **1** — a true positive. `--self-test`: 20 cases |
| `scripts/check-review-rounds.py` | a review round has BOTH halves, or a written `REVIEW GAP:` reason — never blocks when a reviewer cannot run, only when nobody says so. Reads the flat layout AND `docs/reviews/<writer>/`, refusing a basename filed in both (`--self-test`: 27 cases). ⟳ 2026-09-04: this row said **14** while the suite ran **22** — a third declared-count drift, caught by `check-selftest-counts.py` only because backlog #92 happened to touch the file |
| `scripts/check-anchors.py` | every living spec/plan declares the GOAL it belongs to, by a current node slug of `docs/features.md` (ADR-0010, ADR-0016; ADR headers read too; `--self-test`: 23 cases) |
| `scripts/check-explainer-delivery.py` | the explainer delivery loop is described in ONE place; page-producing skills cite it, never restate it (`--self-test`: 8 cases) |
| `scripts/check-test-counts.py` | the roadmap's stated test counts equal the suite's actual counts |
| `scripts/check-arch-findings.py` | ratchet on architecture-review findings |
| `scripts/check-ask-store.py` | every file in `docs/asks/` is a readable ask (A1) that only grows (F1, against the base), and the old store `docs/dashboard-entries.md` stays frozen to its pinned bytes (L1). ⟳ 2026-11-25 (dashboard-retire S2): it was `check-dashboard-entry.py`, and the per-PR entry rule and `NO-ENTRY:` are retired (`--self-test`) |
| `scripts/check-inventory.py` | the marketplace inventory's row contract, and its D1 checkpoint: a fired, unanswered checkpoint is a stop for the owner that must have been ASKED. Exit codes at that stop: **3** an OPEN ask is named for it, `docs/asks/<YYYY-MM-DD>-marketplace-d1-checkpoint.md` (or `-<n>.md`), and `ci.yml` prints a warning; **4** none is, an ANSWERED one included, and CI fails; **2** CANNOT RUN, the ask store has any problem. ⚠ The file NAME is all it reads, not what the ask says. ⚠ CI's enforcement is that step passing rc 3 and nothing else, which no self-test reads. ⚠ Another gate that stops for the owner gets nothing from this. 2026-12-23, backlog #998 (`--self-test`) |
| `scripts/check-plan-code.py` | **`--mutate .` is what CI runs** (backlog #70, 2026-08-29). ⛔ **2026-10-25, the owner: the FULL sweep is CI's, on shards; locally it is PARTIAL** — off CI, `--mutate` times each target's control and REFUSES a run estimated past 10 min (`--allow-long-local` lets THAT one run through; it cannot persist); `--only <script>` is the local diagnostic (backlog #208). Open the PR as a DRAFT once `ci-capacity.py --status` shows no heavy run in flight (the gate refuses it otherwise; backlog #811) so the sweep runs there — a draft asserts nothing about readiness. every mutation in `scripts/mutations/*.json` is applied to the DELIVERED scripts and must go red **via the case it names**, over a control proved green first. Coverage cannot shrink — `EXPECTED_MUTATIONS` pins it, and duplicate names/anchors are refused. ⟳ 2026-08-30: every spawned suite runs under a **redirected `HOME`**, so a mutation cannot reach the reader's live pages under `~/explainers/` — structural, not per-entry, because the per-entry version had already failed once. ⟳ 2026-09-08: `<plan>`/`--evidence`/`--compare`/`--verify-evidence` — **PLAN MODE — are RETIRED and now REFUSE with rc=2** naming the retirement; superseded by `--mutate .` (PR #176), which measures the shipped code rather than a document's copy of it. Refused, not deleted, so an old invocation gets a sentence instead of argparse's "unrecognized arguments" (`--self-test`). ⟳⟳ 2026-09-09 (PR 2 of 2): **the refusals stay; the CODE BEHIND THEM IS NOW DELETED** — 7 functions, 7 constants and 143 cases, `3,607 → 1,983` lines. `EXPECTED_MUTATIONS` for this file falls **44 → 23** and the declared sum **392 → 371**, which is the ONE permitted kind of fall: 20 anchors stop resolving because the code they name is gone, so the entries are *retired with their subject* rather than orphaned, recorded at both sites with the count and the reason. ⟳ 2026-09-07: the harness stages `HARNESS_TREE`, not `scripts/` alone — four guards resolve their SUBJECT from the repo root, so a scripts-only tree gave each a red control and left them unmanifested for weeks. ⚠ That tuple is **not** a containment boundary and reading it as one is what cost the four: `copytree` yields a COPY, and the boundary is `child_env`'s `$HOME` redirect above |
| `scripts/check-page-types.py` | no two page types declare the same question and every type has one; every page tracked under `docs/explainers/` declares a hand-written type or is a line of `scripts/legacy-explainer-pages.txt`, never both, and none is a symbolic link; against the base, no new page is named `-brief-` and the list gains no line; no page there, legacy ones included, has the `<section>` of NEEDS YOU or of the agenda (known by tag and class) in its source, a comment or a script included: quote it as `&lt;section`; the open-row number `/goal-tree` draws is the one `/features` counts, links to it, and comes from that page's own function; a typed topic page declares one `subject` (`backlog #N` naming a row, `node:<slug>` naming a node, `PR #N` or `concept`), a walkthrough or legacy page declares none, and a page agrees with its tracked fragment; with `--built`, each `backlog #N` or `node:` subject's card on its home page links the page, no card links a page about another subject or a `PR #N` or `concept` page, and a drawn link to a page HEAD does not track is counted, not failed. It reads COMMITTED pages. ⚠ **CI runs it on a pull request without `--built`**, because CI builds no pages: whether a GENERATED page other than `/goal-tree` shows those two sections is checked only by hand, `--built <the served directory>`, and so is whether each row or node subject is linked back: build the pages FROM HEAD into a `mktemp -d` directory (never `~/explainers`, never `regen-pages.py`) and pass it as `--built` (the recipe is the script's `--built` usage line; backlog #475). ⚠ At 2026-12-13 HEAD tracks no typed topic page, so that run checks the subjects and links back over ZERO pages until one merges; the generator suites' fixtures are the real check until then. What it cannot read is an item of *Architecture review: read the pages* above (backlog #479; `--self-test`) |
| `scripts/check-plan-file-tags.py` | no document under `docs/` embeds code through a retired plan-mode tag. Retiring plan mode removed the ONLY reader of the `<!-- file: … -->` grammar, so "no plan embeds code" went from enforced to merely true — measured 2026-09-08 as 0 across 1,115 documents, and an empty corpus is **CANNOT RUN**, because a zero over nothing is not a finding. Prose ABOUT a tag (13 documents, all backticked) must keep passing; a bare substring test breaks every one of them, which `plan-mutation-retarget-r1` already paid for. ⚠ The fence rule is `extract`'s own, taken by RUNNING it: v1 reasoned about the parser instead, and its first live run flagged a committed review doc the parser had never seen (`--self-test`: 21 cases) |
| `.github/workflows/ci.yml` | `tsc --noEmit`, unit suite, `service_role` confinement, on Node 22 |
| `.github/workflows/schema-gates.yml` | ⟳ 2026-09-13: **the fifteen schema gates, in CI**, on a database built in a container by `scripts/ci/start-schema-db.sh` (27 migrations + 3 fixtures). ⟳ 2026-09-16 (backlog #137): **NO path filter — it runs on EVERY PR, so the check always reports and can therefore be REQUIRED.** A workflow-level `paths:` filter meant the context never appeared on a docs-only PR, and a required check that never reports leaves a PR *pending forever*; measured, the filter also protected nothing (median 110s beside a 516s `verify`, finishing first in all ten paired runs). ⚠ **Requiring the context is a repo SETTING and must land AFTER this** — the reverse order blocks every docs-only PR. Its `prod-drift` job is the only SCHEDULED gate — production drift is the one subject no push corresponds to. Runs `scripts/check-storage-independence.py`, which holds the fixture to its own claim: it parses with `ast` and derives its file set, because the `grep` it replaced survived 3 of 5 mutations |

---

## Session handoff — the three layers

*Moved verbatim from the always-loaded `docs/plugins.md` on 2026-10-31 to cut the text re-sent on every turn. The rule itself still stands there as one line; this is its full account. Edit the rule there and the account here — never restate the account back into the spine.* The RULE box stays in [`plugins.md`](plugins.md) → *Session Handoff*.

**⚠ `mattpocock:handoff` IS LOCALLY MODIFIED** — it saved to `mktemp`, three such files accumulated in
`$TMPDIR`, and **not one was ever read by a resuming session**. Why that happened, and what it cost the
resume that found it, is in [`process-rationale.md`](process-rationale.md) → *The handoff with no reader*.

⚠ A vendored edit is reverted by `npx skills@latest add mattpocock/skills`, so **it is the weakest of
three layers, not the mechanism:**

| Layer | Where | Survives a vendor update? | Fires |
|---|---|---|---|
| **1 — Authority** | the RULE box above [moved from `plugins.md`; "above" and "this file" mean `plugins.md`] (`CLAUDE.md` imports this file; instructions beat skills) | ✅ | every session, as context |
| **2 — Leading gate** | `scripts/check-handoff-path.py` + `.claude/hooks/enforce-handoff-path.sh` (PreToolUse on `Skill`) | ✅ | at `/handoff` invocation, **before** anything is written |
| 3 — Convenience | `.agents/skills/handoff/SKILL.md` | ❌ reverted | n/a |

**Layer 2's falsifier:** `.agents/skills/handoff/SKILL.md` stops naming `.remember/remember.md` →
`check-handoff-path.py` exits **1** and the hook **blocks the skill with the correct path in the
error**. Mutation-tested 2026-08-27: reverted → `rc=2` (blocked); restored → `rc=0`; an unrelated
skill under the same reversion → `rc=0`, no collateral block. `--self-test` covers 10 cases including
both near-misses (`.remember/handoff.md`, bare `remember.md`) and CANNOT-RUN on a missing or empty
file. Run `python3 scripts/check-handoff-path.py --self-test` after touching it.

⚠ **What layer 2 does NOT do, stated rather than hidden:** it guards the *instruction*, not the
outcome — it cannot observe where the file actually lands. The lagging check still has a job: **if a
resume ever finds a `handoff-XXXXXX.md` in `$TMPDIR`, something wrote one anyway.**

⛔ **Same layer-3 logic applies to a repaired plugin COMMAND: re-author it under
`.claude/commands/`, never patch the vendored copy** (`.claude/commands/clean_gone.md` is the
worked example). ⚠ That directory is a real git checkout whose `.gitignore` is a bare `*`, so
`git status` there answers "clean" about a file it cannot see — measured 2026-09-02, **backlog #86**.
