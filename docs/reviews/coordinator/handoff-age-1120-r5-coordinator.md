# Handoff age, round 5 ruling (coordinator): one pin

```yaml
round: 5
fixes_nontrivial: false
subject: handoff-age-1120
halves:
  claude: ran
  codex: alternation
findings: []
```

REVIEW GAP: codex — alternation

CI's `verify-2` on PR #829 was red on one case: the pinned set of script links in `scripts/check-shipping-sets.py`. The self-test of `compaction-state.py` names three more scripts for its scratch projects, and the pin did not hold them. `610c0d7ac` moves the pin from 490 to 493 links and says which three.

This round read that one change. It is right: exactly those three links are gained and none is lost, no code outside the self-test reaches the three scripts, and one link added, removed or swapped still turns the case red. Not a loosening. No finding, so nothing is folded.

The full self-test of `check-shipping-sets.py` passes on this tree, 241 of 241. The local gate run before the push had listed that suite as NOT RUN, being slow, and it was not run by hand then.
