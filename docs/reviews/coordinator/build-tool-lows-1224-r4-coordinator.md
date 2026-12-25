# Four small tool fixes (backlog #938, #893, #927, #928): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: build-tool-lows-1224
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: listing-record
    disposition: filed
    summary: "a thread that changes the working directory while another lists '.' can have an outside listing recorded as inside; filed as backlog #1061"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: true
    component: listing-record
    disposition: filed
    summary: "the exact-type test compares with ==, so a class whose metaclass raises in __eq__ gets that error from its listing; filed as backlog #1061"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: listing-record
    disposition: filed
    summary: "the advice to pass str(x) is wrong for a bytes or int subclass; filed as backlog #1061"
```

REVIEW GAP: claude — alternation

This is the fourth bug hunt, so the round cap applies: findings are filed unless one is Blocking. Codex called CX-1 a
BLOCKER, CX-2 a MAJOR and CX-3 a MINOR, and ran the suites green on 3.12 and 3.14.

**CX-1 is real and not Blocking.** Master records no listing at all, so the check refuses nothing today that this change
lets pass: every listing it now catches is a gain, and this one stays missed. It needs a program that changes its working
directory in one thread while it lists `.` in another. An `open` of a relative path is made absolute in the hook too, so
from reading it has the same gap; nobody ran that. What is wrong now is the text: the bound is not written down.

**CX-2 and CX-3 were caused by the redesign itself.** CX-2 needs a class whose metaclass overrides `==` and raises.
Codex measured that comparing with `is` keeps the answers. CX-3 is one sentence of a docstring.

**The design's fifth stop condition is observed:** "a second consecutive round with a finding caused by that round's own
fix in this component". The design says that the next step is then the owner's and not another fold. So nothing is folded,
and the listing record (backlog #893) does not land until the owner has chosen. The coordinator recommends landing it
with backlog #1061 open. The other three rows (backlog #938, #927, #928) held and do not wait for that answer.

**The bet lost.** It said nothing above Low and no stop condition observed; there is one Medium, and one was.

**Not checked by this half:** the Linux branch (backlog #1058), as before.
