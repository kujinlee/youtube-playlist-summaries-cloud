Reviewed head: e18b9a6f6184296a83d74a4dc73878a1954dddbb

# transcript-page, round 3, Claude half (adversarial code review)

Subject: (a) the round-2 fold `79eea91b..5a6af993`; (b) the master merge `e18b9a6f`.
Worktree `.claude/worktrees/review-tp-r3-cl`, detached at e18b9a6f. Every hostile input below is synthetic. No
transcript text from a real session appears here.

## Summary

| Severity | Count |
|---|---|
| BLOCKER | 0 measured (F1 would be one if a live browser probe confirms it; see F1) |
| High | 1 (F1) |
| Medium | 1 (F2) |
| Low | 0 |
| Info | 2 (F3, F4) |

The round-2 fold holds against everything I could run. Under jsdom, at the served URL and as a file:// page, no
hostile image form produced an `<img>` whose resolved URL is off this origin. The live CSP header is as claimed and
its nonce changes per response. The merge's numbers re-derive exactly. The one High is NOT fix-induced: it has been
there since the page's first commit (dc50f3ea), and nothing exercised it before this round.

## Findings

### F1 — High (a BLOCKER by the brief's definition if confirmed live) — NOT fix-induced
**A link's HOSTNAME can leave the machine as a DNS lookup with no click on the link: browsers DNS-prefetch anchor
hosts on http:// pages, and the CSP cannot stop that.**

- **Where:** `scripts/transcript_browser.py:536-537` (the `link` renderer keeps any `http(s)://` href). The page has
  no `x-dns-prefetch-control`, either as a header in `page_response` (`:466`) or as a meta in the template.
- **Evidence (measured, jsdom at `http://127.0.0.1:7421/transcripts`):** the input
  `[dnslink](https://synthetic-label.evil.example/) <https://autolink.evil.example/a> www.gfm.evil.example`
  renders as three anchors with hrefs `https://synthetic-label.evil.example/`, `https://autolink.evil.example/a` and
  `http://www.gfm.evil.example`. The live server's header (curl, port 7421) has no `X-DNS-Prefetch-Control`.
- **Evidence (INFERRED, not measured):** I recall that Chromium enables anchor DNS prefetch for documents whose
  scheme is `http` (not https) when its default "preload pages" setting is on. WebKit and Firefox behave the same
  way on http pages. This page is served over `http://127.0.0.1`. If that is right, opening a section (which is what
  renders its markdown) makes the browser resolve each link host. An attacker-chosen label such as
  `<transcript-text>.attacker-domain` then reaches the attacker's authoritative DNS server. CSP governs fetches, not
  DNS prefetch, so `default-src 'none'` does not cover it. Hover-preconnect ("anchor element interaction") is a
  second channel: it needs a hover but no click. **I could not run a real browser network or DNS probe, so treat
  "the lookup happens" as NOT VERIFIED.**
- **Falsifier:** in Chrome, serve a built page whose transcript holds `[x](https://probe-<rand>.<a domain you log
  DNS for>/)`, open the section, do not click, and watch the resolver log (or `chrome://net-export`) for the
  `probe-<rand>` lookup.
- **Fix:** put `<meta http-equiv="x-dns-prefetch-control" content="off">` FIRST in the page template's `<head>`. That
  covers both the served page and a file:// open, and every anchor is created after it, by `render`. Also send
  `X-DNS-Prefetch-Control: off` in `page_response`'s headers. Add a case that asserts both, and a mutation that
  removes each. As defence in depth, consider rendering a link's href as text plus a copy affordance instead of a
  live anchor. That is a product choice for the owner, not required by the fix.
- **Fix-induced:** no. The link renderer predates round 1, and the round-2 fold changed only images. Round 2's bet
  listed "link prefetch" as a failure observation, so a live confirmation would lose that bet.

### F2 — Medium — NOT fix-induced (round-1 fold)
**`explainer-serve.py`'s docstring declares 444 self-test cases but the suite runs 448, so `check-selftest-counts`
(which CI runs at `.github/workflows/ci.yml:823`) is red.**

- **Where:** `scripts/explainer-serve.py:69`.
- **Evidence:** `python3 scripts/check-selftest-counts.py --only explainer-serve.py transcript_browser.py` gives rc=1:
  `✗ explainer-serve.py: [DRIFT] the docstring declares 444 cases; the suite ran 448`. The history accounts for it:
  dc50f3ea added 6 cases and moved the docstring 438→444; 30400a25 (the round-1 fold) added 4 `transcripts:` cases
  and left the docstring at 444. The round-2 fold edited one case and added none; the merge did not touch the file.
  `transcript_browser.py`'s 46 matches its run.
- **Fix:** `# 448 cases`. Re-run `check-selftest-counts.py --only explainer-serve.py`.
- **Fix-induced:** no (round 1).

### F3 — Info — fix-adjacent, harmless
**Hand reversal C survives: `selfImg`'s `catch(e){return ''}` → `catch(e){return h}` leaves 46/46 green.**
It is an equivalent mutant. `new URL(h, location.href)` throws only on a string the browser's own URL parser also
rejects, for example `http://[x` or an out-of-range port. The `<img src>` attribute is that same string after `esc`
plus HTML-parse, so no request can follow. No case or mutation is needed. Recorded so that nobody counts the catch as
witnessed.

### F4 — Info — not fix-induced
**A same-origin image (the only kind now kept) can GET any of the server's routes.** For example, `![x](/latest)` or
any page path runs `fetcher.poke`, which starts a `git fetch` (rate-limited). The request carries no transcript text
off the machine: the path goes only to this server, and its log `docs/explainers/.serve.log` is git-ignored
(`.gitignore:178`). No GET route has a side effect that sends request data outward. No action is needed. Noted
because the brief asked about routes reachable from the page.

## What I attacked and saw hold

**(1) Exfiltration.** I built a page with a synthetic hostile transcript through `build()` and rendered it under
jsdom at `http://127.0.0.1:7421/transcripts` and at `file:///x/t.html`. Every `<img>` was listed with its RESOLVED
URL. Inputs: a reference-style image (`![r][r1]` + `[r1]: https://evil.example/…`); an image inside a link;
`https&#58;//`, `&#104;ttps://` and `&#x2F;&#x2F;`; `/\host`, `https:\\host`, `\\host`, `\/\/host`; credentials
(`https://127.0.0.1:7421@evil.example/…`, the http form too); tab and `%09` forms; leading and trailing whitespace;
`/%2F/host`; an image in a table cell; raw `<style>`, `style=`, `<link rel=prefetch>`, `<meta http-equiv=refresh>`,
`<base>`, and `<form>` with autofocus; and a fenced code block holding an `<img>`.
- **Served:** every remaining `<img>` resolves to `http://127.0.0.1:7421/…`. marked v12 passes entity text through
  undecoded, and `esc` round-trips it, so `&#104;ttps://evil…` becomes a same-origin PATH, not a remote host.
  `\\evil.example/bs3` became `/evil.example/bs3`, also same-origin. No `style`, `link`, `meta`, `base`, `form`,
  `input`, `iframe` or `script` element, and no `[style]` attribute, appeared in `<main>`.
- **file://:** zero `<img>` elements; `__pwned` undefined.
- **Live CSP (curl, port 7421, two GETs):** `default-src 'none'; script-src 'nonce-…'; style-src 'unsafe-inline';
  img-src 'self'; connect-src 'self'; form-action 'self'; object-src 'none'; base-uri 'none'; frame-ancestors
  'none'`. The two nonces differed. font-src, media-src, frame-src, worker-src and manifest-src all fall back to
  `default-src 'none'`. `style-src 'unsafe-inline'` cannot be reached: raw HTML renders as escaped text. A foreign
  Origin's GET got 403.
- **Redirect:** the only same-origin redirect is `/latest` → 302 to a local page, and CSP `img-src 'self'` re-checks a
  redirect target anyway.
- **Search highlighter:** it builds text nodes and `<mark>` from the owner's query, not from transcript text. The
  self-test's search path renders the hostile corpus clean.

**(2) Script.** The probe above and the shipped hostile corpus (direct, search, file://) gave `on: []`, `bad: []`
and `pwned: null`. Every Python-side insertion in `render()` (`:317-357`) goes through `html.escape`. Slot filling
is one pass, so a slot name inside transcript text is never filled. `NONCE_SLOT` cannot appear from transcript text
because `<` is escaped.

**(3) Hand reversals** (each restored with `git checkout`; the tree was clean afterwards):

| # | Reversal | Result |
|---|---|---|
| A | CSP `img-src 'self'` → `img-src 'self' https:` | RED, 45/46 (the "exactly 'self'" case) |
| B | image fallback emits `<a href=original>alt</a>` instead of `esc(text)` | RED, 41/46 (the alt-as-text and `bad` cases) |
| C | `selfImg` `catch(e){return ''}` → `catch(e){return h}` | GREEN, 46/46 — equivalent mutant (F3) |

The manifest's 3 new mutations also all died, inside the 42/42 run below.

**(4) The merge.** I ran the HEAD reader's `tracked` + `exec_edges` over `git archive origin/master` (dd74c779) and
got **384 / 704a0a3097ad615a**. That matches master's own pin. Over `git archive HEAD` and over the worktree I got
**387 / 8255b64aba2347ff**. Sorted diff: exactly `check-selftest-counts.py -> transcript_browser.py`,
`explainer-serve.py -> transcript_browser.py` and `transcript_browser.py -> fixture_git.py`, with 0 lost.
- The ci-layer `mutation-manifests` component lists 114 files, 114 unique: 113 `scripts/mutations/*.json` on disk
  (none missing) plus `expected_mutations.py`. `expected_count` 114 is honest.
- `sweep-costs.json` keeps both new targets (`ci-capacity.py`, `transcript_browser.py`), 113 target rows against
  master's 112. Both source lines are present. `check-plan-code`'s list names both.
- `check-sweep-growth.py --base origin/master`: growth 504.4 s against an allowance of 505 s (471 + 34), OK.
- The decision-log conflict is a union: transcript-page's row, plus master's build-811-t1, build-811-t2 and
  comp-suite-spec rows.

**(5) Other routes.** The fold changed only one `explainer-serve` case. The full suite passes 448/448; the docstring
drift is F2. Only `/transcripts` sends extra headers; `/` sends none, which is unchanged behaviour.

## rc table

| Command | rc | Output |
|---|---|---|
| `python3 scripts/transcript_browser.py --self-test` | 0 | 46/46 |
| `python3 scripts/explainer-serve.py --self-test` | 0 | 448/448 |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/transcript_browser.py` | 0 | 42 mutations, 42 killed, 42 attributed, 0 survivors (a diagnostic slice) |
| `python3 scripts/check-shipping-sets.py --self-test` | 0 | 214/214 |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS (schedule 3% spare, other 1% spare) |
| `python3 scripts/check-selftest-counts.py --only explainer-serve.py transcript_browser.py` (extra) | 1 | DRIFT, F2 |
| `python3 scripts/check-sweep-growth.py --base origin/master` (extra) | 0 | OK, covered by the allowance |
| live probe on 7421 (start, curl ×4, `--stop` with the same env) | 0 | stopped pid 3696; port free afterwards |

## NOT RUN

- A real-browser network or DNS probe, so F1's lookup is INFERRED, not measured. jsdom does no DNS prefetch.
- `python3 scripts/check-plan-code.py --self-test`, which would check its literal manifest total after the merge. I
  read the list but did not run the suite.
- The full mutation sweep (CI's job) and `test:integration` / `test:e2e`.
- `check-shipping-sets` measured with master's OWN reader on master's archive. I used HEAD's reader on both sides;
  it reproduced master's own pin of 384 / 704a0a3097ad615a.

VERDICT: NOT CONVERGED
