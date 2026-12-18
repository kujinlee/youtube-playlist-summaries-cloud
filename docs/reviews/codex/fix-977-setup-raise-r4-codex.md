<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**MEDIUM — ended-early-reporter — CAUSED by the B fold — [fixture_git.py:97](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-977-setup-raise/scripts/fixture_git.py:97), [check-fixture-git-isolation.py:527](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-977-setup-raise/scripts/check-fixture-git-isolation.py:527).** Rule 2 proves the shape of an entry, but it does not prove that an invocation of that entry is the outermost suite block. A suite body can invoke its own entry indirectly; both invocations then report the same escaping exception.

I ran `check_source` and executed this synthetic suite:

```python
import fixture_git, sys

def _self_test():
    with fixture_git.isolated():
        return body()

def body():
    if len(sys.argv) > 2:
        raise ValueError("boom")
    sys.argv.append("nested")
    return globals()["_self_test"]()

if __name__ == "__main__" and "--self-test" in sys.argv:
    _self_test()
```

The guard returned `(0, [])`. Execution returned rc 1 and printed two identical ended-early `[FAIL]` lines for the one raise. This also falsifies the docstring’s claim that rule 2 makes the block the suite’s top level.

Proposed fix: strengthen the static entry/call contract to refuse re-entry, and state any remaining limits accurately. This fix does **not** need runtime state or an exception-type exemption in `_reports_a_raise`. The finding is fold-caused and MEDIUM in `ended-early-reporter`, satisfying the architecture review’s retreat criterion.

I searched callers with `rg -n 'fixture_git\.(isolated|environment)\(|\bwith (isolated|environment)\(' --glob '*.py' --glob '!node_modules/**'`: **310 matching lines**, including test source strings and documentation. I found no additional live caller that needs the other API.

The exception probes produced the intended outcomes: `SystemExit(0)` and `SystemExit(1)` each printed one named line and exited 1; `GeneratorExit` printed one line and exited 1; `KeyboardInterrupt` printed no line and exited on signal 2; an exception whose `__str__` raised `SystemExit(0)` printed the fallback line and exited 1.

Both requested self-tests passed: **84/84** for `fixture_git.py` and **141/141** for the isolation guard. Each of the three Phase 6 mutations was run individually; each made its named self-test fail with rc 1. The changed environment and generator-closure cases are also exercised by the environment-reporting and GeneratorExit mutations, respectively. I did not run the full mutation sweep.

## Loosening answers
LOOSENING-CHECK 4c98b3f0a14b: not a loosening
LOOSENING-CHECK 62bc8c1c158e: not a loosening
LOOSENING-CHECK 63bb3bc52c3e: not a loosening
LOOSENING-CHECK fa0b4342f6b1: not a loosening
LOOSENING-CHECK ade1971e3565: not a loosening
LOOSENING-CHECK 1ac2a4dd3dbb: not a loosening
LOOSENING-CHECK b17133de8837: not a loosening
LOOSENING-CHECK 18dc7fa29696: not a loosening
VERDICT: NOT CONVERGED
