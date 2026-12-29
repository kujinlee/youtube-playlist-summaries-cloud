<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MINOR — [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w3-small-1088/scripts/check-explain-waves.py:3978), `kept_line` / `w3_keeps_rule`.** Claim D says the target is MET only when the generator gives the reason appropriate to each composer failure. The check accepts any reason that *starts* with the expected text, including a different diagnosis appended to it.

I ran `w3_keeps_rule` with otherwise passing observations and this line for **exit 0, no file**:

```text
FAILED — brief-compose.py exited 0 and wrote no page with the Ask tray; it wrote a page without it; /t/features.html is kept as it was
```

The rule returned `(True, 'six ways to fail: ...')`, although that line says the composer wrote a page without a tray. For the two fixed exit-0 reasons, compare the entire reason with the expected text. For exit 3, compare the fixed prefix and the expected composer output under an explicit rule.

## Held

- **A:** `git show HEAD` changes only the three `expect` strings. They now match the full case names reported by the round 1 mutant runs. That review ran all seven mutations individually and reported exactly one red case for each; I did not repeat those lengthy runs.
- **B:** The shipped call uses the fixed `WAVE3_CUTS` mapping. Its matching keys are cut-and-script groups, so the 1,101-key recursion example from round 1 cannot arise from a larger input tree. The helper itself remains recursive.
- **C:** The assignment uses a distinct `(script, entry index)` for each cut-and-script group and can reassign an entry already given to another group. Round 1 compared the matching result with brute force and exercised competing entries. The target also has separate requirements for passed case names, growth and pins.
- **D:** The three expected reason prefixes match the generator’s current messages. Round 1 ran the fetch against copies with each relevant generator check removed and observed NOT MET. CX-1 limits the claim about accepting *only* the correct reason.
- **E:** I found no additional issue beyond CX-1 in the changed paths I examined.
- **F:** The round 1 review ran the two-merge case and its mutation, and checked the counts and growth record. The first closing sentence is qualified by CX-1; the second is supported by that run. Both PR placeholders remain to be filled when a PR exists.

## Not checked

- **A:** I did not rerun the seven full mutation self-tests or CI’s sweep.
- **B:** I did not test arbitrary direct callers of the helper beyond the shipped fixed cut mapping.
- **C:** I did not run `--wave 3 --run --only w3-mutations-grew`; real-suite passed-name collection remains unverified in this review.
- **D:** I demonstrated CX-1 at the shipped rule seam, not by changing a generator copy and running the complete target.
- **E:** I did not exhaustively test unrelated older mutations or run on Linux.
- **F:** I did not independently repeat the round 1 full-suite and count measurements.

## Loosening answers
LOOSENING-CHECK 832446ea4226: not a loosening
LOOSENING-CHECK bca085434491: not a loosening
LOOSENING-CHECK b94adf4be057: not a loosening
LOOSENING-CHECK 222a1486e685: not a loosening
LOOSENING-CHECK 771d4701bbb0: not a loosening
LOOSENING-CHECK 2387b45deafa: not a loosening
LOOSENING-CHECK 80d4df3a2f8d: not a loosening
LOOSENING-CHECK e4e14d8702b2: not a loosening
LOOSENING-CHECK 0b0101390dd4: not a loosening
LOOSENING-CHECK 6ee6a327c709: not a loosening
LOOSENING-CHECK 8b86d2d9da40: not a loosening
LOOSENING-CHECK 1dc6e0473b2f: not a loosening
LOOSENING-CHECK 3e224a28fe50: not a loosening
LOOSENING-CHECK f471f18f700b: not a loosening
LOOSENING-CHECK ed212f61b52c: not a loosening
LOOSENING-CHECK 02587e893496: not a loosening
LOOSENING-CHECK af8d72b26d89: not a loosening
LOOSENING-CHECK 7c0a8f68a6b5: not a loosening
LOOSENING-CHECK 37d43ece1936: not a loosening
LOOSENING-CHECK bf9bb10420c4: not a loosening
LOOSENING-CHECK 1ab651746bfc: not a loosening
LOOSENING-CHECK ca3d38e626e4: not a loosening
LOOSENING-CHECK e373e6581541: not a loosening
LOOSENING-CHECK 628fe93ae36e: not a loosening
LOOSENING-CHECK fc474937fe6e: not a loosening
LOOSENING-CHECK eccaf3e011d4: not a loosening
LOOSENING-CHECK 2306f267b8e8: not a loosening
LOOSENING-CHECK 4227665da5cb: not a loosening
LOOSENING-CHECK 7d9f6a6618e2: not a loosening
LOOSENING-CHECK 1336fd5b965a: not a loosening
LOOSENING-CHECK 442126c34938: not a loosening
LOOSENING-CHECK 90f340196a59: not a loosening
LOOSENING-CHECK 0a8820552a3f: not a loosening
LOOSENING-CHECK ebbc3ab643ca: not a loosening
LOOSENING-CHECK 49d521cac611: not a loosening
LOOSENING-CHECK 998b4a5ad234: not a loosening
LOOSENING-CHECK 817270d89cb2: not a loosening
LOOSENING-CHECK 2e894e5fadb3: not a loosening
LOOSENING-CHECK edda9e51b13e: not a loosening
LOOSENING-CHECK 8a88a2b02fc2: not a loosening
LOOSENING-CHECK 9bcd9460471c: not a loosening
LOOSENING-CHECK 85e573d6c7bc: not a loosening
LOOSENING-CHECK 916085b1adbb: not a loosening
LOOSENING-CHECK 122bb4997933: not a loosening
LOOSENING-CHECK fcf3ea2b71ce: not a loosening
LOOSENING-CHECK 47fce55ca973: not a loosening
LOOSENING-CHECK 7b6490eac0fa: not a loosening
LOOSENING-CHECK 1a65f5bb6619: not a loosening
LOOSENING-CHECK 4fc77331712a: not a loosening
LOOSENING-CHECK 9b3787aa5bba: not a loosening
LOOSENING-CHECK ec80da220f32: not a loosening
LOOSENING-CHECK b3487060ba5c: not a loosening
LOOSENING-CHECK f99388d04682: not a loosening
LOOSENING-CHECK 783b71b00cdc: not a loosening
LOOSENING-CHECK 72e913360d2f: not a loosening
LOOSENING-CHECK 15e86fdd433e: not a loosening
LOOSENING-CHECK b0c183b9a3bb: not a loosening
LOOSENING-CHECK 1dc528c6fdaf: not a loosening
VERDICT: CONVERGED
