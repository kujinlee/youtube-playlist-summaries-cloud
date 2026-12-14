Reviewed head: a96c1beff48607aa3bbdf40848597661f5df2f89

# legacy-explainer-inventory: round 3, Claude half (backlog #814)

Scope: the round-1 fold (92c54db19, 04b463eef) in `scripts/check-explainer-inventory.py`, its mutation manifest, and the
`page_markup` readers it calls (`_events`, `historical`, `has_historical_banner`, `with_historical_banner`; `page_markup.py`
is unchanged on this branch). Adversarial: for each fold claim I tried to build an input that refutes it. Declined findings
R1-CL-L1, R1-CL-L5, R2-CX-M1 and R2-CX-L1 are not re-raised.

## What was run (at a96c1beff; every `--stamp` ran on a copy under the session scratchpad)

| Check | Result |
|---|---|
| `python3 scripts/check-explainer-inventory.py` | 0 problems over 44 pages with no fragment and 2 fragments with no page, rc 0 |
| `python3 scripts/check-explainer-inventory.py --self-test` | 43/43, rc 0 (also 43/43 under `/usr/local/bin/python3.12`, 3.12.9) |
| `python3 scripts/page_markup.py --self-test` | 323/323, rc 0 |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-explainer-inventory.py` | 38 mutations, 38 killed, 38 attributed to the case each names, rc 0; tree clean afterwards |
| `stamp()` on a copy of the real `docs/explainers/` + inventory | 0 written, every file byte-identical (sha1 before and after) |

## The fold's claims, tried

1. **Empty population is CANNOT RUN.** Holds. The guard tests for tracked pages directly under `docs/explainers/`
   (`main`, `if not any("/" not in name for name in pages)`), after the no-inventory guard. Two cases get through by design:
   (a) every remaining page is composed, which gives an empty population and makes any listed name an R2 FAIL, which is
   loud; and (b) a tree with fragments only, which is refused. I found no input where a lost population reads as clean.
2. **Empty inventory is CANNOT RUN.** Holds. `parse_inventory(...) == ({}, [])` is true for comments only, blank or
   whitespace lines only, and the empty file. An indented ` # x`, a CRLF line, a BOM-prefixed name and a space-separated
   line each produce a problem or an R1/R2 FAIL, so none is silently empty.
3. **The population is top-level only.** Holds at both readers: `population` drops every name containing `/`
   (`fragments` too, so `sub/x.fragment.html` does not pair with a top-level `x.html`), and `working_population`
   iterates the directory with no recursion. R6 still reads subdirectory pages.
4. **`--stamp` reads membership from the working tree.** Holds. An untracked fragment removes its page from the set
   (M.11). A listed name with `/`, or one absent from the working tree, is skipped.
5. **Validate-before-write.** Holds for preparation failures. Every read and every `stamped` runs before the first
   `write_text`. A member with no `</title>`, or with a mark and no body and no `</style>`, raises `CannotRun` naming the
   page, and nothing is written. Write-time failure (R2-CX-M1) was declined and is not re-raised.
6. **The title is placed by the parser.** Holds within one Python version for comment and script decoys, an SVG title
   first (the stated bound), uppercase tags, a `<![CDATA[...]]>` decoy and a `<textarea></title></textarea>` decoy
   (Python 3.14). Two inputs refute it. Both are Low, and both are below.

## Findings

### Blocking

None.

### High

None.

### Medium

None.

### Low

**R3-CL-L1 — the title is placed by the LOCAL parser's reading, which differs from the reading under CI's pinned Python.**
`scripts/check-explainer-inventory.py:173` (`stamped`, via `page_markup._events`). CI runs the check on Python 3.12
(`.github/workflows/ci.yml`, `python-version: '3.12'`). This checkout's `python3` is 3.14.4, and the two `html.parser`
versions read a title's content differently: 3.14 treats it as RCDATA, while 3.12.9 parses markup inside it.
Failing input: a listed page whose head is `<title>a <!-- </title> --></title>`. Under 3.14 `--stamp` puts the meta after
the first `</title>`, and 3.14's `historical` reads it, so a second stamp writes nothing. The written page, read under
3.12.9: `historical` = None, `has_historical_banner` = True. CI would then report R4 ("declares no meta, run --stamp")
and R6 ("shows a historical banner but declares no mark"), and re-running `--stamp` locally would not change the page.
The mirror case is `<textarea></title></textarea>` before the title: 3.12.9's parser emits an end-`title` event at
offset 22 (inside the textarea) and 3.14 does not. No listed page has markup inside its `<title>` (checked all 46).
I did not verify the patch level of CI's 3.12. Fix: refuse (raise `ValueError`, which becomes the page-naming
`CannotRun`) when the text between the title start tag and the chosen end tag contains `<`. Either version's reading is
then unambiguous. Alternatively, state the bound in the docstring. **fix_induced: yes** (the parser-based placement is
the R1-CL-L2 fold; the earlier text search read the same under both versions).

**R3-CL-L2 — the end of the `</title>` tag is found by `text.index(">", pos)`, which a quoted `>` in the end tag
defeats.** `scripts/check-explainer-inventory.py:173`. Failing input: `<head><title>z</title x=">"></head><body>x</body>`
on a listed page in a copy. Stamp 1 writes the meta inside the end tag's attribute value
(`</title x="><meta name="historical" content="r">">`), so `historical` = None. Stamp 2 writes a second copy. Only on
the third run does a mark parse, leaving two `name="historical"` strings in the file. The end tag is valid HTML that
browsers tokenise the same way, but no page has one. Fix: after building the result in `stamped`, require
`page_markup.historical(result) == reason`, else raise `ValueError` (then `CannotRun`, nothing written). That one
postcondition also turns any future misplacement into a refusal rather than a bad write. Taking the insertion point from
the next event's offset instead of `index(">")` would remove the cause. **fix_induced: yes** (the `_events` +
`index(">")` placement is new in the fold).

**R3-CL-L3 — `--stamp` silently ignores a malformed inventory line and exits 0.**
`scripts/check-explainer-inventory.py:222` (`entries, _ = parse_inventory(inventory)`). Failing input: append
`zz-new.html historical` (a space, not a TAB) for an unstamped page in a copy. `--stamp` reports
"stamped 0 file(s); commit them, then run the check" and exits 0. The check then names the line, so the gap is one
extra round trip. Fix: when `parse_inventory` returns problems, print them and exit 2 before writing.
**fix_induced: no** (the pre-fold `stamp` discarded the problems the same way).

**R3-CL-L4 — `--stamp` normalises line endings on a page it writes.** `scripts/check-explainer-inventory.py:229,236`
(`read_text` / `write_text` in universal-newline mode). Failing input: a listed page saved with CRLF. After `--stamp`
no `\r` is left anywhere in the file, which contradicts "Nothing else in the document changes". No tracked page under
`docs/explainers/` contains `\r` today. Fix: `open(..., newline="")` for both the read and the write.
**fix_induced: no** (pre-fold lines 205/208 did the same).

## Summary

The fold's five claims hold against every input I built, except two exotic title shapes (L1, L2) that the parser-based
placement introduced. Neither shape occurs in any of the 46 listed files. All 38 mutations are killed and attributed.
No Blocking or High finding.

VERDICT: CONVERGED
