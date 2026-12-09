# Round 1 — `comp-suite-plan` — coordinator — ⟳ NOT CONVERGED (both halves); 15 fixed, 2 rejected

```yaml
round: 1
fixes_nontrivial: true
subject: comp-suite-plan
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: approval-reader, disposition: fixed}
  - {id: R1-CX-H2, severity: High, aim: deliverable, fix_induced: false, component: approval-client, disposition: fixed}
  - {id: R1-CX-H3, severity: High, aim: deliverable, fix_induced: false, component: page-registry, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: approval-reader, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: needs-reader, disposition: fixed}
  - {id: R1-CL-H1, severity: High, aim: deliverable, fix_induced: false, component: walkthrough-typing, disposition: fixed}
  - {id: R1-CL-H2, severity: High, aim: deliverable, fix_induced: false, component: answered-asks, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: approval-client, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: approval-client, disposition: fixed}
  - {id: R1-CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: composer, disposition: rejected}
  - {id: R1-CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: composer, disposition: fixed}
  - {id: R1-CL-M5, severity: Medium, aim: deliverable, fix_induced: false, component: approval-reader, disposition: fixed}
  - {id: R1-CL-M6, severity: Medium, aim: deliverable, fix_induced: false, component: composer, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: needs-reader, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: walkthrough-typing, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: approval-reader, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: regen-pages, disposition: rejected}
```

Subject: `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` at `0b0fe123` (reviewed); the fold is the
commit after it. It implements the APPROVED spec `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`;
the owner's answers are not reopened.

- Codex half: `docs/reviews/codex/comp-suite-plan-r1-codex.md` — 3 HIGH, 2 MEDIUM. NOT CONVERGED.
- Claude half: `docs/reviews/claude/comp-suite-plan-r1-claude.md` — 2 HIGH, 6 MEDIUM, 4 LOW. NOT CONVERGED.

Each finding was checked against the code before folding; each proposed fix was treated as a hypothesis.

| Id | Finding | Verified against | Disposition — where fixed |
|---|---|---|---|
| R1-CX-H1 | 9.4's negated input cannot match `APPROVAL`, so the `not` mutation survives | `not APPROVED by the owner yet` has no date; `APPROVAL` requires `\d{4}-\d{2}-\d{2}` after `owner ` | **Fixed.** 9.4 now drives dated inputs (`not`, `never`, `not yet` + `APPROVED by the owner 2026-12-03`) beside a positive control in one case; the wrong sentence claiming the input matches is deleted |
| R1-CX-H2 | the client disables buttons after the verdict arrives; a click before it, or a redraw after, still POSTs | `DECISION_JS`'s `send` POSTs to `/questions` when `LIVE`; `offer`/Other redraw `.ex-pick` boxes | **Fixed** at the send boundary: marker `/*EX-WALK-GATE*/` in `send`, replaced by `WALK_GATE_JS` for a typed walkthrough only (empty otherwise — bytes unchanged, 8.8). Sends only on `open`/`unread`; undefined says "checking". Cases 9.14–9.16 in brief-compose's `page()` harness (it records `posts`), 2 mutations |
| R1-CX-H3 | `walks` was given "same rules" as `page_type`, which would reject every path | Task 7's interface text | **Fixed.** `walks` has its own rules (one declaration; relative, no `..`/`.`/backslash/NUL, ends `.md`); positive and negative cases; 1 mutation |
| R1-CX-M1 | an unreadable Status (`**Status: APPROVED …`) would answer `open` | `STATUS_LINE` needs `**Status:**`; the 12-02 wave-2 spec opens `**Status: APPROVED` → `parse_status` gives no state | **Fixed.** `approval_verdict` step 3: no state (malformed or absent) → `unread <path>: Status not readable (…)`. Case 9.10 at three values with the real form; 1 mutation |
| R1-CX-M2 | Task 4 silently drops a document whose Status cannot be parsed | `living_documents` gives `state None, why …` for 68 of 215 at `0b0fe123` | **Fixed, narrowed:** a malformed Status matching `NEEDS_WORDS` makes the documents source NOT READ; measured 0 of the 68 mention needs-you, so the rest are a stated BOUND. A `ValueError` from `living_documents` is caught into `errors["documents"]` |
| R1-CL-H1 | Task 10 types 4 walkthroughs, leaving 3 approved ones inviting answers | 8 `**Status: ` specs; marketplace, wave-1, wave-2, concurrency approved with walkthroughs; 11-23 approved in other words | **Fixed.** Task 10 types 7 pages and normalises 5 Status paragraphs (wave-1 reordered; 11-23 gains the sentence); Step 1 re-measures and STOPs on a stale list. Task 11's legacy count 80 → 77 |
| R1-CL-H2 | `answered_but_waiting` had no input, no call site, no NOT READ | `read_asks` → `_judge_asks` skips answered asks (`if answered(text): continue`) | **Fixed.** `check-ask-store.read_answered_asks` (`_judge_asks` with `want="answered"`); pure `answered_waits`; new `item["answered_by"]` key (never `flag`, which `needs_from_backlog` writes); called after `consolidate` inside a `try`, errors → `errors["asks"]`. Cases 6.1–6.6, 4 mutations |
| R1-CL-M1 | 9.8's harness cannot see the banner or buttons | `_run_reload_js` stubs `querySelectorAll` → `[]`, every non-`/_stale` fetch → `'r1'` | **Fixed.** New stub `_run_approval_js` with `disabled` buttons, a banner host and a verdict fetch; 9.8c negative control (approval block cut → assertions false) |
| R1-CL-M2 | disabling once does not stop a redraw from re-enabling a send | as R1-CX-H2 | **Fixed** by the same send gate; disabling is now cosmetic only |
| R1-CL-M3 | `--out` lets a new untyped page compose, against Q4-A | the generators' self-tests compose with `--out` to fresh temp paths; `ask_answerer.compose_with_brief_compose` passes `--out`; the delivery loop composes hand-written pages without `--out` | **Rejected** (the proposed "no file at the path" rule refuses every generator). Replaced by a BOUND traced to Q4-A's *hand-written* page: Task 11 catches a tracked untyped new page; a page outside the repository is not caught |
| R1-CL-M4 | which repository `walks` resolves against is unstated | server `REPO = SCRIPTS.parent`; composer reads cwd; served roots can be `<project>/docs/explainers` | **Fixed.** `page_markup.walk_repo(root, fallback)`; server `walk_repo(ROOT, REPO)`, composer `walk_repo(<served root>, cwd)`. Cases 8.11, 9.12; 2 mutations |
| R1-CL-M5 | a second negation regex beside goal-tree's `NEGATED` | `goal-tree.py:1687` `NEGATED` | **Fixed.** Task 4 moves `NEGATED` into `check-goal-status.py` (goal-tree aliases it; case 4.10 asserts identity; its mutation entry moves manifests); `approval` consumes it. S3's Task 9 starts after S2 merges |
| R1-CL-M6 | meta written once or twice left to the implementer | `compose` keeps the fragment text before the first `</style>` as the head | **Fixed.** `compose` writes no meta; the fragment is the one writer. Case 8.12 (two declarations refused); the mutation reworded to "compose adds a meta of its own" |
| R1-CL-L1 | Task 4's item text and count were stale | 215 documents at `0b0fe123` | **Fixed.** Item text is the first `# ` heading (160 chars, file-name fallback), case 4.9; the count is not copied into any task |
| R1-CL-L2 | Task 10's rewrite leaves an unmatched `**` | the marketplace paragraph closes its bold at `implemented.**` | **Fixed.** Step 2 gives whole lines, removes the closing `**`; FAILS IF on an odd `**` count |
| R1-CL-L3 | `approval()` ignores the parsed state | an obsolete spec may still carry the sentence | **Fixed.** Verdict `obsolete <path>` closes the cards with its own banner; case 9.11 at two values; 1 mutation |
| R1-CL-L4 | Task 3's case reads source text | Task 3 Step 1 | **Rejected** (reviewer marked it optional). The case asserts `PAGE_SOURCES["goals"]`'s value in its own suite; the source read of `gen-goals-page.py` is the provenance half (the paths watched are the ones the generator opens), which an import cannot give |

**Mutation arithmetic after the fold:** `goal-tree.py` 702 → 705 (Task 4: −1 moved, +4) → 709 (Task 5) → 712
(Task 6); `check-goal-status.py` 16 → 17 (Task 4) → 19 (Task 9); `check-ask-store.py` 54 → 55 (Task 6);
`page_markup.py` 87 → 92 (Task 7, 5); `brief-compose.py` 150 → 155 (Task 8, 5) → 157 (Task 9, 2);
`explainer-serve.py` 257 → 265 (Task 9, 8); `regen-pages.py` 68 → 69 (Task 3).

**`fixes_nontrivial: true`** — the send gate is a new mechanism in a shared composer, `walks` gained a rule set,
and Task 6 gained a reader and a call site; none is a wording change.

Next: round 2, ONE half by alternation (Codex), against this fold.

**Verdict: ⟳ NOT CONVERGED** — round 2 follows.
