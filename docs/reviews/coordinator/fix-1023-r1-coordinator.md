# Backlog #1023 and #1027: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1023
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: server-lifeline
    disposition: fixed
    summary: "a killed suite still leaves the fetch cases' stand-in servers and the shipped server alive; the commit claims that no server is left"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: true
    component: world-refusal
    disposition: fixed
    summary: "two case names say nothing is made, and a mkdir whose error is swallowed stays green"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: server-lifeline
    disposition: fixed
    summary: "the Lifeline.end docstring says every holder is gone; end of file proves only that they closed the socket (also CX-1)"
```

Both halves: NOT CONVERGED. The first Codex run did not run the suite and was discarded; its output was read all the same.
Its MAJOR (the shipped server has no lifeline) was shown on a model only, and CL-1 measures it on the real case. Its third
point (a later unrelated child that inherits the socket keeps `end` False) is declined: the Claude half read that no
self-test start passes the descriptor to anything but the daemon, and an answer of False is the safe one.

Codex's run saw no survivor after SIGTERM and SIGKILL at about 100 s; the Claude half killed at the first, second and ninth
server and saw them. The finding with a measured leftover stands.

Rulings:

- CL-1: ONE lifeline for the whole suite, handed to every stand-in server start by the one place that starts them, so a new
  case gets it without asking. A case that cuts its own lifeline keeps its own. A case kills a child suite while a `fetch`
  stand-in runs and reads the server gone; its mutation removes the suite-wide default. The shipped server takes no
  lifeline without a production change: that is stated as a BOUND beside the class, and the row and the commit say
  "stand-in servers", never "no server".
- CL-2: the case names drop what they no longer check, and the comment says that a swallowed error is not seen.
- CL-3: the docstring says what end of file proves.
