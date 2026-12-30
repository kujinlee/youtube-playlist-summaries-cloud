<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [runner_tree](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/goal-tree.py:480) — claim A.** A valid registration in the running tree causes an immediate return, so a malformed registration in the main checkout is never read or named. The run is refused, but it reports the running tree’s valid runner rather than the malformed registration.

I imported the module and used its registration fixture in a temporary directory outside the repository:

```text
$ PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import importlib.util, pathlib, tempfile, sys
p = pathlib.Path('scripts/goal-tree.py').resolve()
s = importlib.util.spec_from_file_location('review_gt', p)
g = importlib.util.module_from_spec(s); sys.modules[s.name] = g; s.loader.exec_module(g)
with tempfile.TemporaryDirectory(prefix='cx2-') as d:
    main, side = pathlib.Path(d)/'main', pathlib.Path(d)/'side'
    for t in (main, side): t.mkdir()
    g._c1_register(side)
    (main/'scripts').mkdir()
    (main/'scripts/explainer-pages.json').write_text('not json')
    print('side registered, main malformed:', repr(g.runner_tree(side, main)))
    try: g.runner_tree(main, side)
    except ValueError as e: print('same malformed registration read first:', str(e))
PY
side registered, main malformed: 'this tree'
same malformed registration read first: scripts/explainer-pages.json: cannot be read as JSON (JSONDecodeError) (in this tree)
```

Smallest fix: read both distinct registrations before returning a runner, propagate a malformed registration with its tree’s name, and add the mixed valid/malformed case.

**CX2-2 — Major — [regen-pages.py case](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/regen-pages.py:2271) — claims C and D.** The case creates the failure marker by calling `mark_pages` directly with a fabricated failure after a successful launch. It does not show that the runner’s failure path creates that marker, and that part of the case cannot go red if the runner stops invoking `mark_pages` on failure.

```text
$ sed -n '2270,2275p' scripts/regen-pages.py
            os.environ["EXPLAINER_SERVE_ROOT"], os.environ["HOME"], _srv_t11.ROOT = str(served), str(base / "home"), served
            rc, _said = launch("goal-tree.py", 60, tmp / "gt1115")
            mark_pages([{"page": "goal-tree", "rc": 1, "tail": "x"}])
            return (rc, sorted(str(p.relative_to(base)) for p in base.rglob("*") if p.is_file()),
                    str(_srv_t11.generated_page("goal-tree").relative_to(base)))
        finally:
```

Smallest fix: exercise the runner’s failure handling with a failing generator in each scratch root, and assert the marker produced by that path.

## Held

- **A:** The tested mixed-registration case still refused the direct run; the defect is the missing malformed-registration diagnosis described above.
- **B:** The goal-tree suite passed: `python3 scripts/goal-tree.py --self-test` → `1157/1157 self-test cases passed`.
- **C:** `python3 scripts/regen-pages.py --self-test` → `173/173 self-test cases passed`. The case exercises page and fragment writing through `launch`; its marker limitation is CX2-2.
- **E:** `python3 scripts/check-plan-code.py --anchors .` exited 0: `every mutation anchor resolves exactly once`, with `126 manifests, 11392 entries`. `python3 scripts/check-sweep-growth.py` exited 0: `growth 287.0 s`, `allowance 287 s`, `OK — covered by the allowance`.
- **G:** `python3 scripts/explainer-serve.py --self-test` exited 0: `self-test: 575/575 passed`.
- **H:** A loosening, at the former unconditional served-path guard in [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/goal-tree.py:6767): a direct run now passes when neither tree registers a runner. The approved specification calls for that behavior.

## Not checked

- **A:** I did not independently exercise every `--out` spelling, detached worktree, unreadable registration, or failed main-checkout lookup.
- **B:** I did not independently test a symlink to the main checkout.
- **C:** I did not apply the wrong-`--out` and missing-root mutations to verify their named case goes red.
- **D:** I did not establish a wrong `runner_tree` implementation that passes every case, or audit every changed case for timing and order dependence.
- **E:** I did not run each new or rebound mutation against its named case. Anchor resolution and counts alone do not establish that each mutation is killed.
- **F:** I did not establish the truth of every changed comment, docstring, and refusal.
- **G:** Passing suites do not independently establish every round-1 invariant.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct run to the former served path passes when neither tree registers a runner
LOOSENING-CHECK 2ee3a62ea535: finding: a direct run to the former served path passes when neither tree registers a runner
LOOSENING-CHECK ba6e3033008f: finding: a direct run to the former served path passes when neither tree registers a runner
LOOSENING-CHECK e625d61f4336: finding: a direct run to the former served path passes when neither tree registers a runner
LOOSENING-CHECK 10f1d57f7a89: finding: a direct run to the former served path passes when neither tree registers a runner
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
