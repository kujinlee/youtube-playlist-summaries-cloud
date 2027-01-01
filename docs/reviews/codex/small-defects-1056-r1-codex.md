<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX1-1 — Blocker: malformed records can let the plan they name through

**Place:** [scripts/check-plan-gate-marker.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1056/scripts/check-plan-gate-marker.py:170)  
**Claims:** A and B. **A loosening.**

In the scratch repository, `alias` was a symlink to the plans directory. A good round recorded `x.md`; another subject’s malformed round named `docs/superpowers/plans/alias/x.md`. The two paths referred to the same file.

```text
$ python3 <master-copy>/check-plan-gate-marker.py --marker <scratch>/marker --root <scratch>
NOT FINISHED: '<scratch>/docs/superpowers/plans/x.md'
  - ... converged_plan: docs/superpowers/plans/alias/x.md wrong
exit=1

$ python3 <head-copy>/check-plan-gate-marker.py --marker <scratch>/marker --root <scratch>
FINISHED: all 1 plan(s) recorded as converged in their present bytes
exit=0
```

The new matcher treats the alias as a different plan, so a dispatch can pass that master refused.

The two-path rule also misses uppercase extensions on this case-insensitive filesystem. With the malformed line `converged_plan: docs/superpowers/plans/other.md docs/superpowers/plans/X.MD`, the same scratch check printed:

```text
FINISHED: all 1 plan(s) recorded as converged in their present bytes
head exit=0
X.MD and x.md same file: True
```

**Smallest fix:** Treat paths whose identity cannot be established safely—including symlink and case aliases—as ambiguous and refusing. Count and inspect path candidates without relying on a case-sensitive count of `.md`. Add both examples as gate-level regression cases.

### CX1-2 — Blocker: a nested plan can be judged as a different plan

**Place:** [scripts/check-plan-gate-marker.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1056/scripts/check-plan-gate-marker.py:103)  
**Claim:** C. **Not a loosening:** master also has this defect.

`plan_rel` takes the suffix after the *last* `/docs/superpowers/plans/`. In the scratch repository, `docs/superpowers/plans/x.md` had a good record; a distinct, unrecorded file with the same bytes was at `docs/superpowers/plans/docs/superpowers/plans/x.md`. The marker named the nested file.

```text
$ python3 <master-copy>/check-plan-gate-marker.py --marker <scratch>/marker --root <scratch>
FINISHED: all 1 plan(s) recorded as converged in their present bytes
master exit=0

$ python3 <head-copy>/check-plan-gate-marker.py --marker <scratch>/marker --root <scratch>
FINISHED: all 1 plan(s) recorded as converged in their present bytes
head exit=0

distinct files: True
```

The nested plan is judged using the outer plan’s record, contrary to the whole-path rule.

**Smallest fix:** Derive the relative path from the checkout root and validate that complete path under the plans directory, rather than splitting at the last occurrence of the directory name. Add a case with two distinct files and identical bytes.

### CX1-3 — Blocker: a comment in one record blocks unrelated finished plans

**Place:** [scripts/check-plan-gate-marker.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1056/scripts/check-plan-gate-marker.py:170)  
**Claim:** B. **Not a loosening:** this adds a refusal.

A coordinator could reasonably append a YAML comment to a record. In the scratch repository, an unrelated round contained:

```text
converged_plan: docs/superpowers/plans/other.md 0000000000000000000000000000000000000000 # see README.md
```

The marker named the separately recorded `x.md`:

```text
$ python3 <master-copy>/check-plan-gate-marker.py --marker <scratch>/marker --root <scratch>
FINISHED: all 1 plan(s) recorded as converged in their present bytes
master exit=0

$ python3 <head-copy>/check-plan-gate-marker.py --marker <scratch>/marker --root <scratch>
NOT FINISHED: '<scratch>/docs/superpowers/plans/x.md'
  - ... converged_plan: docs/superpowers/plans/other.md ... # see README.md
head exit=1
```

The second `.md` is in a comment, but the count makes the line ambiguous for **every** plan. Agents remain blocked until the coordinator corrects the round on `origin/master` and each clone fetches that correction; the hook’s manual marker-removal procedure is another way out after checking by hand.

**Smallest fix:** Identify the record value and its comment separately before deciding how many plan paths the value contains. Keep genuinely ambiguous values fail-closed.

### CX1-4 — Major: the checklist omits another condition for stopping the block

**Place:** [docs/process-checklists.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1056/docs/process-checklists.md:27)  
**Claim:** D. **Not a loosening.**

Even with every named plan recorded and unchanged, an unknown marker line keeps the gate blocked. In the scratch marker, the named plan was finished and the additional line was the hook’s `unreadable plan path`:

```text
$ python3 <head-copy>/check-plan-gate-marker.py --marker <scratch>/marker --root <scratch>
NOT FINISHED: the marker has a line this check does not know: 'unreadable plan path'
exit=1

$ # Remove only that unknown line from the scratch marker and repeat the command
FINISHED: all 1 plan(s) recorded as converged in their present bytes
exit=0
```

**Smallest fix:** Say that a fetch can make the check pass when the fetched `origin/master` records all named plans as finished **and** the marker and required evidence are readable and acceptable. The marker itself remains present.

## Held

- **A:** The ordinary whole-path examples in the new tests passed, but A does not hold generally; see CX1-1.
- **B:** The scratch test confirmed the intended new refusal for a comment mentioning another file; CX1-3 identifies its unnecessary reach. The uppercase two-path counterexample is in CX1-1.
- **C:** The new malformed-record comparison distinguishes ordinary paths in different folders. CX1-2 identifies a separate path-identity failure.
- **D:** A synthetic non-UTF-8 coordinator filename produced `NOT FINISHED`; replacing it with a UTF-8 name produced `FINISHED`. The checklist condition is incomplete as shown in CX1-4.
- **E:** The unmodified scratch suite reported `123/123 self-test cases passed`. All nine new or re-anchored mutations went red through their named cases in isolated copies. `python3 scripts/check-plan-code.py --anchors .` reported that all anchors resolve exactly once, across 126 manifests and 11,535 entries.
- **F:** The manifest has 127 entries, matching the pin. The growth row’s 224 seconds equals seven additions at the recorded 32-second mutation price. The backlog’s statement that all four parts are done is undermined by CX1-1 and CX1-4.
- **G:** The loosening classification is stated for every finding above.

## Not checked

- **A:** I did not exhaust every spelling in the prompt or every filesystem’s normalization rules.
- **B:** I did not establish whether the comment form occurs in an existing `origin/master` review; the evidence uses a scratch coordinator record.
- **C:** I did not prove the absence of other path-identity defects throughout the script.
- **D:** I did not test an actual network fetch; the scratch tests updated the remote-tracking ref directly.
- **E:** I could not run on Linux or as root. The mutation runs overlapped under load, but that does not establish behavior under every loaded-machine condition. I did not exhaustively verify every case’s failure cause beyond the mutation trials.
- **F:** I checked the growth row against the recorded price, not an independent CI timing.
- **G:** No additional flagged IDs were supplied.

The scratch directory was deleted, and `git status --short` remained empty.

VERDICT: NOT CONVERGED
