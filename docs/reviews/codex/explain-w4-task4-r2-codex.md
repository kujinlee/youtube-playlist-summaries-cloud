<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [path filtering](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:5579) — Claim B.** A path cut short by the product’s output is not removed. In the rule probe below, `unreadable` occurs only in a truncated scratch path, yet R12 is MET. The same residue in the control makes a correct product fail. Conversely, an unconditional substring replacement can remove matching text embedded in a larger non-path string.

Smallest fix: recognize the scratch paths and their printed prefixes at path boundaries, and add cases for truncated paths and matching text outside paths.

**CX2-2 — Major — [thread comparison](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:5904) — Claim D.** The comparison accepts a leaf whose description merely starts with the example’s description followed by ` — `. The probe below accepts `hello — different description` for the example description `hello`.

Smallest fix: compare the complete description using a representation that distinguishes it from the rendered state, and add this case.

**CX2-3 — Minor — [port pattern and message](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:5727) — Claim E.** The target says “no port” when `TCP port is 8123` is present, and refuses the innocent phrase `a port 4 files`. The corrected plan prescribes a finite pattern, so these examples also show the limit of what the message can claim.

Smallest fix: make the message describe the pattern’s actual coverage; if the intended contract is to recognize these natural-language forms, extend the pattern and add both cases without dropping the prescribed matches.

**CX2-4 — Major — [row-run self-test](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-explain-waves.py:11056) — Claim G.** The corrected plan accepts a new page whose timestamp equals the start, but `rows_run` expects a strict `>` comparison. The probe below shows the page rule accepts equality while the self-test’s comparison returns false. A clock or filesystem that returns equal timestamps can therefore fail the case.

Smallest fix: use the same non-before comparison as the page rule, while still checking that an existing page’s timestamp changed.

The following command produced the evidence for all four findings. It created and removed its own scratch folder:

```bash
python3 - <<'PY'
import os, runpy, shutil, sys, tempfile
p = tempfile.mkdtemp(prefix='w4-review-')
try:
 os.mkdir(p+'/home'); os.mkdir(p+'/pages')
 os.environ.update(HOME=p+'/home', EXPLAINER_SERVE_ROOT=p+'/pages', PYTHONDONTWRITEBYTECODE='1')
 sys.dont_write_bytecode=True; sys.path.insert(0,'scripts')
 m=runpy.run_path('scripts/check-explain-waves.py',run_name='review_module')
 row=m['W4_ROWS'][11]; obs=m['_w4_row_obs'](row); obs['paths']=['/tmp/unreadable/project/scratch']
 for key in ('with no page','after a snapshot'): obs[key]['out']='NOT READ /tmp/unreadable/project'
 print('cut path:',m['w4_row_rule'](row,obs)[0])
 t='- fix · backlog #2 · hello'; goal='└─ fix\n   └─ ⬜ backlog #2 · hello — different description — open'
 print('different description:',m['w4_thread_shown'](t,goal))
 kept='goal-tree.py --print\nCANNOT RUN\nsession-state.py --add\n1. a\n2. b\n3. c\n4. d\n'
 for s in ('TCP port is 8123','a port 4 files'):
  print(s,m['w4_command_text_rule']({'text':kept+s,'files':['goal-tree.py','session-state.py']})[0])
 t=123456; ran={'at':t,'before':None,'after':(m['W4_THREAD_WORDS'].encode(),t)}
 print('equal timestamps:',m['w4_page_faults']('page',ran,'new'),ran['after'][1]>ran['at'])
finally: shutil.rmtree(p)
PY
```

```text
cut path: True
different description: True
TCP port is 8123 True
a port 4 files False
equal timestamps: [] False
```

## Held

- **A:** Inspection found literal comparisons for the heading and table, plus a comparison of the records against the literals.
- **C:** The inspected follower drops the tested comment forms, refuses unquoted `*` and `~`, and stops after a named command fails. The tested comment parsing returned the expected portions for `a#3`, quoted `#`, and escaped `#`.
- **F:** `python3 scripts/check-plan-code.py --anchors .` returned: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11410 entries read under .`
- **H:** A scratch run of `--only w4-missing-input-R2,w4-missing-input-R3,w4-missing-input-R4` reported all three MET. Its exit was 1 because the invocation did not require those targets.
- **I:** **Not a loosening** at the flagged master paths. The subset extraction preserves the same set expression and copy operation; the other flagged functions and cases, and the flagged `goal-tree.py` and `regen-pages.py` lines, have no change in the requested diff.

## Not checked

- **A:** I did not execute every possible cell, heading, row and order mutation.
- **B:** The finding covers truncated paths; I did not exhaust every quoted, resolved, nested and trailing-slash form.
- **C:** I did not exhaust all shell syntax or run an unbounded-duration experiment.
- **D:** I did not execute every relation and special character. A no-reference thread is not an allowed input to the current `goal-tree.py` parser: its grammar requires a backlog or PR reference.
- **E:** I did not enumerate all Markdown spellings.
- **F:** I did not run the mutation sweep, as instructed, so I did not independently establish that every `expect` is killed by exactly its named case or measure the growth row.
- **G:** I did not run every new or changed case under every machine, clock, load and order.
- **H:** I did not rerun all nineteen targets or audit every message and docstring.
- **I:** The answers below cover every flagged line; I did not establish that every unrelated gate in the repository is unchanged.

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
