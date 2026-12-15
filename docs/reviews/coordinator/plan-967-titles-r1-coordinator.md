# Round 1 — `plan-967-titles` (backlog #967 plan, /transcripts section titles) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: plan-967-titles
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-1, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-cache, disposition: fixed}
  - {id: R1-CX-2, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-bound, disposition: fixed}
  - {id: R1-CX-3, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-privacy, disposition: fixed}
  - {id: R1-CX-4, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-spend-guard, disposition: fixed}
  - {id: R1-CX-5, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-render, disposition: fixed}
  - {id: R1-CX-6, severity: Medium, aim: deliverable, fix_induced: false, component: titles-plan-live-gate, disposition: fixed}
  - {id: R1-CX-7, severity: Medium, aim: deliverable, fix_induced: false, component: titles-plan-isolation, disposition: fixed}
  - {id: R1-CX-8, severity: Medium, aim: deliverable, fix_induced: false, component: titles-plan-bound, disposition: fixed}
  - {id: R1-CX-9, severity: Medium, aim: deliverable, fix_induced: false, component: titles-plan-opt-in, disposition: fixed}
  - {id: R1-CX-10, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-claims, disposition: fixed}
  - {id: R1-CL-H1, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-spend-guard, disposition: fixed}
  - {id: R1-CL-H2, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-mutations, disposition: fixed}
  - {id: R1-CL-H3, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-opt-in, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: titles-plan-render, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: titles-plan-mutations, disposition: fixed}
  - {id: R1-CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: titles-plan-cases, disposition: fixed}
  - {id: R1-CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: titles-plan-ci-gates, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-mutations, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-cases, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-claims, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-bound, disposition: fixed}
  - {id: R1-CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-cache, disposition: fixed}
  - {id: R1-CL-L6, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-claims, disposition: fixed}
  - {id: R1-CL-L7, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-ci-gates, disposition: fixed}
```

Codex: NOT CONVERGED (5 High, 4 Medium, 1 Low). Claude: NOT CONVERGED (3 High, 4 Medium, 7 Low).

**Coordinator's rulings to the fold:** Q1 — owner and mid-turn sections are titled first, within the per-press
bound. Q2 — titling is OFF by default with an opt-in, and this repository opts in; when off, the page says so and how
to turn it on, and never offers "Refresh titles".

**Q2 mechanism:** the environment variable `TRANSCRIPTS_TITLES=on` (only `on`, case- and space-insensitive), read on
every build; this repository sets it in `.claude/settings.json` `env`, a file in no shipped set. Smallest because it
needs no new config key and works the same for any install; the rejected alternative, a key in
`explainer-pages.json`, is a closed key set that ships, so the opt-in would ship with it.

**Folded; verified in scratch, not in the repository.** The plan's blocks, re-assembled by their first lines into the
unedited script: Tasks 1–4 alone gave 58/58, 65/65, 81/81, 96/96; all five gave 105/105 (12.7 s) and a file
byte-equal to the one mutated. 53 mutations (51 new plus the re-bound RB1, RB2) each went red by their named case,
the summary line printed every time. `check-fixture-variation.py` rc 0 with the plan's pins; its self-test 87/87.

One line per finding (fold once where the halves overlap):

- CX-1 / CL-L5: entries carry `seen`; retention by `seen`; saves merge under `fcntl.flock`, every 5 titles — Decision 10, Decision 7 *saving*, case 4.10.
- CX-2 / CL-L4: end-to-end limit 140 s enforced in the pass, build room 60 s ≤ `BUILD_WAIT` — Decision 5, cases 3.12, 3.14, 3.15.
- CX-3: failure reasons are fixed strings (`CALL_ENDS`); unknown → fixed text — case 2.6.
- CX-4 / CL-H1: under self-test the binary must be an absolute path under the suite dir and is executed as resolved — Decision 3, case 2.7.
- CX-5 / CL-M1: blank-message fallback; `load_titles` rejects blank fields — Decision 8, cases 5.6, 4.5.
- CX-6: live gate compares per-key records across presses (`made` stability), counts only — Task 6 Step 2.
- CX-7: isolation claim narrowed to what is ASKED, plus a stream-json init check (`tools: []`, `mcp_servers: []`) — Decision 4, Task 6 Step 2.
- CX-8: fail-stop bound stated as at most 10 failed calls — Decision 5, cases 3.12–3.15.
- CX-9 / CL-H3: Q2 as above; off-state header text, no "Refresh titles" — Decision 7, Task 6 Step 1b.
- CX-10 / CL-L6: measurement table and Self-review say exactly what ran and what did not.
- CL-H2: GET-builds-no-call case 4.14 whose mutation now goes red.
- CL-M2: mutations no longer crash the suite (mkdir, `missing_ok`).
- CL-M3: message cap tested — case 1.10.
- CL-M4: fixture-variation EXEMPT table and re-pins named as a step — Task 6 Step 4.
- CL-L1: second existing mutation (RB2) named and re-bound — Global constraints, Task 4.
- CL-L2: case 2.3 uses a grandchild; a `p.kill` mutation goes red.
- CL-L3: suite cost line re-measured (12.7 s) and `sweep-costs.json` re-time named.
- CL-L7: inventory sentence quoted and updated — Decision 12, Task 6 Step 4.

**NOT RUN at the fold:** any real model call; the live gate; `check-plan-code.py --mutate` / `--anchors` (manifest not
edited); the `explainer-serve` self-test; a measured `TITLE_BUILD_ROOM`.

Round 2: Codex (alternation); Claude half REVIEW GAP — alternation.
