Reviewed head: 2b43add874fe128185b3a91d8b83cde2c7f11eb1

# Explain wave 3 Task 5, round 5: the join of Task 4's closed tree (Claude half)

Scope: the merges 0c9b36365 and 2b43add87 only. Runs on macOS, Node 20.18.2, Python 3.14.4, HOME in a scratch folder.

## Findings

None.

## Held

**A. Every required target reads MET when run alone.** 49 of 49, each `--wave N --run --require <id> --only <id>`, ids read from the three
steps of `.github/workflows/ci.yml`; each exited 0 with `1 met, 0 not met, 0 not run`.

| Wave | Targets, all MET |
|---|---|
| 1 (18) | closure-brief-compose, refresh-everything-present, get-root, closure-skill, closure-server, refresh-no-registration, refresh-generator-absent, refresh-unknown-key, bad-registration-refuses-start, stop-under-bad-registration, closure-generator, closure-runner, generator-suite-without-hook, hook-suite-without-hook, subset-gate-closed, subset-gate-fires, server-suite-wave1-only, page-root-per-project |
| 2 (13) | w2-home-page-unchanged, w2-epic-still-refused, w2-g3-still-reads, w2-goals-still-reads, w2-group-claims-still-reads, w2-closure, w2-closure-generator, w2-goals-refuses-missing, w2-no-foreign-content, w2-page-under-project-root, w2-no-backlog-refusal, w2-suites-fresh, w2-tray-on-first-page |
| 3 (18) | w3-closure, w3-closure-generator, w3-print-out, w3-suites-fresh, w3-checkers-here, w3-home-page-unchanged, w3-template-shipped, w3-root-settings, w3-page-under-project-root, w3-out-flags, w3-no-tree-refusal, w3-tray-on-first-page, w3-no-runner-refresh, w3-own-words, w3-keeps-tray-page, w3-links-present-only, w3-held-words, w3-mutations-grew |

`w3-home-page-unchanged`, the one that failed on Task 4: "the page equals the one of 1a9dbced6, 45 nodes". The slowest were `w3-suites-fresh`
(230 s for six suites, other work running beside it) and `w3-mutations-grew` (197 s). The 18 wave 3 targets added up to about 530 s run one
by one, against the step's 15 minutes; in one run those two share their suites.

**B. The join lost nothing.**
- Lines of both parents (73122f370, d35091058) against HEAD, with the common base 9a2dd8af8: no backlog, decision-log, sweep-growth, ci.yml or
  features-generator line is missing except where one side changed it after the base. In `check-explain-waves.py` and `expected_mutations.py` the
  only lines missing are the joined count line of each (369 and 358 became 372; 281 and 274 became 285).
- `git show --remerge-diff`: the hand resolution removed conflict markers, wrote the joined counts, added one JSON separator, and put Task 5's
  four growth rows after Task 4's. Nothing else.
- Every string of the script in either parent, so every case name, is in HEAD, except the module docstring that carries the count.
- Mutations: 270 in the base, 281 and 274 in the parents, 285 now, which is 270 + 11 + 4. No duplicate name. The one name gone is "w2 Task 15 (behaviour 10): wave 2's acceptance skips ...".
- That replacement is deliberate: `accept_wave2`'s start moved into `accept_world`, which waves 2 and 3 share, and the mutation moved with it
  under the name "an acceptance skips wave 1's --world and --port refusals", with the same `expect`. Applied by hand in a copy, the self-test
  gave 370 of 372: the behaviour 10 case it names went red, and so did wave 3's own case for a `--world` that is not empty.
  Two more (r1 N2, behaviour 9) kept their names with new anchors.
- The first legend paragraph of `gen-features-page.py` is byte-equal to that of 1a9dbced6, and both pieces in `WAVE3_HELD_WORDS` are in that commit's text.

**C. The acceptance still judges Task 4's change.** The real run, in a new folder outside the repository, exited 0:

    STEP 1 w3-no-tree-refusal: MET — exit 2 naming docs/features.md, and its one copy command leads to the page
    STEP 2 w3-own-words: MET — two worlds, each page only its own words and the page's
    STEP 3 w3-tray-on-first-page: MET — qbox, one POST to /questions, ✓ Sent, the marker in questions.md, once, under `## 2026-12-26 15:44:39 — features`
    STEP 4 w3-no-runner-refresh: MET — 400, `no page runner is registered`, the page unchanged, no .regen-failed
    STEP 5 w3-links-present-only: MET — five builds: each link drawn only when its page is there, and none dead
    acceptance: rc 0 — accepted: every step MET

The 45 held pieces were printed, and the world's HOME was gone afterwards. The same command in a copy of the tree, unchanged and then with one
edit at a time to the generator:

| Edit | Exit | Step 5 |
|---|---|---|
| none (control) | 0 | MET |
| `only_pages(None)`: links to pages that are not there | 1 | NOT MET: links to all three absent pages, dead links answered 404 |
| `only_pages(["features"])`: nothing is ever linked | 1 | NOT MET: the second build has no link to /goals or /goal-tree |
| a plain `/goals` link in the legend, outside `key_link` | 1 | NOT MET: dead link in the first and third builds |
| a link to `/nowhere-page` | 1 | NOT MET: dead link in the first three builds |

So it fails for a link to an absent page, and it does not pass because nothing is linked.

**D. All exit 0.** `check-explain-waves.py --self-test` 372/372; `gen-features-page.py --self-test` 126/126; `page_markup.py --self-test` 340/340;
`check-plan-code.py --anchors .` (126 manifests, 10954 entries); `check-page-links.py --sources`; `check-fixture-variation.py`;
`check-decision-scheme.py`. Also run, exit 0: `gen-backlog-page.py --self-test` 353/353, `check-docs.py`, `check-review-rounds.py`,
`check-sweep-growth.py --base origin/master` at 4f5dc90c3 (growth 1,976.8 s, allowance 1,982 s).

## Not checked

- A: no wave was run whole, so the ratchet over a whole step and the steps' real times on a CI runner are CI's to show. The local Node is 20, CI's is 22.
- B: one mutation was run, the replaced one. The other 284 were checked for presence and anchors only.
- C: steps 1 to 4 were not broken in turn here; only the links step was.
- D: nothing left out.
- Two of my own calls ran past the 270 s limit and finished in the background; no result was lost.

VERDICT: CONVERGED
