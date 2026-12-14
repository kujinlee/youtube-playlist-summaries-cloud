# Round 2 — `fix-944-unlinked-keys` (backlog #944) — coordinator

```yaml
round: 2
fixes_nontrivial: false
subject: fix-944-unlinked-keys
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-1, severity: Medium, aim: deliverable, fix_induced: true, component: unlinked-keys-docstring, disposition: fixed}
```

REVIEW GAP: claude — alternation (both halves ran round 1).

Codex: **CONVERGED** (one Medium). It confirmed three things. The R4-L1 case pins the converse table bound
(`<td>#</td><td>1</td><td>2</td>` → `#12`; `reverse=False` gives 47/48). The declined open-versus-close proposal does
not separate `<br>` from `</font>` ("I found no basis to require it here"). And the narrowed `&#10;` bound is accurate.
The self-test passes 48/48, and the real-tree output is byte-identical to `origin/master`.

**The bet of 23:45 held:** no BLOCKER and no High.

**R2-CX-1, fixed (wording only; the round-1 fold caused it).** Rule 2 said that once a digit sits in the `#`'s block,
the key ends at the block's end. It does not: `<p>#1<b>2x</b></p>` reports `#1`. The whole block `#12x` is no key, and
the shorter end at the `<b>` joint is. Rule 2 and the comment beside `ends` now say what the code does. The own-block
end is tried first. Then every other end is tried, longest first: each joint in reach, inside the block or past it,
and the reach limit. Both examples are written in the docstring, and both were run through `unlinked_keys`:
`#1` and `#12`. Self-test 48/48. The real-tree output is byte-identical to the r1 fold commit `dd876de4f`. Anchors
resolve (8971).

**Thrashing:** only one round carries fix-induced findings, so the check is not armed. The fix is a comment, so
`fixes_nontrivial: false` holds.
