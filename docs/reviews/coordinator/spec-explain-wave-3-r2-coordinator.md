# Explain plugin wave 3 spec: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: spec-explain-wave-3
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Blocking
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "cut M is confined to key_link, but two callers lose a refused link: xview_html drops the label, fragment_parts turns None into the text None and links it"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "cut J refuses every symlink, while served_root, named as its one rule, follows one for a root outside the project"
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "items 3 and 8 still pass on wrong results: a page written by the first run, a missing refusal text, a skipped case under exit 0, exit 4 with no list"
  - id: CX-4
    severity: High
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "item 5 checks only hrefs that begin with a slash, so a dead same-page link passes"
  - id: CX-5
    severity: High
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "cut K and risk 4 say the page itself warns of the missing tray as the backlog page does; the backlog generator only prints the warning"
  - id: CX-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "SERVED_ROOT_PAGES is also read by regen-pages.py, for the page root and for the failure marker; the cut names only the server"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

The coordinator read each finding against the code before ruling: `xview_html` filters with `if h`, `fragment_parts` returns
`str(entry.get("href", ""))`, `served_root` states its symlink bound, the backlog generator's fallback writes the fragment
and prints, and `regen-pages.py` reads `SERVED_ROOT_PAGES` twice.

Rulings:

- CX-1: cut M covers the callers too. Every caller of `key_link` whose link may be refused is traced and listed with what it
  draws then: the label as plain text, never nothing and never `None`. Section 9's "the callers were listed, not each
  traced" goes, because they now are. The price is worked out again from that list.
- CX-2: the existing bound of `served_root` is adopted as it is. The spec states it and changes no shared rule.
- CX-3: each item's FAILS IF names every observation the item states. Item 8 fixes the expected number of cases, compares
  the names of the cases that did not run with a written list, and asks for exit 4 exactly when that list is not empty.
- CX-4: item 5 resolves same-page links against the ids of the same page as well.
- CX-5: the page ends as the backlog page ends: the warning is printed, the page does not carry it. The text is corrected
  and nothing is added to the price. Question 3 tells the owner exactly that.
- CX-6: `regen-pages.py` is named as a reader, with both of its uses.

Is this thrashing? No. Round 1 reviewed a first draft, so none of its findings came from an earlier fold. This is the first
round with findings in text that a fold wrote.
