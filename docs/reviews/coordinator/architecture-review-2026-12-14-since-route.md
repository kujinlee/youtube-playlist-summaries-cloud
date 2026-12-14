# Architecture review (Phase 6, narrow) — the goal-tree page's "changed since T" route (`since-route`, backlog #392)

**Subject:** component `since-route` on branch `goal-tree-changed-since` at `e548219d3` (no file under `scripts/`
differs from `3ec91f586`, the tree round 3 reviewed). In `scripts/explainer-serve.py`: the `/goal-tree/since` branch
of `do_GET` (`:3712-3722`), `since_response` (`:1759-1791`), `since_fault` (`:1739-1756`), `cross_site`
(`:1584-1603`), `GOAL_TREE_SINCE_HEADER` (`:1714`) and the schema copy (`:1721-1729`). In `scripts/goal-tree.py`:
`since_request` behind `--since-query` (`:2960-2989`), `pick_base` (`:2884-2892`), `SINCE_FIELDS` and `SINCE_EXIT`
(`:2696-2700`), `SINCE_JS` and its `valid()` (`:3010-3048`).

**Armed by:** `check-review-decision.py --subject goal-tree-changed-since` prints `ARCHITECTURE_REVIEW — thrashing:
'since-route' carried fix-induced findings in r2 and r3` (re-run in this review). The two findings are R2-CX-M2
(Medium, fixed) and R3-CL-L1 (Low, declined).

**Read first:** `docs/review-method.md` (Q5, *The stop condition*, *The arming condition — full account*),
`docs/dev-process.md` → *Phases*, `CONTEXT.md` (no term for this component; nothing conflicts), `docs/adr/`
0001–0016 (none governs the explainer server's request admission or this schema; none is re-litigated), the three
coordinator documents `goal-tree-changed-since-r{1,2,3}-coordinator.md` and the halves they cite.

**Tagging:** **[M]** = measured in this review by running it or by reading the cited lines. **[I]** = inferred.
No server was started, no mutation sweep was run, no file other than this one was changed.

---

## Conclusion

1. **Verdict: NOT thrashing. The counter fired on two unrelated chains that share a component label.** [M]
   R2-CX-M2 comes from the round-1 fold's answer validator (`since_fault`, `valid()`). R3-CL-L1 comes from the
   round-2 fold's request admission (the `do_GET` condition). Neither finding re-opens the fix before it, neither
   fix was undone, and the second chain's parent (R2-CX-M1) is recorded as NOT fix-induced. Severity fell every
   round (High, Medium, Low) and round 3 changed no code. This is the heuristic's known false positive: both are
   branch-coverage findings ("the rule does not say what happens in case X"), not mechanism findings.
2. **The one real redesign was already made, inside the round-2 fold.** [M] Admission moved from refusing a request
   that LOOKS foreign (round 1: `Origin`, `Host`, then `Sec-Fetch-Site`) to requiring PROOF the page sent it (the
   custom header). That is what ended the admission holes; round 3 tried ten hostile requests against the real
   handler and all were refused.
3. **Recommendation: change nothing in this PR. File two backlog rows (F1, F2) and one note (F3).** Neither
   remaining class can produce a High here, because both fail closed: every path ends in an answer that says NOT
   read. The round-3 tree is the tree that merges, and a code change now would leave a tree no round has seen.

---

## 1. Thrashing, or two defects in one component? — per finding

| | R2-CX-M2 (Medium) | R3-CL-L1 (Low) |
|---|---|---|
| What | a `kind` that is not a string was not refused | a request lacking only the header is told "refused: cross-site" |
| Where | `since_fault` `explainer-serve.py:1744-1746`; `valid()` `goal-tree.py:3019` | `do_GET` `explainer-serve.py:3714-3718` |
| Sub-mechanism | answer validation (child → server → page) | request admission (browser → server) |
| Caused by | round-1 fold of R1-CX-H2 (the schema check) | round-2 fold of R2-CX-M1 (the header clause) |
| Did it re-open the fix before it? | No. The schema check stood; one branch was missing | No. The refusal is correct; one message is shared |
| Would a redesign remove it? | Only partly (section 2, F1) | Yes, but it is wording (section 2, F2) |

- The two chains do not touch. R3-CL-L1 was not caused by the fix for R2-CX-M2, and R2-CX-M2 was not caused by
  any admission change. Each chain is one step long. [M, from the three coordinator documents]
- Thrashing means a fix generating the defect that the next fix generates again. Here no line was written twice:
  the `isinstance(kind, str)` guard (`:1745`) and the header clause (`:3714`) are both additions that still stand.
- Applying the single test, *can a redesign remove it?*: for R2-CX-M2 the finding lives in two interpreters of one
  table, in two languages, and a JavaScript coercion (`["unread"]` read as the key `"unread"`) that no Python-side
  shape removes. For R3-CL-L1 a reshaping removes it, but what it removes is a sentence, not a behaviour.
- **The admission predicate was amended in every round** (r1 added `Sec-Fetch-Site`, r2 added the header, r3
  found the message). That is the nearest thing to a real chain, and it IS a mechanism story for rounds 1 and 2:
  refusing by evidence of foreignness cannot be completed, because a client that sends no evidence passes. The
  round-2 fold replaced that shape. Round 3's finding is what is left after the redesign, not a sign one is owed.

## 2. Can a redesign remove the class?

Two classes, answered separately.

**Class A — two validators of one schema disagree on an input neither test list holds.**
- The TABLE is already one thing: `SINCE_FIELDS` and `SINCE_EXIT` are defined in `goal-tree.py:2696-2700`, copied at
  `explainer-serve.py:1721-1725`, required equal by a case (`goal-tree.py:7638-7639`) and filled into the page
  (`goal-tree.py:3056`). R2-CX-M2 was not table drift. It was in the code that READS the table.
- That reader exists three times: `since_fault` (Python, server), `valid()` (JavaScript, page) and `conforms`
  (Python, goal-tree's own suite, `goal-tree.py:7621-7627`). They cannot be one function: two files with no import
  (a recorded choice) and two languages.
- The hostile inputs are also written twice, by hand: the server's list (`explainer-serve.py:6168-6194`) and the
  page's (`goal-tree.py:7660-7669`). R2-CX-M2 was an input on neither list. Round 3 closed the gap ONCE, by hand:
  a differential run over 4,508 generated bodies, kept only in the session scratchpad. Re-run in this review at
  `e548219d3`: 4,508 bodies, 849 accepted by each validator, 0 disagreements. [M]
- **Smallest change that removes the class:** one committed corpus of hostile answers with an expected verdict
  per body, defined once (in `goal-tree.py`, beside `SINCE_FIELDS`) and read by BOTH suites, the same way the schema
  literal is read today. Each validator must give the expected verdict on every body; agreement follows.
  Cost: about 40 lines, 2 mutations, one sweep-growth record. It adds no production code.
- **Where: file as backlog (F1), not this PR.** The class cannot produce a High through the real route, because
  the validators are in SERIES (section 3, S1): the page only sees what `since_fault` passed.

**Class B — an admission clause reuses another clause's reason.**
- **Smallest change:** split the one condition at `explainer-serve.py:3714-3718` into an ordered list of
  (clause, reason) pairs, read by the handler and by its cases; the header clause says the page is older than the
  server and should be rebuilt. Cost: about 10 lines, 1 case, 1 mutation.
- **Where: file as backlog (F2), not this PR.** The refusal itself is right and is NOT read; only the wording
  misleads, and only for a page built before the round-2 fold.

## 3. What the per-round reviews could not see — server, child and page together

- **S1. The validators are in series, and that bounds Class A.** [M for the lines, I for the pre-fold behaviour]
  A child answer reaches the page only through `since_fault` (`explainer-serve.py:1786-1790`). Before the round-2
  fold a list `kind` raised `TypeError` there, so no body was sent and the page's `catch` said NOT read
  (`goal-tree.py:3044`). So R2-CX-M2's page half (the page showing "Nothing changed" for an array kind) needed a
  responder other than this server on the port. The round reviewed each validator alone and rated the pair Medium;
  end to end it failed closed. The page's `valid()` is a second layer for a foreign responder, not a peer.
- **S2. The three parts bind the schema at three different TIMES.** [I] The page carries `FIELDS` and the header
  name from when it was BUILT. The server holds its copy from when it STARTED. The child is read from disk at each
  QUERY (`explainer-serve.py:1774`). The equality case compares source files at test time, never the running parts.
  After a schema or header change, an old page or an old server meets a new child. Every such skew fails closed:
  `since_fault` answers "cannot vouch", `valid()` answers "no answer this page can read", the handler answers 403.
  None of the three messages says "this page (or this server) is older than the code; rebuild (or restart)".
  R3-CL-L1 is one instance of this, seen from the header side; the class is skew, not that one message.
- **S3. Each admission clause now answers a different threat, and only one is pinned at the call site.** [M]
  With the header required: the header stops a plain cross-site request (an `<img>`, a form, a no-CORS fetch);
  the `Host` half of `cross_site` is the ONLY defence against a rebound DNS name, whose page is same-origin to
  the browser and so can send the header; `Origin` and `Sec-Fetch-Site` are now defence in depth. The route's
  cases drive `do_GET` with `Host` fixed at `127.0.0.1:7391` (`explainer-serve.py:6224`), so no committed case
  sends a rebound `Host` WITH the header through this route. `cross_site` has its own `Host` cases (`:7119-7122`)
  and a mutation deletes the whole `or cross_site(...)` line; a mutant that passed `None` for `Host` there would
  survive. Round 3 checked a rebound `Host` by hand against the live handler (403), which is not kept.
- **S4. The "NOT read" sentence is written three times.** [M] `goal-tree.py:2897` (from `NOT_NOTHING`),
  the page's `unread()` (`goal-tree.py:3028`, filled from `NOT_NOTHING`) and the server's `_since_unread`
  (`explainer-serve.py:1734-1736`, typed out). The server's copy fits the schema (checked: `since_fault` passes it),
  but no case ties its wording to `NOT_NOTHING`. Cosmetic today.

## 4. What did this branch decide that is not written down?

1. **Admission is by proof, not by evidence.** The round-2 coordinator records the header and why another site
   cannot send it. It does not record that this REPLACED the round-1 shape as the load-bearing rule, nor which
   clause answers which threat (S3). The next person to tidy the "redundant" `cross_site` call would remove the
   only rebinding defence.
2. **Skew between page, server and child fails closed and is not named** (S2). The round-3 decline rests on "the
   page is rebuilt by hooks", which covers the page and says nothing about a long-running server.
3. **The server validator is the gate; the page validator is a second layer** (S1). Both were built as equals.
4. **The 4,508-body differential was run once and not kept.** Nothing says whether that was a choice.
5. **Any local process that sends the header is answered.** `cross_site`'s docstring states the bound for a
   client with no headers (`:1592-1593`); the header's own comment (`:1711-1713`) does not restate it for this route.

---

## Findings

| # | Severity | Finding | Where it goes |
|---|---|---|---|
| F1 | Low | Class A: the two validators share a table but not a corpus; their agreement was measured once, by hand (0 of 4,508), and is not kept. Fix: one committed hostile corpus with expected verdicts, read by both suites | **file as backlog** |
| F2 | Low | Class B / R3-CL-L1: three admission clauses share one reason, "refused: cross-site". Fix: an ordered list of (clause, reason), read by the handler and its cases | **file as backlog** (may fold into F3) |
| F3 | Low | S2: version skew between the built page, the started server and the per-query child fails closed but is never named as skew. Fix: name it in the three messages, or have the page send its schema version and the server answer "rebuild" | **file as backlog** |
| F4 | Low | S3: no committed case sends a rebound `Host` with the header through `/goal-tree/since`; the `Host` argument at `:3715` is the only rebinding defence and a mutant passing `None` would survive. Code is correct today | **file as backlog** (one case, one mutation; rides with F2) |
| F5 | Info | Section 4 items 1, 3 and 5: the threat each admission clause answers, and the series order of the validators, are not written at the code. A comment at `:3712` is enough | **file as backlog** (rides with F2) |
| F6 | Info | S4: the server's "NOT read" sentence is a third, untied copy | **file as backlog**, or decline |
| — | — | The thrashing signal itself: a false positive caused by one component label covering two sub-mechanisms. No action on the code; record the answer in the round-3 document | **this PR** (the record only) |

**Nothing here blocks the merge.** No finding is a defect in behaviour: every path examined ends in an answer
marked NOT read. What would make this review's verdict FAIL: a body the two validators disagree on, or a request
without proof of the page that starts a child. The first was measured at 0 of 4,508 at this head; the second was
measured by round 3 against the live handler and is pinned by the cases at `explainer-serve.py:6235-6255`, with
the gap F4 names.
