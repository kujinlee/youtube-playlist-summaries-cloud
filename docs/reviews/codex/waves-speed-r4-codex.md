<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: 65bf3f9349ab00fa79589873b204b04fc7fe9211

## Findings

- **CX4-1 — Major — `scripts/check-explain-waves.py`, `let_go_late`**: The test starts a 0.4-second timer before calling `end_claimed`. If the process is delayed before the port check, the timer closes the listener first. The one-shot mutation then sees a refused connection and the case passes, so the sweep can reject the mutation as surviving. The unmodified self-test passed on this run; the timing window follows from the ordering in the case. **Fix:** coordinate release with the first port probe, using events or a controlled connection stub, so the one-shot probe must observe the held port and the retrying implementation must observe its release.

- **CX4-2 — Minor — `scripts/check-explain-waves.py`, `_still_answers`**: A connection attempt can start before the five-second deadline, time out after the listener closes, and reach the deadline check without another probe. A controlled-clock prototype returned `True` at 5.45 seconds for a port released at 4.99 seconds. **Fix:** make a final connection probe after the deadline before reporting the port held, with a bounded timeout, and test release during an in-flight timeout.

## Held

- The self-test completed with **435/435 cases passed**. The anchor check passed for 126 manifests and 11,211 entries.
- The explain-waves manifest and expected count both contain **386** entries. The last growth row’s arithmetic is consistent: 32 × 61 + 185 = 2,137 seconds.
- The two older `_still_answers` callers still check whether their server’s port remains held after teardown.
- The coordinator declined CL3-2 with a reason. I did not establish a case that is NOT RUN today that warrants reporting it again.

## Not checked

- No mutation sweep was run. Anchor resolution does not establish that the three mutations are killed by exactly their named cases; CX4-1 identifies a reason the new one-shot mutation can survive.
- The deadline prototype modeled socket timing; it was not an operating-system reproduction on both Linux and macOS.
- The full cross-platform claims about every possible connection error and cleanup under exceptional resource failures were not established.

## Loosening answers
LOOSENING-CHECK 78c8ea4d682f: not a loosening
LOOSENING-CHECK 2386e4281be6: not a loosening
LOOSENING-CHECK 832446ea4226: not a loosening
LOOSENING-CHECK bca085434491: not a loosening
LOOSENING-CHECK b94adf4be057: not a loosening
LOOSENING-CHECK 9155f5677691: not a loosening
LOOSENING-CHECK fc4d12927be4: not a loosening
LOOSENING-CHECK 29074699ece6: not a loosening
LOOSENING-CHECK 7c21c82fc415: not a loosening
LOOSENING-CHECK 10bb70debaac: not a loosening
LOOSENING-CHECK e6e8b8b767be: not a loosening
LOOSENING-CHECK af5586c4342c: not a loosening
LOOSENING-CHECK 748205038cba: not a loosening
LOOSENING-CHECK 795cf8e35deb: not a loosening
LOOSENING-CHECK 9e16dd60b63f: not a loosening
LOOSENING-CHECK 5a9a27b48402: not a loosening
LOOSENING-CHECK 1e85d8d70c6d: not a loosening
LOOSENING-CHECK b26c04dcf3a2: not a loosening
LOOSENING-CHECK 48a3186d1e5a: not a loosening
LOOSENING-CHECK b5b35c0a3999: not a loosening
LOOSENING-CHECK c6fec0f910f8: not a loosening
LOOSENING-CHECK ee089bcf7500: not a loosening
LOOSENING-CHECK 12dbf75491bb: not a loosening
LOOSENING-CHECK 0964f6d002ba: not a loosening
LOOSENING-CHECK bb01390fd889: not a loosening
LOOSENING-CHECK eccde6266386: not a loosening
LOOSENING-CHECK 81c47b69a7d4: not a loosening
LOOSENING-CHECK ede26df7f58b: not a loosening
LOOSENING-CHECK 07160b85d5aa: not a loosening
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
VERDICT: NOT CONVERGED
