# Round 1 — `comp-suite-s2` — coordinator — ⟳ NOT CONVERGED (both halves); 1 MEDIUM fixed, 5 LOW fixed, 4 LOW filed

```yaml
round: 1
fixes_nontrivial: true
subject: comp-suite-s2
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: check-goal-status, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-needs, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-needs, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-needs, disposition: filed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-needs, disposition: fixed}
  - {id: R1-CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-needs, disposition: fixed}
  - {id: R1-CL-L6, severity: Low, aim: deliverable, fix_induced: false, component: regen-pages, disposition: filed}
  - {id: R1-CL-L7, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-needs, disposition: filed}
  - {id: R1-CL-L8, severity: Low, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: R1-CL-L9, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-needs, disposition: filed}
```

Subject: branch `comp-suite-s2-needs`, plan `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` Tasks 4-6,
spec `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` §6.1. Both halves reviewed `0f992b6a`
(Codex: `docs/reviews/codex/comp-suite-s2-r1-codex.md`; Claude: `docs/reviews/claude/comp-suite-s2-r1-claude.md`,
verdict recorded by `scripts/record-review-verdict.py`). Filed in `c3fe36a4`; the fold is `f01cfd51` + `26b118e1`.
The canon functions (`consolidate`, `identity`, `_item`, `needs_from_asks` / `_ledger` / `_backlog`) are untouched.

## R1-CX-M1 — `parse_status` reads an alive word as a PREFIX — FIXED (as a class)

`**Status:** 🟠 needs-youish` parsed as `needs-you` (`words.startswith(w)`), so a different word landed in NEEDS YOU
as a `documents` decision with no problem. The same flaw held for the other alive word (`currently` → `current`); the
other three states take no word, so `ALIVE_WORDS` is the whole class.

- **Red first.** check-goal-status case `⛔ a word that only BEGINS with an alive word is refused …` over six words
  (`needs-youish`, `needs-yours`, `needs-you_x`, `currently`, `current-ish`, `current2`): got `needs-you` ×3,
  `current` ×3, want `None` ×6 — 53/54. goal-tree consumer case `⛔ comp-suite R1-CX-M1: 🟠 needs-youish is no NEEDS YOU
  item …`: got an item, want no item and one problem — 762/763.
- **Fix:** the word must be followed by neither a word character nor a hyphen (`re.match(re.escape(w) + r"(?![\w-])")`).
  An identity case keeps `needs-you.`, `needs-you: one`, `needs-you—x`, `current,`, `current — x` parsing. Green
  54/54, 763/763. On the real corpus `check-goal-status.py` is still OK (72 documents declare a state, 4 needs-you).
  The malformed `needs-youish` line now reaches `needs_from_documents`' existing problem path (its text names the wait).
- **Searched for the class:** `ALIVE_WORDS`' only other reader is `gen-goals-page._state_marks` (a key map, no match);
  `check-ask-store.answer_line` compares exactly. No other prefix match on a status word.
- **Mutation** `the alive word is matched as a PREFIX again …` — killed by hand on a copy by its named case (53/54,
  rc 1). Pin `scripts/check-goal-status.py` 18 -> 19.

## R1-CL-L1 — a snapshot with no `needs` key draws each group `nothing` under NOT KNOWN — FIXED

`needs_state` calls a key-absent snapshot not-read; `needs_groups` read unknown groups from `needs_not_read` only.
Red: `needs_lines({})` / `needs_html({})` — got `(2, False, 0)`, want `(2, True, 2)`. Fix: `unread = set(NEEDS_GROUPS)
if "needs" not in snap else groups_not_read(…)`. Green 764/764. Mutation `a snapshot with no needs key leaves the
groups KNOWN …` killed by its named case on a copy; pin `scripts/goal-tree.py` 713 -> 714.

## R1-CL-L2 — `answered_waits`' BOUND described the reverse of `consolidate` — FIXED (docstring)

`consolidate` never merges a row into an ask: an open ask naming a row is appended to the row's `also`, and the row
stays top-level, so a row an open ask references IS marked. The sentence now says so; the plan's Task 6 BOUND
describing the reverse is moot (no behaviour change).

## R1-CL-L4 — an unclosed-bold needs-you Status is silent — FIXED (the BOUND widened)

`needs_from_documents`' BOUND now names it: a line that does not match `STATUS_LINE` is ABSENT, not a problem. None
in the corpus (`^\*\*Status: .*needs[ _-]*you` over specs and plans: 0, 2026-12-09). Task 9's own reading covers it.

## R1-CL-L5 — the module header still said ONE list from THREE sources — FIXED

Header: two groups, four sources (the documents source listed), "ALL FOUR"; `needs_state`'s docstring "every source".

## R1-CL-L8 — the sweep-growth row's reason was inconsistent — FIXED

Re-priced with the fold to 73 s (gate: 72.2 s — goal-tree net +12 at 5.81 s, check-ask-store +2, check-goal-status
+3), the reason now per-mutation, not "the whole ~60 s suite" each.

## Filed (backlog candidates, drafted for landing): R1-CL-L3, L6, L7, L9

- **L3** — a failed ANSWERED-ask read widens to both groups NOT READ though every open ask was read (plan 6.5's design;
  conservative, not wrong).
- **L6** — a spec/plan Status edit does not mark `/goal-tree` stale (parity with `docs/backlog.md`; S1 r1's shape).
- **L7** — an empty read group is a bright `<h2>`: a judgement for the owner on the served page, not a defect.
- **L9** — the answered read's own problems are never exercised (the `aproblems` sever survives); a case with a stub
  or a dropped merge — more than a one-liner.

## Checks after the fold

`goal-tree.py --self-test` 764/764; `check-goal-status.py --self-test` 54/54; `check-ask-store.py --self-test`;
`check-selftest-counts.py --only` both edited scripts; the anchor resolve over all manifests; `check-sweep-growth.py
--base origin/master` OK (73 s allowance); `check-review-rounds`, `check-decision-scheme`, `check-docs`,
`check-ratchet-contract`, `check-review-recorded` — rc's in the fold's report.
