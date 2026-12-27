# Explain wave 3 Task 5: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-task5
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "the links step builds the page again, so a dead link on the first page alone is accepted"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "a world only partly built leaves its HOME"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: declined
    summary: "wave 2 passes over a busy or live port handed out by an injected finder, where it refused the first"
  - id: CL-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "same cause as CX-1, for the tray of the first page"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "a request that gets no answer is NOT MET, while the docstring reads as CANNOT RUN"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "the case on how the acceptance ends has no interrupted run and probes one port"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "same subject as CX-2"
```

FOLD: coordinator — every finding names its own fix; the change passes one page into three helpers, moves one line into a `try`, and adds their cases, mutations and counts

**CX-1 and CL-1.** `tray_seen`, `refresh_seen` and `links_seen` now take the page and do not build it themselves. The acceptance hands all three, and the words
step, the page the printed copy command led to. The links step is now last, because it alone puts other pages into the folder. The wave's own targets build
their page first and pass it in. Two cases use a generator that is wrong on its first build only, once in a link and once in the tray.

**CX-2 and CL-4.** `build_world` runs inside the `try`, which removes `world/home`. The caller's folder was found empty just before, so that path is the run's own.

**CX-3, declined.** Without an injected finder, wave 2 already took its port from `free_port`, which passes over both kinds of port. Only a case can inject a finder.
A port named with `--port` is refused as before, and a finder that never gives a free port ends in CANNOT RUN. This also answers the loosening finding on the same line.

**CL-2.** The docstring was changed, not the result. The server is part of what is judged, and waves 1 and 2 also read a missing answer as NOT MET. The exit code stays 1, the stricter reading.

**CL-3.** The case now has an interrupted run and probes the port of all four runs that start a server. With the removal of HOME moved out of `finally`, it fails (run by the coordinator).

**Run by the coordinator at the fold:** the suite passes (367); all ten mutations of the acceptance are killed, the three new ones and the re-anchored one among them; the tray, refresh, links and own-words targets
pass on real builds; one real acceptance in an empty folder is accepted, rc 0, and leaves no HOME. Not run: the older mutations, `--wave 3 --run`,
wave 2's real acceptance, the full gates before a push.

**The next round goes to Codex**, since the coordinator wrote this fold.
