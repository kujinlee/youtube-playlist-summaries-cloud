# Round 2 — `docker-on-demand` — coordinator — NOT CONVERGED (Codex 2 HIGH, all fold-caused); 5 fixed, 0 filed

Half: [`codex/docker-on-demand-r2-codex.md`](../codex/docker-on-demand-r2-codex.md) (NOT CONVERGED, 2 HIGH, 3 MEDIUM) at
`116e0c8d9`.

REVIEW GAP: claude — alternation (round 2 runs ONE half)

Fold: `4c3b548a5`. **The round-1 bet is LOST**: every r2 finding was caused by the r1 fold — all five live in the
ownership protocol that fold grew. This is ONE fold-caused round; a second consecutive one (r3) arms Phase 6 (thrashing).

**Route for this fold: simplify, not accrete.** The coordinator's rule: leaving the stack up when unsure costs memory
only and is stated as a BOUND; stopping a stack not provably started by this wrapper must be impossible. So the pid
fallback and the pre-start null marker were DELETED, not patched.

```yaml
round: 2
fixes_nontrivial: true
subject: docker-on-demand
halves:
  codex: ran
  claude: gap
findings:
  - {id: R2-1, severity: High, aim: deliverable, fix_induced: true, component: with-db-marker, disposition: fixed}
  - {id: R2-2, severity: High, aim: deliverable, fix_induced: true, component: with-db-state, disposition: fixed}
  - {id: R2-3, severity: Medium, aim: deliverable, fix_induced: true, component: with-db-marker, disposition: fixed}
  - {id: R2-4, severity: Medium, aim: deliverable, fix_induced: true, component: with-db-marker, disposition: fixed}
  - {id: R2-5, severity: Medium, aim: deliverable, fix_induced: true, component: with-db-signals, disposition: fixed}
```

| Id | Finding | Disposition |
|---|---|---|
| R2-1 (HIGH) | A null identity plus a pid match authorised a stop, so a hand restart during the command was stopped | Fixed: the marker is written only with a verified identity; release stops only on `identity == now`. Bound: a start whose identity could not be read stays up |
| R2-2 (HIGH) | `ps -o lstart=` formats in the caller's TZ/locale, so a wrapper in another TZ pruned a live user | Fixed: `ps` runs with `TZ=UTC LC_ALL=C`; case with two TZ values for one live pid |
| R2-3 (MEDIUM) | An interrupted start lost ownership | Fixed simply: INT/TERM/HUP are held from `supabase start` until the marker is written, then re-raised. Bound: SIGKILL mid-start leaves the stack up |
| R2-4 (MEDIUM) | An inspection error read as "down"; a single-quoted TOML `project_id` mis-parsed | Fixed: `stack_identity` is three-state (up / confirmed down / unknown); unknown at exit keeps the marker for a retry, unknown before a start is CANNOT RUN (rc 2); `tomllib` parses the config |
| R2-5 (MEDIUM) | Signals reached only the immediate child | Fixed: own process group, forwarded with `os.killpg`, handlers before `Popen`, child awaited before release. Bounds: no controlling terminal for the command; a descendant surviving the forwarded signal is not awaited |

7 new cases, all red on `38eb27f9f` first (18/25). Checks at `4c3b548a5`, re-run by the coordinator: self-test 25/25;
mutation slice 26/26 killed and attributed; ratchet contract, fixture variation, docs, sweep growth OK.

Round 3: ONE half (alternation) — Claude.
