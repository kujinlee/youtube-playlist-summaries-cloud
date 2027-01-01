<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Blocker: the port teardown check now passes a case that master refused.** Claim A, [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-joint/scripts/check-explain-waves.py:382). If a connection attempt starts before the wait expires, times out after it expires, and the port has become free in the meantime, master reports the port held; the branch retries and reports it free. That result reaches `served`, where master raises `CannotRun` and the branch can continue. This is the intended correction for backlog #1112, but it is a loosening under the review’s stated criterion.

Evidence, using the actual function from each revision with the same stand-in clock and connection:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import ast, subprocess, types
for rev in ('origin/master', 'HEAD'):
    src = subprocess.check_output(
        ['git', 'show', rev + ':scripts/check-explain-waves.py'], text=True)
    node = next(n for n in ast.parse(src).body
                if isinstance(n, ast.FunctionDef) and n.name == '_still_answers')
    now = [0.0]
    def connect(where, timeout):
        if now[0] >= 0.9:
            raise ConnectionRefusedError()
        now[0] += timeout
        raise TimeoutError()
    clock = types.SimpleNamespace(monotonic=lambda: now[0], sleep=lambda _: None)
    socket = types.SimpleNamespace(create_connection=connect)
    scope = {'time': clock, 'socket': socket}
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<fixture>', 'exec'), scope)
    print(rev, 'port reported held:', scope['_still_answers'](1234, 0.75))
PY
```

```text
origin/master port reported held: True
HEAD port reported held: False
```

Smallest fix under the stated gate rule: retain master’s deadline decision. If the correction is intended to supersede that rule, have the coordinator explicitly accept this loosening.

## Held

- **A:** The other flagged paths preserve or tighten the relevant refusal, apart from the marker exception already accepted in round 1. The answer list contains 40 unique IDs.
- **B:** The inspected callers of the changed helpers remain connected, and the changed CI-run and marker-list cases have corresponding mutation-manifest changes. This is limited to the interactions inspected.
- **C:** Wave 4 is declared beside waves 1–3 with the same reader. `python3 scripts/check-plan-code.py --anchors .` exited 0: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 127 manifests, 11827 entries read under .`
- **D:** The conventions page specifies Git 2.47, backlog #1144 exists, and `ask_copies` invokes `git refs verify`. The isolated `--wave 4 --run --only w4-conventions` trial reported `MET: w4-conventions — a line for each of 13 inputs, and both examples run`; the command exited 1 because that MET target was not added to `--require`.

## Not checked

- **A:** No whole self-tests were run.
- **B:** I did not exhaustively execute every combination of the seven changes or the CI mutation sweep.
- **C:** I did not test the absent wave-4 acceptance record from its separate pull request.
- **D:** I did not run a real Git older than 2.47, nor every case that reads the conventions page.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: finding: a teardown passes when the port becomes free during the final pre-deadline attempt
LOOSENING-CHECK c103a75293a5: finding: a teardown passes when the port becomes free during the final pre-deadline attempt
LOOSENING-CHECK 4783d88fb981: not a loosening
LOOSENING-CHECK e06ddb29387d: not a loosening
LOOSENING-CHECK 2d23b98a388e: not a loosening
LOOSENING-CHECK 63894ade3bc9: finding: a recorded plan passes beside a malformed record naming a different regular plan with the same filename
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: not a loosening
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK 85755010fdd8: not a loosening
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening
VERDICT: NOT CONVERGED
