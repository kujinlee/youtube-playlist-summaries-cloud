# Round 1 — `explain-w2-t12` — coordinator — NOT CONVERGED (Claude), NOT CONVERGED (Codex); folded

Subject: explain-plugin wave 2, Task 12 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`). A missing
or table-less `docs/backlog.md` is a named refusal pointing at a shipped template, and a first page gets the Ask tray
from the seed page. Both halves reviewed head `1afaec4c3`. Claude (`docs/reviews/claude/explain-w2-t12-r1-claude.md`)
reported NOT CONVERGED with 1 MEDIUM and 3 LOW. Codex (`docs/reviews/codex/explain-w2-t12-r1-codex.md`) reported NOT
CONVERGED with 1 MEDIUM, the same defect as Claude's L1.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-t12
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed, summary: "the seed retry loaded the composer in-process with no except; a composer raising at import (or lacking SEED_REMEDY/SEED_PAGE) gave rc 1 and no page"}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed, summary: "an unreadable or non-UTF-8 docs/backlog.md ended in a traceback; one reader, two named refusals now"}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed, summary: "the same defect as CX-M1, Claude's half"}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: declined, summary: "a | # | header only inside a code fence builds a 0-row page; parse treats fences as not special, by design"}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: regen-backlog-hook, disposition: fixed, summary: "the hook printed the coverage-refusal hint beside an rc-2 refusal; the hint is now printed for rc 1 only"}
```

## Rulings

Every code fix was written test-first, and each new case was seen red on the head's code (1afaec4c3) before the fix.
Every case runs in a staged world with a temporary HOME; the hook case too. The owner's `~/explainers` was not written.

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CL-M1 (a composer that will not load kills the generator) | **FIXED.** New `_seed_names()` loads the composer ONCE, inside `except (Exception, SystemExit)`, and returns `(SEED_REMEDY, SEED_PAGE)`, None when the tree has no composer, or a one-line reason. A reason skips the retry and keeps the trayless path, printing `(no first-page retry: scripts/brief-compose.py would not load, or lacks SEED_REMEDY or SEED_PAGE (<exc>))` under the existing `⚠ WITHOUT the Ask tray` line. The old code also executed the composer twice (once per attribute); now once. **Red first** (head code, staged world, `--out <w>/p.html`): a composer of `raise RuntimeError('composer broken at import')` gave `RuntimeError: composer broken at import`, `rc=1`, no page; a composer that refuses under `if __name__ == '__main__'` and defines neither name gave `AttributeError: module 'brief_compose' has no attribute 'SEED_REMEDY'`, `rc=1`. The two new cases were `[FAIL]` on the head's code (0 of the new cases passed). After: both `rc=0`, the page written trayless with the reason line. |
| R2 | CX-M1 = CL-L1 (an unreadable or non-UTF-8 backlog ends in a traceback) | **FIXED, with ONE reader.** `backlog_refusal()` became `read_backlog() -> (text, refusal)`: it reads the file once, strictly as UTF-8, and `main` parses the text it returns. `main`'s second `BACKLOG.read_text()` is gone, so the refusal and the build can no longer decode two ways (the head's refusal read `errors="replace"` and `main` read strictly). Two new refusal lines, each naming the path and what is wrong: `REFUSED: <path> cannot be read (PermissionError: Permission denied) — fix its permissions; nothing was written.` and `REFUSED: <path> is not UTF-8 text (invalid start byte: byte 0xff) — re-save it as UTF-8; nothing was written.` The template is not offered for these, because it is no remedy there. **Rc: `REFUSED_NO_BACKLOG` (2), not a new code.** rc 2 is already this script's "refused before building, nothing written, the line names the remedy" class (a refused page root, a bad data file, no backlog). Every caller treats any non-zero rc alike (Claude r1 enumerated `regen-pages.py`, Refresh and the hook), so a distinct code would be read by nobody. rc 1 stays a `ShapeError`, a backlog whose rows break the shape. **Red first** (head code): mode 000 gave `PermissionError: [Errno 13] Permission denied`, `rc=1`; a `0xff` inside a row gave `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 109`, `rc=1`; `\xff\xfe` just before `\| # \|` on the header line gave `REFUSED: <w>/docs/backlog.md holds no item table`, `rc=2`, about a file that has one. After: all three `rc=2`, one line naming the path, no Traceback, nothing made. |
| R3 | CL-L2 (`\| # \|` only inside a code fence) | **DECLINED.** `parse` treats fences as not special (`block_error`'s docstring), and behaviour 5 makes a header with no rows rc 0 by design. Making the refusal see fences would give the refusal and `parse` two meanings of "this file holds a backlog table", which `ITEM_HEADER` exists to prevent. Recorded as a bound. |
| R4 | CL-L3 (the hook's coverage hint beside an rc-2 refusal) | **FIXED.** `.claude/hooks/regen-backlog-page.sh` prints `If this is a coverage refusal…` only when the validation run's rc is 1. **The case lives in `regen-pages.py`'s backlog #493 hook harness**, which runs the hook in a scratch repository with a fake generator and a scratch HOME. It asserts both sides: val rc 1 → exit 2, refusal on stderr, hint present; val rc 2 → exit 2, refusal on stderr, hint absent. **Placement was measured:** a first version ran the hook from the generator's own suite, and W-5's required `w2-closure` and the explain-wave-2 closure step both went red (`gap: .claude/hooks/regen-backlog-page.sh — the package's own text reaches it, and its declaration omits it`), as did `check-shipping-sets`' pinned edge set (`gained: scripts/gen-backlog-page…`). It also contradicted plan Task 14 behaviour 3 ("the generator's suite no longer reads the hook"). So the case moved, and gen-backlog-page's count is 342, not 343. **Red first:** on the head's hook (0b9e9cb90) the case got `{1: (2, True, True), 2: (2, True, True)}` against `want {1: (2, True, True), 2: (2, True, False)}`, 166/167 there. After: 168/168. |

## Codex's LOOSENING-CHECK lines

Codex answered all 11 flagged ids with **not a loosening**, and this round agrees with each one:

`04e94cfb295c` `c26322fe4cca` `2083888ecbb5` `f945b7a9b7fd` `6febe25aabe4` `6f77197ba1ee` `b21181fae6a4` `d89dc989bdcb`
`9b2135f536f3` `973daded425c` `05b4bdd71cd3`

These lines come from a diff against origin/master, and the stack under this branch (explain-w2-t11, PR #787) is not
merged, so they are the stack's lines plus this task's. This fold loosens no gate. The refusal gains two conditions
(unreadable, non-UTF-8), the seed retry gains a guard that keeps the existing trayless path, and the hook's hint gains
a condition on what it prints. No exit path changes from non-zero to zero, except the composer-load failure. That one
was rc 1 and a lost page; it is now rc 0, a trayless page and the reason, which is plan behaviour 10's contract.

## Mutations

| Manifest | Count | Run (each mutation alone in a git-archive copy; only its named cases run) |
|---|---|---|
| gen-backlog-page | 139 → 142 | 3 new. The one reader decoding with `errors="replace"`: killed by the r1 CX-M1 bad-byte case (0/1). The reader catching only `IsADirectoryError`: killed by the r1 CX-M1 mode-000 case (0/1). The composer load catching only `ImportError`: killed by both r1 CL-M1 cases (0/2). 1 re-anchored: "the no-backlog refusal is deleted" now replaces `text, refusal = read_backlog()` with `BACKLOG.read_text(), None`, and it is still killed by behaviour 1 (0/1) |
| hook (by hand; a manifest `file` must be `scripts/<stem>.py`) | — | two hand mutants in git-archive copies, each run against `regen-pages.py --self-test`. The hint made unconditional: killed by the Task 12 r1 (Claude L3) case, got `2: (2, True, True)` (166/167). The hint deleted: killed by the same case, got `1: (2, True, False)` (166/167) |

`expected_mutations.py` now matches, and `check-plan-code.py --anchors .` resolves every anchor exactly once
(121 manifests, 9677 entries). The full sweep was not run.

## Route and bet

**ACCRETE.** These changes are one reader replacing the refusal function, one guarded loader for the seed names, one
condition in the hook, six cases (five in gen-backlog-page, one in regen-pages), and comments. None came from an earlier fold. This subject's decision-log row,
carrying the bet for round 2, was appended to `docs/reviews/decision-scheme/decision-log.jsonl` before round 2.

**Bound (not fixed here):** a run with no `--out` loads the composer through `default_out` (Task 11), and a composer
that raises at import still raises there. That path predates this task (base 59f3796ef has it). `--out`, which the
regen hook's validation run uses, is the path CL-M1 measured, and it is fixed.
