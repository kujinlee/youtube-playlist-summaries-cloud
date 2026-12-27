# Backlog #1065: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: home-path-1065
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: check-plan-code
    disposition: declined
    summary: "An entry with an empty edits list gets --anchors' all-clear although nothing was checked for it. Inherited: the same at 83b28716e."
```

REVIEW GAP: claude — alternation

Codex read 2962893ac. It repeated the inputs of all four round 1 findings and found each one gone, ran the self-test unmodified (753 of 753), and saw each of the five new mutations fail its named cases.

Its one finding is declined for this branch, on three grounds. It is inherited: the reviewer saw the same answer at 83b28716e, before this work. It is a different rule: this branch makes `--anchors` refuse home paths, and an empty entry has no text that could hold one. And it lets nothing through: `run_mutations` applies no edit for such an entry, so the suite stays green and the entry is reported SURVIVED, which is red (read in the code by the coordinator, NOT RUN). The better repair is one shape check in `load_manifests`, which also crashes on several malformed shapes; that is backlog #1098, its own change with its own review.

The bet of this round is half lost: it said no finding above Minor, and this one is graded Major; it also said none caused by the fold, and that held.

No code changes after this round. The loop is not closed: a full-loop change needs two rounds in a row without non-trivial fixes, and round 1's were non-trivial. Round 3 goes to Claude, on the same code. The reviewer reports that some of its first setup and read-only commands ran with the real HOME; it reports no write there.
