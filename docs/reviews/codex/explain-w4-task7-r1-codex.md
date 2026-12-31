<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t7/scripts/goal-tree.py:6919), [regen-pages.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t7/scripts/regen-pages.py:585) — claim C.** A build can remove this repository’s links while another page is temporarily absent, and they stay removed after that page appears. The runner builds pages concurrently. Its success report discards successful generators’ output, so its user is not told that goal-tree dropped links.

A scratch project with a registered runner, all linked pages except `goals.html`, and the same `main` test seam produced:

```text
first: 0 goals links: 0 ['not linked, no such page in …/world/pages: goals']
after goals appears, before rebuilding: 0
after rebuilding: 0 goals links: 1
```

The trial called `_c1_main([], b, r, run, marker=True)`, created `goals.html`, read the already-built page, then called `_c1_main` again. `sed -n '585,615p' scripts/regen-pages.py` shows the concurrent build and that `report()` includes generator tails only for failures. The temporary project was deleted.

Smallest fix: arrange for goal-tree to be rebuilt after its linked pages are available, including on a first or concurrent rebuild, and surface any remaining omission through the runner’s report.

**CX-2 — MAJOR — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t7/scripts/goal-tree.py:10678) — claims C, G and J.** The case named “our page is the same” compares two pages made by the **new** implementation. It does not compare before and after bytes, as the plan requires. A change that adds the same unwanted sentence to both outputs passes this comparison.

Command:

```sh
sed -n '10676,10687p' scripts/goal-tree.py
```

Output:

```text
ours = built(world, others, marker=True)
kept = built(world, argv=("--out", str(base / "p.html")))
...
case("explain wave 4 cut 4: our page is the same",
     ([x in ours[2] for x in whole], "not linked" in ours[1], ours[2] == kept[2]), ...)
```

Smallest fix: compare the current output against a controlled pre-change rendering of the same fixture, normalizing only permitted stamps and ages.

**CX-3 — MAJOR — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t7/scripts/goal-tree.py:10648) — claims G and J.** The planned goals case requires zero links without the page and **four** with it. This fixture checks only one with the page. It also fails on features-link and span counts, so its failure is not confined to the reason stated in the case table. The cut-4 cases also do not assert that `7391` stays absent, although the plan explicitly requires that case.

Command:

```sh
sed -n '10643,10655p' scripts/goal-tree.py
```

Output includes:

```text
case("explain wave 4 cut 4: a goals link needs the goals page",
     [(rc, page.count('href="/goals'), page.count('href="/features'), page.count('class="xviews"'))
      for rc, _said, page in (first, second, third)], [(0, 0, 0, 0), (0, 1, 0, 1), (0, 1, 2, 1)])
```

Smallest fix: use a fixture containing all four intended goals emitters, assert their absence and presence separately from features behavior, and assert the port word is absent from the built page.

**CX-4 — MINOR — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t7/scripts/goal-tree.py:6206) — claim B.** When features is absent, the anchor is removed but the sentence still points the reader to `/features`. The scratch trial under `only_pages(['goal-tree'])` printed:

```text
missing features text: <p class="open-rows">0 open backlog rows on /features</p>
```

Smallest fix: render wording that does not direct the reader to the missing page when its link is suppressed.

**CX-5 — MINOR — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t7/scripts/goal-tree.py:79) — claim I.** The module documentation still says the frozen archive is “linked from the timeline” unconditionally.

Command: `sed -n '76,80p' scripts/goal-tree.py`

Output:

```text
A frozen record of the retired page ... is at `/work-lines-archive`, linked from
the timeline.
```

Smallest fix: say that the timeline links it when the page root holds it.

## Held

- **E:** `only_pages` restores its previous value in `finally`; its existing cases cover normal and exceptional exits. The new context surrounds the page write.
- **F:** The new malformed-registration case passed in the goal-tree self-test. The guarded path still catches the registration error and returns 2.
- **H, in part:** `python3 scripts/check-plan-code.py --anchors .` printed `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11449 entries read under .`
- **K:** **not a loosening** at the flagged paths. The diff does not change `regen-pages.py`; the page-write call gains the runner argument, and the guard’s current refusal remains in place.

`python3 scripts/goal-tree.py --self-test` completed with `1175/1175 self-test cases passed`.

## Not checked

- **A:** I did not establish that every producer in snapshots, answers, NEEDS YOU, agenda, timeline, tray and scripts is covered, or run the complete new-project server link check.
- **B:** Apart from CX-4, I did not exhaustively inspect every rendered combination for dangling prose or separators.
- **C:** CX-1 refutes the claim; I did not compare this repository’s complete page byte-for-byte against the base.
- **D:** I did not test every relative, symlinked and case-varied `--out` spelling through both the runner and Refresh.
- **E:** I did not independently exercise every other caller of `pages_beside` or run the features self-test.
- **F:** I did not independently repeat all malformed-registration variants.
- **G:** CX-2 and CX-3 refute the named cases; I did not audit every case for clock, load, machine or ordering dependence.
- **H:** Anchor and pin checks passed, but I did not individually apply every new or changed mutation and verify its exact named failure. I did not independently measure the growth row.
- **I:** CX-5 identifies one false description; I did not exhaustively inspect all comments and documentation.
- **J:** CX-2 and CX-3 refute parts of the case table; the complete FAILS IF and both design departures were not independently verified.
- **K:** The answers below cover the flagged lines. I did not audit unrelated gates outside the specified diff.

## Loosening answers
LOOSENING-CHECK 0245acf53598: not a loosening
LOOSENING-CHECK 10e4d3fc6018: not a loosening
LOOSENING-CHECK 2ee3a62ea535: not a loosening
LOOSENING-CHECK ba6e3033008f: not a loosening
LOOSENING-CHECK e625d61f4336: not a loosening
LOOSENING-CHECK 10f1d57f7a89: not a loosening
LOOSENING-CHECK 48881d62a577: not a loosening
LOOSENING-CHECK 5ff26a8e5e1c: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
