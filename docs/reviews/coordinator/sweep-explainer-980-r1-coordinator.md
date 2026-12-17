# Round 1 — `sweep-explainer-980` (backlog #980) — coordinator — NOT CONVERGED (Codex); Claude CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: sweep-explainer-980
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: false, component: reader-set, disposition: rejected}
  - {id: CX-H2, severity: High, aim: deliverable, fix_induced: false, component: holder-pin, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: naming-targets, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: holder-pin, disposition: fixed}
```

Both halves on `40dc2cd10`. Codex: `docs/reviews/codex/sweep-explainer-980-r1-codex.md` (2 High, NOT CONVERGED).
Claude: `docs/reviews/claude/sweep-explainer-980-r1-claude.md` (3 Low, CONVERGED). CX-H2 and CL-L3 are one finding
(the directory pin cannot see a new reader); one fix, the residual filed.

**Held (both halves measured):** self-test 684/687 (the 3 are the known missing-`node_modules` cases); every anchor
resolves; the five declared readers are exactly the targets whose self-test opens a dated page (Claude re-ran the
open audit over all 117 targets).

## Dispositions

| Finding | Outcome | Evidence |
|---|---|---|
| **CX-H1** — check-page-types / check-explainer-inventory read real pages in CI, so they are readers | **REJECTED** | (a) The sweep decides a kill ONLY by running the target's `--self-test` in the staged copy: `run_suite_parts` runs `[sys.executable, name, "--self-test"]` (plus `--suite-stop` when early-stopping), and `run_mutations` requires the mutation's named case to be red. A page edit changes a kill only if that self-test reads the real page. (b) Re-measured: both self-tests run with an `open`/`listdir`/`scandir`/`glob`/`walk` audit hook (and a `subprocess.Popen` log) in a `git archive` copy of `40dc2cd10` holding a NEW pair `docs/explainers/2099-01-01-topic-new{,.fragment}.html` — check-page-types 81/81, check-explainer-inventory 43/43; zero accesses to the copy's `docs/explainers`, zero to the 2099 pair; every `git` child ran with a `fixture-tmp-*` cwd; the only other hits are relative `open("explainers")` calls (fixture `rmtree` by `dir_fd`). Their REAL-tree runs are CI STEPS (`ci.yml` "page types (pull request …)" and "explainer inventory …"), which run on every PR whatever the sweep selects, so a page that breaks either is still caught. |
| **CX-H2 + CL-L3** — the pin tracks quoting, not behaviour | **FIXED (cheap part) + BOUND filed** | `_data_literal_holders` for a DIRECTORY key now counts targets quoting the directory OR walking its top-level directory (`_walks_dir(s, "docs")`, which counts walks below it too). The real-tree pin grew 23 → 29 (check-docs, check-goal-status, check-merge-ready, check-review-decision, check-review-rounds, check-roadmap-consistency — the reviewer's list less the three already quoting). New cases: a `docs` walker is a holder and a bare `ROOT / 'docs'` is not; a NEW `docs` walker makes the declaration STALE (ordinary rules + `stale:` line). The residual — a target ALREADY in the pin starting to read the pages, or reading through a helper — is stated in the comment and docstring and appended to backlog #979's row ("also for docs/explainers (#980)"). No dependency-closure fingerprint built. |
| **CL-L1** — `fullmatch` → `match` survived | **FIXED** | `docs/explainers/2026-12-17-topic-new.html.orig` and `….html~` added to the not-a-dated-page case; the `match` mutant is a new manifest entry and dies by that case (kill run below). |
| **CL-L2** — `named` scanned targets only | **FIXED (reused the ordinary branch's lookup)** | The page's namers are now computed over `mods` (targets + non-target modules) and closed with `_importers`, exactly as rule 7 does — a two-line change. New case: a non-target helper naming an old page, imported by a target, selects that target. Two mutations (closure dropped; namers over targets only) die by it. |

## Mutations

471 → 476: five new (CL-L1 match; CL-L2 closure dropped, namers over targets only; CX-H2 walker term dropped, walker
asked of the key's own directory). Three #980 entries re-bound to the fold's text (naming target, prose pin,
never-matching pin) and three re-pointed at the renamed not-a-dated-page case; names unchanged. Each of the 13 changed
or new entries killed alone on a copy by its named case, through the harness's own `run_mutations` (see the fold
commit). `--anchors .`: every anchor resolves — 118 manifests, 9354 entries. Sweep-growth: +175 s row (5 × 35 s).
