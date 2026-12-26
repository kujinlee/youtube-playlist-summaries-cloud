# Four small tool fixes (backlog #938, #893, #927, #928): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-tool-lows-1224
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Medium
    aim: deliverable
    fix_induced: true
    component: listing-record
    disposition: fixed
    summary: "an object that answers a different descriptor when asked twice is recorded as another directory"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: true
    component: listing-record
    disposition: declined
    summary: "a world built through another letter case of its own path has its descriptor listings counted as foreign"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: listing-record
    disposition: declined
    summary: "the hook imports fcntl before the program does, so the program can see it loaded"
```

REVIEW GAP: claude — alternation

The Codex half ran all six suites green (355/355, 46/46, 450/450, 110/110, 573/573, 307/307).

**CX-1: Medium, accepted, fix-caused.** Codex gave it BLOCKER. The defect is real: the hook asks the object again, and a
second answer need not be the first. It is not Blocking because no ordinary program lists a directory through such an
object, and a program that means to deceive the record can already write any line to the audit log (`_event` says so).
The fix is smaller than the code it replaces, so it is made.

**CX-2: Low, declined.** It is wrong in the safe and loud direction: a directory inside the world is reported as foreign.
It needs a caller that spells an existing parent folder in another letter case. No caller here does; the links that do
occur (`/tmp`, `/var`) were tested by Codex and pass. The bound is written down (point 2).

**CX-3: Low, declined.** The hook has always imported `json`, `os` and `sys` before the program, and a stand-in for any
of them runs at the same moment. `fcntl` adds one name to that list and no new kind of effect. The bound is written down.

**What the fold must do.**

1. The hook never asks an object a second time. A descriptor is resolved only when the value is an int, by its own
   integer value and not by a method that a subclass can replace; anything else that is no path and not None counts as
   foreign. First measure, on Python 3.12 and 3.14, what the listing event carries for an object with `__index__` and for
   one with `__fspath__`. If the event carries the original path object, the same double question exists there: say so in
   the report, and solve it only if `pathlib.Path` listings inside the world stay inside; otherwise state it as a bound.
2. Two bounds in the `read_audit` docstring, one sentence each: CX-2's and CX-3's.

Nothing else changes.

**Loosening.** Seven answers call the silent-listener case weaker because it no longer measures seconds. That is round 1's
ruling (CL-1, and the declined bare sleep): the old case went red on a slow machine and stayed green on a stop request
that waited three times its deadline. `0a0b5f014d42` is the same trade for the escaped descendant, whose limit is now
asserted by what is returned. `b6e291fe7751` is what backlog #893 asks for: a listing is a new event, so its line must be
accepted. All are intended.

**Not verified by this half, owed by round 3 (Claude):** the hook's exit under a refused kill; every reader of a record
with no exit code; the listing hook under threads, signals, generators and fork; the other readers of the audit log;
two breaks per case; the mutation entries; the comments.
