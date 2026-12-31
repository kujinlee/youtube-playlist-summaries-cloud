<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER: a worktree without the registration can overwrite the served page.**  
Place: [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/goal-tree.py:6751). Claims A and J.

The guard reads registration from the executing tree. A linked worktree can lack `scripts/explainer-pages.json` while its main checkout has a runner. The worktree then writes both the served page and the main checkout’s log. The old guard refused the same destination regardless of registration.

I ran a scratch fixture with a real linked Git worktree, a registered runner in its main checkout, no registration in the worktree, and the scratch home’s `explainers` symlinked to the served root:

```text
$ HOME=<scratch>/home EXPLAINER_SERVE_ROOT=<scratch>/pages \
  TMPDIR=<scratch>/tmp python3 <scratch>/worktree-probe.py
main runner: True worktree runner: False
main rc, changes: (2, [])
worktree: (0, "goal tree: snapshot logged -> .claude/goal-tree-log.jsonl
goal tree page -> <scratch>/worktree-world-4/pages/goal-tree.html
...", ['pages/goal-tree.fragment.html', 'pages/goal-tree.html',
      'project/.claude/goal-tree-log.jsonl'])
served page replaced: True
main log written: True
```

Smallest fix: make the guard also account for the main checkout’s registration before permitting a served-page write, and add a real worktree case where the two registrations differ.

**CX-2 — MAJOR: the runner case passes without writing a page.**  
Place: [regen-pages.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/regen-pages.py:2250). Claim G.

The named case promises that the runner writes the goal tree where the server reads it. Its stand-in replaces its arguments with `--print-out`; the assertion compares only the printed path and `generated_page`. It never observes a page or fragment. For example, a launcher that supplies an incorrect `--out` to the real generator could evade this particular case because the stand-in discards the launcher’s arguments.

```text
$ nl -ba scripts/regen-pages.py | sed -n '2250,2255p;2263,2265p;2271,2272p'
2250  # ... a stand-in that asks the real one for
2251  # its `--print-out` ...
2254      f"import runpy, sys\nsys.argv = [..., '--print-out']\n"
2264      rc, said = launch("goal-tree.py", 60, tmp / "gt1115")
2265      return (rc, said == str(served / "goal-tree.html"),
             _srv_t11.generated_page("goal-tree") == served / "goal-tree.html")
2271  case("explain wave 4 cut 1: the runner writes the goal tree page where the server reads it",
2272       ...)

$ HOME=<scratch>/home EXPLAINER_SERVE_ROOT=<scratch>/pages \
  TMPDIR=<scratch>/tmp python3 scripts/regen-pages.py --self-test
...
173/173 self-test cases passed
```

Smallest fix: launch a fixture generator that writes the page and fragment, then assert their locations and the server’s marker location.

**CX-3 — MINOR: the required spend-log entry is absent.**  
Place: [Global Constraints](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md:87).

The constraints require each task to append measured agent minutes to the Wave 4 section. The subject diff has no spend-log change:

```text
$ git diff --name-only 039052ce8 bd3e7595e | rg 'spend-log|goal-tree|regen-pages'
docs/goal-tree-answers.json
scripts/goal-tree.py
scripts/mutations/goal-tree.json
scripts/mutations/regen-pages.json
scripts/regen-pages.py
```

Smallest fix: append the measured task minutes in the required format.

## Held

- **A/J:** The ordinary registered-main-checkout refusal held in the scratch reproduction, but the worktree bypass is a **loosening** at the guard in CX-1.
- **C/D:** The inspected runner passes a set root as an absolute path to the generator; the server and runner use `SERVED_ROOT_PAGES` for the goal tree. The unset default remains `~/explainers/goal-tree.html`. The server and runner suites passed.
- **E/F:** The changed dispatch delays page-root and registration reads until a page or its path is requested. A repository search found no remaining importer of the removed goal-tree `DEFAULT_OUT`.
- **H:** `python3 scripts/check-plan-code.py --anchors .` reported all anchors resolving exactly once and manifest counts matching pins. `check-sweep-growth.py` reported 210.8 seconds of growth covered by 211 seconds of allowance.
- **I:** The changed answers-file description names the page root and `--print-out`.
- The three self-tests returned `1154/1154`, `575/575`, and `173/173`. Documentation integrity passed. The scratch folder was removed, and `git status --short` was empty.

## Not checked

- **A:** The full cross-product of option abbreviations, case variants, symlinks, environment settings and working directories was not executed. CX-1 establishes a counterexample.
- **B:** I did not execute every combination of missing, relative and absolute roots from both working directories.
- **C/D:** I did not run an end-to-end rebuild through a live server or inspect the owner’s page.
- **G/H:** I did not run the mutation sweep or individually apply every mutation, verify every `expect`, or establish a wrong implementation that passes *every* case. CX-2 identifies a case that does not prove its named behavior.
- **I:** I did not establish that every historical document reference to the former home is current guidance.
- The vocabulary check could not read its catalog because the local Docker daemon was unavailable; it reported `CANNOT RUN`.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a worktree without registration can overwrite the served page while its main checkout has a runner
LOOSENING-CHECK 2ee3a62ea535: finding: a worktree without registration can overwrite the served page while its main checkout has a runner
LOOSENING-CHECK ba6e3033008f: finding: a worktree without registration can overwrite the served page while its main checkout has a runner
LOOSENING-CHECK e625d61f4336: finding: a worktree without registration can overwrite the served page while its main checkout has a runner
LOOSENING-CHECK 10f1d57f7a89: finding: a worktree without registration can overwrite the served page while its main checkout has a runner
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
