Reviewed head: c22979780131f374b1f713b1044edd30f63756c9

# fix-source-footer-overlap — round 1 — Claude half

Reviewed: `git diff origin/master...HEAD -- scripts/explainer-serve.py` (`source_footer()` and the
backlog #627 footer case in `_serve_copy_cases`). Baseline: `python3 scripts/explainer-serve.py --self-test`
on this worktree: **571/571 passed**, rc 0.

How I tested layout: headless Chromium (Playwright), on `about:blank`, with a document built from
(a) the Ask tray CSS and markup copied verbatim from
`docs/explainers/2026-12-17-walkthrough-backlog-status-facet.html` lines 130-134 and 1155-1163,
opened (`#tray.on`), and (b) the exact string `source_footer()` returns for a real long label,
`source_label("no-copy", None, "0123456789abcdef", note="the fetch of origin/master FAILED: timed out
after 30 s, so the copy may be stale")` (187 characters). I hit-tested the centre of each tray button
with `document.elementFromPoint`. Nothing was run on port 7391; no tracked file was edited.

## Findings

### F1 — BLOCKER — the reported defect is not fixed: the footer still covers Send and Close in the open tray
`scripts/explainer-serve.py:2751-2756`

The Ask tray is `position:fixed;bottom:0;z-index:50` (page CSS, line 130 of the page above). Body
`padding-bottom` moves only in-flow content; it cannot move a fixed element, so it does nothing for
the tray. The footer is also fixed, at `bottom:.4rem` with `z-index:2147483647`, so it sits on the
tray's bottom row — exactly where `.trow` (Send / Close) is. `max-width:calc(100vw - 1rem)` is not a
cap that helps: with `right:.5rem` and no `left`, the box could already only grow to about the
viewport width, and that is what it does with a long label.

Reproduction (tray open, long label above):

| viewport | footer box | Send centre hits | Close centre hits |
|---|---|---|---|
| 1280x800 | left 0, width 1272, height 38 (2 lines), top 755 | `ex-source` | `ex-source` |
| 375x700 | width 367, height 89 (5 lines), top 605 | `ex-source` | `ex-source` |

So on both a desktop and a phone width, the owner's report ("the footer sat on top of the Send and
Clear buttons when its label was long") still reproduces. The only remedy is the click-to-hide,
which the user has to discover, and which costs them a click that does not send (F3). A fix needs to
keep the footer off the tray: for example, place it at the TOP (or the left) while `#tray.on`, raise
the tray above it, shrink it to one line with `white-space:nowrap;overflow:hidden;text-overflow:ellipsis`
and a narrow `max-width`, or give the tray a bottom inset equal to the footer's measured height.

### F2 — HIGH — the padding is a fixed 4rem and does not track the footer's real height
`scripts/explainer-serve.py:2751` (`<style>body{padding-bottom:4rem}</style>`)

The footer's height depends on the label length and the viewport width; the padding does not. At
375x700 the long label wraps to 5 lines (89 px) while 4rem is 64 px. Scrolled fully to the bottom
with the tray closed, the page's last paragraph's bottom is at y=636 and the footer's top at y=605;
`elementFromPoint` at the last line returns `ex-source`. The docstring's promise ("the page is
padded below by the bar's height, so its last line scrolls clear") is therefore false for any
label that wraps beyond about three lines. At 1280 wide it held (last line bottom 736, footer top 755).
Fix: measure (`document.body.style.paddingBottom = el.offsetHeight + margin + 'px'` from a small
script, updated on resize), or prevent wrapping (single line, ellipsis) so a fixed figure is true.

### F3 — MEDIUM — the footer swallows the first click meant for the control beneath it
`scripts/explainer-serve.py:2752` (`onclick="this.remove()"`)

Because the footer is on top (max z-index), a click aimed at Send lands on the footer. Reproduced at
375x700: a click dispatched at Send's centre fired the footer's handler (the footer was removed) and
Send's click listener did NOT run (`firstClickSent: false`). The user sees the bar vanish and their
question not sent. Before this change the click did nothing at all, so this is not a regression in
reachability, but it means hiding does not make the overlap harmless: the first attempt at the
covered control always fails. The handler itself does not stop propagation and cannot affect clicks
outside its own box, so it swallows nothing it is not already covering.

### F4 — LOW — the appended rule LOWERS the bottom padding of pages that already set a larger one
`scripts/explainer-serve.py:2751`

The `<style>` is appended after the page's own stylesheet with the same specificity (`body{}`), so
it wins. Pages that declare more than 4rem get less: e.g.
`docs/explainers/2026-10-06-brief-dev-process-speed.html` (`body{...;padding:2.2rem 1.25rem 5rem}`)
drops from 5rem to 4rem. Use `padding-bottom:max(4rem, <existing>)` semantics — e.g. a script that
only increases, or `body::after{content:"";display:block;height:...}` which adds to rather than
replaces the page's padding.

### F5 — LOW — the hide does not survive the live reload
`scripts/explainer-serve.py:3456` with `RELOAD_JS`

The footer is re-emitted on every request and `onclick` removes only the DOM node; the page's
live-reload client reloads on change, and the footer (and the overlap) come back. Persisting the
choice (e.g. `sessionStorage`) would make the hide stick for the visit.

### F6 — MEDIUM — the self-test asserts the fix's tokens, not the property, so it passes with the defect present
`scripts/explainer-serve.py:4900-4903`

The case checks `"body{padding-bottom:" in body and 'onclick="this.remove()"' in body`. Those are
the mechanism's own strings. It goes red if either is deleted (see mutation results below), but it is
green on the tree that F1 and F2 reproduce on: nothing asserts that the footer does not overlap the
tray or that the padding is at least the footer's height. A property-level check (even a pure one:
the footer is single-line/ellipsised with a width cap below the tray's free space, or is moved while
the tray is open) would have caught F1. The case also does not cover the index page, which emits
the footer through a second call site (`scripts/explainer-serve.py:1547`); the index case at
line 5323 checks only `id="ex-source"`.

Mutation results (scratch copies of `scripts/` from `git archive HEAD`, under the session
scratchpad `fsfo-pad/` and `fsfo-hide/`; the tracked file was not edited):

| mutation | result |
|---|---|
| drop `'<style>body{padding-bottom:4rem}</style>'` (replaced by `''`) | 570/571, rc 1; the only failing case is "⭐ #627 FAILS-IF: every served HTML page's footer names its source" |
| drop `onclick="this.remove()" ` | 570/571, rc 1; the same single case fails |

So check 5 holds as far as it goes: removing either piece turns the named case red, and only that case.

## What I tried to break and could not

- **Escaping (check 2).** `page_markup.escape` is applied to the label; the label is element text,
  not an attribute or script. `source_footer('<script>alert(1)</script>"&')` emits
  `&lt;script&gt;alert(1)&lt;/script&gt;&quot;&amp;`. The JS (`this.remove()`) and the `title` are
  constants; no label reaches either. The `✕` is a constant.
- **Parsing (check 4).** The emitted string parsed in Chromium into one `style` and one `#ex-source`
  div with the text and the `span` inside it; `onclick` ran. It is appended after `</html>`, which
  the HTML parser reparents into `body` (the pre-existing behaviour of this footer).
- **Click scope (check 3).** The handler is on the footer only; it does not `preventDefault` or
  `stopPropagation`, so clicks outside its box are untouched (F3 is about clicks inside it).
- **CSP.** The served pages that carry a Content-Security-Policy are `/transcripts` (with a nonce),
  which do not go through `page_body`; no explainer page I found blocks inline style or handlers.

VERDICT: NOT CONVERGED
