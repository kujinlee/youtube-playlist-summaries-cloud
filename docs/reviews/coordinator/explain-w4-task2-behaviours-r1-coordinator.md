# Explain wave 4, Task 2: ruling on the behaviours review (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: explain-w4-task2-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: declined
    summary: "No new row holds that another spelling of the served path, or a link to it, is refused."
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "The server row passes with goal-tree absent from SERVED_ROOT_PAGES, since resolve_page reads the page root today."
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "The page's fragment is ignored by no line of .gitignore, though the page itself is."
  - id: CX-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "No row starts from a project whose own page root does not exist yet."
  - id: CX-5
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "The other modes, --out alone and --print-out beside other flags are named by no row."
  - id: CX-6
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "The states of the registration file, and whether a preview or the runner reads it, are not fixed."
  - id: CX-7
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "Four mutation entries of backlog #610 and their fixture depend on DEFAULT_OUT and are not in the steps."
  - id: CX-8
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "A row says it holds today, which is so only where the page root is the home folder."
  - id: CX-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: declined
    summary: "The old copy of the page would stay under the home folder and could still be served."
```

REVIEW GAP: claude — the plan's footer asks one Codex review of the list of behaviours; the code itself gets both halves in round 1

**CX-1, declined as already held.** The two cases of backlog #610 r1 (`the served page spelled another way`) run both spellings, and Task 2 keeps them. The plan now names them where it states what the guard asks.

**CX-2, fixed.** The row asks `generated_page`, the failure marker and `/_stale` too, and says why the page's address alone shows nothing.

**CX-3, fixed.** Confirmed in the main checkout: `git status` lists `docs/explainers/goal-tree.fragment.html` as untracked. The line of `.gitignore` is part of the task. No case: the file is not one a suite of the shipped scripts can read in a new project.

**CX-4, fixed.** Confirmed in the code: `served_root` returns the project's own missing `docs/explainers`, and `_replace_into` of `goal-tree.py` makes no folder. This is the first command of a new project, so it is the most useful finding of the nine.

**CX-5, fixed** by three rows, and one row widened to seven modes. `--print-out` is used alone, as `--agenda` is, which settles its order against every other flag in one rule.

**CX-6, fixed.** The registration is read last, only by a run that would write the served page outside the runner. Three file states are added to the malformed row. An unreadable file is not: `register_pages` refuses it in the same branch as text that is not JSON. The tables `register_pages` fills belong to the server's module; `goal-tree.py` runs no server, so nothing reads them.

**CX-7, fixed.** The step names the four entries, and three more whose case may use `goal-tree` as the page outside the page root.

**CX-8, fixed** in the row. The two other remarks of this point are CX-2, and the runner fixture's snapshot, which the case of backlog #610 it extends already has.

**CX-9, declined.** On this machine `~/explainers` is a link to `docs/explainers`, so the page stays the same file. No other project has a goal tree page yet. The sentence of `docs/goal-tree-answers.json` that names the old home is found by the task's own search step.

The estimate of new entries for `goal-tree.json` rises from 6 to 8; the plan's price table keeps its first estimate.

The reviewed list is the plan's, before any code. The plan is corrected in the commit that carries this ruling, and the task is built from the corrected list.
