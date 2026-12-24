# Backlog #998, the owner stop inside the gate: redesign round 1 ruling (coordinator)

Both halves ran on head `179a36ab1`. Codex: NOT CONVERGED (one Major, one Minor). Claude: CONVERGED (one Minor, three
Nits). Neither showed a wrong exit code in a state that can occur today: every finding but two is about words, and
those two (CX1-1, CL1-4) are declined below.

```yaml
round: 1
fixes_nontrivial: true
subject: build-998-redesign
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX1-2, severity: Major, aim: deliverable, fix_induced: false, component: check-inventory, disposition: fixed, summary: "an answered ask with no recorded answer is told only to record it, though the answer may be over an earlier checkpoint"}
  - {id: CL1-1, severity: Minor, aim: deliverable, fix_induced: false, component: check-inventory, disposition: fixed, summary: "the same line cannot be followed when the owner chose neither bar"}
  - {id: CX1-1, severity: Minor, aim: deliverable, fix_induced: false, component: check-inventory, disposition: declined, summary: "max() names -9 as later than -10 when ten or more asks for the stop share a day"}
  - {id: CL1-2, severity: Low, aim: deliverable, fix_induced: false, component: check-inventory, disposition: fixed, summary: "the stream of four verdict lines and one use of max(was) are held by no case"}
  - {id: CL1-3, severity: Low, aim: deliverable, fix_induced: false, component: check-inventory, disposition: fixed, summary: "inventory.json's note says a re-fire is rc 3; it is rc 4 until an ask is open"}
  - {id: CL1-4, severity: Low, aim: deliverable, fix_induced: false, component: check-inventory, disposition: declined, summary: "a SystemExit raised while check-ask-store.py loads would pass main's net as exit 0"}
```

The three Nits read `Low`, the lowest word the round header takes.

| Finding | Ruling |
|---|---|
| CX1-2 and CL1-1 (found independently, one line) | **Accepted, one fix.** The two "answered" lines give the SAME remedy text, from one place: if that ask answers THIS checkpoint and chose a bar, record it exactly as answered; if not, ask again in a NEW ask; never edit the record to fit an old answer. The gate still does not read what an answer says. |
| CX1-1 | **Declined**, as CL2-3 was in round 2. It takes ten asks for one stop on one day. The exit code does not depend on it, only the name printed. A numeric sort is a rule with its own cases for a state nobody has seen. |
| CL1-2 | **Accepted** for the four streams and `max(was)`: extend existing cases rather than add new ones where possible. The `-10` pattern edit is left, with CX1-1. |
| CL1-3 | **Accepted.** One phrase in the note. |
| CL1-4 | **Declined.** `check-ask-store.py` exits only under its `__main__` guard, and other scripts import it. (⟳ 2026-12-23, round 3: this read "its own self-test imports it", which is false.) Catching `SystemExit` would guard against an edit nobody proposed. |

**Fixed in `162f3f985`** (CX1-2, CL1-1, CL1-2, CL1-3). The remedy is one text both lines print; the needs-you skill's
sentence on an answered stop was corrected to match. CL1-2: the six stream edits (the four named, plus the stop line and
the line naming what moved, which survived too) and `min(was)` were re-applied to the reviewed code, and all seven left
the old suite at 383/383. The extended `--render` and "different checkpoint" cases fail on them now. Cases stay 383;
mutations 193 -> 202, 9 new; every backlog #998 entry was killed by its named case on a copy beside a passing control.

Thrashing: not answerable at round 1 of a new design; no finding is fold-caused.

**Next:** the fold, then round 2 by ONE half (Codex, since the Major was its finding).

**Record note:** the Claude half has NO verdict file. The coordinator committed this ruling before running
`record-review-verdict.py`, which then refused (TREE MOVED). The Codex half's verdict covers the same head. The
coordinator also added the first line of the Claude review, `Reviewed head:`; the reviewer's text is unchanged.
