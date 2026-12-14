# Round 1 — `legacy-explainer-inventory` (backlog #814) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: legacy-explainer-inventory
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: explainer-inventory, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: explainer-inventory, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: explainer-inventory-stamp, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: explainer-inventory, disposition: declined}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: explainer-inventory-stamp, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: explainer-inventory-stamp, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: ci-workflow, disposition: fixed}
  - {id: R1-CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: explainer-inventory, disposition: declined}
```

Codex: NOT CONVERGED (1 High, 2 Medium). Claude: CONVERGED (5 Low). Both reviewed 8f887fa06.
Every fixed finding in `scripts/check-explainer-inventory.py` was first reproduced by a case that went red on the
unfixed code (9 cases red: I.1b, I.3b, I.6c, S.7, M.9, M.9b, M.10, M.11, M.12; 34/43 before, 43/43 after).

**Fixed:**
- **R1-CX-H1** — reproduced: a repository with no page under `docs/explainers/` and a comment-only inventory exited 0,
  "0 problem(s) over 0 page(s)" (M.9b). `main` now raises CANNOT RUN (exit 2) when the revision tracks no page directly
  under `docs/explainers/` (M.9, M.9b) and when the inventory lists no name and has no malformed line (M.10). M.3 now
  asserts its own cause ("tracks no scripts/explainer-inventory.txt"), so an absent inventory and an empty one stay
  told apart. Bound: if the orphans ever all get fragments, an empty inventory is CANNOT RUN, not clean; the file
  then keeps a line or is deleted together with the check.
- **R1-CX-M1** — reproduced: `sub/new.html` was asked for an inventory line (I.3b). `population` keeps only names with
  no `/`, as the backlog #384 §1 command (`git ls-tree` without `-r`) does (I.1b). A listed subdirectory name is told
  it is outside the population (I.6c). R6 still reads every tracked page.
- **R1-CX-M2** — reproduced: a page whose fragment existed only in the working tree was stamped (M.11). `--stamp` now
  takes membership from the working tree (`working_population`, the same suffix rules as check-page-types' readers,
  regular files directly under `docs/explainers/`). It is the tree it writes, so `--rev` is no longer read by `--stamp`.
- **R1-CL-L2** — reproduced: three stamps of a page with `<!-- <title>old</title> -->` or a `'</title>'` script string
  before its title wrote three marks into the decoy and no banner (S.7). The mark now goes after the first `title` END
  TAG as html.parser reads it (`page_markup._events`, the reading `historical` uses). Bound: an inline SVG `<title>`
  before the head's title is still the first title tag; none exists today.
- **R1-CL-L3** — reproduced: a member with no `</title>` left an earlier member written and the message named no page
  (M.12). `stamp` computes every stamp before writing any, and the refusal is
  `CANNOT RUN: docs/explainers/<name>: <why> — nothing was written`.
- **R1-CL-L4** — `.github/workflows/ci.yml`'s wave note now says 81 shards, 81 / 12 = 7 waves (ceil 6.75).

**Declined:**
- **R1-CL-L1** (a `.Fragment.html` name) — the readers in `check-page-types.py` match the suffix case-insensitively and
  key a fragment by its page, dropping the real suffix; carrying the tracked name through means changing a shared
  reader that check-page-types' own rules and mutations depend on. No such name exists, and after the L3 fix the only
  harm left is bounded: `--stamp` refuses with the member named and writes nothing, and the check names a line to add.
- **R1-CL-L5** (the banner's reason never compared with the mark) — not trivial in effect: requiring the exact
  `historical_banner_html(reason)` would turn any later change to the banner's markup or style into 44 failing pages
  that `--stamp` does not redraw (it skips a page that already has a banner), so it needs a redraw path first. A hand
  edit of a stamped page's meta or banner is the remaining gap.

Mutations: check-explainer-inventory 31 → 38 (7 new; 3 re-anchored to the rewritten code: the mark written, the
no-title refusal and the stamp's write; 2 re-targeted: the case-sensitive title regex is gone, so its entry restores
the text search, and "the stamp reads the committed inventory" now reads it with `git show`).
