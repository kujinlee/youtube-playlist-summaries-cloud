<!-- codex-review: model=gpt-6.1-terra effort=high -->

No defects found in the #1089 change or its join. The review is incomplete in the respects listed under **Not checked**.

## Held

**A.** The note in the generator matches the architecture review’s final paragraph. The code reads at most 400 subjects, filters them by `PR_TAIL`, matches reviews by filename stem, and caps each node’s changes at five. In scratch trials, `job-of` matched `Job runner (#1)` on one identifying word; `feature-map` did not match `A feature's documents (#2)` on one word. `Beacon (#1)` passed the tail filter and `Beacon (#1).` did not. The generator self-test passed **133/133** cases.

For links, `page_markup.render_inline` left `Fix beacon (#5)` plain both with and without a repository; with `owner/repo`, it linked the explicit `PR #5` in `Fix beacon PR #5 (#5)`. The final note makes no link claim.

**B.** I found no sentence that misleads on the inputs I examined. The note warns that either keyword source can miss an item or attach one belonging elsewhere, then describes the text compared and the commit limits.

**C.** The held words contain the same paragraph. The wave-three self-test passed **97/97** cases, including its held-words case.

**D.** The count case returned `((3, 5), (3, 5), True)` unchanged, `((3, 6), (3, 5), False)` with the cap changed to six, and `((3, 5), (3, 6), False)` with the note changed to six. The phrase-matching regex found `five` with a newline after each of its four successive words. The greedy comparison mutation was killed; its case reported `the note twice` among the changes wrongly accepted.

**E.** `python3 scripts/check-plan-code.py --anchors .` returned: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11442 entries read under .` The growth row records three mutations and 66 seconds. In scratch trials, the cap mutation and both comparison mutations were killed by their named cases.

**F.** The search found the old wording in the dated owner’s ask and wave-three acceptance record. I found no present-tense description of these matches that still calls them lower bounds.

**G.** **Loosening:** the agreed `W3_SET_ASIDE` exception stops comparing the keyword-note paragraph in `w3-home-page-unchanged`; `w3-held-words` separately holds its words. The joined wave-four change also loosens the goal-tree refusal: a direct write to the home served path can pass the guard when neither tree registers a runner. In the guard conditions, the old refusal evaluated `True` for a direct home-path write; the new refusal evaluated `False` when the runner was absent. That change is outside the #1089 review subject, but is answered below as requested.

## Not checked

**A:** I did not independently run two inputs for *every* sentence, including a fresh 401-commit history, review-file attachment cases, and the empty-project page. The architecture review reports those trials; I inspected its reasoning and the corresponding code.

**B:** I did not conduct a reader-comprehension test with a person unfamiliar with the code.

**C:** I did not independently mutate each held word on a built page.

**D:** I did not independently run the separate mutation that removes *every* matching note whole; the named case’s twice-note probe was exercised through the greedy mutation.

**E:** I did not run the full mutation sweep or independently measure the growth row’s seconds. The named mutation cases and anchor check were run as described above.

**F:** I did not manually classify every historical document returned by the broad search.

**G:** The flagged goal-tree and marker-documentation paths were read in context; I did not review the rest of wave four.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct write to the home served page passes this guard when neither tree registers a runner
LOOSENING-CHECK 2ee3a62ea535: finding: a direct write to the home served page passes this guard when neither tree registers a runner
LOOSENING-CHECK ba6e3033008f: finding: a direct write to the home served page passes this guard when neither tree registers a runner
LOOSENING-CHECK e625d61f4336: finding: a direct write to the home served page passes this guard when neither tree registers a runner
LOOSENING-CHECK 10f1d57f7a89: finding: a direct write to the home served page passes this guard when neither tree registers a runner
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: CONVERGED
