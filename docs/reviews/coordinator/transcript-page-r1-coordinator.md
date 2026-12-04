# Round 1 — `transcript-page` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: transcript-page
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: page-render, disposition: fixed}
  - {id: R1-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: page-render, disposition: fixed}
  - {id: R1-CL-H1, severity: High, aim: tests, fix_induced: false, component: page-render, disposition: fixed}
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: build-write, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: refresh-route, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: sections, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: shipping, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: sections, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: page-render, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: build-read, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: build-write, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: tests, fix_induced: false, component: server-selftest, disposition: fixed}
```

**Subject:** the side job `transcript-page` at `d624d41c` (`git diff 0a9abace d624d41c`, 12 files): a /transcripts
page on the explainer server, its Refresh route and its registrations. Both halves reviewed `d624d41c`, both
NOT CONVERGED.

**Agreement — the BLOCKER, found by both halves independently.** The build escapes every transcript text, and the
self-test checks that. But when a section opens, or a search matches it, the page's JavaScript decodes the text,
passes it to the vendored `marked` (no sanitiser) and assigns the result to `innerHTML`
(`scripts/transcript_browser.py:454-456`). A transcript line `<img src=x onerror=…>` or `[x](javascript:…)`
becomes live. Claude proved it end to end on a test server: the payload's same-origin POST to /transcripts/refresh
returned 200. Same-origin script also reaches /questions (starts a model run) and /regenerate, and can send every
transcript to any host, since the response carries no CSP. Transcript content is untrusted: it holds web pages,
file contents and other sessions' text.

**R1-CL-H1:** the escaping case reads only section titles, and no case runs the page's JavaScript. All three of
each half's hand mutations stayed green at 22/22: removing `html.escape` from `md()`, replacing markdown with plain
text, writing the output directly instead of by atomic rename, skipping symlinked files.

**R1-CX-H1:** `ensure_ignored` checks the final path, not the temporary `.<name>.<pid>.tmp`. With a custom output
whose ignore rule names only the final file, an interrupted replace left the temp file untracked and holding the
transcript text. **R1-CL-L3:** `ensure_ignored` also lets the write through when git cannot run. Fix both by
restricting output to the ignored cache directory, failing closed, and removing the temp file on failure.

**R1-CX-M1:** `cross_site(None, host)` is False, so /transcripts/refresh accepts a request with no Origin.
Require a present, matching Origin on this route only; do not change the shared predicate's other callers.

**R1-CX-M2:** `sections()` keeps one current section across all sessions after sorting their records together, so
interleaved sessions put session A's reply under B's prompt. **R1-CL-M2:** a teammate message from another agent is
classified as the owner's prompt and passes the owner-only filter.

**R1-CL-M1:** the shipping declaration adds `transcript_browser.py` to a package's installed files without
`marked.min.js`, so an installed plugin always answers /transcripts with 500; the server's docstring says the
module is not shipped. Decision (revised during the fold): it IS shipped, with `scripts/vendor/marked.min.js` beside
it, and the docstring is corrected. Leaving it out is impossible while the shipped `explainer-serve.py` imports it:
`check-shipping-sets --closure` reports that as a gap, and making the import optional would only hide it from the
checker.

**Lows:** L1 search highlighting garbles `&lt;` when the query is `lt`/`gt`/`amp`; L2 one unreadable `.jsonl` fails
the whole build (skip it and say how many were skipped); L4 the server's transcript cases leak a temp directory.

**Coordinator decision on the BLOCKER fix**, so the fold does not guess: defence in two layers. (1) Configure
`marked` so raw HTML in the source is rendered as escaped text, and only `http:`, `https:`, `mailto:` and `#`
URLs survive in links and images. (2) Serve /transcripts with a Content-Security-Policy that forbids connections
and form posts anywhere but the server, plus `object-src 'none'` and `base-uri 'none'`. The tests must RUN the
page's render path (node is available) over hostile inputs and assert no element with an `on*` attribute and no
`javascript:` URL comes out. A check of the HTML source is not enough; that is what H1 found.

REVIEW GAP: none — both halves ran.
