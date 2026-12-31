<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — Minor — [newest_plan BOUND](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/check-stalled-work.py:863), claim A**

The BOUND says a new plan over 24 hours old whose steps are all done is called stale by age. A hand-ticked step with no source remains done when the new plan is derived, so an all-done plan of that kind has no age.

The following trial used the actual readers and a temporary scratch HOME:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import json, os, pathlib, runpy, tempfile
with tempfile.TemporaryDirectory(prefix='review1123-', dir='/tmp') as d:
    os.environ['HOME'] = d
    m = runpy.run_path('scripts/check-stalled-work.py', run_name='review')
    gt = m['_goal_tree']()
    p = pathlib.Path(d) / 'agenda.jsonl'
    plan = {'kind':'agenda','at':'2026-11-05 08:30','id':1,'window':'w',
            'change_if':None,'steps':[{'when':'today','text':'write notes','refs':[]}]}
    tick = {'kind':'tick','at':'2026-11-05 08:31','of':1,'step':1}
    p.write_text(''.join(json.dumps(x)+'\n' for x in (plan,tick)))
    snap = {'at':'2026-11-05 08:00','goals':[],'agenda':None}
    new = m['newest_plan'](snap,p,gt)
    print('step state:', new['agenda']['steps'][0]['state'])
    print('stale after 25h:', m['agenda_stale'](new,gt,'2026-11-06 09:30'))
PY
```

```text
step state: merged
stale after 25h: {}
```

Smallest fix: qualify the BOUND and header clause to distinguish source-backed steps from hand-ticked free steps.

**CX4-2 — Minor — [newest_plan BOUND and unread propagation](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1123/scripts/check-stalled-work.py:877), claim A**

The new sentence says what the snapshot could not read is also said of the new plan. When the new plan and snapshot have the same recorded minute, the strict `<` skips the unread reason. This can occur without a clock moving back.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import json, os, pathlib, runpy, tempfile
with tempfile.TemporaryDirectory(prefix='review1123-', dir='/tmp') as d:
    os.environ['HOME'] = d
    m = runpy.run_path('scripts/check-stalled-work.py', run_name='review')
    gt = m['_goal_tree']()
    p = pathlib.Path(d) / 'agenda.jsonl'
    step = {'when':'today','text':'write notes','refs':[]}
    old = {'kind':'agenda','at':'2026-11-05 08:00','id':1,'window':'w',
           'change_if':None,'steps':[step]}
    new = dict(old,id=2,at='2026-11-05 08:30')
    p.write_text(''.join(json.dumps(x)+'\n' for x in
        (old,{'kind':'replaced','at':new['at'],'of':1,'states':[]},new)))
    own = {'id':1,'at':old['at'],'window':'w','change_if':None,
           'steps':[dict(step,n=1,state='open',detail='')],
           'merges':{'rows':[],'unread':'fetch failed'}}
    for at in ('2026-11-05 08:30','2026-11-05 08:31'):
        snap = {'at':at,'goals':[],'agenda':own}
        got = m['newest_plan'](snap,p,gt)
        print('snapshot',at,'new plan',new['at'],'merges',got['agenda']['merges'])
PY
```

```text
snapshot 2026-11-05 08:30 new plan 2026-11-05 08:30 merges {'rows': []}
snapshot 2026-11-05 08:31 new plan 2026-11-05 08:30 merges {'rows': [], 'unread': 'fetch failed'}
```

Smallest fix: qualify the sentence for the equal-minute case, or propagate the reason there if the intended rule requires it.

## Held

- **B:** I found no case where a late merge listed by the snapshot is lost without a note. Listed rows are filtered against the new plan’s time and passed to `plan_stale`; the equal-minute finding concerns an *unread reason*, not a listed merge.
- **C:** The #1124 change filters `<synthetic>` from model notices, and the existing assistant-row requirement remains. Its self-test passed `122/122`. The prior ruling settled the resulting master-held case as not a loosening.
- **D:** The #1123 and #1124 result statements are supported by the implementation and recorded tests. The named #1076 records support the teardown and later-gap statements.
- **E: not a loosening**, applying the round-1 ruling at `row_gives` in `scripts/check-compaction-boundary.py`. The synthetic-notice case does change a master hold to an allow; the coordinator explicitly declined treating that correction as a loosening, and I found no evidence refuting its stated reason.

The stalled-work self-test also passed `392/392`. `git status --short` produced no output after the trials.

## Not checked

- **A:** I did not exhaust every possible malformed input or concurrent replacement of the agenda log; the round-2 pipe-race ruling remains settled.
- **B:** I did not repeat the prior round’s 20,997-comparison oracle.
- **C:** I did not run the mutation sweep.
- **D:** I did not rerun the six server suites or independently reproduce the zero server counts in #1076.
- **E:** I did not execute every gate in the repository; the conclusion covers the branch diff and the checks described above.

VERDICT: CONVERGED
