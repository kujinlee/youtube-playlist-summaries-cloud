Reviewed head: 0347397879d863dff3fa8ab96e013f6a537812af

# Round 3 — `subject-s2-backlinks` (backlog #475 slice S2) — Claude half

Scope: the r2 fold (`git diff 3d3f06b56..HEAD`: c99d701e3 `page_title` skips a head `<template>`'s content and adds
cases 1.24/1.25; 034739787 the sweep-growth row), then the whole slice (`git diff origin/master..HEAD`). Codex sits
this round out by alternation. Python 3.14.4 locally; CI pins 3.12.

## Checks run (worktree at 034739787, main checkout's node_modules symlinked in, removed afterwards)

| Check | Result |
|---|---|
| `page_markup.py --self-test` | 316/316, rc 0 |
| `gen-backlog-page.py --self-test` | 264/264, rc 0 |
| `gen-goals-page.py --self-test` | 104/104, rc 0 |
| `brief-compose.py --self-test` | 339/339, rc 0 |
| `check-shipping-sets.py --self-test` | 241/241, rc 0 |
| `check-shipping-sets.py --map docs/marketplace/components.json` | `0 gaps`, rc 0 |
| `check-plan-code.py --mutate . --only scripts/page_markup.py` | 152 mutations, 152 killed, 152 attributed, 0 survivors, rc 0 (1m58s; a diagnostic slice, not the gate) |
| scratch mutants (copy of `scripts/` outside the repo, below) | 2 killed, 3 survived |

## Hunt 1 — the template count in `page_title` (scripts/page_markup.py:1004-1023)

Probed directly (`page_title` is pure) on 3.14.4:

| Input | Result | Browser |
|---|---|---|
| nested `<template><template><div>` then `</template></template><title>Real` | `Real` | `Real` |
| `<title>` inside a nested template, real title after | `Real` | `Real` |
| unclosed `<template>` then `<title>T` | `""` | `""` (all inert) |
| stray `</template>` then `<title>T` | `T` | `T` |
| `<TEMPLATE>…</Template>` case variants | `T` | `T` |
| template in the body | `T` (scan stopped at `<body>`) | `T` |
| `<template shadowrootmode=open>` | `T` | `T` |
| `<template>` in a comment / in a `<script>` string | `T` | `T` |
| `<svg><title>` inside a head template | `T` | `T` |
| `<template/>` then `<title>T` | **`T`** | `""` (see L2) |
| `<noscript><div></div></noscript><title>T` in head | **`""`** | `T` with scripting on (see L3) |

No input loops: the function is one pass over `_events`. No real title was lost and no wrong title taken for any
in-subset input. The decrement is floored, so a stray `</template>` cannot go negative — but nothing witnesses the
floor (L1).

## Hunt 2 — case 1.25's dup-fd probe (scripts/page_markup.py:2272-2294)

Mutated on a scratch copy (`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/rvs2r3/`):

- **Reader through a different descriptor** (`path.read_bytes()` then the size check): KILLED by 1.25 —
  `got (True, False, 0, True)`; the dup's offset stays 0, so the `> 0` control and the `big.html == cap` control both
  go red.
- **`os.pread(fd, 1 << 30, 0)`** (reads the whole page without moving the offset; mmap behaves the same): KILLED by
  1.25, same tuple. The probe cannot pass while blind: a read it cannot see fails the control rather than passing the
  bound.
- The one shape that would pass with the defect present is a reader that reads past the cap and then `lseek`s back
  to cap + 1 — adversarial, not a plausible regression. Not a finding.
- Ambient failure: none found. Each dup is held until its offset is read, so no descriptor number can be reused
  under it; `dup` sharing the file offset is POSIX (macOS and Linux). A future BUFFERED correct reader (`os.fdopen`)
  would over-read and turn 1.25 red — a false red, never a false green. Not a finding.

## Hunt 3 — the rest of the slice

- **Card and row links:** `attach_explainers` (gen-backlog-page.py:1877, gen-goals-page.py:721) are kind-aware and
  keyed on the exact row number / current slug; former slugs are noted, not attached. Covered by 3.x / 4.x cases.
- **Hostile titles:** a title containing `backlog #9`, `PR #12`, a URL or `<b>` goes through `explained_html`
  escaped, and the generators' later `link_html` pass does NOT nest a second `<a>` inside the drawn link (probed:
  one anchor each).
- **Home pages with no subject page:** `explained_html([])` is `""`, the card gains nothing, and both `.explained`
  rules are emitted only when some card carries one (gen-backlog-page.py `explained_css`, gen-goals-page.py
  `explained_rule`); the CSS variables they use exist on each page.
- Nothing new found above Low.

## Findings

### L1 — LOW — the template depth's floor has no witness (fix_induced: yes)

- **Where:** scripts/page_markup.py:1011, `max(template - 1, 0)`; case 1.24 at :2262.
- **Failure scenario:** the mutant `template - 1` (floor removed) survives all 316 cases. With it, a page whose head
  has a stray `</template>` before its `<title>` drives the depth to -1, which is truthy, so every later event is
  skipped and the real title is lost (`""` instead of `T`). Today's code is correct; nothing would notice it
  regressing.
- **Evidence:** scratch copy, mutant `max(template - 1, 0)` → `template - 1`: `316/316 passed`, rc 0. Probe of the
  real code on `<head></template><title>T</title>`: `'T'`.
- **Fix:** add `page_title("<head></template><title>T</title>")` → `"T"` to case 1.24, and a manifest entry for the
  floor-removed mutant. Introduced by the r2 fold (c99d701e3), so fix-induced.

### L2 — LOW — a self-closed `<template/>` is not counted (fix_induced: no)

- **Where:** scripts/page_markup.py:1010, `kind in ("start", "end")`.
- **Failure scenario:** html.parser reports `<template/>` as `startend`; a browser ignores the self-closing flag and
  opens a template, so everything after it is inert and the page has no title. `page_title` returns the inert title.
  The page is outside the supported subset (`subset_problems` reports a non-void self-close), so this is a hostile
  page drawing a wrong label, not a wrong link.
- **Evidence:** `page_title("<head><template/><title>T</title>")` → `'T'`. Scratch mutant counting `startend` as a
  start also passes 316/316 — no case decides either way. Not fix-induced: the pre-fold code returned the same `T`.
- **Fix:** either count `startend` template as a start, with a case, or state in the docstring that an out-of-subset
  `<template/>` is not modelled. File.

### L3 — LOW — a head `<noscript>` holding a body element ends the head (fix_induced: no)

- **Where:** scripts/page_markup.py:1001 (`_HEAD_CONTENT`) with :1018.
- **Failure scenario:** with scripting on (every browser that renders these pages), a `<noscript>` in the head is raw
  text, so a `<div>` inside it does not end the head and a `<title>` after it is the page's. `page_title` stops at
  the `<div>` and returns `""`, so the card link falls back to the file name. No page under docs/explainers/ has a
  `<noscript>` or `<template>` today (grep), so this is latent.
- **Evidence:** `page_title("<head><noscript><div></div></noscript><title>T</title>")` → `''`. From the r1 fold's head
  bound (CL-F5), not the r2 fold.
- **Fix:** skip `<noscript>` content in the head the way `<template>` is skipped, with a case; or file as accepted.

### Notes, not findings

- Scratch mutant dropping the `not inside and` guard (line 1010) survives, but is equivalent on 3.14 (title is RCDATA,
  so no tag events occur inside it). On a 3.12 without that parser change, both forms already diverge from a browser
  on `<title>a<template>b</template>c</title>` (`abc`/`ac` vs `a<template>b</template>c`); a page outside the subset.
- `page_title` takes only the head's title; a browser's `document.title` takes the first HTML `<title>` anywhere
  (case 1.24 asserts `""` for a title after a body `<div>`). That is the r1 design decision (CL-F5), recorded here
  only so it is not re-found.

## Verdict reasoning

Three Lows, no Medium or higher. One (L1) is caused by the r2 fold, and it is a missing witness for a correct clause,
not a behaviour defect. Round 3 is the last round before the cap; per §0 Q4c these are FILED. Whether L1 plus round
2's two fix-induced Lows count as thrashing (two consecutive rounds of fix-induced findings in `page-markup-title`)
is the coordinator's call. I flag it: L1 is in the same component as R2-CX-L1.

VERDICT: CONVERGED
