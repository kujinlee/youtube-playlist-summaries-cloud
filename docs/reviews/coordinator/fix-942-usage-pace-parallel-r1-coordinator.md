# Round 1 — `fix-942-usage-pace-parallel` — coordinator — both halves NOT CONVERGED; the held-open margin is now 0.5 s over the same hook's start-up

```yaml
round: 1
fixes_nontrivial: true
subject: fix-942-usage-pace-parallel
halves:
  claude: ran
  codex: ran
findings:
  - {id: CX1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: held-open-bound, disposition: fixed}
  - {id: CX1-L1, severity: Low, aim: deliverable, fix_induced: false, component: held-open-mutation, disposition: fixed}
  - {id: CL1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: held-open-bound, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: held-open-mutation, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: figures-prose, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: held-open-bound, disposition: fixed}
```

**Subject:** `6493004c3`. Reviews: `docs/reviews/codex/fix-942-usage-pace-parallel-r1-codex.md`,
`docs/reviews/claude/fix-942-usage-pace-parallel-r1-claude.md`.
**Fold:** `157378fee` (+ sweep-growth row `2b4049732`, 11 s).

Both halves found the same Medium. The branch subtracted the hook's start-up from the held-open-stdin time but kept
master's 1.5 s margin. On master that 1.5 s also had to cover the 0.5 s start-up. So the branch admitted about 0.5 s
more read-wait than master did, and a hook that waits 2.2 s on its 1 s deadline passed here but went red on master.

- **CX1-M1 (Medium) = CL1-M1 → FIXED.** `HELD_MARGIN_S = 0.5`, so both held-open cases now assert
  `took_h - base_h < READ_DEADLINE_S + 0.5`. The case titles say "+ 0.5 s over its closed-stdin start-up".
  Measured 12-11 (difference = held minus closed):

  | Run | Wake | Prompt | Red |
  |---|---|---|---|
  | fix, idle (2 runs) | 1.02, 1.19 s | 0.96, 1.05 s | 0 of 2 |
  | fix, 8 suites + 48 busy loops on 12 cores, machine load average 190–280 (24 runs) | 0.48–1.40 s | 0.43–1.23 s | 0 of 24 |
  | 2.2 s read deadline, idle | 2.21 s | 2.20 s | both cases red |
  | 2.2 s read deadline, same load (8 runs) | 1.79–2.31 s | 1.13–1.84 s | wake 8 of 8, prompt 3 of 8 |

  The bound (1.5 s) is tighter than master's in effect. Master allowed about 2.0 s of read-wait (2.5 s fixed minus
  the 0.5 s start-up); this branch allows 1.5 s over the measured start-up. **BOUND, stated in the code comment:**
  under heavy load the fix's prompt-case distribution and the 2.2 s mutant's overlap. So under load the prompt case
  is not a reliable witness for a 2.2 s wait, and the fix's worst wake reading (1.40 s) leaves 0.1 s of slack. No
  margin separated both distributions on both cases under that load. 0.5 s keeps the defect caught (idle on both
  cases; the wake case under load), with 0 red in 24 loaded runs. Codex's other point (a slow baseline can hide a
  slow held run, and load rising after the baseline can still give a false red) is the same bound. Under the load
  measured, that variation stayed within the numbers above.
- **CL1-L3 (Low) → FIXED.** `held_open` computes its env, then starts its clock BEFORE `Popen`, as `startup` does
  around `subprocess.run`. Both clocks now include fork/exec.
- **CX1-L1 (Low) = CL1-L1 → FIXED.** New mutation (224 -> 225): `read_payload`'s default deadline goes 1 s -> 2.2 s,
  the defect the Medium showed. When idle it kills both held-open cases through the timing conjunct alone (rc 0, the
  decision right: `got (0, False, 'deny')`). Its `expect` names only the WAKE case, because under heavy load the
  prompt case survived it 5 times in 8 (table above). The `expected_mutations.py` note now says what IS mutated (that
  timing conjunct) and what is NOT (the two load fixes as forms, CPU time and the baseline subtraction: their old
  forms pass on an idle machine). Codex's suggestion of an injected clock was not built. The 2.2 s mutant witnesses
  the conjunct end to end through the real hook, and that is the property the Medium is about.
- **CL1-L2 (Low) → FIXED.** The code comment and the backlog row now both give 2.38–3.02 s, named as "the two
  held-open runs" / "across both hooks". The comment's earlier 2.76–3.02 s covered only the wake. Both now also
  carry the round-1 measurements above.

**Codex loosening answers.** `6fc358c4daa7`, `8833c69a7b31` and `9dbd49a3b6e8` (held-open runs past the old 2.5 s
can pass) are the Medium, now fixed. `16e141e19900` and `30cebe076927` ("the 75.1 percent near-edge input is no
longer checked") apply only to the HOOK case. That case moved to 82.5 because the hook reads its own clock and 75.1
held for only 18 s of latency. The band edges are still witnessed in-process at a fixed `NOW`: "⭐ 5h block: ahead
15.1 (65.1 at 50%) is AT MOST 2 AGENTS", "⭐ 5h block: AT MOST 2 AGENTS, the whole message" (75.1), and the
exact-15 / exact-30 boundary cases. The #645 zone-edge mutations still kill them. Not a loosening.

Mutations: 1 new, checked by hand against the final file (rc 1, `445/447`; the named wake case matched exactly
once). 4 expects renamed for the new case titles. Manifest `check-usage-pace.json` 224 -> 225; pin 225.
Round 2 alternates: Codex half; Claude half is the gap.
