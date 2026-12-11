Reviewed head: fa679b4562d91d068ad45386123bc74d5e5f7517

# fix-943-slash-keys — round 1, Claude half (adversarial)

Subject: backlog #943. The shared `BARE` pattern in `scripts/check-reference-namespace.py` now reads a `#` after `/`
when the text before that `/` is a `#N` key. The new `chain_head` reads the qualifier written before a list's first key.
Both are used by `scripts/check-unlinked-keys.py` and `scripts/check-transcript-references.py`.

## What was run (against the head above)

| Check | Result |
|---|---|
| `check-reference-namespace.py --self-test` | 56/56 |
| `check-unlinked-keys.py --self-test` | 45/45 |
| `check-transcript-references.py --self-test` | 27/27 |
| `check-unlinked-keys.py` | 1128 in 44 fragments |
| `check-reference-namespace.py` (diff vs origin/master) | OK, no bare `#N` added |
| `check-plan-code.py --mutate . --only scripts/check-reference-namespace.py` | 29/29 killed, attributed |
| `check-plan-code.py --mutate . --only scripts/check-unlinked-keys.py` | 26/26 killed, attributed |
| `check-plan-code.py --mutate . --only scripts/check-transcript-references.py` | 9/9 killed, attributed |
| `check-sweep-growth.py` | OK, 5.1 s growth within the 6 s allowance |
| Corpus diff: master's vs the branch's `check-unlinked-keys` over all 44 fragments (distinct file+label pairs) | +3, -0, no relabels: `#202` (recent-prs-found-solved:418), `#481` (481-early-stop-sweep:276), `#63` (brief-rounds-rising-walkthrough:160), each labelled `backlog`. This matches the builder's claim |

I fed about 40 hand-written inputs through all three readers: `BARE.finditer`, `violations()` on a scoped path,
`unlinked_keys("<p>…</p>")` and `bare_references()`. They agree on every one except the two noted below (CL1-L1 and
CL1-L4). Each of these behaved correctly and the same in all three readers:
- `see #201/#202` and `#1/#2/#3/#4/#5`: every key is read.
- `backlog #1/…/#8` and `phase 6 #1/#2`: the qualifier covers every key.
- `PR #3/#4 and #5`: only `#5` is bare.
- `backlog #12, #13/#14`: `#13` and `#14` are bare. The comma list was not covered before this change either, so this is not a regression.
- These stay keyless: `v1#2/#4`, `##4/#5`, `_#12/#13`, `see #12345/#6`, `app/#/#5`, `step 3/#4`.
- Qualifier window: `backlog <35 chars> #12/#13` is bare for both keys. The window is measured from the head, so it is consistent.
- A slash list split across a newline is two separate keys.

Accepted, documented bound, not a finding: `docs/#12/#13` and `github.com/o/r/pull/#12/#13` read `#13` as a key in all
three readers. The comment on `BARE` states this.

Backtracking: none in the regex itself. `BARE.finditer` over a 60 000-char `#1/#1/…` chain takes 0.01 s. See CL1-L3 for
the quadratic cost, which sits in `chain_head`.

## Findings

### CL1-M1 (Medium): nothing pins a 4-digit list head. Three mutants that break it survive all three self-tests

Every new case uses heads of 1 to 3 digits (`#201`, `#5/#67/#890`, `#321`, `#7`). On scratch copies of `scripts/` I
applied each mutant below and ran all three `--self-test`s. Each mutant exits 0 in all three:

| Mutant | Effect |
|---|---|
| Delete the `|(?<=(?<![\w#])#\d{4}/)` alternative from `BARE` | The second key of `#1000/#1001` is never read again. This is the #943 defect, back for 4-digit heads |
| `chain_head`: `range(max(0, idx - 6), idx - 2)` becomes `idx - 5` | `backlog #1000/#1001` fires on `#1001` again: the qualifier is lost |
| Drop the inner lookbehind of the 4-digit alternative (`(?<=#\d{4}/)`) | `x#1234/#5` reads `#5` |

The code is correct today. Probe: `see backlog #9999/#1` gives 0 violations, labels `backlog #9999` and `backlog #1`, and
no transcript finding. But backlog numbering is at 943, so 4-digit keys arrive with backlog #1000. That is the first
input where the alternative and the `-6` bound matter, and nothing would turn red if either regressed. The manifest pins
the 2-digit alternative's inner lookbehind (mutation 3) but not the 4-digit one.

Fix: one case per reader with a 4-digit head, for example `see #1000/#1001` read as both keys, `backlog #1000/#1001`
qualified, and `x#1234/#5` keyless. Add a mutation for the 4-digit alternative and one for the `- 6` bound.

### CL1-L1 (Low): the look-back window in `check-unlinked-keys` is one character short, so the readers disagree on `x#1234/#5`

`block_keys` hands the shared rule `before = text[max(0, here - KEY_REACH - 1):here]`, which is 6 characters. The
4-digit alternative of `BARE` inspects 7: `#dddd/` plus the character before the `#` that its inner `(?<![\w#])` checks.
With that character cut off, the inner lookbehind sees the start of the string and succeeds.

- Input `<p>x#1234/#5</p>` → `unlinked_keys` reports `line 1: #5`.
- Input `x#1234/#5` → `BARE.finditer`, `violations` and `bare_references` all give `[]`.

The comment above the slice ("a whole key and its `/`") misses that extra character. Related: the mutant
`text[max(0, here - KEY_REACH):here]` (a 5-character window, which also loses 4-digit heads such as
`<p>see #1234/#5</p>` → `#5` missed) survives all three self-tests. This errs toward a report and has no effect on the
corpus (the diff above is exactly +3). Fix: `KEY_REACH + 2`, or a named look-back constant, plus the CL1-M1 case.

### CL1-L2 (Low): the `and BARE.match(text, at)` clause in `chain_head` survives deletion

When I removed it, all three self-tests still passed. In `check-reference-namespace` and `check-transcript-references`
the clause cannot matter: a key that `BARE` matched after `/` already has a key-shaped head. In `check-unlinked-keys` a key
that follows a tag gap can have a non-key head, for example `v1#2/<b>#4</b>`. I could not build an input whose label
changes with or without the clause, because the qualifier regex anchors at `$`. Either pin it with a case or delete it as
dead. As written it is an unpinned clause that claims to do something.

### CL1-L3 (Low): `chain_head` is quadratic in the length of a slash chain

Every key walks back to the head of its list, so a chain of k keys costs O(k²) regex calls. Measured with
`bare_references`:

| Chain length | Time |
|---|---|
| 1000 keys | 0.81 s |
| 3000 keys | 7.2 s |
| 30 000-char line (~10 000 keys) | 88.7 s (same in `unlinked_keys`) |
| 4000-char `violations` line | 1.6 s |

`check-transcript-references` runs as a hook on the assistant's turn, but a chain this long is not realistic prose.
Recorded so that the bound is known. A cache of the last head, or a single forward pass, would make it linear.

### CL1-L4 (Low): `check-unlinked-keys` treats a tag as a gap for a list's head but not for its next key

Input `<p>v1<b>#2/#4</b></p>` → `line 1: #2` is reported, by the documented BOUND that a tag separates `#2` from `v1`.
`#4` is not reported, because the 6-character look-back shows the shared rule `v1#2/`, and there the head is glued to
`v1`. The two keys of one list get opposite readings of the same tag. The miss is toward silence. Corpus impact: none.

### CL1-L5 (Low): an emphasised list head still hides the next key in Markdown

`backlog **#12**/#13` and `**#12**/#13`: `BARE` reads only `#12` in `violations` and `bare_references`, because the
character before `/` is `*`. The HTML equivalent `<b>#12</b>/#13` is read in full by `check-unlinked-keys`, since the
markup carries no asterisks. This is the same #943 defect behind an emphasis mark. It is narrow and was not in the
filed scope.

## Summary

The fix is correct on every 1-to-3-digit input I tried. The three readers agree, the corpus moves by exactly the three
keys the row names, and every manifest mutation dies by its own case. CL1-M1 is a real coverage hole on the next input
class the repository will produce (4-digit backlog keys), and it costs one case per reader to close. That is why this
round does not converge.

VERDICT: NOT CONVERGED
