<!-- codex-review: model=gpt-6.1-terra -->

### X5-L1 — Multiline plain scalars are accepted despite the stated fail-closed description

**Severity:** Low  
**BLOCKER:** no  
**Location:** [scripts/check-plan-code.py:2505](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-790-anchors-only/scripts/check-plan-code.py:2505)

With an otherwise valid workflow and anchors step, give the verify job this value:

```yaml
    runs-on: ubuntu-
      latest
```

`anchors_ci_problems` returns `[]`. js-yaml parses the value as `ubuntu- latest`. The continuation is at indent 6, so the job-key scan treats it as content under a key and does not inspect it. This is narrower than the documented claim that continuation lines are unreadable. The probe did not show a CI run passing with an unbound anchor.

**Fix:** either reject multiline plain scalar continuations in the portions the reader claims to check, or narrow the reader and architecture documentation to describe which nested value lines it leaves unexamined.

### Commands run

- `python3 scripts/check-plan-code.py --self-test` — passed, **658/658**.
- `python3 scripts/check-plan-code.py --anchors .` — passed, 113 manifests and 8,253 entries.
- `python3 scripts/check-sweep-growth.py` — passed; 414.1 seconds of predicted growth covered by a 417-second allowance.
- `python3 /tmp/r5_yaml.py` — compared reader results with js-yaml for baseline, comments and blank lines, mixed indentation, tabs, document markers, block scalar, and multiline plain scalar fixtures. The mixed-indent and tab fixtures were invalid YAML; the markers and block scalar were refused.
- `python3 /tmp/r5_hook.py` — real pushes to a throwaway local bare remote passed from the main checkout, subdirectory, linked worktree, symlinked path, and separate-git-dir checkout. The nested-copy `GIT_DIR` attack was refused. The scratch hook used a minimal checker to identify which tree was read.
- `python3 /tmp/r5_mut_full.py` — applied the six new mutations separately to scratch archive copies. All six exited nonzero and each failed its named case. An initial attempt using `--suite-stop` exited before reaching the cases; the full self-test reruns supplied the evidence.
- `git status --short` — clean. No tracked files were modified.

VERDICT: CONVERGED
