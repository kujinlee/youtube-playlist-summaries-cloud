# Round 4 — `fix-868-shipping-sets` — coordinator — Codex half (the cap round, after Phase 6); NOT CONVERGED (a BLOCKER: checkout runs smudge filters)

```yaml
round: 4
fixes_nontrivial: true
subject: fix-868-shipping-sets
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-B1, severity: Blocking, aim: deliverable, fix_induced: true, component: edges_at, disposition: fixed}
  - {id: R4-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: edges_at, disposition: fixed}
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: edges_at, disposition: fixed}
```

Header note (aim, fix_induced and component added after the fact): all three are in the Phase 6 rebuild of `edges_at`
(`47f97d8f`), a fix written after round 3, so each is `fix_induced: true`. R4-CX-M1's unscrubbed `GIT_*` environment
already existed in round 1's fold; it is still a fold's defect, not master's.

REVIEW GAP: claude — alternation. The Codex half took round 4, the first round over the Phase 6 rebuild `47f97d8f`.

The review is `docs/reviews/codex/fix-868-shipping-sets-r4-codex.md`. Codex confirmed 234/234, NOT RUN for a missing
blob and a checkout timeout, and two hand-applied mutations killed.

## Why the cap does not file these

R4-CX-B1 is a BLOCKER: the branch makes the hook do something master never did, so the cap's "file unless BLOCKER"
sends it to a fix. M1 and L1 are fixed in the same fold, because they are the same seam: which git configuration,
environment and attributes the plumbing sees.

## Decisions — these bind the fold

- **R4-CX-B1 (BLOCKER): `checkout-index` runs the filters the real repository configures** (a `.gitattributes`
  naming a filter defined in `.git/config`, `~/.gitconfig` — git-lfs installs one there — or the system config).
  A filter is arbitrary code, it can write anywhere, and it outlives a killed caller.
  - **Decision:** run the plumbing against a THROWAWAY git directory, never the real one: `git init --bare` in the
    temp dir, the real object store reached through `objects/info/alternates`, and the environment
    `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `core.hooksPath=/dev/null`. Then no filter, hook,
    `info/attributes` or config of the real repository or the user applies, and a `.gitattributes` naming a filter
    with no definition is a plain copy.
  - **State the bound:** the base set is the RAW blobs (no smudge, no eol conversion). That is what the live reader
    sees for any tracked file without a filter; a file with one is the difference, and the docstring says so.
  - **Cases:** Codex's fixture (a filter that writes a file in the source worktree) must leave the source untouched
    and the filter must never run; the same with the filter defined in a `GIT_CONFIG_GLOBAL` file. Red on `47f97d8f`.
  - **Mutations:** dropping the throwaway git dir (pointing back at the real one) must die, and so must dropping
    `GIT_CONFIG_GLOBAL`.
- **R4-CX-M1 (MEDIUM): an inherited `GIT_DIR`/`GIT_WORK_TREE` (any `GIT_*`) picks another repository.**
  - **Decision:** every git call here gets an environment with every `GIT_*` removed, then only the ones this code
    sets. The merge base is resolved in the supplied root, explicitly (`-C root`).
  - **Case:** Codex's fixture: `GIT_DIR`/`GIT_WORK_TREE` naming a second repository must not change the result.
- **R4-CX-L1 (LOW): a checkout failure loses the outside-link NOTE.**
  - **Decision:** enumerate the links from the temp index (after `read-tree`, before `checkout-index`), so the NOTE
    exists before any later step can fail.
  - **Case:** Codex's fixture (an escaping relative link plus a missing blob) gives NOT RUN with the NOTE.
- Keep every existing case green; update the manifest, the pin and the declared count. Do not touch
  `scripts/sweep-growth.jsonl`.
