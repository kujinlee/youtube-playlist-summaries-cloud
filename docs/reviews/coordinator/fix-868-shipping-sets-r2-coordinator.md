# Round 2 — `fix-868-shipping-sets` — coordinator — Codex half; NOT CONVERGED (a symlink is laid out as a regular file)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-868-shipping-sets
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: edges_at, disposition: fixed}
```

REVIEW GAP: claude — alternation. The Claude half takes round 3.

The subject is `05954ef6`, and the review is `docs/reviews/codex/fix-868-shipping-sets-r2-codex.md`. Codex ran the
self-test (222/222). It applied two of the new mutations, and each went red on the case it names. It confirmed three
more points:
- the temp dir is removed when `exec_edges` raises;
- a git failure gives NOT RUN, never [] and never the stale-on-base text;
- a green pin never calls `branch_edges`.

The wrapper listed no flagged lines.

## Decisions — these bind the fold

- **R2-CX-M1 (MEDIUM).** `edges_at` writes every tree entry as a regular file, and a symlink entry (mode `120000`)
  is no exception: the file gets the link target's NAME as its content. Codex's fixture shows the result:
  `b.py -> real.py`, an unchanged working tree, and the diagnosis reports `b.py -> c.py` as gained.
  - **Decision:** lay each entry out with its mode's meaning.
    - A `120000` entry becomes a real symlink with the blob's text as its target. Refuse an absolute target, and
      refuse one that resolves outside the temp dir: lay it out as an empty file and add a NOTE naming it.
    - A `160000` gitlink becomes an empty DIRECTORY, not an empty file.
  - **Case:** Codex's fixture, an unchanged tree with a symlinked module, must give the stale-on-base diagnosis with
    no gained edge. It is red on `05954ef6` today. Add one case for the gitlink-as-directory.
  - **Mutations:** writing a symlink as a regular file must die, and so must a gitlink laid out as a file.
- **Bound to state in the docstring:** the base set equals the live reader's set only for what `exec_edges` reads.
  That is tracked `.py` sources, plus the existence of every other tracked path.
