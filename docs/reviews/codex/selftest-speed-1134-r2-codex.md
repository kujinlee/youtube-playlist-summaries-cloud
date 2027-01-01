<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [scripts/compaction-state.py:1712](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-speed-1134/scripts/compaction-state.py:1712) — claim A.** `in_process` does not give the same exit answer as `run_capture` for every `SystemExit` or return value. In particular, `SystemExit()` is reported as exit 1 in process, but exits 0 in a real child. A returned `None` is reported as the timeout sentinel, while the capture entry point exits 1; a returned 256 is reported as 256, while the child exits 0.

I ran the following probe in the scratch directory. It extracts the branch’s actual `in_process` and `run_capture` functions and changes a scratch child for each trial; the child ends through `os._exit`, as the capture entry point does.

```python
# probe.py
import ast, pathlib, textwrap, types, sys, io, time, subprocess, os, signal
from contextlib import redirect_stdout, redirect_stderr

p = pathlib.Path("a/scripts/compaction-state.py")
s = p.read_text()
tree = ast.parse(s)
body = next(n for n in tree.body if getattr(n, "name", None) == "_self_test_body")
fn = next(n for n in body.body if getattr(n, "name", None) == "in_process")
code = textwrap.dedent("\n".join(s.splitlines()[fn.lineno-1:fn.end_lineno]))
run_node = next(n for n in tree.body if getattr(n, "name", None) == "run_capture")
exec("from __future__ import annotations\n" + ast.get_source_segment(s, run_node), globals())
real_run_capture = run_capture
light = pathlib.Path(".").resolve()
script = pathlib.Path("child.py")
exec(code, globals())

for name, expr in [
    ("SystemExit(None)", "raise SystemExit()"),
    ("return None", "return None"),
    ("return 256", "return 256"),
]:
    exec("def f():\n    " + expr, globals())
    own = types.SimpleNamespace(main=lambda args: f())
    child = light / script
    child.write_text("def f():\n    " + expr + "\nimport os\nos._exit(f())\n")
    print(name, "in_process=", in_process([sys.executable, str(child)], 10),
          "process=", real_run_capture([sys.executable, str(child)], 10))
```

Command and output:

```text
$ PYTHONDONTWRITEBYTECODE=1 python3 probe.py
SystemExit(None) in_process= (1, '') process= (0, '')
return None in_process= (None, '') process= (1, '')
return 256 in_process= (256, '') process= (0, '')
```

Smallest fix: normalize the `SystemExit` and return paths to the status the child entry point would produce, including its `--capture` exit behavior, and add cases comparing them with real children.

## Held

- **A, decorator cut:** In a scratch copy, I changed `lines[:start - 1]` to `lines[:body.lineno - 1]` and ran the crafted decorator comparison. Output: `decorator-cut case: FAIL decorator retained: True`.
- **B:** I tried two scratch entry-point breaks: restricting the `if __name__` guard to `--self-test`, and making the final `end(...)` call conditional on `--self-test`. Each run reported `221/241 self-test cases passed` and `exit=1`. These trials do not refute the ruling’s reason.
- **C, merge records and counts:** `git show --remerge-diff 19b293c94` showed both sides’ conflicting growth and decision-log records retained. Counting the mutation JSON lists produced `check-stalled-work 303`, `check-compaction-boundary 91`, and `compaction-state 203`.
- **E:** The cited review records 25.5/44.5 ≈ 0.57; multiplying the prior 25 s price by that ratio gives approximately 14.3 s, rounded to 15 s as the note says.
- **F:** **a loosening**, at `row_gives` in `scripts/check-compaction-boundary.py`: the `<synthetic>` model notice case can now allow a compaction that master held. The coordinator explicitly considered and declined that behavior as the defect correction for #1124; I did not raise it again as a finding.

## Not checked

- **A:** I did not establish timeout equivalence for every possible child, prove clock identity throughout every case, or exercise restoration after every possible suite termination.
- **B:** Other possible entry-point breaks were not exhausted.
- **C:** I did not prove that every case is present exactly once or run the mutation sweep. The three counts above are list lengths, not proof that every mutation is accepted and killed by CI.
- **D:** I read the sentence changes but did not independently exercise every sentence and every factual assertion in the four backlog rows.
- **E:** I checked the recorded arithmetic, not a new CI timing.
- **F:** The answers below address the named flagged paths; they are not a proof about every gate in the repository.

The scratch directory was deleted. `git status --short` produced no output.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK ec7a3ce54b17: not a loosening
LOOSENING-CHECK 95854d3e9c5e: not a loosening
LOOSENING-CHECK 038f1d0549a3: not a loosening
LOOSENING-CHECK efd402e621ef: not a loosening
LOOSENING-CHECK 3f8bc8969376: not a loosening
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 58bf24e8d2ed: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
VERDICT: NOT CONVERGED
