# Round 2 — `fix-493-regen-hook-failure` — coordinator — Codex NOT CONVERGED; a back-dated marker no longer lowers a newer one

```yaml
round: 2
fixes_nontrivial: true
subject: fix-493-regen-hook-failure
halves:
  claude: gap
  codex: ran
findings:
  - {id: CX2-H1, severity: High, aim: deliverable, fix_induced: true, component: marker-writes, disposition: fixed}
  - {id: CX2-M1, severity: Medium, aim: deliverable, fix_induced: false, component: marker-writes, disposition: declined}
  - {id: CX2-M2, severity: Medium, aim: deliverable, fix_induced: false, component: marker-writes, disposition: declined}
```

REVIEW GAP: claude — alternation (round 2 is the Codex half).

**Subject:** `c5d621e8a` (round-1 fold `8bbeecc8d`). Review: `docs/reviews/codex/fix-493-regen-hook-failure-r2-codex.md`.
Findings are numbered in the review's order: CX2-H1 (High), CX2-M1 (Medium), CX2-M2 (Medium).

The design is unchanged from round 1. There is one writer, `mark_failed`, and it writes beside the generator's page. A writer
that holds the tree lock dates its marker now. A writer without the lock back-dates it to when its attempt began. This
round adds one rule to the back-dated writer: **it never lowers the date of a marker that is already there.**

- **CX2-H1 (High, caused by round 1's back-dating) → FIXED.** Codex's sequence: run A begins and waits for the lock. Run B
  rebuilds the page. A later run fails under the lock and marks the page. Then A gives up and writes its back-dated marker.
  A's write re-dated the newer marker to A's start, the page rebuilt in between outranked it, and the later failure
  disappeared. Now `mark_failed(..., since_ns=…)` leaves alone any marker whose date is at or after `since_ns`, keeping
  both its date and its note. A newer marker can only come from a later failure, because removal still happens in one
  place only: `mark_pages` on an `rc == 0` result, which runs inside `with tree_for()` after a successful rebuild. This
  was verified: the CANNOT RUN path, the crash path and the Refresh timeout only write markers, never remove them.
  Case: "a back-dated marker write never lowers a NEWER marker's date …". It replays Codex's timeline with fixed times
  (A at 10 s, B's page at 20 s, the later failure at 30 s). Its control is a marker OLDER than A's start, which is still
  replaced and back-dated as round 1 requires. With the fix removed, the case went red (the mutation below).
  **BOUND:** reading the existing marker's date and writing the new marker are two separate steps, not one. A locked
  writer that lands in the moment between them is overwritten. The window is one `stat`, and the docstring states it.
- **CX2-M1 (Medium) → DECLINED, with a stated bound.** The finding: someone touches or re-copies a generated page by
  hand while a Refresh runs, the Refresh times out, and the page's newer date outranks the click-dated marker. Dating
  the timeout marker "now" was checked and is **not sound**. On a timeout the server does NOT know that no rebuild
  finished after the click. The runner may rebuild the page, remove its marker under the lock, and only then be
  SIGTERMed while it reports. And a click that timed out waiting for the per-page lock was waiting on another run,
  which may have rebuilt the page. Dating the marker now would put a FAILED banner on a page that was rebuilt. That is
  the case round 1 pinned ("… a page the runner did rewrite before the deadline outranks that marker"). **BOUND:** the
  marker's only evidence of a rebuild is the page's modification time. Any write to the generated page, from anything,
  counts as a rebuild. Touching or copying over a generated page by hand is outside that model and can hide a
  timeout's banner. The old content stays, and the 504 answer to the click still says NOT REBUILT.
- **CX2-M2 (Medium) → DECLINED, by design (round 1, CX1-M1).** A failed rebuild writes its marker beside the file the
  generator writes (`generated_page`). `/_stale` reads beside the file it serves. A COPY of `goals.html` under a custom
  `EXPLAINER_SERVE_ROOT` is not a page any generator writes. No rebuild of it was attempted, so no marker describes it.
  Signalling it would need the server to map served copies back to generator outputs, a second rule for where markers
  go, which round 1 removed. **BOUND:** a copied page is not a regenerated page. Under a custom served root that holds
  copies, a failed rebuild of the original raises no banner on the copy.
- **Codex note (the self-test's guard against the real `~/explainers` is lexical) → FIXED.** `mark_failed` and
  `mark_pages` now compare `page.parent.resolve()` with `_HOME_GENERATED.resolve()`, so a symlink to the real
  directory is refused too. There is one case in each suite: "inside the suite, mark_failed refuses a SYMLINK to the
  real generated directory …" (explainer-serve.py) and "inside the self-test, mark_pages refuses a SYMLINK to the real
  generated directory too" (regen-pages.py). Both directories are scratch in both cases.

Mutations: 3 new and 1 re-anchored. Each was run by hand on a scratch copy of the tree, with only that edit applied,
and all 4 were KILLED by the case they name:

- explainer-serve.py, 2 mutations: the CX2-H1 keep-newer block removed, and the lexical guard in `mark_failed`.
- regen-pages.py, 1 mutation: the lexical guard in `mark_pages`.
- re-anchored: round 1's Claude L4 mutation (`mark_pages`'s refusal dropped). It is now bound to the resolved guard line.
  It turns red its own case and also the new symlink case.

Each of the 3 new mutations turned exactly ONE case red: the case it names. Manifests: explainer-serve.json 298 → 300,
regen-pages.json 80 → 81.
The pins in `scripts/mutations/expected_mutations.py` and the case counts in each script's usage line
(540, 149) move with them.
