# check-plan-code small faults (backlog #1097, #1098, #1090): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: plan-code-1097
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: sweep growth manifest reading
    disposition: fixed
    summary: "check-sweep-growth.py reads each manifest itself before the shared loader does, so one nested too deep ends in CANNOT RUN without its name."
```

REVIEW GAP: codex — alternation

Claude alone read head `b6976ad7c`, whose code is that of `99a389ad1`, and converged with one Minor.

**CL3-1, fixed.** The reviewer's run ends in rc 2 and *Treat this as NOT RUN*: no pass and no traceback, only no manifest's name. `entry_problems` in `scripts/check-sweep-growth.py` now leaves a manifest nested too deep to the shared loader, which names it, as it already did for JSON that does not parse; its docstring no longer says the loader crashes on `[null]`. One case, red before the fix, and one mutation, which dies by that case.

An earlier commit of this ruling filed it as a backlog row. A finding may be filed only from the 4th round, so the row, never pushed, is withdrawn.

FOLD: coordinator — the finding names its exact fix (catch the error there too and correct the docstring); the case and the mutation show it, and nothing else is touched. Round 4 goes to Codex.

**What the reviewer ran that round 2 had not:** 25 mutations, each red through the case it names (20 of `check-plan-code.py`, 5 of `batch-ci.py`); about 30 malformed manifests, none a traceback or a pass; two real red job logs of 9112 lines and a line built from each of the 11017 entries, where every quoted line is dropped and no report line is.

**Not run by it:** the other 31 new or changed mutations of `check-plan-code.py` and the whole self-test of `batch-ci.py`. The author ran 53 mutations, all killed; the local gates run the suite and CI's sweep runs the mutations.

**The bet of round 2 held in its first half:** no Blocker, no Major, one Minor. It is not about a case or a mutation that claims more than it shows, so the second half failed.

**Thrashing or prose floor?** Neither: the one finding is older than this branch. Round 4 reads the fix only.
