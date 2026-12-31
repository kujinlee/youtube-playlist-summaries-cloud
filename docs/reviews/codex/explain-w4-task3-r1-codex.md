<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — Major — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t3/scripts/check-explain-waves.py:5354) — Claims B and D.** `w4-served` discards the status of the request with the page’s header. A server can return HTTP 500 with `{"ok":true}` and the target calls it MET, although P5(c) requires HTTP 200.

The following command produced the output shown:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import importlib.util, sys
from pathlib import Path
p = Path("scripts/check-explain-waves.py").resolve()
sys.path.insert(0, str(p.parent))
s = importlib.util.spec_from_file_location("review_w4", p)
m = importlib.util.module_from_spec(s)
sys.modules[s.name] = m
s.loader.exec_module(m)
print(m.w4_served_rule({
    "page": (200, '<i id="goal-welcome-screen">'),
    "with": (500, '{"ok":true}'),
    "without": (403, "denied"),
}))
PY
```

```text
(True, 'the page and its request are answered; the request without its header gets 403')
```

Smallest fix: require the header-bearing response’s status to be 200, with a case for a non-200 response containing valid `ok: true` JSON.

**CX-2 — Major — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t3/scripts/check-explain-waves.py:5376) — Claim B.** `w4-features-links` checks four distinct fragment links against whatever `goal-` IDs are present, but never checks that those IDs are the template’s four nodes. A goal tree and features page containing four invented nodes pass P6 while omitting every template node.

The probe below also exposes CX-3:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import importlib.util, sys
from pathlib import Path
p = Path("scripts/check-explain-waves.py").resolve()
sys.path.insert(0, str(p.parent))
s = importlib.util.spec_from_file_location("review_w4", p)
m = importlib.util.module_from_spec(s)
sys.modules[s.name] = m
s.loader.exec_module(m)
r = {"rc": 0, "wrote": [m.GOAL_TREE_PAGE]}
f = {"rc": 0, "wrote": [m.FEATURES_PAGE]}
ids = ["fake1", "fake2", "fake3", "fake4"]
h = "".join('<i id="goal-%s"></i>' % x for x in ids)
links = "".join('<a href="/goal-tree#goal-%s">x</a>' % x for x in ids)
print(m.w4_features_rule({
    "the goal tree page": r, "the features page": f,
    "tree_html": h, "features_html": links,
}))
PY
```

```text
(True, 'four links to the goal tree, each to a node it has')
```

Smallest fix: carry the template node slugs into this observation and require the four links to name exactly those nodes.

**CX-3 — Major — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t3/scripts/check-explain-waves.py:5111) — Claim D.** The global constraint requires observations without exit code **and text** to be NOT MET. `_run_faults` checks for an exit code but accepts a missing `out`. The CX-2 command passes both builds without an output field, and the target returns MET.

Smallest fix: reject a missing output field in `_run_faults`, and exercise that failure independently of the missing-exit-code cases.

**CX-4 — Major — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t3/scripts/check-explain-waves.py:5751) — Claim E.** The W4-2 pin searches step text without verifying the job or whether the job runs. Adding `if: false` to `verify-2` leaves both the pin and the step-excusal check green:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import importlib.util, sys
from pathlib import Path
p = Path("scripts/check-explain-waves.py").resolve()
sys.path.insert(0, str(p.parent))
s = importlib.util.spec_from_file_location("review_w4", p)
m = importlib.util.module_from_spec(s)
sys.modules[s.name] = m
s.loader.exec_module(m)
ci = Path(".github/workflows/ci.yml").read_text()
changed = ci.replace("  verify-2:\n", "  verify-2:\n    if: false\n")
print("job disabled:", changed != ci, "pin:", m.pin_red(changed, m.W4_2),
      "excused:", m.step_excused(changed, m.W4_2))
PY
```

```text
job disabled: True pin: None excused: []
```

Smallest fix: pin the command within `verify-2` and reject job conditions or other workflow changes that prevent that job from running on a pull request. Add a case for a disabled job.

**CX-5 — Major — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t3/scripts/check-explain-waves.py:430) — Claim A.** The wave-4 served target calls `world_served`, which calls `served`; `served` creates its claim directory with no `dir=`, outside the run’s `ctx.scratch`. It normally removes the directory, but the write itself violates the requested per-run scratch boundary.

```bash
rg -n 'mkdtemp\(prefix="served-claim|def served\(|world_served\(p.world' scripts/check-explain-waves.py
```

```text
417:def served(tree: Path, root=None, launch=None, find_port=None, timeout=120):
430:    own = Path(tempfile.mkdtemp(prefix="served-claim-"))
5192:        with world_served(p.world, p.tree) as st:
```

Smallest fix: pass the run’s scratch directory to the server helper and create the claim directory under it.

## Held

- **C:** `run` evaluates targets outside `--require` unless `--only` excludes them; an unrequired MET target sets the ratchet and exits 1. The list-equality case also pins the current required and not-yet-required lists.
- **E:** The current workflow contains the eight specified IDs in W4-2. Its comment identifies the 224-second measurement as local and says CI has not yet measured it. The requested final CI-derived cap is a known later action.
- **G:** `python3 scripts/check-plan-code.py --anchors .` reported: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11401 entries read under .`
- **J:** The flagged rewrites below do not loosen their previous failure paths. The separate defect in CX-4 is a gap in the new W4-2 pin.

## Not checked

- **A:** I did not run the complete target set, test concurrent runs, or establish every possible filesystem and network path.
- **B:** I did not establish a counterexample for every required target. CX-1 and CX-2 are concrete counterexamples.
- **C:** I did not run all six currently unrequired targets or simulate each later task completing.
- **D:** I did not exhaustively test missing tools, startup failures, timeouts, and every partial-page observation. CX-1 and CX-3 demonstrate exceptions to the claim.
- **E:** I did not start a workflow or measure CI duration.
- **F:** I did not execute every new case under varied clocks, loads, and ordering.
- **G:** I checked anchor resolution and counts, but did not apply each mutation and run its expected case. I did not independently verify the growth row against a sweep-cost run.
- **H:** I inspected the shared helper rewrites, but did not run all earlier-wave targets and suites.
- **I:** I did not audit every comment, docstring, and message.
- **J:** The answers below cover the listed flagged lines; I did not prove that every other change in the diff preserves every prior gate.

## Loosening answers
LOOSENING-CHECK b0c03c175500: not a loosening
LOOSENING-CHECK d747dc7c1b47: not a loosening
LOOSENING-CHECK ddb5bdef08c1: not a loosening
LOOSENING-CHECK 42beb9bcb97c: not a loosening
LOOSENING-CHECK f97d37d4ed9c: not a loosening
LOOSENING-CHECK a75c4d23ed82: not a loosening
LOOSENING-CHECK 34618ab169c1: not a loosening
LOOSENING-CHECK 8be5b0ef258a: not a loosening
LOOSENING-CHECK f06a69b6dd0c: not a loosening
LOOSENING-CHECK 184c4765f15f: not a loosening
LOOSENING-CHECK c31cebe3d0a6: not a loosening
LOOSENING-CHECK 10e4d3fc6018: not a loosening
LOOSENING-CHECK 2ee3a62ea535: not a loosening
LOOSENING-CHECK ba6e3033008f: not a loosening
LOOSENING-CHECK e625d61f4336: not a loosening
LOOSENING-CHECK 10f1d57f7a89: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
