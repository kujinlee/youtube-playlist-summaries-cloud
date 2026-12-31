<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX3-1 — MAJOR — Silent loss of a human message.**  
Place: [scripts/compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:469), claim B. **The last repair caused the silent failure:** the command parser already discarded words outside an empty command name, but the repair suppresses the warning because the turn has human origin.

I compared the synthetic record below against master and HEAD:

```bash
python3 -B - <<'PY'
import runpy, subprocess
head = runpy.run_path('scripts/compaction-state.py')
src = subprocess.check_output(
    ['git', 'show', '49d96eba9:scripts/compaction-state.py'], text=True)
base = {'__name__': 'review_baseline', '__file__': 'scripts/compaction-state.py'}
exec(compile(src, 'baseline', 'exec'), base)
record = {
    'type': 'user', 'sessionId': 'synthetic', 'origin': {'kind': 'human'},
    'message': {'content': '<command-name></command-name> save the draft'},
}
for label, module in [('baseline', base), ('head', head)]:
    prompts, answers, counts = module['owner_items']([record], 'synthetic')
    section = module['owner_section'](prompts, answers, counts, None, 3000)
    print(label, 'prompts=', prompts,
          'NOT EXTRACTED=', 'NOT EXTRACTED' in section,
          'none in window=', '- none in the window read' in section.split('### Prompts')[-1])
PY
```

Output:

```text
baseline prompts= [] NOT EXTRACTED= True none in window= False
head prompts= [] NOT EXTRACTED= False none in window= True
```

The baseline warning was inaccurate about human origin, but HEAD says there were no prompts while dropping “save the draft.” Smallest fix: preserve non-wrapper words when the command name extracts empty, or explicitly mark that text as not extracted without claiming the turn was not human.

**CX3-2 — MAJOR — An exception can destroy the snapshot while its reason is being rendered.**  
Place: [scripts/compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/compaction-capture-1129/scripts/compaction-state.py:1049), claim A. **The last repair exposed this case:** it newly catches `BaseException` from sources, but rendering an exception whose `__str__` raises is unguarded.

```bash
python3 -B - <<'PY'
import runpy
m = runpy.run_path('scripts/compaction-state.py')
class Bad(BaseException):
    def __str__(self):
        raise ValueError('cannot stringify')
def fail(_):
    raise Bad()
try:
    m['snapshot'](
        {'session_id': 'synthetic'}, None, m['REPO_ROOT'],
        lambda *args: (0, ''), 0, transcript=fail,
        asks=lambda _: (0, [], None), main=m['REPO_ROOT'])
except BaseException as exc:
    print('snapshot exception:', type(exc).__name__, str(exc))
PY
```

Output:

```text
snapshot exception: ValueError cannot stringify
```

The other sources do not survive in a returned snapshot. Smallest fix: guard exception formatting itself and use the exception class plus a fallback reason if conversion fails.

## Held

- **C:** A comparison with master’s substitutions found no mismatch in 10,003 synthetic inputs, including a tail at the start, multiple tails, and a prefix followed by a tail. The new search and prefix removal are linear in input length; the former whitespace backtracking is gone. The comparison command reported `cases: 10003 mismatches: 0`.
- **D:** The no-time prompt inherits the preceding accepted prompt’s sort time, and the bound names both JSON decoding and splitting into lines as lock-holding work.
- **F:** `python3 scripts/check-plan-code.py --anchors .` reported: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11432 entries read under .` A check of changed `expect` strings reported `changed expect entries: 1 missing case strings: 0`.
- **G:** **A loosening:** the prompt-extraction check no longer warns for the case in CX3-1. The last commit does not change a merge gate.
- **H:** CX3-1 and CX3-2 are the Major findings identified in this review.

## Not checked

- **A:** Normal synthetic `SystemExit` and `KeyboardInterrupt` reasons appeared with `NOT CAPTURED`; CX3-2 refutes the unrestricted claim.
- **B:** CX3-1 refutes the claim that no message with words is silently lost. I did not establish the claim for every possible transcript form.
- **C:** The comparison sampled inputs; it was not an exhaustive execution over every string.
- **D:** I did not independently benchmark the documented machine-specific lock timings.
- **E:** `python3 scripts/compaction-state.py --self-test` passed `238/238 self-test cases`. I did not establish that every changed case can independently go red for its stated reason.
- **F:** Anchors and changed case-name strings were checked; the mutation sweep was not run, as requested.
- **G:** The flagged paths are answered below.
- **H:** The whole change was inspected, but absence of other missed Major defects cannot be proved by this review.

## Loosening answers
LOOSENING-CHECK efd402e621ef: finding: human-origin queued prompt attachments are accepted as owner prompts, which master omitted
LOOSENING-CHECK 3f8bc8969376: finding: a human-origin turn whose command extraction is empty can now pass without the previously emitted NOT EXTRACTED warning
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
VERDICT: NOT CONVERGED
