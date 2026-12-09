# Round 2 — `comp-suite-plan` — coordinator — ⟳ NOT CONVERGED (Codex half); 4 fixed, 0 rejected, 1 found by the coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: comp-suite-plan
halves:
  codex: ran
  claude: alternation
findings:
  - {id: R2-CX-H1, severity: High, aim: deliverable, fix_induced: true, component: composer, disposition: fixed}
  - {id: R2-CX-H2, severity: High, aim: deliverable, fix_induced: true, component: answered-asks, disposition: fixed}
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: approval-client, disposition: fixed}
  - {id: R2-CX-M2, severity: Medium, aim: deliverable, fix_induced: true, component: answered-asks, disposition: fixed}
  - {id: R2-CO-1, severity: Medium, aim: deliverable, fix_induced: false, component: composer, disposition: fixed}
```

REVIEW GAP: claude — alternation

Subject: `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` at `3afcc93f` (reviewed, the round-1 fold);
the round-2 fold is the commit after it. It implements the APPROVED spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`; the owner's answers are not reopened.

- Codex half: `docs/reviews/codex/comp-suite-plan-r2-codex.md` — 2 HIGH, 2 MEDIUM. NOT CONVERGED.
- Claude half: not run this round (alternation, `docs/review-method.md` → *Round topology*); round 3 is Claude's.

Each finding was checked against the code before folding; each proposed fix was treated as a hypothesis.
`fix_induced: true` for the four Codex findings: each lands in text the round-1 fold wrote (the `--out` BOUND, the
Task 6 call site, cases 9.14–9.16, the `answered_waits` interface). Two consecutive rounds whose findings come from
the previous round's fix, in ONE component, is the Phase 6 arming condition; round 1's findings were not
fix-induced, so this is the FIRST such round, not thrashing. Round 3 decides it: a fix-induced finding there in
`composer` or `answered-asks` arms Phase 6.

## R2-CX-H1 — round 1's rejection of R1-CL-M3 was WRONG

The spec's words, §5 (*DECIDED, owned by the Q4-A work*): *"A new hand-written page is given its type when it is
composed, and nothing else the composer does today changes. FAILS IF a new page is composed with no type, or the
composer's own suite or any generator's composed page changes otherwise."* §5's BOUND list (*"Each of these is read
at the architecture review, not gated"*) names three items, none of them this one. So the clause is gated, and
round 1's disposition — re-label the `--out` hole a "BOUND traced to Q4-A" — downgraded a DECIDED property to an
accepted hole. Its argument (Q4-A is about *hand-written* pages, and the delivery loop composes those without
`--out`) describes the usual channel, not a property: nothing stopped a hand-written page from being composed
with `--out` outside the repository, and the spec's FAILS IF is then observed. Two independent reviewers flagged it
(R1-CL-M3, R2-CX-H1).

What round 1 got right and stays: the REVIEWER'S RULE (refuse an untyped `--out` when no file exists at the path)
refuses every generator, since each generator's self-test composes into a fresh temporary path. Re-verified at
`3afcc93f`: `gen-backlog-page.py` (`--slug backlog-table … --out`), `gen-features-page.py`, `gen-goals-page.py`,
`goal-tree.py` (the composer `cmd`, `--out <private> --exclude <served>`), `ask_answerer.compose_with_brief_compose`
(`--slug ask … --out`) — all `--out`, all untyped. A path rule (e.g. "refuse when `--out` lands in
`docs/explainers/`") was considered and rejected: it catches only in-repository pages, which Task 11's 11.3
already fails, and leaves exactly Codex's case (outside the repository) open.

**Fixed:** the distinction is made by the CALLER, explicitly — `--untyped {generator,recompose}`, valid only with
`--out` and only with an untyped fragment. The four generators pass `generator`; `ask_answerer` (which recomposes an
existing page) passes `recompose`. No composed byte changes (8.8); the composer's suite gains an argv token on its
untyped `--out` calls, read as part of "given its type" (the caller declares what it composes). New cases: 8.13 (an
untyped fragment with `--out` outside any repository and no flag → exit 2; with `--untyped recompose` → composes —
RED against the round-1 draft) and 8.14 (`--untyped` without `--out`, with a typed fragment, or an unknown value →
exit 2). Mutations +2 (`--out` alone admits untyped → 8.13; `--untyped` honoured without `--out` → 8.14). A caller
that misses the flag is red at once in `regen-pages.py --self-test` and `ask_answerer.py`'s end-to-end case. The
residue is stated in Task 8: a hand-written compose that writes `--untyped generator` itself passes (a declared
lie in its own command; Task 11 still fails it if committed). Global constraints and the self-review's decision 3
reworded to match (the latter said "there is no flag", meaning `--type`).

## Table

| Id | Finding | Verified against | Disposition — where fixed |
|---|---|---|---|
| R2-CX-H1 | the `--out` exemption leaves the approved compose-time requirement unenforced | spec §5 *owned by the Q4-A work* (quoted above); §5 BOUND list; the five `--out` callers | **Fixed** — above. Task 8 *Decisions*, Files, 8.8, 8.13, 8.14, Steps 2/3/5; pin `brief-compose.py` 150 → **157** (Task 8, 7) → **159** (Task 9, 2) |
| R2-CX-H2 | the answered-ask error path appends to a key that normally does not exist | `goal-tree.py`, the NEEDS YOU assembly: `if problems: errors["asks"] = "; ".join(problems) + " — NOT READ"` — the only writer of the key, so it is absent when the open read is clean | **Fixed.** Task 6 call site: `extra` collected, then `errors["asks"]` MERGED (`errors.get`, the prior suffix stripped, one `— NOT READ`). 6.5 split: (a) clean open read + raising answered read → completes, `asks:` line present (RED against the append); (b) both fail → one line, both messages. Mutation +1 (prior message overwritten → 6.5(b)) |
| R2-CX-M1 | 9.14–9.16 cannot drive the specified harness | `brief-compose.py` suite `_harness`: `page(protocol, kids, store, status, tray)` runs `src` read from `process.argv[2]` (the raw `DECISION_JS`) in `vm.runInNewContext(src, ctx)`; `ctx` is not returned; returns `{posts, body, boxes, labels, click}` | **Fixed.** Task 9 states the harness change: `page` takes an optional `script`, returns `verdict: v => { ctx.exApproval = v; }`; the Python side extracts the ONE `<script>` whose text starts with `DECISION_JS` up to the marker (the page holds it as `<script>{DECISION_JS}</script>`, `compose`), zero or two → the case fails. New 9.17 negative control (gate text removed → the pre-verdict click POSTs). Mutation expectations: the inverted `'open'` test now names 9.14 AND 9.15 |
| R2-CX-M2 | answer text can make the declared identity ambiguous | `check-ask-store._judge_asks`: `"body": "\n".join(lines[1:])` (answer included); `goal-tree.identity`: `None` unless exactly one token | **Fixed.** `read_answered_asks` dicts gain `asked` (body before the answer line); `answered` refactored onto `answer_line(text)`, ONE boundary rule. `answered_waits` reads `identity(question + "\n" + asked)`. Cases 6.6b (`asked` cut, fenced `## Answer` not the boundary) and 6.7 (answer naming row 6 leaves row 5 marked — RED against `body`). Mutations +2 (6.6b, 6.7). Pins: `check-ask-store.py` 54 → **56**, `goal-tree.py` 709 → **714** |
| R2-CO-1 | the untyped refusal (no `--out`) reds `check-explain-wave1.py` | `check-explain-wave1.FIRST_FRAGMENT` (no `page-type`), composed with NO `--out` by Target 16 (`fetch_page_root`) and by the acceptance script it writes (`run("scripts/brief-compose.py", "--content", "first-fragment.html", …)`) | **Fixed.** Task 8 Files: `FIRST_FRAGMENT` gains the `topic` meta; both readers find the page by the suffix `first-page.html`, which `<date>-topic-first-page.html` keeps. Step 3 runs that suite. Found by the coordinator while verifying H1 |

**Mutation arithmetic after the fold:** `goal-tree.py` 702 → 705 (Task 4) → 709 (Task 5) → **714** (Task 6, 5);
`check-goal-status.py` 16 → 17 (Task 4) → 19 (Task 9); `check-ask-store.py` 54 → **56** (Task 6, 2);
`page_markup.py` 87 → 92 (Task 7); `brief-compose.py` 150 → **157** (Task 8, 7) → **159** (Task 9, 2);
`explainer-serve.py` 257 → 265 (Task 9); `regen-pages.py` 68 → 69 (Task 3). Task 8 also edits five other manifested
scripts (`goal-tree.py`, three generators, `ask_answerer.py`) without adding mutations: their pins do not move,
and Step 3 runs the anchor resolve over all manifests.

**`fixes_nontrivial: true`** — a new composer flag with five call sites, a merged error path, a harness extension
and a new answer-boundary function; none is a wording change.

Next: round 3, ONE half by alternation (Claude), against this fold. Round 4+ files findings unless a BLOCKER
(`docs/review-method.md` §0 Q4c).

**Verdict: ⟳ NOT CONVERGED** — round 3 follows.
