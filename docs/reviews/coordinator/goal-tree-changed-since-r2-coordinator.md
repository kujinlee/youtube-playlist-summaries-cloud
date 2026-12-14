# Round 2 — `goal-tree-changed-since` (backlog #392) — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: goal-tree-changed-since
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: since-route, disposition: fixed}
  - {id: R2-CX-M2, severity: Medium, aim: deliverable, fix_induced: true, component: since-route, disposition: fixed}
```

REVIEW GAP: claude — alternation (both halves ran round 1).

Codex: CONVERGED, with 2 Medium findings. It reviewed e4c6bf20d. Each finding was first reproduced by a case that went
red on the unfixed code, then fixed and seen green.

**The round-2 bet did not fully hold.** The bet was no High and nothing fold-induced. It held on High: there was none.
It failed on fold-induced, because R2-CX-M2 was caused by the round-1 fold's schema check.

**Fixed:**
- **R2-CX-M1**: a request with neither `Origin` nor `Sec-Fetch-Site` was read as same-origin and started the child.
  This gap predates the fold; r1 M2's fix was incomplete. Reproduced: the request was answered with no header at all.
  The page's fetch now sends a CUSTOM header, `X-Goal-Tree-Since`. Its name is defined in explainer-serve as
  `GOAL_TREE_SINCE_HEADER` and in goal-tree.py as `SINCE_HEADER` (filled into `SINCE_JS`). Another site's fetch would
  need a CORS preflight to send the header, which the server never grants. An `<img>` or a form cannot send it at all.
  The route refuses any request without the header, or with a blank one: 403, NOT read, before any child runs. The
  `Origin` and `Sec-Fetch-Site` refusals stay. A goal-tree case runs the page's script under node, records the headers
  its fetch sent, and requires the name explainer-serve defines (read from that file's literal) with a non-blank
  value. Server cases cover:
  - no header, refused;
  - the header with `Sec-Fetch-Site` cross-site or same-site, or with a foreign `Origin`, refused;
  - the header same-origin, or with no Fetch Metadata, answered.

  The existing route cases now send the header.
- **R2-CX-M2**: a non-string `kind` was not refused. Reproduced on both sides:
  - Server: `since_fault` raised `TypeError` on a list kind, and on an object kind.
  - Page: the page showed Codex's `{"kind":["unread"],"ok":false,"say":"Nothing changed",…}` as an answer, because
    JavaScript coerces `["unread"]` to the key `"unread"`.

  Both validators now require `kind` to be a string before any lookup. A kind that is not a string is NOT read. The
  cases cover array and object kinds on both sides, the page side through the node stub harness. On the page side,
  only the array kinds were red. An object kind coerces to `"[object Object]"`, which the page already refused. Those
  cases pin the rule.

Mutations: goal-tree 780 → 783 (3 new), explainer-serve 312 → 314 (2 new, 1 re-bound). The goal-tree mutants are:
- the page's fetch sending no header of its own;
- goal-tree's header name drifting from the server's;
- the page looking up a kind that is not a string.

The explainer-serve mutants are:
- a request without the header answered;
- a kind that is not a string reaching the dict lookup.

"392: /goal-tree/since answers another site" is re-bound to the `or cross_site(...)` line, because the header clause
now opens that condition. Its intent is the same. Each new or re-bound mutant was killed by the case it names, on a
tree staged by the sweep's own `stage_tree` outside the repository, with a green control per file.
