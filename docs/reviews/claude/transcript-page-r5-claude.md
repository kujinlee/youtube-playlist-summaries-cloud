Reviewed head: ee16c612ee5ea44fd4940e3fa00404797c93a77c

# transcript-page (PR #699) — adversarial code review, round 5, Claude half

Subject: `git diff c5a8d10f ee16c612` — the CI fix. `explainer-serve.py` now loads the transcript browser through
the `"transcripts"` key in `scripts/explainer-pages.json`, and the PR/master-push sweep timeout goes from 65 to 70
minutes, with the matching pin in `check-merge-ready.py`. Codex sits this round out (alternation). Round 5 is past
the cap, so only a BLOCKER is fixed; every other finding is reported for filing.

All inputs were synthetic. No real transcript text was read into this review or quoted in it.

## Findings

### R5-CL-B1 — BLOCKER: the transcript loader imports code from OUTSIDE scripts/ through a symlink placed after registration

- **Where:** `scripts/explainer-serve.py:1558-1568` (`_transcript_module`), and `:1342` (the index link uses the
  same check).
- **What happens:** `register_pages` checks containment only when the named file already exists
  (`:459`, `(transcripts.exists() or transcripts.is_symlink()) and not _resolves_inside(...)`). That is deliberate,
  so that an install without the file can still start. But `_transcript_module` checks only `path.is_file()`. That
  call follows symlinks. The function then runs `spec_from_file_location(key, path)` on the **unresolved**
  registered name. So, for as long as the server runs, either of these leads to code from outside scripts/ being
  run:
  1. The name is ABSENT at `start`, which is exactly the explain wave-1 install state that this fix invites, and
     `scripts/<name>` is later created as a symlink to a file outside scripts/.
  2. The name is PRESENT and contained at `start`, and is later swapped for such a symlink. A swap made before the
     first request is loaded. A swap made after the first load is only read on the next restart.
- **Evidence:** an in-process probe that loads the head's `explainer-serve.py` into a temp scripts/ (script at
  `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r5b/probe.py`; the fixture module writes a
  marker at an absolute path OUTSIDE scripts/ when it is imported):
  ```
  reg (absent): regen-pages.py
  before link: (404, 'not installed: transcripts')
  after link: loaded= True outside code ran= True None
  reg (present): regen-pages.py
  swap after start: loaded= True outside code ran= True
  ```
- **Why this is a BLOCKER, not an accepted residual:** the brief lists "the registration loader able to import
  code from outside scripts/ (symlink …)" as a BLOCKER. This file already settled the same question for the page
  runner. At review r2 (Codex High 2), the runner's containment was re-checked at USE, and the RESOLVED path is
  what runs (`:3133-3145`, the comment "a runner swapped for a link out of scripts/ after `start` is refused"). The
  only residual accepted there is the instant between that check and the exec. The transcript loader has no
  re-check at use, so its window is the server's whole lifetime. The module it loads runs in-process (it is
  imported, not a subprocess), and it owns the CSP and the Origin rule.
- **Fix:** in `_transcript_module`, set `real = _resolved_inside(path, path.parent)`.
  - If `real is None`: answer `(404, NOT_INSTALLED_TRANSCRIPTS)` when nothing exists at the name (neither
    `exists()` nor `is_symlink()`). Otherwise answer a 500 refusal, "the registered transcript module no longer
    resolves to a file in scripts/ — not loaded".
  - Key the module on `real`, and load `real` rather than `path`.
  - Make the index condition at `:1342` use `_resolves_inside(TRANSCRIPT_MODULE, TRANSCRIPT_MODULE.parent)`
    instead of `is_file()`.
  - Add a case with two variants: register with the name absent, then plant `scripts/<name>` as a symlink to a
    module outside, then GET. Also register with the name present, swap it for the symlink, then GET. The
    expected result is a refusal with the outside marker never written. Add a mutation that restores
    `not path.is_file()` and is expected to go red on that case.

### R5-CL-L1 — LOW: the server suite no longer composes the real module with the real handler

- **Where:** `scripts/explainer-serve.py` `_transcript_cases` (from about `:5009`). The removed cases are
  `csp_sent` and `dns_prefetch_sent`.
- **Evidence:** the server cases now drive a synthetic module. They prove pass-through: "passes the module's
  status, body and EVERY header through unchanged", and the real `_send` emits every extra header.
  `transcript_browser.py --self-test` proves that `page_response` returns the nonce CSP, `img-src 'self'`,
  `X-DNS-Prefetch-Control: off` and a fresh nonce per response, and checks the git-ignored output path (cases
  11-14 and 23-25 of its 48). Taken together the security properties hold on the module-present path. I also
  confirmed that the real registration resolves to `scripts/transcript_browser.py` and loads it with
  `page_response` present. But no single case drives the REAL module through the REAL handler. A drift in the
  shape of `page_response`'s return value (for example, headers moved into the body tuple) would pass both suites.
- **Fix (file it):** add one `transcript_browser` case, NOT RUN when the module is absent, that registers the real
  module and asserts the CSP nonce and the DNS-prefetch header on a driven GET with a synthetic world.

### R5-CL-I1 — INFO: the registration accepts `"transcripts"` naming the runner itself, or any other bare script

- **Where:** `scripts/explainer-serve.py:455-460`.
- **Evidence:** the trust rule is the runner's: any bare `.py` name in scripts/. There is no marker check like
  the runner's `EXPLAINER_PAGE_RUNNER = True`. So `"transcripts": "regen-pages.py"` would import the runner
  in-process at the first GET. Nothing is crossed: it is in scripts/ and the registration is tracked. Noted only
  as an asymmetry with the runner.
- **Fix (optional):** require a module marker such as `TRANSCRIPT_BROWSER = True`, read by AST before the import,
  as the runner's marker is.

## Each BLOCKER clause, tried

| Clause | Result |
|---|---|
| Transcript text runs script in the served page, or leaves the machine without a click | Not refuted by the diff. Page rendering is unchanged in `transcript_browser.py`, and its suite (48/48) covers the nonce CSP, `img-src 'self'` and `connect-src 'self'` |
| Real transcript text in a tracked file | None in the diff. The fixtures are invented (`fixture transcripts page`) |
| A security property lost on the module-present path | Not lost. The headers pass through unchanged (server case), and the module emits them (module suite). Composition gap: L1 |
| The loader imports code from outside scripts/ | **REFUTED → R5-CL-B1** (symlink at use time). Path traversal, `/`, and a non-`.py` name are refused at registration (8 trigger cases) |
| The wave-1 install still crashing | Not crashing. `check-explain-wave1.py --run --only server-suite-wave1-only` → `MET … rc 0 — self-test: 454/454 passed` |
| 65→70 loosens anything else | No. The only non-comment line changed in ci.yml is the `&sweep-limit` line. Its alias `SWEEP_TIMEOUT_MINUTES` is the same limit by design. The pin moved in step in `check-merge-ready.py:335`. `sweep-costs.py --fit` reports `FITS — other: … 3794 s against a 4080 s budget (70 min …), 7% to spare`, and the schedule is unchanged (130) |

## Hand reverts of the new fixes (each in a `git archive` copy of the head, never in this tree)

| Revert | Result |
|---|---|
| A: `_transcript_module` imports `transcript_browser` by name again (the pre-fix load) | RED: 449/454, 5 transcript cases fail |
| B: an ABSENT registered file refuses the registration (drop the `exists() or is_symlink()` guard) | RED: 453/454, "a registered transcripts file ABSENT from scripts/ is not installed" |
| C: the index links /transcripts unconditionally | RED: 453/454, "the index links /transcripts only when a transcript module is registered AND installed" |

## rc table

| Command | rc | Tally |
|---|---|---|
| `python3 scripts/explainer-serve.py --self-test` | 0 | 454/454 |
| `python3 scripts/transcript_browser.py --self-test` | 0 | 48/48 |
| `python3 scripts/check-explain-wave1.py --self-test` | 0 | 134/134 |
| `python3 scripts/check-merge-ready.py --self-test` | 0 | 464/464 |
| `python3 scripts/check-explain-wave1.py --run --only server-suite-wave1-only` | 1 (MET, not in `--require`) | 1 met, 0 not met |
| `python3 scripts/sweep-costs.py --fit` | — | FITS on both events |

## NOT RUN

- No live probe on port 7419. The probes were in-process, because a live GET of /transcripts would build from
  real transcripts.
- The mutation sweep for the 12 new `explainer-serve.json` entries (local runs are scoped out by the 10-minute
  refusal).
- `check-explain-wave1.py --acceptance`.
- `test:integration` and `test:e2e` (not touched by this diff).
- Codex half (alternation).

VERDICT: NOT CONVERGED
