# Page titles and head declarations (backlog #958 and #959): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-958-compose-head
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: declaration-gates
    disposition: fixed
    summary: "the subject gate accepts a fragment with a second subject outside its head, which it refused before"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: title-round-trip
    disposition: declined
    summary: "a title of one non-breaking space becomes Brief on the next answer"
```

REVIEW GAP: claude — alternation

Codex ran all five suites (336/336, 346/346, 138/138, 88/88, 45/45) and compared the old and new readers over 72 generated
inputs and 301 real pages.

**CX-1: accepted, High.** Codex gave it BLOCKER. It is the round 1 defect at a third gate: round 1's fold made the two
gates over committed PAGES refuse a declaration no reader sees, and the gate over committed FRAGMENTS was not in the
ruling's list. It is not caused by the fold; it was there before it. The composer refuses such a fragment, so no page can
be built from one.

**CX-2: declined.** Round 1's ruling asked for the decoded emptiness test, and a page titled with nothing visible is better
named Brief. The claim in the brief was wider than the ruling.

**What the fold must do.**

1. `subject_problems` in `check-page-types.py` refuses a fragment for which `page_markup.unread_declaration(fragment,
   fragment)` answers. It calls that rule and does not restate it. The case covers all four names, a second `historical`
   included.
2. The same question for EVERY caller, once and for all: list each call of `subject`, `page_type`, `walks`, `historical`
   and `subject_pages` in `scripts/`, and for each one say whether a page with an unread declaration can reach it without
   passing one of the gates. The list goes in the report, not in the code. A caller that is a gate and lost a refusal is
   fixed the same way; a caller that only displays stays as it is.
3. `subject_pages`' docstring promises a note for a second or invalid subject in the body. Make the sentence true to the
   code.
