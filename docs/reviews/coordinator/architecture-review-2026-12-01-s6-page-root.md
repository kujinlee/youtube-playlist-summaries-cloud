# Architecture review (Phase 6) — PR #674, explain wave 1 slice S6: the page root in `brief-compose.py`

- **Subject:** `scripts/brief-compose.py` at `351c889e`, the component `page-root-first-compose`: `served_root`
  (`:89-132`), `find_source`'s missing-root branch (`:838-840`), `main`'s root, compose, `mkdir` and write
  (`:2009-2031`). Also the tied component `brief-compose-seed-current`: `newest_tray_page`, `seed_now`,
  `seed_is_current` (`:857-886`). The contract is `.agents/skills/shared/explainer-delivery.md` §1.
- **Armed by:** THRASHING. `check-review-decision.py`, for the subject `explain-w1-s6`: `page-root-first-compose`
  carried fix-induced findings in round 2 (M1) and round 3 (F1, F3). Scope-rank: NO LEAD, two components tied at
  three appearances, so this review examines both.
- **Read first:** `CONTEXT.md`, `docs/adr/`, `docs/review-method.md` (the stop condition, *can a redesign remove
  it?*, the arming condition), the three coordinator round documents, the four review halves of rounds 1 to 3,
  the contract's §1, and the two precedents (`architecture-review-2026-12-01-w1t5-absent-hook-control.md` on
  master, `architecture-review-2026-11-30-w1t1-suite-target.md`).
- **Changed by this review:** this file, and backlog row #783 in `docs/backlog.md`. No code.
- **Tagging:** **[M]** = measured by me (a command run, or code quoted with file:line). **[I]** = inferred.
- **Baseline [M]:** `git archive 351c889e` in the session scratch directory. Python 3.14.4.
  `brief-compose.py --self-test` there: 279/279, rc 0. `seed_is_current()` there: True.
- **NOT RUN by me:** the mutation sweep, the other touched suites, `check-explain-wave1.py --run`,
  `check-sweep-growth.py`, CI. Nothing on GitHub was read. Treat each as not run.
- **Instruments:** all on copies, never the worktree. Scratch directory:
  `/Users/kujinlee/.claude-tmp/claude-501/-Users-kujinlee-code-agentic-ai-docs-youtube-playlist-summaries-cloud/ca92d502-e60f-45ae-8940-518395e3c285/scratchpad/p6s6/`.
  - `tools/race.py`: runs `main()` from a copy, in a temp project, and swaps `proj/docs` for a link at a chosen
    point. Nine experiments, over the head's tree and round 1's fold tree (`141a5cb0`).
  - `tools/seed.py`: `newest_tray_page` and `seed_is_current` on a copy, with and without a planted non-dated page.

## Conclusion

**Recommendation (b): there is no structural cause that a small redesign removes. PR #674 merges, and the three
Lows stay filed as backlog #783, with two of that row's fixes corrected by this review.**

1. **The proposed redesign does not remove the class [M].** "One function that validates and creates" closes the
   gap between the check and the `mkdir`. It does not close the gap between the check and the WRITE, and that is
   the gap that matters:
   - with the page root already present, so that no `mkdir` creates anything, a `docs` swapped for a link after
     the compose still puts the page outside the project, rc 0;
   - with the row's own fix prototyped (re-check immediately before the `mkdir` and again after it), a swap
     between the `mkdir` and the write still puts the page outside the project, rc 0.

   Every check made by path has a later step that follows the path again. Only descriptor-relative creation and
   writing (`os.mkdir(dir_fd=…)`, `O_NOFOLLOW`) would close it. That is a different composer, for POSIX only,
   and it protects nothing: the server and the answerer follow the same root with no check at all
   (`explainer-serve.py:149`, `ask_answerer.py:104-107`) **[M]**, and a process that can write both trees can
   write the outside one directly **[I]**.

2. **Round 3's F1 is not caused by round 2's fold [M].** The same swap, run on round 1's fold tree, writes the
   page outside the project too. Round 2 moved the `mkdir`; the write was already after the compose. So F1 is one
   unqualified sentence in a docstring ("a project's pages stay inside the project"), and by the test's own
   words it survives every reasonable reshaping. **The fix is the threat-model sentence, and only that.**

3. **Round 3's F3 is a sentence that outlived its decision [M].** "create it and re-run" was written by the
   slice's build commit (`7b166587`), when `served_root` refused every missing root. Round 1 made it unreachable
   for the project's own root, and round 2 made it reachable again. It is wrong for BOTH missing roots that reach
   it: a fresh project, and a missing `~/explainers`. In each, re-running with `--source` alone composes the page
   and `main` creates the directory. **The fix is three words deleted, unconditionally**, not the conditional
   that backlog #783 named.

4. **So the thrashing signal is weaker than recorded.** Round 2's M1 is fix-induced. Of round 3's two, F3 is
   fix-induced only in that a fold re-exposed a stale sentence, and F1 is not fix-induced at all. The arming
   condition fired correctly on the recorded tags; the answer to *thrashing or prose floor?* is **prose floor**.

5. **The tied component, `brief-compose-seed-current`, did not thrash.** It carried one fix-induced finding
   (round 2's H1), was redesigned in that fold, and round 3 failed to break the redesign with four edits. F2 is
   real and is a branch the rule governs, not a shape defect. It stays filed as written.

6. **What stays true of the code as it is.** One function decides (`served_root`), and one pre-existing line
   creates (`main`'s `out.parent.mkdir`, on master at `:1921`). The creator is unconditional; the decision is the
   only gate. That split exists because round 2 added a second requirement, *a failed first compose leaves
   nothing behind*, and it is the right shape for that requirement. Merging the two functions would reverse it.

**The threat-model sentence, for the `served_root` docstring and the contract's §1:**

> The symlink and file refusals are a guard against a MISCONFIGURED project: a `docs` or `docs/explainers` that
> is a link or a file when the composer starts. They are checked once, at the start. They are not a boundary
> against another process that changes the tree while the composer runs.

**The observations that would make this conclusion wrong:**

- **A reader that relies on "inside the project" as a security property.** I found none: the server and the
  answerer do not check, and on the owner's machine the unset default is itself a symlink (contract §1).
- **A path-based check sequence in `main` after which no step follows the path again.** I know of none while
  the page and its fragment are written by `Path.write_text`.
- **A third population that reaches `find_source`'s missing-root branch and does need the directory made by
  hand.** `served_root` returns an existing directory, the fresh project's root, or `~/explainers` **[M]**
  (`:112-132`). Outside the suite, `main` (`:2013`) is the only caller of `find_source` in `scripts/` **[M]**.

## 1. The finding chain

| Round | Finding | Caused by the previous fold? | Can a redesign remove it? | Kind |
|---|---|---|---|---|
| r1 C2+F2 | a fresh project cannot follow the contract: the root is refused | no | yes, and round 1 did | mechanism (two rules contradicted) |
| r2 M1 | both paths resolved before comparing, so `docs -> outside` creates `outside/explainers` | **yes** | no: it is the branch "a component is a link" of the rule round 1 added | branch coverage |
| r3 F1 | a `docs` swapped after the compose puts the page outside | recorded yes, **measured no** | **no** [M], short of descriptor-relative writes | prose floor: an unqualified claim |
| r3 F3 | a fresh project with no `--source` is told to "create it" | re-exposed, not caused | no: three stale words | prose floor: a sentence that outlived its decision |

| Round | Finding (`brief-compose-seed-current`) | Caused by the previous fold? | Kind |
|---|---|---|---|
| r1 C1+F3 | the seed check compared the seed with a page made from the seed | no | mechanism, fixed |
| r2 H1 | both operands went through `extract_tray` | **yes** | mechanism, redesigned in the fold (whole-page bytes) |
| r3 F2 | newest page chosen by a sort over every name; the check raises, never returns False | no | branch coverage, filed |

## 2. The measurements

All by `tools/race.py`. Each run: a temp project, `EXPLAINER_SERVE_ROOT=<project>/docs/explainers`, the cwd the
project, `--source` the shipped seed. "Swap" replaces `<project>/docs` with a link to a sibling `outside`.

| Tree | State before the run | Swap happens | rc | Written under `outside/` |
|---|---|---|---|---|
| head `351c889e` | `docs/` real and empty (round 3's F1) | after `compose_page` | 0 | the page and its fragment |
| head `351c889e` | `docs/explainers/` real and present | after `compose_page` | 0 | the page and its fragment |
| head, plus a re-check before and after the `mkdir` | `docs/` real and empty | between the `mkdir` and the write | 0 | the page and its fragment |
| round 1's fold `141a5cb0` | no `docs/` (its `served_root` creates the root first) | after `compose` | 0 | the page and its fragment |
| round 1's fold `141a5cb0` | `docs/explainers/` real and present | after `compose` | 0 | the page and its fragment |

Rows 2 and 3 are why the redesign does not remove the class. Rows 4 and 5 are why F1 is not fix-induced.

| Tree | Root | `--source` | Result |
|---|---|---|---|
| head | a fresh project's `docs/explainers` (absent) | none | refused: "…create it and re-run with `--source …`"; nothing created |
| head | the same | the seed | rc 0; `docs/explainers/` created, the page written |
| head | `~/explainers` (absent), variable unset | none | refused, the same sentence |
| head | the same | the seed | rc 0; `~/explainers/` created, the page written |

In both populations the remedy's second half is enough. "create it and" is never needed.

The seed component, by `tools/seed.py` on a copy of the head:

| Tree | `newest_tray_page` | `seed_is_current` |
|---|---|---|
| head | `2026-11-29-brief-explain-wave1-spec-walkthrough.html` | True |
| head plus `how-to-ask.html` (a copy of an older tray-bearing page) | `how-to-ask.html` | raises `SystemExit` (the theme-toggle refusal) |

This reproduces round 3's F2. Three tracked pages have non-dated names today, and none carries a tray **[M]**.

## 3. The candidates

| | What it is | Removes F1? | Removes F3? | Cost |
|---|---|---|---|---|
| head | `served_root` decides; `main`'s `mkdir` creates after the compose | no | no | none |
| **(A)** one function validates and creates, at the start | round 1's shape plus round 2's `lstat` checks | **no** [M]: rows 4 and 5 | yes: the root exists, so the other message is reached | reverses round 2's *nothing is left behind* (one case, one mutation) |
| **(B)** one function validates and creates, at the write | re-check, then `mkdir` component by component | **no** [M]: row 3 | no | a second caller of the checks |
| **(C)** descriptor-relative create and write | `dir_fd`, `O_NOFOLLOW` | yes, for the composer only | no | a rewritten write path, POSIX only; the server and answerer stay unchecked |
| **(D)** the sentence, and three words deleted | prose | makes the claim true as stated | yes | two edits, no new case needed for F1; one case for F3 |

(D) is backlog #783. It is not a redesign, so it is not folded here: a code commit after round 3 would owe a
round 4, which is the cap, to review two sentences.

## 4. What we decided this slice that is not written down

1. **The threat model.** The page-root guard is against a misconfigured project, not a concurrent writer. No
   spec, contract or docstring says so. The sentence is above; backlog #783 carries it.
2. **A failed first compose leaves nothing behind.** Round 2's fold introduced this as a case and a mutation.
   It is in no spec and not in the contract. It is the reason the check and the creation are apart.
3. **The symlink refusal applies to one spelling only.** `<cwd>/docs/explainers` is refused when reached through
   a link. Any other root that exists is accepted, link or not, and the unset default on the owner's machine is a
   link. A project whose `docs/` is legitimately a link cannot use the contract's value. The contract's §1 says
   which path is created; it does not say which is refused.
4. **Two rules for "newest".** `find_source` picks the newest page by mtime (`:842`). `newest_tray_page` picks by
   name (`:863`), because a fresh checkout gives every file one mtime. So the seed is checked against the tray of
   the last-NAMED page. A later-dated page composed from an older tray would turn the seed check red in a change
   that never touched the composer **[I]**; I did not build that case.
5. **"This repository" means the tree holds `docs/marketplace/components.json` as a file**
   (`fixture_git.is_source_repository`). It is in the code and in round 1's coordinator document, and not in
   `CONTEXT.md`.

## 5. What I did not establish

- **That candidate (C) works.** It is described, not built.
- **Item 4's red.** Inferred from the two sort keys, not run.
