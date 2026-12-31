# Small defects 1131, 1132, 1135: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: small-defects-1131
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: whose page the home folder holds
    disposition: fixed
    summary: "The home folder typed in other capitals is not known as that folder, so one project replaces the page of another without a word."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "The page still says that one project's page replaces another's; the second build is refused now."
```

REVIEW GAP: codex — alternation

Claude on 3e78f835f: NOT CONVERGED. Neither finding comes from round 2's repair: `in_home_folder` is as the first build (85372ddf9) wrote it, and the text of CL3-2 is older than this branch.

**CL3-1, fixed** (a5464fbf6). One rule, `_same_page`, asks the file system whether two paths are one page. `in_home_folder` uses it, and so does the older check that keeps a direct run off the served page where a page runner is registered (backlog #610): it had the same gap. That second use refuses more than before, never less. The reviewer's trial was run again on this Mac's own disk, on old and new code: old, the page of the other project replaced four times out of four, each rc 0; new, rc 2 each time. The case plays a disk that ignores capitals, so it means the same on CI's Linux.

**CL3-2, fixed** (a5464fbf6): the sentence says that the second build is refused.

**Bound.** A page file that does not exist yet is known by its folder and its exact name: the first build of `~/explainers/Goal-Tree.html` takes no lock.
