Reviewed head: 3bcdac63b50c8567c0910e441b682a6cdea0358f

# Round 1 (Claude half): backlog #471 slice S2, the status-word migration and its readers

**Subject:** `git diff 24f8c6c39..HEAD` (the base is origin/master), plan
`docs/superpowers/plans/2026-12-13-backlog-status-facet.md` (Global constraints, Decisions 10 and 11, Review focus,
Tasks 3-6), and the S2 carry plus stop condition in
`docs/reviews/architecture-review-2026-12-15-backlog-status-owner-list.md`.

All the measurements below ran on copies under the session scratchpad (`s2r1-claude/{base,head,world,tools}`). The
real `docs/backlog.md` was never migrated in place.

## What was run (macOS, this machine, 2026-12-15)

| Check | Result |
|---|---|
| Before/after parse of every row: base = the 24f8c6c39 readers over 24f8c6c39's backlog; head = HEAD's readers over HEAD's backlog and the real record (`tools/cmp.py`) | 922 rows on each side, none added or dropped. `closed` is **identical on all 922**. title, section, warned, kind, touches, size and bundle are unchanged. sev and was change on 299 rows (the Item `✅ (was X)` → `X`, Decision 7) |
| Line diff (`tools/lines.py`, `tools/fw.py`) | 821 lines changed and 101 unchanged (92 pending, plus 9 that already said `open`). Every changed Status cell is exactly `word + " " + base cell`. Each of the 299 Item edits is exactly `✅ (was X) ` → `X ` |
| Word map | open ← PENDING 44, OPEN 351, REOPENED 1, FILED 118. done ← CLOSED 134, MERGED 8, RESOLVED 5, FIXED 63, DONE 86, SHIPPED 2, plus 6 rows whose cell starts `✅ (was 🟡) CLOSED`. parked ← DEFERRED 2, PARKED 1. needs-you 0. pending 92. This matches the record's counts |
| goal-tree `needs_owner` (`tools/owner.py`) | empty on both base and head; nothing lost or gained |
| goal-tree row fates and `needs_from_backlog` (`tools/fates.py`) | identical on base and head (919 fate rows) |
| `backlog_status --check`, `--check --base origin/master`, `--verify --base origin/master` | 0 problems each, rc 0. A bad ref gives CANNOT RUN, rc 2. `--verify` with no `--base` is REFUSED, rc 2. `--verify --base HEAD` prints "not a migration PR" |
| Readers on the real file: check-group-claims, check-backlog-closure, check-docs, check-reference-namespace `--base origin/master` | rc 0 each (closure: 14 stale warnings, warn-only) |
| A new row without a word (row 973, `🔲 open …`, on a world copy) | check-group-claims and check-backlog-closure: CANNOT RUN naming the row, rc 2. check-features fails. `backlog_status --check` alone reports 0, which is correct because it is not the parse gate |
| Self-tests | backlog_status 63/63, check-reference-namespace 70/70, check-docs 21/21, check-group-claims 33/33, check-backlog-closure 22/22, gen-features-page 80/80, check-features 130/130, check-merge-ready 474/474, gen-backlog-page 283/283, goal-tree 834/834 — all rc 0 |
| Ledgers | `check-plan-code --anchors`: 118 manifests, 9159 entries, each resolves once. `check-sweep-growth --base origin/master`: OK. `sweep-costs --fit`: FITS (7%/8% to spare). check-fixture-variation OK. check-ratchet-contract OK. `check-plan-code --self-test` 658/658, rc 0. `check-selftest-counts`: 107 declared counts verified, rc 0 |
| Exemption attack (`tools/apply_ns.py`) | 6 pending rows hold bare refs; every answer for each is exempt (0 not exempt). A line that adds prose is not exempt (below) |
| Phase 6 stop condition on `owner_list_main` (`scripts/backlog_status.py:988-1036`) | HEAD is resolved once (`rev-parse --verify HEAD^{commit}`, 1007) and the blob is read from that sha (1013). There is no working-tree read and no second resolution: clauses 1 and 2 hold |

NOT run: the full mutation sweep (a Codex half was running concurrently), `test:integration`/`e2e` (not touched), Linux.

## The questions

1. **Does the migration change any row's meaning?** No. `closed` is identical on all 922 rows. The only reader-visible
   change is the severity display on 299 done rows (L3), which Decision 7 accepts.
2. **Can the pending set grow, or a non-pending row slip past Task 6?** No row can enter the record's `pending` on a
   PR: `pending_errors` clauses 4-5 refuse growth and any departure that is not an applied answer. A non-pending row
   whose first token is not one of the four words is a ShapeError in parse. That reaches every parse-based gate,
   measured with row 973. The deletion bound is in I2.
3. **Do all readers agree?** Yes. gen-backlog-page, goal-tree, gen-features-page, check-docs, check-group-claims and
   check-backlog-closure all read `closed` or `state` through `_BS`. Their outputs were compared base against head
   above. One import-time binding is noted in L4.
4. **Can the reference-namespace exemption admit prose?** I could not construct such a line. `status_only` accepts
   an added line only when it equals `migrate_line(without_status_word(base k), word, answered=False)`, with an
   optional kind marker added. That is a deterministic function of a *removed* base line, so the only bytes it can
   add are the status word, the dropped `✅ (was …)`, and a marker that carries only a qualified `backlog #N` or an
   epic slug. I tried two lines: a bare ref appended to the title, and a word plus extra text in the Status cell.
   Both were refused. The direction the exemption gets wrong is the other one, a false positive (L1).
5. **Can the CI wiring fail open?** `ci.yml:906-918`: `--check` runs on every event. `--check --base` and `--verify
   --base origin/$GITHUB_BASE_REF` run on pull requests. Each command's failure paths exit 2 (CANNOT RUN) and none
   exits 0. One silent case remains: a deleted record on a push run (I1).
6. **Can a new case not fail? Are the pins consistent?** All self-tests are green at their stated counts. The anchors
   resolve, sweep growth is covered and the fit holds. check-merge-ready's PR-only step pin (6 → 8) matches the two
   new steps.

## Findings

| # | Severity | Finding | Evidence | Proposed fix |
|---|---|---|---|---|
| L1 | Low (latent) | `status_only` rebuilds the expected line with `answered=False`, but `--apply` writes answered rows with `answered=True`, which always prepends and handles an `item` part. Scenario: an S2b answer PR applies an answer to a pending row (a) whose cell already begins with a status word, or (b) that is answered with an `item` part on an item-tick row with no `(was …)`. The applied line then differs from the `answered=False` rebuild, so if the row also holds a bare `#N` the PR is refused as "new prose". This is a false positive and never a fail-open. Measured exposure today: 0 of the 6 bare-ref pending rows | `scripts/check-reference-namespace.py` (`status_only`), `scripts/backlog_status.py:514-550` (`migrate_line`), `:661` (`apply`) | Accept a line when it equals either rebuild (`answered=False` or `answered=True` with the answer's parts), or derive the expected line from the record's `asks` for that row. Add a case that applies an `item` answer to a bare-ref row |
| L2 | Low | The exemption is not limited to `docs/backlog.md`. It applies to any in-scope surface whose removed line, after `migrate_line`, equals an added line. Harmless today, because only a status word can be added, but the scope is wider than the reason for the exemption | `scripts/check-reference-namespace.py` (`scan` now computes the budget for every path) | Compute the status-only budget for `docs/backlog.md` only, or state the wider scope in the docstring |
| L3 | Low (accepted by Decision 7, stated for the record) | The severity of 299 done rows no longer appears. gen-backlog-page `card()` loses the "was 🟡" chip, and the card shows sev `done`. gen-features-page `backlog_band` labels a closed row `#N 🟡 Title` instead of `#N ✅ (was 🟡) Title`, so closedness is carried only by the `frag closed` class | `scripts/gen-backlog-page.py:1947-1953`, `scripts/gen-features-page.py:938-947` | None needed if Decision 7 stands. Otherwise the features band could prefix `✅` for a closed row |
| L4 | Low | `SHOWN_CLOSED = _BS.CLOSED \| {...}` is bound at import, so it does not follow a later rebinding of `_BS.CLOSED`. Decision 1 says the facet is read at call time. No caller rebinds it today, so a self-test that patches `CLOSED` would see a stale set | `scripts/gen-backlog-page.py:1844` (and `STATE_SHOWN_JS`, 1852) | Compute it inside the function that uses it, or document it as an import-time constant |
| I1 | Info | With `scripts/backlog-status-migration.json` deleted, a push run of `--check` prints NO_RECORD and exits 0, and every row reverts to EVERY_ROW (all pending). Only the PR `--check --base` clause catches the deletion. Master is reached only through a PR, so this is a bound and not a hole | `scripts/backlog_status.py:864` (`check_main`) | State the bound in `check_main`'s docstring, or make `--check` exit 2 on NO_RECORD once the record exists at the base |
| I2 | Info | A pending row can be deleted and re-added with a word in a later PR, or re-filed under a new number, and the owner's answer is then bypassed. Deletion is allowed by design (the set only shrinks) | `scripts/backlog_status.py:755-815` (`pending_errors`) | State the bound in the plan's Decision 10 text. A guard is not proposed |
| I3 | Info | The verify (iii) bound stands as the plan states it. The Phase 6 redesign of `--owner-list` is in place and satisfies stop-condition clauses 1 and 2 | `scripts/backlog_status.py:988-1036` | none |

No BLOCKER, no High, no Medium. No finding changes a row's meaning, grows the pending set, or makes a gate exit 0
when it cannot read what it measures.

VERDICT: CONVERGED
