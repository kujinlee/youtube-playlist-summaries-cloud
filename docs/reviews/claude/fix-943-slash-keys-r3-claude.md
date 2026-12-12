Reviewed head: 2a4ac3bfbc206d38c9216b662f6a45fd96567069

# fix-943-slash-keys — round 3, Claude half (adversarial)

Subject: `git diff origin/master...HEAD` at the head above. The mandate was to refute three claims: round 2's
decline of CX2-M1, the freshness of every count the round-1 fold moved, and backlog #945's row.

## What was run (all from the worktree, at the head above)

- The three self-tests: `check-reference-namespace.py` 59/59, `check-transcript-references.py` 28/28,
  `check-unlinked-keys.py` 46/46.
- `check-unlinked-keys.py`: `unlinked keys: 1128 in 44 of 44`.
- Mutation pins against the manifests: `check-reference-namespace.json` 30 (pin 30), `check-transcript-references.json`
  10 (pin 10), `check-unlinked-keys.json` 28 (pin 28). Master's 25 + 8 + 24 = 57; the branch's 68 = 57 + 7 + 4, which
  matches the two `sweep-growth.jsonl` rows (7 mutations, then a net +4).
- `check-selftest-counts.py --jobs 4`: rc=1. Its one problem was `check-merge-ready.py: --self-test exited 1`, and it
  reported no count disagreement. Run alone straight afterwards, `check-merge-ready.py --self-test` printed
  `474/474 self-test cases passed`, rc=0. The branch does not touch that file. This looks like the same failure under
  load that backlog #942 records for `check-usage-pace.py`, not a defect of this branch. The gate cannot see CL3-L2
  (below).
- A master-vs-branch probe of all three readers, each run in its own process. In one process
  `check-unlinked-keys` caches its namespace module, so the second load sees the first copy.
- A whole-tree scan: `violations()` over every line of every tracked in-scope file, using master's rule and then the
  branch's rule (master's `check-reference-namespace.py` placed in a copy of the branch's `scripts/`). Master 471, branch
  481. The 10 extra keys sit on ten lines, and master already flags each of those lines (backlog.md 108, 127, 187, 195,
  209, 247, 945; roadmap 1601, 2018, 2047). That matches the #943 closure note's "10 more".

## Claim 1: round 2's decline of CX2-M1

**For the two Markdown readers the claim holds, and it holds for every input, not only `?q=`.** Under the branch, a key
that master does not read is a list continuation, and its root key is one master reads, because the root never follows
`/`. `violations()` and `bare_references()` skip a continuation only for two reasons:

- **A qualifier:** the qualifier window sits before the list's head, so the root and the continuation get the same
  window.
- **Inline code:** the test is the parity of the backticks before the key's offset. Nothing lies between the root's
  digits and the continuation's `#` except `/`, so the parity is the same.

So a continuation is flagged only when its root is flagged. Probed: `` `x #12`/#13 `` gives 0 and 0, and
`` backlog `#12`/#13 `` gives 0 and 0.

**For `check-unlinked-keys.py` the claim is false.** See CL3-L1.

### CL3-L1 (Low): in `block_keys`, a linked or quoted root carries a false key onto a line master reports nothing for

`scripts/check-unlinked-keys.py:235-240`. `head_at[here + len(key)] = head` is recorded BEFORE the
linked/quoted `continue` (lines 241-243). So a root that is masked still anchors the list after it. That is intended
for a real key (`<a href="x">#5</a>/#67` reports `#67`, pinned by the r0 case). But it also applies to the false root
that CX2-M1 is about:

| input | master | branch |
|---|---|---|
| `<p><a href="u">https://example.com/?q=#12</a>/#13</p>` | `[]` | `['line 1: #13']` |
| `<p><code>https://example.com/?q=#12</code>/#13</p>` | `[]` | `['line 1: #13']` |

On these inputs the branch adds a false key to a block where master reports none. So the coordinator's sentence "the
extra report lands only on a line master already flags" is false for one of the three readers, and so is backlog
#945's "though only onto a line that is already flagged".

**Severity Low, and the decline itself stays reasonable:**
- `check-unlinked-keys` only reports and never fails.
- Neither shape occurs in the 44 fragments: the total is still 1128, the three keys #943 named.
- The fix still belongs to the `=` root (backlog #945), not to this branch.

**Fold:**
- Correct the claim in #945's row and in the record.
- Add the linked-root input to #945's cases.
- #945's fix must reject the root inside the shared rule (`list_head` returning None, so no `head_at` entry is made).
  A per-reader check placed after the head is recorded would leave this case alive.

## Claim 2: stale counts

### CL3-L2 (Low): `check-reference-namespace.py`'s docstring declares 54 self-test cases; the suite runs 59

`scripts/check-reference-namespace.py:96`: `--self-test  runs 54 cases over lines and repositories ...`. On master
that was true: master's copy runs `54/54 passed`. The branch added five #943 cases (three of them from the r1 fold),
and the suite now prints `59/59 passed`. No gate sees this:
- The declaration uses the non-canonical `runs N cases` form, not `--self-test  # N cases`.
- The file is not in `check-selftest-counts.py`'s `POPULATION`.

This is the same near-miss that `check-selftest-counts.py` documents for `check-doc-citations.py` ("no `#`, so
`count_drift`'s canonical form did not match ... never verified"). The 2a4ac3bfb fix (26 → 28 in
`check-transcript-references.py`) was caught only because that file is in the population. **Failing observation:**
`grep -n "runs 54 cases" scripts/check-reference-namespace.py` matches, while the self-test prints `59/59`. **Fold:**
54 → 59. Optionally, change it to the canonical form and pin it, so the next case added is gated.

`check-transcript-references.py` (28, now gated) and the `check-unlinked-keys.py` docstring (`1128 since backlog
#943`) are current. `check-unlinked-keys.py:78` declares no number.

### CL3-L3 (Low): backlog #943's closure note names `chain_head`, a function the branch no longer has

`docs/backlog.md:921`: "...and the shared `chain_head` reads a list's qualifier before its first key (also used by
`check-unlinked-keys.py` and `check-transcript-references.py`)". The r1 fold replaced `chain_head` with
`list_head`/`keys`. `git grep chain_head` outside `docs/reviews/` finds only this line. Its other clause ("`BARE` reads
a `#` after `/` when a key and that `/` precede it") is still true, but now as `list_head`'s rule, not `BARE`'s: the
branch's `BARE` accepts every `/#N` as a candidate. A reader who follows the closure note to the code finds no such
symbol. **Fold:** `chain_head` → `list_head` (and say the rule is in `list_head`, not `BARE`).

## Claim 3: backlog #945's row

- **Accurate:** on master, `?q=#12` is a bare key in all three readers. Probed: master `violations()` 1, `bare_references()`
  `['#12']`, `block_keys` `['line 1: #12']`.
- **Not accurate:** the "only onto a line that is already flagged" clause. See CL3-L1.
- **Proposed fix, plausible with two bounds worth writing into the row:**
  1. It must act in `list_head` (or before `head_at` is written), so that a rejected root anchors no list. See CL3-L1.
  2. "No whitespace back to `://`" misses a URL without a scheme (`example.com/?q=#12`, `docs/page?q=#12`), so that
     shape stays a false key. That is acceptable as a stated bound toward a report.

  The prose control `x = #12` is the right adjacent negative.

## Verdict

Three Lows, and no input that makes the gating reader (`violations()`) newly fail a line. CL3-L2 and CL3-L3 are
wrong text this branch introduced. Each is a one-line fold. CL3-L1 corrects a claim in the round-2 record and in
backlog #945; it is not a code change here. None is a BLOCKER. At round 3, a later round would FILE them, but each is
cheaper to fold than to file.

VERDICT: NOT CONVERGED
