# Delete hook, the session's own scratch folder (backlog #1051): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1051-scratch-delete
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: find-exemption
    disposition: fixed
    summary: "a scratch find whose output goes to a file is exempt, and the shell empties that file wherever it is"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: find-exemption
    disposition: fixed
    summary: "a find over the backup folder and the scratch folder together is refused, which was allowed before"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: refusal-hint
    disposition: fixed
    summary: "the mktemp line in a refusal is not quoted for the shell, so a dollar sign in the folder name expands"
```

REVIEW GAP: claude — alternation

NOT CONVERGED: one BLOCKER, one MAJOR, one MINOR, each reproduced.

**What changed.** A scratch `find` that sends output to a file is no longer plain, so it is refused as before the branch; `/dev/null` and
a descriptor (`2>&1`) stay allowed. The fold's own probe found the same hole one step wider than CX-1 states: `> FILE find …`, with the
redirection BEFORE the command, was still allowed after the first fix, because only the words after the start paths were read. The check
now reads the whole simple command. **Bound, written at the function:** a redirection on a `{ …; }` around the `find` is not seen, and
neither is a bare `> FILE`: this hook guards deletes, and never looked at a command with no `rm` or deleting `find` in it.

Each start may now lie in either exempt folder, the backup folder or this session's scratch (CX-2). The hint goes through `shlex.quote` (CX-3).

**Evidence.** Self-test 161/161. The comparison of old and new over 25,088 `find` commands: the only new permissions are starts inside the
scratch folder, alone or beside a backup-folder start; no command in it goes from allowed to refused.

**Thrashing or not.** Two of the three were caused by round 1's fold, one of them in `find-exemption`. Round 1's own findings were about
the first version, not a fold, so this is the first round with a fold-caused finding there. A round 3 finding in `find-exemption` caused
by this fold makes it two, and Phase 6 fires.

FOLD: coordinator — every finding names its fix, the scope is what they name, the anchors are resolved again, and round 3 is Codex's.
