<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — MAJOR — [spec-table comparison](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:10865) — Claim A.** The comparison accepts a changed input cell whenever it still contains the record’s `lacks` substring. It substitutes the changed spec cell into the code side before comparing, so it does not compare that cell independently.

Command:

```bash
python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/check-explain-waves.py')
t = open('docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md').read()
r = m['W4_ROWS']
def compare(text):
    said = m['_w4_spec_rows'](text)
    lacks = [c[1] if r[n].lacks in c[1] else r[n].lacks for n, c in enumerate(said)]
    return len(said), [(x.row, l, x.exit_code, x.words, x.page_after_snapshot, x.page_with_none)
                       for x, l in zip(r, lacks)] == said or said
print(compare(t))
print(compare(t.replace('a remote `origin`', 'a remote `origin` that is broken')))
PY
```

Output:

```text
(13, True)
(13, True)
```

Smallest fix: independently normalize and compare the full input cell, with explicit mappings for the prose cells, and add a case that changes a cell while retaining its input name.

**CX-2 — MAJOR — [word control](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:5629) — Claims C and I.** R12 depends on the scratch directory’s name. The successful control build prints its page path, so a directory named `unreadable` makes the control conclude that the undamaged product printed the diagnostic word.

Command, with the temporary project, HOME and page root removed on exit:

```bash
python3 - <<'PY'
import tempfile, os, subprocess, pathlib
with tempfile.TemporaryDirectory(prefix='w4review-') as d:
    p = pathlib.Path(d)
    for x in ('home', 'unreadable', 'pages'):
        (p / x).mkdir()
    env = {**os.environ, 'HOME': str(p/'home'), 'TMPDIR': str(p/'unreadable'),
           'EXPLAINER_SERVE_ROOT': str(p/'pages')}
    r = subprocess.run(
        ['python3', 'scripts/check-explain-waves.py', '--wave', '4', '--run',
         '--only', 'w4-missing-input-R12'],
        env=env, text=True, capture_output=True)
    print('exit:', r.returncode)
    print(r.stdout)
PY
```

Output:

```text
exit: 0
NOT MET: w4-missing-input-R12 — an undamaged project says `unreadable` too
0 met, 1 not met, 0 not run
```

The same target was MET with an ordinary scratch path. Smallest fix: exclude or normalize fixture paths before testing diagnostic words, and add a case with a scratch path containing a row word.

**CX-3 — MAJOR — [follower verdict](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:5796) — Claim D.** The verdict accepts a named command that itself exits 2, although Task 4 requires the named command to exit 0. The current follower stops on that result, but the rule must also reject an observation containing this chain.

Command:

```bash
python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/check-explain-waves.py')
obs = {
    'commands': [
        ('python3 scripts/a.py', 2, '`python3 scripts/b.py`'),
        ('python3 scripts/b.py', 2, '`python3 scripts/c.py`'),
        ('python3 scripts/c.py', 0, m['W4_THREAD_WORDS']),
    ],
    'at': 10, 'before': None, 'after': (m['W4_THREAD_WORDS'].encode(), 11),
}
print(m['w4_followed_rule'](obs))
PY
```

Output:

```text
(True, '3 commands, the thread printed, the page built')
```

Smallest fix: when checking a refusal, require both the next command’s identity and its exit code 0; add this chain as a NOT MET case.

**CX-4 — MAJOR — [follower parsing](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:5741) — Claim D.** An inline shell comment is accepted as an ordinary command line but passed as arguments. A reader executing the same line succeeds while the follower fails.

Command:

```bash
python3 - <<'PY'
import runpy, tempfile, pathlib, subprocess, sys
m = runpy.run_path('scripts/check-explain-waves.py')
f = m['follow_command_file']
with tempfile.TemporaryDirectory(prefix='w4follow-') as d:
    p = pathlib.Path(d)
    (p/'scripts').mkdir()
    (p/'scripts/x.py').write_text('import argparse\nargparse.ArgumentParser().parse_args()\n')
    (p/'command.md').write_text('```bash\npython3 scripts/x.py # explanation\n```\n')
    def child(world, args):
        r = subprocess.run([sys.executable, *args], cwd=d, capture_output=True, text=True)
        return r.returncode, r.stderr, 0
    f.__globals__['w4_child'] = child
    print('reader shell exit:', subprocess.run(
        ['sh', '-c', 'python3 scripts/x.py # explanation'], cwd=d).returncode)
    print('follower:', f(None, p/'command.md')['commands'])
PY
```

Output:

```text
reader shell exit: 0
follower: [('python3 scripts/x.py # explanation', 2, 'usage: x.py [-h]\nx.py: error: unrecognized arguments: # explanation\n')]
```

Smallest fix: parse shell comments correctly without invoking a shell, or explicitly refuse inline comments before running the block.

**CX-5 — MAJOR — [conventions verdict](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:5855) — Claim E.** The check looks only for the text after the last ` · `, so a different thread with the same description proves the example was shown.

Command:

```bash
python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/check-explain-waves.py')
lines = [f'| {r.lacks} | what is seen without it |' for r in m['W4_ROWS']]
text = ('\n'.join(lines) + '\n`docs/asks/` must hold `.gitkeep`.\n'
        '```bash\npython3 scripts/session-state.py --add job x y\n```\n'
        '```text\n- fix · backlog #222 · duplicate title\n```\n')
obs = {
    'owners': ['goal-tree'], 'text': text, 'add': {'rc': 0, 'out': ''},
    'shown': {'rc': 0, 'out': 'GOAL 1 · welcome-screen\n'
              '  declared in the ledger (job)\n'
              '  - fix · backlog #111 · duplicate title\n\n'},
}
print(m['w4_conventions_rule'](obs))
PY
```

Output:

```text
(True, 'a line for each of 13 inputs, and both examples run')
```

Smallest fix: compare the example’s complete thread identity with the displayed thread under the goal.

**CX-6 — MAJOR — [text and conventions patterns](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:5720) — Claim E.** The patterns impose formatting that the specification does not require and can also accept an unrelated numbered list as the four retained rules.

Command:

```bash
python3 - <<'PY'
import runpy
m = runpy.run_path('scripts/check-explain-waves.py')
lines = [f'|{r.lacks} | what happens without this input |' for r in m['W4_ROWS']]
print('table:', m['w4_without_line']('\n'.join(lines)))
base = 'goal-tree.py --print\nCANNOT RUN\nsession-state.py --add\n'
files = ['scripts/goal-tree.py', 'scripts/session-state.py']
print('parentheses:', m['w4_command_text_rule'](
    {'text': base + '1) one\n2) two\n3) three\n4) four\n', 'files': files}))
print('unrelated:', m['w4_command_text_rule'](
    {'text': base + '1. one\n2. two\n3. three\n4. four\n', 'files': files}))
PY
```

Output:

```text
table: ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R11', 'R12', 'R13']
parentheses: (False, 'numbered rules none, not 1 to 4')
unrelated: (True, '2 scripts, each of the subset; no port, no row; the four kept things are there')
```

Smallest fix: accept valid table-row and numbered-rule forms without requiring a space after `|` or a period after each number. Identify the retained rules by their required content, or explicitly leave that content to review and avoid claiming the pattern proves it.

## Held

- **A:** The thirteen record IDs and their targets are enumerated. The cell comparison has the gap in CX-1.
- **B:** The rules check exit codes, required words, traceback text, absent scripts, page bytes and timestamps. This is not a claim that every wrong product was exhaustively tested.
- **C:** The control rejects a word in the successful build’s output; CX-2 shows that this includes fixture paths.
- **D:** The follower uses argument arrays, refuses the specified shell characters, and stops on an already-run named command. CX-3 and CX-4 remain.
- **E:** The implementation checks the listed script, port and row patterns and performs the two examples. CX-5 and CX-6 remain.
- **F:** R12 and R13 ran in an isolated project and both reported MET with an ordinary scratch path. This does not establish the future targets’ eventual results.
- **G:** The focused trials used temporary projects, scratch HOME and page roots, and cleaned them up. No repository file was changed.
- **H:** The CI diff lists the eight existing targets and eleven new required rows; the cap is 12 minutes.
- **I:** The row-field loop and named cases exist. CX-2 demonstrates a machine-path dependency.
- **J:** `python3 scripts/check-plan-code.py --anchors .` returned: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11406 entries read under .`
- **K:** The `subset_files` and `_ships` extractions preserve the expressions they replace; `w4_absent` preserves the earlier script-name expression.
- **L:** CX-3 and CX-6 identify claims made by verdict messages that their checks do not establish.
- **M:** **Not a loosening** on the flagged existing paths: the relevant code was extracted equivalently, or is outside this diff.

## Not checked

- **A:** Every possible cell edit, dropped row and reordered column was not trialled.
- **B:** I did not run all eleven required rows or enumerate a wrong product for every row.
- **C:** Other possible incidental occurrences of each diagnostic word were not exhaustively tested.
- **D:** I did not exhaust all command-file syntax or timeout paths.
- **E:** I did not establish that every valid Task 10 or Task 12 document can pass after the fixes above.
- **F:** I did not run all eight future targets or simulate their completed tasks.
- **G:** Concurrent full runs and every possible external read were not traced.
- **H:** I did not run CI, verify the three reported durations, or measure the complete job under load.
- **I:** I did not execute every new case or establish that each mutation of each field fails solely for its named reason.
- **J:** I did not run the mutation sweep or individually apply all five mutations to verify their expected failing cases.
- **K:** I did not run the earlier waves’ full suites or run steps.
- **L:** I did not audit every comment, docstring and message.
- **M:** I did not establish that every unflagged check in the entire change is free of loosening; the findings above identify false passes in new checks.

## Loosening answers
LOOSENING-CHECK 0555abcd03f0: not a loosening
LOOSENING-CHECK 8e8341dc64b2: not a loosening
LOOSENING-CHECK cf73899a6e33: not a loosening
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
LOOSENING-CHECK d64149c7f733: not a loosening
LOOSENING-CHECK aca89ba668aa: not a loosening
LOOSENING-CHECK c31cebe3d0a6: not a loosening
LOOSENING-CHECK 10e4d3fc6018: not a loosening
LOOSENING-CHECK 2ee3a62ea535: not a loosening
LOOSENING-CHECK ba6e3033008f: not a loosening
LOOSENING-CHECK e625d61f4336: not a loosening
LOOSENING-CHECK 10f1d57f7a89: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
