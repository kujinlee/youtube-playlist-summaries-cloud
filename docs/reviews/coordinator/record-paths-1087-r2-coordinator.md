# Backlog #1087: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: record-paths-1087
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the names of the mutations
    disposition: fixed
    summary: "two mutations say the pin never matches or holds nothing, while every quoter of docs is still a holder"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — the finding names its fix: rename two mutations to the change they make; plus one expectation in the same manifest

**CX-1 is right.** Since round 1 every key inside a folder holds the quoters of `docs`, so reading a folder key as a file name loses only a target that quotes that
folder and never `docs`. Both names now say that. Their edits and their cases are unchanged, and those cases do test a target that quotes the folder alone.

**Found by the coordinator's own run, not by the review:** the mutation "a holder is any MENTION of the file" was not caught as its entry says. Its second
expected case, the real-tree pin of `docs/backlog.md`, no longer goes red, because the wider pin already holds every target that only mentions the file. That
expectation is removed. The fixture case written for this mistake still goes red.

**Run after the fold:** the three mutations, each caught by its named case; every anchor resolves once. Before it, 8 more touched mutations were caught.
No script changed in this round. Backlog #1090 is filed beside it, from pull request 809's red shard; it is not part of this change.

Not run: the whole sweep, Linux, and the self-test in the harness's staged copy.
