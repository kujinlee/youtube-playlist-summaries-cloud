# Round 2 — `land-1210d` — coordinator — Codex CONVERGED, no findings; one fold after it: the shipping-sets pin 418 -> 419

```yaml
round: 2
fixes_nontrivial: false
subject: land-1210d
halves:
  claude: gap
  codex: ran
findings: []
```

REVIEW GAP: claude — alternation; round 1 was the Claude half.

**Subject:** `b56c77132`. Review: `docs/reviews/codex/land-1210d-r2-codex.md`. CL1-L1 is safe as round 1 said (master refuses;
HEAD leaves the existing local branch untouched, and the push uses an empty lease); the sweep prices match their branches; the
#917, #918, #924 and #929 closures are true of their diffs.

**Fold after the round (found by the count check, not the review):** `check-shipping-sets.py --self-test` failed 240/241 on the
joined tree. fix-924 added one edge (`check-decision-scheme.py` -> `check-review-decision.py`, `subject_kinds`) and never moved
the pin; land-1210c passes 241/241. Pin moved 418 -> 419 with its comment; the case reports gained exactly that edge, lost none.
Now 241/241, count verified, anchors resolve. A one-constant pin move, so trivial.

**Next:** none owed.

**Second fold after the round (PR #735 CI red, run 48656750803; test-only, no gate logic changed):**
- `batch-ci.py --self-test` 231/233 in CI only: its `local_batches()` read `.git/refs/heads/batch/*` files, and CI's git
  (2.56) packs refs after a fetch, so loose files vanished while no ref moved. It now asks `git for-each-ref`. Reproduced
  locally with a git shim that packs after every fetch (3 FAIL before, 233/233 after, and 233/233 without the shim).
- check-merge-ready mutations #680 (2) r1 C3/C4: backlog #924 made `thrash_gate` call `crd.hidden_rounds` first, so the C4
  stub (no `hidden_rounds`) went CANNOT RUN on an AttributeError and the mutation survived; the stub now hides nothing. C3's
  `_tgate` case is no longer the catcher (r4 clean is now left out); its `expect` names the pure case that is. Both
  mutations applied by hand: each reds exactly its named case. Self-test 474/474.
