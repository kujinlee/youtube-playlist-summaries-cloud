# Architecture review 2026-12-28: the features page's cases on the real tree

Subject: `_real_tree_cases` in `scripts/gen-features-page.py`, branch `explain-w3c-t5`. "Measured" = the whole page suite, run in a staged copy with a scratch `HOME`.

## Conclusion
**No redesign is owed. The round 4 fold was the redesign. One comparison in `counts` is still partial, and
a five-line edit makes it whole. It can land in this branch now.**

- The thrash had one cause: "which nodes carry the no-area sentence" was asked of two sources, the tree and
  the rendered page, in one case. Rounds 3 and 4 moved it back and forth. At head each case asks one
  question: `no_area` reads the tree alone, `counts` reads the page.
- Round 5 found what is left: `counts` asks whether the wanted text is IN the line, not whether the line
  says that and nothing else. It never reads the heading's text for this.
- The literal list holds no rule a fixture does not hold already. It is a tripwire on the tree, and rounds 3
  and 4 could be written only because it exists. Deleting it is not for this branch (2c).

## 1. The facts, and who holds each
| # | Fact | Kind | Held today by | Needs the real tree? |
|---|---|---|---|---|
| 1 | The nodes with no area, own or inherited, are these seven | tree | `no_area`, once | yes, it is about this tree |
| 2 | An ancestor's area counts (`inherits_area`) | rule | fixture "index: an inherited area still counts"; `no_area` again | no. Measured: walk broken, three fixture cases red |
| 3a | No area, own or inherited, and no row: the sentence | page rule | fixtures ("…says so", the two-tree case of backlog #768); `counts` again | no. Measured: predicate always true, always false, own areas ignored: fixtures red each time |
| 3b | A row placed there by `epic:` turns the sentence into a count | page rule | **nobody today** | no |
| 4 | A line carries exactly one of the two texts | page rule | fixtures, for a fault on every node; **nobody** for a fault on one real node, or in the heading alone | partly |
| 5 | Index count, heading count and listed rows agree, card by card | page with itself | `counts` twice: `gap_disagreements`, and its own `bad` | yes, real row text (round 1) |
| 6 | The headings add up to the backlog's open rows | page with backlog | `counts`, through `g7_refusal`, once | yes |
| 7 | A counted row's severity is the glyph its line shows | page with backlog | `counts` (`sevless`), mutation entry 25 | yes |

- **3b, held by nobody.** Measured: ` and not band` taken out of `claims_no_area`, 132/132. `counts` sees it
  only if the backlog holds such a row, and it holds none. Round 3's ruling said so and filed nothing.
- **4, held by nobody on the real page.** Measured at head, 132/132 each: the three faults marked green in section 3.
- **Held twice:** facts 2, 3a and 5. Measured: own areas ignored by the predicate, real-tree cases green, two fixture cases red.

## 2. A smaller shape
- **(a) Equality, not substring: recommended.** The gap texts of the index line, and those of the heading,
  must each equal a list of the one wanted text. Round 5's finding cannot be written against that.
- **(b) Move the rule to fixtures: no.** They hold 2 and 3a already. Taking the rule out of `counts` would
  lose fact 4 for one real node and gain nothing.
- **(c) The literal list: stays in this branch.** Its worth is fact 1 only: a node whose gaps are not counted
  cannot arrive unnoticed. Its cost is a hand edit per such tree change. Deleting it removes a case, spec
  item C4 (a) allows no suite fewer cases than at the base commit, and its name is pinned in
  `check-explain-waves.py`, the plan and two specs. That is a loosening for the owner, in its own branch.
- **(d) Nothing but the filed row: nearly.** No finding of rounds 2 to 4 is open at head (measured, below).

## 3. The edit, prototyped
In `counts`, replace the lines from `parents = by_slug(nodes)` to `page = render(...)` by:
```python
        parents, page = by_slug(nodes), render(nodes, frag, built_at="2001-01-01T00:00")
        said = lambda html: re.findall(r'<span class="gaps[^"]*">([^<]*)</span>', html)
        head = lambda n: _found(re.search(rf'id="{frag_id(n.slug)}"[^>]*>\s*<summary.*?</summary>', page, re.S), 0)
        bad = [n.slug for n in nodes
               if not said(lines[n.slug]) == said(head(n))
               == [gap_label(open_gaps(frag[n.slug]), order)
                   if n.areas or inherits_area(n, parents) or frag[n.slug]["backlog"]
                   else "claims no area — gaps not counted"]]
        sevless = ...  # unchanged
```
The comment above gains "and no other gap text, in the index line and in the heading". No name, count or list
changes. **The new condition implies the old one**, so nothing the case saw is lost. Each earlier fold lacked that.

| Fault or edit (reviewer's input) | Wanted | Head | With the edit |
|---|---|---|---|
| none; and row 75 moved to `cloud-sync` (round 3, a right page) | green | green | green |
| long rows lost from the band, from the count, from both (round 2) | red | red ×3 | red ×3 |
| `cloud-sync` given an area; a new node with no area; each with and without row 75 there (round 4) | red | red ×4 | red ×4 |
| count and sentence for `summarise-a-playlist` (round 5) | red | **green** | red, by `counts` alone |
| the same in the heading alone; `0 gaps` in the heading of `cloud-sync` | red | **green ×2** | red ×2 |
| sentence before the count; predicate always true, always false; walk broken; band clause removed with row 75 moved | red | red | red |
| band clause removed, today's backlog (fact 3b) | red | **green** | **green**: not this edit's |

An index-only equality (one line) catches round 5's fault and leaves both heading faults green (measured). Round 2's clock finding was read, not run.

**Mutations.** No entry of `scripts/mutations/gen-features-page.json` anchors in the changed lines (measured
by search). Entry 25 alone names either case, and still turns `counts` red (measured). None can be
re-anchored to hold the equality. One new entry would: round 5's fault as an edit of `gaps_html`, expecting
`counts` (measured: 131/132, that case alone). It moves the pin in `expected_mutations.py` (137 to 138) and
this branch's line in `sweep-growth.jsonl`. The case edit is sound without it.

## 4. Now, or in a branch of its own
**The case edit lands now.** It changes one case's body, can only turn more inputs red, and was run against
every reviewer input of rounds 2 to 5. It answers backlog #1100's "fails if". A branch and review of its own
would cost more than the five lines. The mutation entry may ride with it: CI's sweep judges an entry, so it
needs no review round. If the pins are unwelcome here, backlog #1100 stays open for the entry alone.
**Filed, not folded:** fact 3b, older than this branch and outside the real-tree cases. Measured fix: one more
item in the fixture case "index: a node claiming and inheriting no area says so", a closed row placed on the
node, wanting `["0 gaps"]`; the band-clause fault is then red by that case. For the owner, later: 2c.

## 5. What would show this wrong
- A tree or backlog edit that leaves the page right and turns `counts` red under the equality: a line with
  two gap texts by design, or a slug whose heading the pattern misses. None today, over all real nodes.
- A fault of the round 2 to 5 kind that the edited case passes. The one known is fact 3b.
- A later finding caused by this edit. Then the rule belongs in fixtures and (b) is owed.

## Not checked
- The full mutation sweep and the other 136 entries against the edit; `check-explain-waves.py`; CI.
- The staged copies had no `node_modules` (the staging helper said so); the page suite ran 132/132 there.
- Inferred, not measured: that no ordinary edit gives a line two gap texts; that the literal has no other reader.
