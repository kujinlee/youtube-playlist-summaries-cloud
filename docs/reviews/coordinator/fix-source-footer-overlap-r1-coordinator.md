# Round 1 — `fix-source-footer-overlap` — coordinator — fold (REDESIGN: the footer leaves `position:fixed`)

```yaml
round: 1
subject: fix-source-footer-overlap
fixes_nontrivial: true
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-CL-F1, severity: Blocking, aim: deliverable, fix_induced: false, component: source-footer, disposition: fixed}
  - {id: R1-CL-F2, severity: High, aim: deliverable, fix_induced: false, component: source-footer, disposition: fixed}
  - {id: R1-CL-F3, severity: Medium, aim: deliverable, fix_induced: false, component: source-footer, disposition: fixed}
  - {id: R1-CL-F4, severity: Low, aim: deliverable, fix_induced: false, component: source-footer, disposition: fixed}
  - {id: R1-CL-F5, severity: Low, aim: deliverable, fix_induced: false, component: source-footer, disposition: fixed}
  - {id: R1-CL-F6, severity: Medium, aim: deliverable, fix_induced: false, component: footer-self-test, disposition: fixed}
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: source-footer, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: source-footer, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: footer-self-test, disposition: fixed}
```

Both halves reviewed `c22979780` and both showed in a real browser that the first attempt (body padding, a width cap,
click-to-hide) leaves the footer on top of the Ask tray's Send and Close. The cause was the shape: a `position:fixed`
bar at maximum z-index. Padding moves only in-flow content, so no amount of padding moves a fixed bar off a fixed tray.
No patch that keeps the bar fixed can fix this, so the fold is a **redesign**, logged as such in
`docs/reviews/decision-scheme/decision-log.jsonl` before round 2.

**The redesign.** `source_footer()` now returns an ordinary in-flow `<div id="ex-source">`: `display:block`,
`width:fit-content`, `max-width:100%`, `overflow-wrap:anywhere`, centred with a top margin. It has no `position`, no
z-index, no `<style>` rule, no `onclick` and no ✕. `page_body()` appends it AFTER the Ask panel, so it is the last
non-script thing in the body. Content after `</body>` is placed at the end of the body by the parser, so the footer is
the page's last line. The text and the `page_markup.escape(label)` call are unchanged. The index page calls the same
function at the end of its document (`index_html`'s last `+` in `scripts/explainer-serve.py`), so it gets the same
fix with no separate edit.

## R1-CL-F1 (BLOCKER) = R1-CX-H1 (High): the footer covers Send and Close in the open tray

Fixed by construction: an in-flow element cannot sit above a fixed one. The fixed tray (z-index 50) paints over the
footer when they meet. Measured with headless Chromium (Playwright from the main checkout's `node_modules`). The real
page `docs/explainers/2026-12-17-walkthrough-backlog-status-facet.html` was loaded with this branch's
`source_footer()` output appended, using the reviewer's 187-character label. The tray was opened (`#tray.on`) and
`document.elementFromPoint` was read at the centre of each button:

| viewport | scroll | Send centre hits | Close centre hits | footer `position` | footer height |
|---|---|---|---|---|---|
| 1280x800 | top | `sendbtn` | `closebtn` | static | 38 |
| 1280x800 | bottom | `sendbtn` | `closebtn` | static | 38 |
| 375x700 | top | `sendbtn` | `closebtn` | static | 89 |
| 375x700 | bottom | `sendbtn` | `closebtn` | static | 89 |

Control: the same harness on `HEAD`'s `source_footer()` returned `ex-source` for both buttons in all four rows. So the
harness does detect the defect. With the tray closed and the page scrolled to the end, the footer's centre hits
`ex-source` at both widths (bottom 792 of 800, and 692 of 700), so the footer is fully reachable.

## R1-CL-F2 (High) = R1-CX-M1 (Medium): the 4rem padding does not track the footer's height

Fixed by removal. There is no padding rule. Because the footer is in flow, its own height is part of the document, and
the page's existing bottom padding sits below it like any other last line.

## R1-CL-F3 (Medium): click-to-hide swallows the first click meant for Send

Fixed by removal. There is no handler, and the footer is never over Send (F1).

## R1-CL-F4 (Low): the appended `body{padding-bottom:4rem}` lowers a page's larger padding

Fixed by removal. The `<style>` element is gone, so a page's own `padding` is untouched.

## R1-CL-F5 (Low): the hide does not survive the live reload

Moot, so dispositioned fixed. Nothing is hidden any more, so there is nothing to persist.

## R1-CL-F6 (Medium) = R1-CX-M2 (Medium): the case asserts the fix's tokens, not the property; the index is unchecked

Fixed. The new `footer_in_flow_and_last(doc)` PARSES the served document with `html.parser`. It returns `""` only
when there is exactly one `#ex-source`, its own `style` has no `position` of fixed, sticky or absolute, and nothing
but scripts and whitespace follows it. Otherwise it returns the reason. Two cases use it: the
`⭐ #627 FAILS-IF: every served HTML page's footer names its source — master, unmerged, generated` case, for three
served pages, and the index condition in `⭐ #627 r1 (Codex 5, Claude F1): THROUGH do_GET on a temp clone …`.
Red/green was proved on a scratch copy outside the repository (`git archive HEAD` plus this file):

| mutation | result |
|---|---|
| none | 571/571, rc 0 |
| `position:fixed;right:.5rem;bottom:.4rem;z-index:2147483647;` restored in the footer's style | 569/571, rc 1: the two cases above fail |
| `position: Sticky ;bottom:0;` (spacing and case varied) | 569/571, rc 1: the same two |
| `<p>after</p>` emitted after the footer, before the Ask panel | 570/571, rc 1: the FAILS-IF case fails |

The case's name is unchanged, so the existing manifest entry "#627 FAILS-IF: the source footer is never appended"
still names it. Its anchor (`    extra += source_footer(served.label)`) still resolves once
(`check-plan-code.py --anchors`, rc 0). No new manifest entry was added. The restored-`position:fixed` mutation above
was run by hand; adding it to the manifest would need a `sweep-growth.jsonl` row, which is left to the coordinator at
landing.

## Bounds

- The property is checked on the MARKUP, not the layout. A page whose own CSS targets `#ex-source`, or a fixed element
  of a page's own, is outside it. The browser table above is the layout evidence for one real page at two widths.
- "Last line" is in DOM order. A page that puts its own fixed control over the bottom of the document (the Ask tray
  does) will cover the footer while the tray is open. That is the intended direction: the control stays usable.
