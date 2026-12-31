<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — Major — [goal-tree.py:6798](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:6798) — claims A and D.** The second `default_out({})` call is outside the new composer-load guard. `_sibling` imports afresh, so a composer that becomes unreadable between the two calls raises instead of producing the required refusal.

I ran `HOME=<scratch-home> EXPLAINER_SERVE_ROOT=<scratch-pages> TMPDIR=<scratch-tmp> python3 <scratch>/second.py`. The probe made the first composer load succeed and the second raise `ImportError`:

```text
composer loads: 2 result: 'raised ImportError: second load failed' printed: '' wrote: []
```

The smallest fix is to guard both page-root lookups with the same refusal handler. The round 3 ruling’s statement that CL3-1 is fixed is therefore incomplete.

**CX4-2 — Major — [goal-tree.py:6787](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:6787) — claim B.** A runner-started plain command has no explicit `--out`; it therefore needs `default_out()` and refuses when the composer cannot load. `regen-pages.py` launches the generator without arguments.

I ran `HOME=<scratch-home> EXPLAINER_SERVE_ROOT=<scratch-pages> TMPDIR=<scratch-tmp> python3 <scratch>/probe.py`, using the runner environment and a composer load that raises `SyntaxError`:

```text
args= [] regen= True rc= 2 output= 'CANNOT RUN — scripts/brief-compose.py did not say where pages go (SyntaxError: bad composer): put that file back, then build the page again. Nothing was logged or written.\n' wrote= []
```

To meet B, give the runner a reliable destination independent of the broken composer, and exercise that actual runner invocation. This must retain the served-path guard for direct runs.

**CX4-3 — Major — [goal-tree.py:10566](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:10566) — claim C.** If the first timed build raises, the suite exits before recording the named time-limit case. The cleanup does restore `_sibling`, the clock and `subprocess.run`, but the case does not go red under its own name.

I ran `HOME=<scratch-home> EXPLAINER_SERVE_ROOT=<scratch-pages> TMPDIR=<scratch-tmp> python3 <scratch>/cases.py`, with `write_page` raising on `slow.html`:

```text
raised before named case: RuntimeError build failed
restored sibling, clock, run: True True True
```

Catch the build exception inside the case, retain the `finally` cleanup, and pass a failure value to its named assertion.

**CX4-4 — Major — [goal-tree.py:10596](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:10596) — claim C.** The direct-build case tests only `SyntaxError`. A wrong implementation that catches only `SyntaxError` at the new guard passes all three changed cases while allowing `ImportError`, missing functions and unreadable files to escape.

In a scratch copy, I narrowed that handler from `except Exception` to `except SyntaxError`, then ran `HOME=<scratch-home> EXPLAINER_SERVE_ROOT=<scratch-pages> TMPDIR=<scratch-tmp> python3 <scratch>/cases.py`:

```text
PASS explain wave 4 cut 2: the second run has what is left of the one time limit
PASS explain wave 4 cut 2: a composer that will not load leaves the page without its box, and it is said
PASS explain wave 4 cut 2: with a composer that will not load a direct build is refused in one line that names it
```

Exercise at least one non-`SyntaxError` load failure through the direct-build guard and assert the absence of both page and snapshot writes.

**CX4-5 — Minor — [goal-tree.py:6798](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:6798) — claim F.** **A loosening:** the direct served-page gate now permits a project with no registered runner to write the home served page. Master refused that path regardless of registration. The coordinator identifies this as permitted by the approved specification; it remains a loosening under the merge detector’s stated definition.

`git show origin/master:scripts/goal-tree.py | rg 'a.page and a.out.resolve'` output:

```text
if a.page and a.out.resolve() == DEFAULT_OUT.resolve() and not os.environ.get(_SS.MAIN_CHECKOUT_ENV):
```

The scratch `cases.py` probe, with no runner and the page root unset, output:

```text
no runner, home served path: rc 0 wrote ['home/explainers/goal-tree.fragment.html', 'home/explainers/goal-tree.html', 'project/.claude/goal-tree-log.jsonl']
```

No code fix is proposed for the approved behavior; the merge-gate answers must record the loosening.

## Held

- **A:** The first page-root lookup catches ordinary exceptions; the scratch syntax-error trial printed one refusal and wrote nothing. The second lookup does not hold, as in CX4-1.
- **C:** The injected timed-build exception restored all three patched globals. The changed cases passed for the narrowed-handler counterexample in CX4-4.
- **D:** The current unmodified suite passed `1166/1166`; the ruling correctly describes the two exception types and the one-second clock increment present in the cases.
- **E:** `python3 scripts/check-plan-code.py --anchors .` exited 0: `every mutation anchor resolves exactly once ... 126 manifests, 11444 entries`. `python3 scripts/goal-tree.py --self-test` reported `1166/1166 self-test cases passed`; `python3 scripts/brief-compose.py --self-test` reported `353/353 passed`.
- **F:** The page-writing call rewrite and the two `regen-pages.py` documentation lines do not loosen their paths. The served-page gate does, as in CX4-5.

## Not checked

- **A:** I did not separately trial every combination of unreadable file, missing function, `--page`, explicit `--out`, and `served_root` refusal.
- **B:** I did not launch the full regeneration workflow; the probe used its documented argument and environment contract.
- **C:** I did not inject a build exception at every build site or verify every possible unrelated failure.
- **D:** I did not rerun the three historical mutations from the ruling.
- **E:** I did not run the mutation sweep, as instructed.
- **F:** The approved specification’s authorization does not change the factual merge-gate answers below.

The scratch folder was removed; `git status --short` produced no output.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct run with no registered runner can write the home served page that master refused
LOOSENING-CHECK 2ee3a62ea535: finding: a direct run with no registered runner can write the home served page that master refused
LOOSENING-CHECK ba6e3033008f: finding: a direct run with no registered runner can write the home served page that master refused
LOOSENING-CHECK e625d61f4336: finding: a direct run with no registered runner can write the home served page that master refused
LOOSENING-CHECK 10f1d57f7a89: finding: a direct run with no registered runner can write the home served page that master refused
LOOSENING-CHECK 48881d62a577: not a loosening
LOOSENING-CHECK 5ff26a8e5e1c: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening

VERDICT: NOT CONVERGED
