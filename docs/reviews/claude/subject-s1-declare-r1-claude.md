Reviewed head: 0740a7b1da7f9dd86a35fa7c395ebecacf3720a9

# subject-s1-declare — round 1, Claude half (adversarial code review)

Scope: `git diff origin/master..HEAD` (Tasks 1, 2, 2b of plan `2026-12-12-explainer-subject-backlinks`, slice S1;
8 files). All breakage was done in a COPY of the tree (`<scratchpad>/s1-claude-copy`), never in the worktree.

## What was run, and what it showed

| Check | Result |
|---|---|
| `python3 scripts/page_markup.py --self-test` | 305/305 passed (0.3 s) |
| `python3 scripts/brief-compose.py --self-test` | 337/337 passed (11 s) |
| `python3 scripts/ask_answerer.py --self-test` | 136/136 passed |
| `python3 scripts/check-explain-wave1.py --self-test` | 176/176 passed |
| `check-selftest-counts.py --only` for each of the four | each verified by running it (docstrings 305 / 337 / 136 / 176 match) |
| `check-plan-code.py --anchors .` (in the copy) | every anchor resolves exactly once — 116 manifests, 8900 entries |
| `check-explainer-delivery.py` | 1 shared description, 1 skill cites it, 0 restatements |
| The 9 new `page_markup.json` mutations, applied by hand in the copy | 9/9 KILLED by the case each names |
| The 9 new `brief-compose.json` mutations + the rebound `walk_repo` one | 10/10 KILLED by the case each names (the rebound "refused subject" entry with its second edit, too) |
| Pins | `scripts/mutations/expected_mutations.py`: `page_markup.py` 131, `brief-compose.py` 200, as the plan asks |
| Existing pages (item 4) | `docs/explainers` and `~/explainers`: 0 pages declare `page-type` `topic`, 0 declare `subject`; 28 walkthrough declarations, none with a subject. `subject_pages` over both directories returns `({}, [])`: no notes. The three generators (`gen-backlog-page`, `gen-goals-page`, `gen-features-page`) built from the copy with `--out` into scratch, rc 0 each. So nothing composes differently or is refused today |
| Escaping (item 3) | the subject's key is fixed by the grammar (digits or a `SLUG`), and is `html_escape`d anyway (`brief-compose.py` `subject_line_html`); the PR href's repo comes from `origin_repo`, which `GITHUB_REMOTE` limits to `[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+`, also escaped; `explained_html` escapes both its title and its href. A `concept` subject draws nothing (2b.5, and `subject_line_html` returns `""`) |
| Seed path | `seed_now` calls `compose_page` without `compose_kind`, and the seed fragment `scripts/fixtures/seed-page.fragment.html` declares no type, so the seed check is not affected |

Extra mutations I wrote (beyond the manifests), to look for behaviour no case holds:

| Mutation | Result |
|---|---|
| X1 `page_markup.origin_repo(repo)` → `None` in `main` (`brief-compose.py:2262`) | **SURVIVED**: full suite green |
| X2 `origin_repo(repo)` → `origin_repo(pathlib.Path.cwd())` | **SURVIVED** |
| X3 draw the line for every kind, not only `topic` | survived: an equivalent mutant (an untyped fragment carrying a subject is refused before `main` draws) |
| X4 node subject's text `node:{key}` → `{key}` (`brief-compose.py:2112`) | **SURVIVED** |
| X5 `subject_pages` skips the not-a-topic check | killed (1.13) |
| X6 `key_link("page")` admits a `.fragment.html` | killed (1.9) |
| X7 `page_title` stops folding white space | killed (1.12/1.13/1.15) |
| X8 lists not sorted | killed (1.12) |
| X9 `strip(ASCII_WHITESPACE)` → `strip()` (`page_markup.py:982`) | **SURVIVED** |
| X10 drop the `is_dir()` early return | survived: equivalent (`glob` on a missing directory yields nothing) |

## Findings

### R1-CL-M1 — MEDIUM — the composed page's PR link is never tested through `main`; the origin wiring can be removed and everything stays green

`scripts/brief-compose.py:2262` (`main`: `subject_line_html(page_markup.subject(content), page_markup.origin_repo(repo))`).

Task 2b's FAILS IF reads: *a composed topic page about `backlog #N`, `node:<slug>` or `PR #N` (with a GitHub origin)
holds no visible link to that subject's home*. The backlog and node halves are held end to end (2b.1 and 2b.2 read a
page `main` composed). The PR half is not: 2b.3 and 2b.4 call the PURE `subject_line_html` with a hand-given
`repo_slug`, and 2.1's `PR #12` page is asserted only for its head meta. Measured in the copy: replacing
`page_markup.origin_repo(repo)` with `None` (X1), or reading the origin from the cwd instead of the repository
`compose_kind` was given (X2), leaves all 337 cases green.

Failure scenario: a later edit drops or mis-wires the origin argument (for example passes the served root rather
than `repo`, or `None` during a refactor of `main`). Every `PR #N` topic page then shows `About PR #N` as plain text,
or links the wrong repository, and no case goes red, though the plan's own FAILS IF says that is a failure.

Proposed fix: one case that composes a `PR #12` topic through `_main8` with the served root at
`<tmp>/proj/docs/explainers`, where `<tmp>/proj` is a `git init` with `origin` `https://github.com/o/r.git` (so
`walk_repo` gives `<tmp>/proj` and `origin_repo` gives `o/r`), and asserts the page holds
`<a href="https://github.com/o/r/pull/12">PR #12</a>` inside `.subject-of`; with the cwd a directory whose origin is
different or absent, so X2 is also red. Add a mutation `origin_repo(repo)` → `None` naming that case (pin 201).

### R1-CL-L1 — LOW — a node subject's visible text is not asserted

`scripts/brief-compose.py:2112`; case 2b.2 at `scripts/brief-compose.py:5197`.

2b.1 asserts the exact backlog line and 2b.3 the exact PR anchor text, but 2b.2 checks only that one
`<a href="/goals#goal-page-suite">` exists. X4 (the text drawn as `page-suite` instead of `node:page-suite`)
survives. Failure scenario: the line reads `About page-suite`, the reader cannot tell that it names a node, and
the plan's interface (*KEY the escaped key text (`backlog #N`, `node:<slug>`, `PR #N`)*) is silently broken.
Fix: assert the whole element in 2b.2, as 2b.1 does:
`['<p class="subject-of">About <a href="/goals#goal-page-suite">node:page-suite</a></p>']`.

### R1-CL-L2 — LOW — a dangling `*.html` symlink in the directory is skipped in silence, and the "unreadable" branch has no case

`scripts/page_markup.py:1039` (`... or not path.is_file(): continue`) and the `except OSError` arm below it;
case 1.13 at `scripts/page_markup.py:1987`.

Review focus 5 says an unreadable page gets *a note naming it … never silence*. Measured with a scratch directory:
a `chmod 000` page gives the note (`y.html: could not be read ([Errno 13] Permission denied …)`), but a symlink
`x.html` whose target is gone gives `({}, [])` with NO note, because `is_file()` is False for a dangling link and
the page is skipped before it is opened. `~/explainers` is itself a symlink, so links are not foreign to this
directory. Separately, no case exercises the `except OSError` arm at all: 1.13's only unreadable page is the
not-UTF-8 one, so deleting the OSError arm (or merging it into the decode arm with the wrong reason) stays green.
Fix: skip only `path.is_dir()` (or `is_file() or is_symlink()` to read), so a dangling link reaches `read_bytes` and
becomes the OSError note; add one 1.13 page that cannot be opened (a dangling symlink is portable and needs no
chmod) and assert its note names it and says it could not be read.

### R1-CL-L3 — LOW — "ASCII white space only" is enforced but not held by a case

`scripts/page_markup.py:982`; case 1.2 at `scripts/page_markup.py:1892`.

Decision 1 says the content is trimmed of ASCII white space at both ends. The code does that (measured:
`backlog #5 ` is refused), but X9 (`.strip()`, which also trims NBSP and other Unicode spaces) survives,
because 1.2 tries only ASCII spaces. Failure scenario: a later "simplification" to `.strip()` silently accepts a
subject pasted with a trailing NBSP, which the gate in S3 and any other reader using exact matching would then
disagree about. Fix: add `"backlog #5 "` to 1.2's refused inputs.

### R1-CL-L4 — LOW — case 2b.9 cannot fail

`scripts/brief-compose.py:5234`.

2b.9 asserts an untyped and a generated compose hold no `subject-of`. No realistic edit can make it red: an untyped
fragment that carries a subject is refused by `compose_kind` before `main` draws, and one with no subject makes
`subject_line_html(None, …)` return `""`. Measured: X3 (draw for every kind, `if True`) leaves it green. The plan
already says 2b.9 *passes before and after*, so this is not a defect in intent, but it reads as a guard while it
guards nothing. Fix: keep it, but say in its name that it holds by construction (`compose_kind` refuses the only
input that could draw a line there), so nobody counts it as coverage of the `kind == "topic"` condition.

## Not findings (checked, sound)

- The two rebound mutations: the `walk_repo` entry now anchors to the `repo = …` line with the same substitution,
  and is killed by comp-suite 8.11; the "refused subject composes" entry's second edit only stops `main` from
  re-raising on the refused subject — the first edit alone is already killed (2.3), so the second does not hide
  anything. (Its JSON indentation differs from its neighbours; cosmetic.)
- Head placement: `in_head` reads `content.split("</style>", 1)[0]`, the same split `compose` makes
  (`brief-compose.py:1939`), and `with_subject_line` uses `partition` on the same token, so the meta check and the
  drawn line agree on where the body starts.
- Performance on generated composes: `subject` over the 6 MB backlog fragment costs 0.02 s (the parse is shared),
  so the new read in `compose_kind` adds nothing material to a generator run.
- Not verified: `check-shipping-sets.py` (the plan's after-S1 step) — its output did not reach me in this round.

VERDICT: NOT CONVERGED
