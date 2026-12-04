# Round 1 — `fail-shape-655-775` — coordinator — ⟳ NOT CONVERGED (both halves); all findings fixed or filed

```yaml
round: 1
fixes_nontrivial: true
subject: fail-shape-655-775
halves:
  codex: ran
  claude: ran
findings:
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: false, component: self-test-cases, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: self-test-cases, disposition: fixed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: L3, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: L4, severity: Low, aim: deliverable, fix_induced: false, component: other-printers, disposition: filed}
  - {id: X2, severity: Low, aim: deliverable, fix_induced: false, component: self-test-cases, disposition: accepted}
```

Both halves reviewed `8adf82cb`. **Held, by both:** the new reporter round-trips through the REAL `parse_fail_names`
for every name tried with a colon, an em dash or `": got "`, and for messages with quotes, newlines and `": got "`. It
breaks only for a name with leading/trailing whitespace or a newline, and no live case name has either. Run against
the OLD reporter, the new mutation is killed but NOT attributed (the parsed name carries the SyntaxError text), so it
measures the fix. Restoring the old shape turns both new cases red. #655's "a red sweep does not reset it" holds:
a 40 h green marker followed by a red run gives STALE.

**M1 (both halves, the same finding):** the case guarding the `": got "` break-up had `": got "` in its own name, and
it compared the parsed STRING, so a failing run printed a `got` that holds the delimiter. If the break-up is removed,
the case goes red but its parsed name is `…: got "a: b`, which is backlog #775's defect inside its own fix. **Fixed:**
the case is renamed without the delimiter and compares `== "a: b"` to `True`, so the failing line holds no delimiter.
A new manifest entry removes the break-up and is attributed to that case (27/27 killed and attributed; pin 25 → 27).

**L1 (Claude):** the 200-character cut was untested; removing it still passed. **Fixed:** a case asserts that a
5,000-character message yields a line under 300 characters.

**L2 (Claude):** `check-plan-code.py`'s docstring says no live case name contains `": got "`, and M1's old name made
that false. **Fixed by M1's rename:** zero case names in peer-sites contain it again (checked by regex over `case("…"`).

**L3 (Claude):** "no GREEN full sweep" was broader than the code, which reads only a SCHEDULED master sweep. A 40 h
master marker plus a 1 h `batch/x` marker gives `stale`, measured. **Fixed:** the row now says no GREEN scheduled
master sweep in 36 h, and that neither a red run nor a `batch/**` run resets it.

**L4 (both halves):** eight printer lines in seven other scripts print an exception message unbroken. It is latent:
no message raised in `scripts/` contains `": got "` today. **Filed** as backlog #798. That is class work outside this
row's scope.

**X2 (Codex):** the self-test re-types `parse_fail_names`' expression as a literal, so the two could drift.
**Accepted as a bound:** the literal avoids an import edge, and the manifest entries run the REAL consumer end to end.
They do not compare the two rules, so a drift in line SELECTION would show up only in the sweep.

**Process note (Claude):** the branch edits the coordinator-owned files (backlog, pin, sweep ledger). They were
edited by the coordinator, so this is the guard working as intended, not a breach.

Gates after the fold: peer-sites self-test 76/76; `--mutate . --only scripts/peer-sites.py` 27/27 killed and
attributed; check-docs, gen-backlog-page --self-test, check-features, reference-namespace, backlog-closure,
fixture-variation, selftest-counts, ratchet-contract and sweep-growth all rc 0.
