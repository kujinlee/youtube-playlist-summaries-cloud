<!-- codex-review: model=gpt-6.1-terra -->

1. **High — Task 5, Steps 1–3, lines 909–921: the strict-probe run cannot become green before migration.**  
   `fix_induced: true`  
   Step 1 enables strict parsing before the real backlog has facet words. Suites that read the real backlog therefore fail on its legacy rows. Step 2 requires the whole red list to pass under the probe after *fixture* repairs, but Step 3 migrates the real backlog only afterward. The instruction that real-file cases are not edited leaves no way to satisfy Step 2 as written.  
   **Fix:** Separate fixture failures from real-backlog failures, and require the latter to pass after Step 3, or run the probe against a migrated scratch backlog. Name the real-backlog readers and verify both groups explicitly. This means **R1-CL-H3 is not fully closed**: the probe finds more failures, but the task sequence does not resolve all of them at the stated point.

2. **High — Decision 10, clauses 5–6, lines 299–307: newest-ask precedence can be changed by reordering history.**  
   `fix_induced: true`  
   Ask order determines which answer may settle a row, but clause 6 requires only that base ask entries remain “unchanged.” Python dictionary equality ignores insertion order. Given base asks A then B, a head record reordered to B then A can satisfy an ordinary unchanged-entry comparison and make A appear newest. Clause 5 then accepts A’s answer.  
   **Fix:** Require the head ask sequence to start with the exact ordered sequence of base ask paths and mappings, permitting only appended asks. Test and mutate a reorder of existing asks. This is a gap in the fold for **R1-CL-L5**, despite the new precedence rule.

3. **Medium — Task 3, `migrate` and CLI, lines 627–632 and 659–663: the landed-migration guard trusts an arbitrary base.**  
   `fix_induced: true`  
   After the record has landed, a caller can supply an older ref without the record to `--migrate --write --base REF`. `base_has_record` is false, so the command can add an unsettled row to `pending`. The PR gate should reject that growth against the actual PR base, but the CLI still violates its stated post-landing contract and can rewrite local files.  
   **Fix:** Establish landing against a trusted target ref independently of the caller-selected comparison base, and test an old record-free ref after landing. **R1-CX-9 remains open** at the CLI boundary.

4. **Medium — Decision 11, lines 313–322: fixture isolation relies on an unverified assumption about exact row bytes.**  
   `fix_induced: true`  
   A fixture containing an exact copy of a real pending line with the same number is treated as pending. Its behavior then changes when that real key leaves the record. The statement that a fixture is “never byte-identical” is not enforced, and case 6.11 tests only a deliberately different line.  
   **Fix:** Use an explicit empty pending binding for suites or a separate explicit real-file context; alternatively, mechanically reject fixture collisions and test an identical line. The strict probe does not establish this isolation once the probe is removed.

5. **Medium — Task 3, `norm_ask_path` and record loading, lines 608–610; Decision 10, lines 295–306: normalized path collisions and ordering are unspecified.**  
   `fix_induced: true`  
   A record can contain both `./docs/asks/x.md` and `docs/asks/x.md` as distinct JSON keys. Duplicate-key detection accepts them before normalization. Normalizing both into a dictionary can overwrite one ask’s pins and alter the effective newest-ask history.  
   **Fix:** Normalize before constructing the effective ask map, reject collisions between original spellings, preserve validated order, and add a collision case. The existing path test covers equivalent CLI inputs separately, not a record containing both.

6. **Medium — Task 3, `apply`, lines 643–652: an unknown ask can raise instead of reporting skipped answers.**  
   `fix_induced: true`  
   `apply` indexes `record["asks"][ask_path]` while checking whether an answer is “not in this ask.” If the supplied existing ask file has no record entry, the lookup raises `KeyError`; the promised report and skip behavior is not defined for that path.  
   **Fix:** Validate the normalized ask path before processing and either refuse with a named actionable error or consistently report its answers as not listed. Add a case for an existing but unregistered ask.

7. **Low — Task 3, case 3.24, line 701: the record-path test requires altering the real script directory.**  
   `fix_induced: true`  
   The case calls for the “real directory holding a fixture record.” In a normal checkout that location can contain the real migration record; replacing it to run the suite risks changing repository state, and before migration it creates a real-path artifact.  
   **Fix:** Copy the module into a temporary `scripts` directory with a fixture record beside it, import that copy from a different working directory, and assert its resolved path and loaded pins.

The other specifically targeted round-one mechanisms have substantive fold changes: the gate now compares the answer and base pin; pending bytes are frozen; deleted rows have an apply path; and `setdefault` before the deferred sibling load gives the `__main__` CLI and plain import the same module object under the specified loading order. Task 3 moves the parser branch earlier to address **R1-CL-H2**. The `gen-features-page` window rule now uses `closed`. I did not find another unclosed round-one finding beyond those identified above, but this is a plan review, not execution of the future implementation.

I measured `fa78e7eec`: **910 numbered table lines and 910 distinct numbers**, supporting the snapshot claim for **R1-CX-4**. Future duplicate numbers still need the specified rejection.

I executed both fenced Python harnesses without modifying the worktree. Case 5.2 returned `[]` for the model and detected each of its three named mutations. Case 7.1 returned `[]`, exercised 17 stubs, and detected the self-comparison, missing, outside, wrong-value, and refused-file mutations with the counts claimed in the plan. These runs validate the stand-in harnesses, not the future real reader adapters.

The listed arithmetic is correct: **88 cases**, **72 mutations**, the `backlog_status` pin chain **8 → 15 → 38 → 7**, and **56 cases deleted**.

VERDICT: NOT CONVERGED
