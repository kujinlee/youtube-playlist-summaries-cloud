<!-- codex-review: model=gpt-6.1-terra -->

**Findings**

- **MEDIUM — A failed compose leaves a stale fragment beside the new page.** In `scripts/goal-tree.py:write_page`, the sidecar is rewritten only after a successful splice. If a prior build created `goal-tree.fragment.html` and the next compose crashes or times out, the page is replaced with the current tray-less fallback, but the sidecar still contains the old fragment. A later recompose from that advertised source can restore stale content. Probe: `python3 /tmp/review-847-probes/probe.py` produced a fallback with `#tray-missing` while the sidecar remained `STALE OLD FRAGMENT`.

- **LOW — The byte-equivalence case cannot establish that the splice is exercised.** In `scripts/goal-tree.py:_self_test_cases`, the reference is composed from the sidecar produced by `write_page`. If splitting is disabled, both outputs are whole composes, so the equality assertion still passes. The separate composer-input case detects that particular mutation, but the equivalence assertion alone does not prove the claimed splice equivalence. Evidence: `git diff fdcffab1..1b4d1a74 -- scripts/goal-tree.py`.

| Probe | Result |
|---|---|
| `python3 scripts/goal-tree.py --self-test` | 689/689 passed; exit status read separately as `0`. |
| Duplicate begin marker in synthetic input | `split_timeline` returned `None`, selecting whole compose. |
| No markers in synthetic input | `split_timeline` returned `None`, selecting whole compose. |
| Composer exits nonzero with an existing sidecar | Fallback showed `#tray-missing`; sidecar remained stale. |
| Missing composer executable | Raised `FileNotFoundError`; this used the injectable composer seam, not the normal Python invocation of `brief-compose.py`. |

The marker probes exercised the splitting function directly; they do not establish how a marker embedded in rendered user content is escaped. I did not measure the full page build or verify timeline selection behavior in a browser.

VERDICT: NOT CONVERGED
