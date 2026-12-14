Reviewed head: 3ec91f58619e21c4158647689a289919fa4c554e

# Round 3 — `goal-tree-changed-since` (backlog #392) — Claude half

Scope: the round-2 fold (commit 573bb53a0), plus `git diff origin/master...HEAD` for anything earlier rounds missed.
I read the r1 and r2 coordinator documents. Nothing they declined is re-raised here.

## What I tried to refute, and what happened

**(1) A cross-site page cannot get an answer.** NOT refuted. I measured this against the real `Handler`: the
module was loaded from the worktree and served by `ThreadingHTTPServer` on an ephemeral port (not 7391), with
`since_response` stubbed so I could count child launches. The probe script is
`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/probe.py`.

| Request | Status | Child run |
|---|---|---|
| no custom header (a simple GET: `<img>`, form, fetch with no custom header) | 403 | no |
| `X-Goal-Tree-Since: 1` | 200 | yes |
| header name in lower case / upper case | 200 / 200 | yes (`HTTPMessage.get` ignores case) |
| value `"   "`, value `"\t"`, an empty copy sent first and then `1` | 403 / 403 / 403 | no |
| header + `Origin: http://evil.example`, `Origin: null`, `Origin: http://localhost:8000` | 403 ×3 | no |
| header + `Host: evil.example:<port>` (DNS rebinding) | 403 | no |
| header + `Sec-Fetch-Site: cross-site` | 403 | no |
| CORS preflight: `OPTIONS` + `Access-Control-Request-Headers: x-goal-tree-since` | **501** (no `do_OPTIONS`) | no |
| header, no `Host` (only a non-browser client can send this) | 200 | yes (the accepted local-client bound) |

- No response carried any `Access-Control-*` header. The only `Access-Control` text in `explainer-serve.py` is a comment and a self-test note.
- A preflight fails, so a cross-origin `fetch` cannot add the custom header.
- A simple request without the header is refused before any child starts.

Four requests reached the child: the header row, the two case variants, and the no-Host row. All four are legitimate
or out of scope.

**(2) One definition of the header name.** REFUTED as worded, and the decline still holds. There are two copies:
`GOAL_TREE_SINCE_HEADER` (explainer-serve.py:1714) and `SINCE_HEADER` (goal-tree.py:2681). A case binds them: it
parses explainer-serve's literal with `ast`, runs the page script under node, and requires the page's fetch to send
that name. This is the same two-files-no-import pattern r1 accepted for `SINCE_FIELDS`, so it is not a finding. I
killed the drift mutant by hand (below). Two limits of this binding:
- It is stricter than HTTP. A drift in letter case only (`x-goal-tree-since`) would fail the case although the server
  would still accept it. That fails closed, so it is harmless.
- A drift on the server's side, in `GOAL_TREE_SINCE_HEADER`, is caught only by goal-tree.py's suite. No
  explainer-serve mutant covers it, but that suite does see it.

**(3) The two validators agree.** NOT refuted. I ran a differential test: 4,508 answer bodies built from the whole
answer of each kind with one or two fields replaced or removed. The replacement values included arrays and objects
as `kind`, `"__proto__"`, `"constructor"`, `1` for `ok`, extra fields, and bad `between` steps. I fed each body to
`since_fault` (with the exit code its kind requires) and to the page's `valid()`, extracted from `since_script()` and
run under node.
- Both accepted 849 and refused the rest. **There were 0 disagreements.**
- Script: `/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/diff.py`.

**(4) Mutations.** The harness was not run. `check-plan-code.py --mutate . --only scripts/goal-tree.py` refuses
only AFTER its control run. That run is about 35 s, so 784 suites would come to about 7.6 h, far over the 600 s local
budget. I started it, killed it during the control (it never reached a verdict), and removed the orphaned suite
process it left. Instead I killed each of the six new or re-bound mutants by hand. Each ran on a `git archive HEAD`
copy outside the repository, applied with the manifest's own edits, and every anchor resolved exactly once.

| Mutant | Result |
|---|---|
| explainer-serve "392: /goal-tree/since answers another site" (re-bound to `or False and cross_site(...)`) | killed: 561/563. The named case fails, because `drive("http://evil.example")` sends the header and no `Sec-Fetch-Site`, so only `cross_site` stands in the way. Precedence (`A or (False and B) or C`) disables just that clause, so its reason still holds. |
| explainer-serve "r2 CX-M1: a request without the page's own header is answered" | killed: 562/563, the named case |
| explainer-serve "r2 CX-M2: a kind that is not a string reaches the dict lookup" | killed: 562/563, the named case (`RAISED TypeError … unhashable type: 'list'`) |
| goal-tree "r2 CX-M1: the page's fetch sends no header of its own" | killed: 824/825, the named case (`[False, False, …]`) |
| goal-tree "r2 CX-M1: goal-tree's header name drifts…" | killed: 824/825, the named case |
| goal-tree "r2 CX-M2: the page looks a non-string kind up…" | killed: 824/825, the named case (Codex's array body shown) |

Two other mutants I checked by reading the code only: dropping `.strip()` on the header value is killed by the `"  "`
row of the no-header case, and a blank header value in the page is killed by the `bool(...strip())` element.

**(5) Self-tests.** `goal-tree.py --self-test`: 825/825 passed, rc 0, 35 s. `explainer-serve.py --self-test`: 563/563
passed, rc 0, 49 s. Both ran at the reviewed head.

**Whole-branch read.** I re-read `parse_since`, `_day_of`, `_since_merge`, `_stamp_end`, `pick_base`, `since_answer`
and `since_request`, and found nothing new at Medium or above. Two things look odd but cannot be reached:
- A count over 4,300 digits makes `int(n)` (goal-tree.py:2835, outside the `try`) raise, and the user would see "not
  computed, NOT read" instead of "refused". `SINCE_MAX_TEXT = 200` in the server makes this unreachable from the page.
- `_since_merge` skips the after-now check. Its `at` is a logged stamp, so it cannot be in the future.

## Blocking

None.

## High

None.

## Medium

None.

## Low

**R3-CL-L1: a same-origin request that lacks only the custom header is told it is "cross-site".**
explainer-serve.py:3714–3718. Every clause of the condition returns `_since_unread("refused: cross-site")`.
- **Failing input:** the goal-tree page is gitignored (`docs/explainers/goal-tree.html`) and rebuilt by hooks, so a page
  built by the r1-fold `goal-tree.py`, which sends no header, can be served by this server. Such a page, or any
  same-origin request without the header (`Sec-Fetch-Site: same-origin`, `Origin` = this server), shows:
  "⚠ The goal-tree log was NOT read: refused: cross-site — …". The request was not cross-site. The actual cause is a
  page older than the server, which a rebuild fixes, and the message points the reader the wrong way.
  - The answer is still correctly NOT read, so this is only a wording fault.
- **Fix:** test the header in its own branch, ahead of the cross-site clauses, with its own reason. For example:
  `refused: the request lacks the page's X-Goal-Tree-Since header — reload or rebuild the goal-tree page`. Keep
  `refused: cross-site` for the Origin/Host/Sec-Fetch-Site clauses. Add a case that asserts which reason each refusal
  gives.
- **fix_induced:** yes. The header clause came in with the r2 fold and reuses the cross-site reason.

VERDICT: CONVERGED
