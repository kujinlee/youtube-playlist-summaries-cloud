# Round 1 — `subject-s1-declare` — coordinator — ❌ NOT CONVERGED (both halves)

Both halves ran on `0740a7b1d` (backlog #475 slice S1: Tasks 1, 2, 2b). No High, no blocker. Every
finding is accepted and folded before round 2.

```yaml
round: 1
fixes_nontrivial: true
subject: subject-s1-declare
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: brief-compose-subject-line, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: brief-compose-subject-line, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-reader, disposition: fixed}
  - {id: R1-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-reader, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-reader, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: brief-compose-subject-line, disposition: fixed}
  - {id: R1-CX-L2, severity: Low, aim: instrument, fix_induced: false, component: brief-compose-mutations, disposition: fixed}
```

## Rulings

| Id | Ruling |
|---|---|
| R1-CL-M1 | ACCEPT. A PR subject is never driven through `main`: `origin_repo(repo)` replaced by `None` stays green, and Task 2b's FAILS IF names exactly this. Add one end-to-end case composing in a temporary git repo whose origin is `o/r`, asserting the link, and a mutation on that call (brief-compose pin 200 → 201) |
| R1-CL-L1 | ACCEPT. 2b.2 also asserts the visible text `node:<slug>` |
| R1-CL-L2 + R1-CX-L1 | ACCEPT, one fix: the same gap seen twice. A page whose read raises `OSError` (a broken `*.html` symlink is a deterministic one) yields a NOTE naming it, and the other pages are still read; a case reaches the `except OSError` branch. A broken symlink must not be skipped silently |
| R1-CL-L3 | ACCEPT. A case asserts only ASCII white space is trimmed (a non-ASCII space around the value is refused, or kept, as the code intends today); `.strip()` must go red |
| R1-CL-L4 | ACCEPT. Rename 2b.9 to say what it can witness (an untyped fragment with a subject is refused before any line is drawn) |
| R1-CX-L2 | ACCEPT. Rebind the `frag_out.write_text` mutation to code this slice adds, keeping a mutation that makes the copied fragment lack the drawn line, still killed by 2b.6 |

## Fold applied

Applied on top of `55bf6f15b`. Suites after the fold: `page_markup` 307, `brief-compose` 338, `ask_answerer` 136,
`check-explain-wave1` 176, all green; pins `page_markup.py` 131 → 135, `brief-compose.py` 200 → 201.

| Id | What changed | Witness (case / mutation, each proved red via the case it names) |
|---|---|---|
| R1-CL-M1 | New case 2b.10 composes a `PR #12` topic through `main` with the served root at `<proj>/docs/explainers`, `<proj>` a `git init` whose origin is `https://github.com/o/r.git`, the cwd not a repository; asserts the whole `.subject-of` element with `<a href="https://github.com/o/r/pull/12">PR #12</a>` | case 2b.10; mutation "main draws a PR subject with no origin (`origin_repo(repo)` → None)" KILLED by hand in a copy. The reviewer's X2 (origin read from the cwd) KILLED by 2b.10 too (not manifested) |
| R1-CL-L1 | 2b.2 asserts the whole element, so the visible text `node:page-suite` is held | case 2b.2; the reviewer's X4 (`node:{key}` → `{key}`) KILLED by hand (not manifested); the `/features` mutation still KILLED |
| R1-CL-L2 + R1-CX-L1 | `subject_pages` skips only a DIRECTORY (`path.is_dir()`), not `not path.is_file()`, so a dangling `*.html` symlink reaches the read and becomes a "could not be read" note naming it | new case 1.16 (a dangling symlink and a `sub.html` directory beside the `_base` pages: exactly one note, `k.html`, saying it could not be read; the readable pages still listed); 3 mutations KILLED by the sweep: the `is_file()` filter restored, the `except OSError` arm removed, the note dropped. The generated-name entry re-anchored onto the rewritten skip line, same intent |
| R1-CL-L3 | A case pins that only ASCII white space is trimmed: a trailing NBSP, a leading NBSP and a trailing U+2003 are each kept, so the value is refused (the code's behaviour today) | new case "1.2: subject trims only ASCII white space …"; mutation `.strip(ASCII_WHITESPACE)` → `.strip()` KILLED by the sweep |
| R1-CL-L4 | 2b.9 renamed (number kept): "an untyped or a generated compose holds no subject-of element — by construction, since an untyped fragment with a subject is refused before any line is drawn"; a comment says it is not coverage of `kind == "topic"` | case 2b.9 (no mutation: it holds by construction, as the finding says) |
| R1-CX-L2 | The 2b.6 mutation re-anchored from the pre-existing `frag_out.write_text(content, …)` line onto the slice's own `drawn = (` line: `content = drawn = (…)`, so the fragment copy holds the drawn line | mutation "the line drawn into the fragment content itself, so the fragment copy holds it" KILLED by 2b.6 by hand in a copy |

Mutation proofs: `check-plan-code.py --mutate . --only scripts/page_markup.py` — 135 mutations, 135 killed, 135
attributed, 0 survivors (a diagnostic slice). `brief-compose`: the full sweep is refused locally as too long, so every
`backlog #475 Task 2b` entry and the new R1-CL-M1 entry were applied by hand to a copy of the tree — 5/5 KILLED by the
case each names. `check-plan-code.py --anchors .`: every anchor resolves exactly once (116 manifests, 8905 entries).
