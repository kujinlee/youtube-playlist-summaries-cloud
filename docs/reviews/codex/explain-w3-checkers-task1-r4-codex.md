<!-- codex-review: model=gpt-6.1-terra effort=high -->

No findings in the round 3 fixes.

## Held

- **A.** A real wave-3 world contained `python3`, `git`, `node`, `sh`, `cp`, and `mkdir`. With the plan’s ADR lookup made harmless in a scratch copy, the page suite passed 123/127; the four failures were the real-file cases identified by the plan. The wave-1 and wave-2 allow-lists were unchanged.
- **B.** The new case passed as written. Removing `mkdir` from the allow-list made it fail with exit 127 and `mkdir: command not found`. It uses the same `mkdir -p … && cp …` command shape as the generator. Its temporary directory was removed.
- **C.** The C2 case failed when exit-0 openings were ignored. The C3 case failed both when the shortest matching name was selected and when names were cut at the first dash.
- **D.** The renamed cases retain their earlier assertions and add the new ones. I found no mutation expectation carrying either stale name.
- **E.** The variation checker passed for the instrument. The new direct calls vary `name`; the three remaining exemption descriptions match the direct suite call sites.
- **F.** The self-test passed **403/403**. The manifest contains **338** entries, 53 more than master; the growth row is **1,590 seconds**.
- **G.** The round-3 diff does not change the required rules. Against master, the flagged base check still refuses a missing base, and the suite runner retains its default runner and failure handling.

## Not checked

- **A:** I did not prove executable availability on every supported machine or exercise every future must-run case.
- **B:** I did not exhaust every possible infrastructure failure; the control and missing-`mkdir` runs isolate the reported failure.
- **C–D:** I did not rerun the entire mutation manifest; the targeted mutations above were run.
- **E:** I did not independently audit every exemption in the variation checker.
- **F:** I did not remeasure the per-mutation CI price.
- **G:** I did not run all wave-3 targets or exhaust all possible observations of required targets.

The scratch directory was deleted, and the worktree remained clean.

## Loosening answers
LOOSENING-CHECK d24c6b4aa1cc: not a loosening
LOOSENING-CHECK 20f1035d4c27: not a loosening
LOOSENING-CHECK 35bace0646a3: not a loosening
LOOSENING-CHECK 863a72fa4326: not a loosening
VERDICT: CONVERGED
