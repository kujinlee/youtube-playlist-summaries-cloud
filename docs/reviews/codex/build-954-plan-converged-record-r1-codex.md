<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — BLOCKER: Git replacement refs can make an unrecorded plan pass.**  
[scripts/check-plan-gate-marker.py, `git` and `on_master`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/scripts/check-plan-gate-marker.py:176)

Input: `origin/master` points to a commit containing `docs/superpowers/plans/a.md` but no coordinator rounds. A local `refs/replace` entry substitutes a commit containing the same plan and a matching coordinator record.

What happens: Git reads the substituted commit. The checker prints `FINISHED` and the dispatch hook exits 0. Without replacement objects, the actual `origin/master` tree has no round recording the plan. The checker should refuse because the named ref itself has no such evidence.

Evidence: in a scratch repository, I created the two commits, pointed `origin/master` at the commit without reviews, and installed the replacement ref. The checker returned 0 and the hook returned 0; `git --no-replace-objects ls-tree -r --name-only refs/remotes/origin/master` showed only the plan.

**CX-2 — MAJOR: Manual-clear instructions can erase an unreadable pending plan.**  
[.claude/hooks/block-implementation-before-plan-gate.sh, refusal text](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/.claude/hooks/block-implementation-before-plan-gate.sh:88)

Input: the marker contains both a `plan: ` line and `unreadable plan path`, produced by writes to a normal plan and a plan whose path contains a newline. After checking the normal plan by hand, the instructions say to remove its line and delete the marker when no `plan: ` line remains.

What happens: following that instruction deletes the remaining unreadable-path warning too, and a subsequent dispatch passes. The instructions should retain the marker until its unreadable-path entries have also been resolved.

Evidence: I armed both entries using the scratch hooks. Dispatch initially exited 2. After removing the normal line and deleting the marker as instructed, dispatch exited 0.

## Held

- The required self-test ran with a temporary HOME: **90/90 passed**.
- A relative plan path was added to the scratch marker and caused dispatch to refuse.
- A marker naming a recorded plan passed in the scratch repository.

## Not checked

The review did not complete the requested A–I adversarial matrix. In particular, I did not run eight independent mutants, complete the end-to-end squash-merge procedure, or systematically test the requested YAML, filesystem, Git-object, timing, and concurrent-writer variants. The passing suite therefore does not establish those claims.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: a dispatch passes while the marker exists when the checker reports every named plan finished
LOOSENING-CHECK 87d62672d29a: finding: a dispatch passes while the marker exists when the checker reports every named plan finished
VERDICT: NOT CONVERGED
