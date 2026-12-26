# Full sweep started at night (backlog #1070): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: sweep-on-time
halves:
  codex: gap
  claude: ran
findings:
  - id: CL-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: prose
    disposition: fixed
    summary: "the bound on when a red sweep is seen still counted 3.75 h of sweep: it is about 42 h, not 38 h"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: prose
    disposition: fixed
    summary: "two comments still derived their text from the schedule"
```

REVIEW GAP: codex — alternation

FOLD: coordinator — comments, one figure in prose and one explanatory string; no logic changes.

**Converged.** The reviewer covered what round 2 left open: 33 mutations went red through the case each names, no ordinary list of runs gives
CANNOT RUN, and the job conditions hold for each pair of event and ref it worked out.

**The round 1 ruling was wrong on one point.** It said the "~38 h" bound still holds. Its last term was the sweep's length in November. With 6 to 8 h
of sweep the sum is 40 to 42 h, and the bound is now written as ~42 h.

**Not established by any round:** the fallback's token really starting a run on GitHub. The first night shows it; until a green sweep of master
appears, the SessionStart line reports the sweep as stale after 36 h.
