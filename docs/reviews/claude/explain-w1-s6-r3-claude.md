Reviewed head: 0739866c9c6c99cf83154c1d6c2cdb9843796eb8

# Explain wave 1 S6 (PR #674, plan Tasks 8–10, backlog #762) — round 3, Claude half

Adversarial review. Codex skips this round by alternation. The aim was to refute the r2 fold (3fecc4c9, bc04570f) first, then
the whole `git diff origin/master...HEAD`. All mutation experiments ran in `git archive HEAD | tar -x` copies under the session
scratchpad, never in the worktree.

## The r2 fold — what was tried, and what held

### H1 redesign: is the seed compared as whole-page bytes?

I applied four independent edits, one per copy, with no monkeypatching. Each was checked with `seed_is_current()` and then the
full `brief-compose.py --self-test`.

| Copy | Edit | `seed_is_current()` | self-test |
|---|---|---|---|
| base | none | True | rc 0, 279/279 |
| (a) extractor | `extract_tray` wrapped so its CSS gains `/*xtr*/` (a source edit, not the suite's own 99% patch) | False | rc 1: "⭐ the seed is current…" FAIL, plus 4 idempotence cases |
| (b) composer chrome | `compose()` emits an extra `<meta name="x">` after the charset | False | rc 1: only "⭐ the seed is current…" FAILs |
| (c) seed edit | one byte in `seed-page.html` (`<body>` → `<body> `) | False | rc 1: only "⭐ the seed is current…" FAILs |
| (d) shared chrome | `page_chrome.chrome_css()` gains `/*chrome*/` | False | rc 1: only "⭐ the seed is current…" FAILs |

All four go red, so H1 is fixed. `main` and `seed_now` both call `compose_page` (`scripts/brief-compose.py:853`), and the
shipped seed's bytes have nothing applied to them.

### M1: does the symlink refusal cover every path component?

These runs were real CLI processes, with `cwd` set to the project and `--source` set to the seed:

| # | Layout | Result |
|---|---|---|
| 1 | `docs -> outside`, with no `outside/explainers` | refused, rc 1; nothing created in `outside` |
| 2 | `docs -> outside`, with `outside/explainers` present | refused, rc 1; nothing written |
| 3 | `docs/explainers -> outside` | refused, rc 1 |
| 4 | `docs/explainers` a dangling link | refused, rc 1; the link target is not created |
| 8 | case 3 with a trailing `/` on the variable | refused |
| 9 | `p/docs/../docs/explainers`, where `docs` is a link | refused (lexical normalisation, then `lstat`) |
| 5 | the project reached through a symlinked path (legitimate) | rc 0; the page is written in the project |
| 6 | a relative `EXPLAINER_SERVE_ROOT=docs/explainers` in a fresh project | rc 0; the root is created |
| 10 | `cwd` ≠ project, and the variable names another project's EXISTING symlinked `docs/explainers` | rc 0; written through the link |

Case 10 is not a regression. The shape test applies only to the `cwd` project, and before S6 any existing directory was
accepted, as `~/explainers -> …/docs/explainers` still relies on. The contract (`explainer-delivery.md` §1) runs every command
from the project's top directory.

Every path component is covered (`docs`, then `docs/explainers`). The race between the check and the `mkdir` is a separate
question; it is F1 below.

### Did the fold break what round 1 fixed?

The fold touched only `brief-compose.py`, the seed, the fixture and the manifests. I checked each round-1 fix:
- The fresh-project root is still created (cases 5 and 6).
- The real-half detection, the reference-namespace scope and the rc-4 harness handling are untouched by the fold, and their
  suites are green (table below).

Nothing regressed.

## Findings

### F1 — Low — fix-induced: yes — a check-then-act gap between the `lstat` refusal and `main`'s `mkdir`

Locations: `scripts/brief-compose.py:126` (`if not own.exists(): return own`) and `:2027`
(`out.parent.mkdir(parents=True, exist_ok=True)`).

The r2 fold moved root creation out of `served_root` and placed it after `compose_page`. The window between the `lstat` check
and the `mkdir` now spans the whole compose. `mkdir(parents=True)` follows a symlink placed in that window.

**Reproduction (ran):** I ran `main()` in-process with `cwd` set to a fresh project whose `docs/` was real and empty. I wrapped
`compose_page` so that, after composing, it replaced `proj/docs` with a link to `outside`. Result: rc 0, and
`outside/explainers/2026-12-01-brief-first.html` plus its fragment were written outside the project.

**Threat model:** none is stated. Neither `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` nor
`explainer-delivery.md` nor the docstring mentions a race or a concurrent actor. The docstring's claim, "a project's pages stay
inside the project", is unqualified.

**Severity:** Low. The swap needs a concurrent local actor that can already write both the project and the target. The guard
works as a misconfiguration guard, not as a security boundary.

**Fix (either one):**
- re-`lstat` `docs` and `docs/explainers` immediately before the `mkdir`, and re-check after it; or
- state the bound in the docstring: a misconfiguration guard, with no concurrent writer assumed.

### F2 — Low — fix-induced: no — a non-dated tray page outranks every dated page as "newest", and a stale-seed red aborts the suite with a misleading message

Location: `newest_tray_page`, `scripts/brief-compose.py:860`. It sorts by `q.name` in reverse, and its docstring says "a page's
name carries its date".

`docs/explainers/` already holds tracked non-dated pages: `dashboard-archive.html`, `frag-plan-mode-question.html` and
`work-lines-archive.html`. Letters sort after `2026-…`, so these names all outrank every dated page. None of them carries a
tray today, so `newest_tray_page` still returns `2026-11-29-brief-explain-wave1-spec-walkthrough.html`.

**Reproduction (ran, in the base copy):** I copied an older tray-bearing page with a different tray
(`2026-08-13-explanation-money-guard-converged-8ba3183.html`; 38 pages carry a tray that differs from the newest) to
`docs/explainers/how-to-ask.html`. `newest_tray_page` then picked it. `--self-test` exited rc 1. The failure was not the
seed-current case: the run ended at `[FAIL] the suite runs to completion without raising`, with
`raised: SystemExit('brief-compose: this page has a WORKING theme toggle, but its light palette does not cover every token…')`.

Two consequences:
- `seed_is_current` raises instead of returning False when the "newest" tray does not compose with the seed fragment. The
  remaining cases do not run, and the message names neither the seed nor `--reship-seed`.
- `--reship-seed` in that state would ship the older tray, or refuse.

It is red, not a false pass, so Low. The same name sort existed in r1's `_newest`, so it is not fix-induced.

**Fix (all three):**
- sort only names that match `^\d{4}-\d{2}-\d{2}-`;
- catch `SystemExit` inside `seed_is_current` and return False, naming the cause;
- make the case's failure detail say "re-run `brief-compose.py --reship-seed`". No failure output mentions it today: `grep
  reship` finds it only in the stamp constant, the docstrings and the flag's help.

### F3 — Low — fix-induced: yes — a fresh project composed without `--source` is told to "create it"

Location: `scripts/brief-compose.py:840`.

In r1, `served_root` created the root before `find_source`. Since r2 it does not, so a fresh-project compose without
`--source` now reaches `find_source`'s branch "no explainer directory at … For a project's first page, create it and re-run
with --source …". That contradicts `explainer-delivery.md` §1, which says "the composer creates the missing
`docs/explainers/` itself".

**Reproduction (ran):** case 7 above. A fresh `p7` with no `--source` gives rc 1 and that message, and nothing is created.

The advice is harmless, because following either half works. It is still a second, conflicting instruction.

**Fix:** drop "create it and" when `root` is the `cwd` project's `docs/explainers`.

## rc table (all at head 0739866c, in the worktree unless noted)

| Command | rc | Result |
|---|---|---|
| `ask_answerer.py --self-test` | 0 | 128/128 |
| `brief-compose.py --self-test` | 0 | 279/279 |
| `check-explain-wave1.py --self-test` | 0 | 86/86 |
| `check-fixture-variation.py --self-test` | 0 | 67/67 |
| `check-plan-code.py --self-test` | 0 | 508/508 |
| `check-reference-namespace.py --self-test` | 0 | 54/54 |
| `check-selftest-counts.py --self-test` | 0 | 62/62 |
| `explainer-serve.py --self-test` | 0 | 416/416 |
| `fixture_git.py --self-test` | 0 | 66/66 |
| `regen-pages.py --self-test` | 0 | 130/130 |
| `check-explain-wave1.py --run --require <ci.yml list>` | 0 | all 12 required MET (incl. page-root-per-project); NOT MET closure-generator, closure-runner, generator-suite-without-hook and NOT RUN hook-suite-without-hook — none required, all S4/S5 (unmerged PRs #671/#673) |
| `check-selftest-counts.py --jobs 6` | 0 | 98 scripts declare a count, every one verified by running it |
| `check-sweep-growth.py --base origin/master` | 0 | growth 664.1 s, allowance 665 s |
| `check-reference-namespace.py --base origin/master` | 0 | no bare `#N` added in 15 surfaces |
| brief-compose self-test, copies (a), (b), (c) and (d) | 1 each | seed-current case red in each (table above) |
| brief-compose self-test, base copy with a non-dated older-tray page | 1 | aborted at "suite runs to completion without raising" (F2) |

## NOT RUN

- **The brief-compose mutation sweep** (`check-plan-code.py --mutate`, 149 entries). Not run: it would exceed the per-command
  time bound. The kills of the 13 re-anchored or new entries are taken from the r2 coordinator record, not re-verified here.
- **The other touched manifests' sweeps.** Not run, for the same reason.
- **`test:integration` and `test:e2e`.** Not applicable: the diff touches no app code.

VERDICT: CONVERGED
