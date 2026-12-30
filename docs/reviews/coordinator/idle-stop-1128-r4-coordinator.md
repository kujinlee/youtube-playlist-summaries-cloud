# Backlog #1128, the Stop hook keeps time for the heartbeats: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: idle-stop-1128
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the heartbeat scan
    disposition: declined
    summary: "A not-found error during the scan is read as a folder that does not exist."
  - id: CX4-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: docs/backlog.md
    disposition: filed
    summary: "Row 848 says that the refusal never recommends --from-ledger; since this change it does."
```

REVIEW GAP: claude — alternation

Codex alone, on the constant remedy that the architecture review gave. No Blocker. From the 4th hunt a finding is filed unless it is a Blocker, so the loop ends here and no code changes after this round.

**CX4-1, declined.** The review made `os.scandir` raise the error with a mock, over a folder that exists. In the real scan three places can raise it. Opening the folder: the folder is not there. An entry that vanished before `is_file`: Python's `DirEntry.is_file` does not raise for it; it answers from the listing (tried here on macOS: True for a file already deleted), or False where it has to look, and the later read of that file covers nothing. Reading the next entry: the system may answer so when the folder itself was removed during the scan (known behaviour of Linux, not tried here). So this error means that the folder is gone, and the docstring's sentence (a missing folder is no cover) is the right answer. The error direction is also the safe one: no cover refuses the stop. No state was shown in which the folder is there and the scan ends so.

**CX4-2, filed.** True. Row 848 is changed in the same pull request as the tick of row 1128, after master is merged in, because that file is being changed on another branch now.

**Thrashing: NO.** The one finding that the last repair caused is a sentence in another document; the refusal's text has none for the first time.

**Also filed from the architecture review,** option (c'): on a ledger problem the watchdog also prints the by-name command for the builders that it did read. It gets a backlog row of its own in the same pull request.

**Loosening.** Not a loosening: five answers, agreed.
