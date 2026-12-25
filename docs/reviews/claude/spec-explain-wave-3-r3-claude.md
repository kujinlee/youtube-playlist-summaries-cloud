Reviewed head: 82b44c32cbaefa17fcad3369641cc7a2e6bf9e5e

# Wave 3 spec, review round 3 — Claude half

Spec: `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md`. "Ran" below means executed in a scratch
world (the map's files for the fourteen components, an empty git repository, own `HOME`, a three-node tree named
`alpha-node`, `beta-node`, `gamma-node`, the template backlog).

## Findings

### CL-1 — MAJOR — item 9 can never pass: `goal-tree` is one of the forbidden slugs, and item 5 requires the page to show it

- **Spec:** line 156, "Neither holds any slug of this repository's `docs/features.md`"; against lines 103-104,
  "Each node heading still shows the words `goals` and `goal-tree`".
- **Code:** `docs/features.md` has a node whose slug is `goal-tree`; `scripts/gen-features-page.py`, `xview_html`,
  draws that word on every node heading.
- **Failure (ran):** I built the page in the scratch world and searched it for every slug of `docs/features.md`.
  One is present, `goal-tree`, six times, twice for each of the three nodes. Cut M keeps the word whether or not
  the link is drawn, so a correct build is red on item 9, and a build made to satisfy item 9 is red on item 5.
- **Written by the round 2 fold:** the collision is older. The slug clause was already in the text the fold
  replaced; the fold rewrapped item 9 and kept it.
- **Fix:** exclude the link words the page draws itself, by name: "holds no slug of this repository's
  `docs/features.md` other than `goal-tree`, which is the name of a page and is drawn as a link word". Or compare
  only node headings and index lines with the slugs.

### CL-2 — MAJOR — Q3 does not tell the owner that a failed build will replace a good page and clear its failure banner

- **Spec:** lines 310-311, "a composer failure that today ends the features build with exit 1 and no page will end
  with a tray-less page and the warning"; Q3-A, lines 484-486; Q3-A′, lines 488-489 ("exit 1 with no page").
- **Code:** today `gen-features-page.py:2371-2374` prints FAILED and returns 1 without touching the output file, so
  the previous page stays, and `regen-pages.py`, `mark_pages`, puts the "last rebuild FAILED" banner on it. The
  ending cut K copies does `out.write_text(fragment)` over the existing page (`gen-backlog-page.py`, `main`, the
  `composed.returncode != 0` branch) and returns 0, for which `mark_pages` removes any earlier banner.
- **Failure (ran):** with both pages built and holding a tray, I made the composer fail. The features generator
  exited 1 and its page was unchanged, byte for byte, tray included. The backlog generator exited 0 and its page
  was overwritten; the tray was gone. After cut K the features page does the second thing on any composer failure
  here. The person reading `/features` loses the Ask tray and the banner. "No page" is true only of a first build.
  The owner is choosing between A and A′ on a description that leaves out the main difference between them for an
  existing page. Risk 4 (lines 437-440) has the same gap.
- **Written by the round 2 fold:** partly. The round 2 fold wrote Q3-A's account of the ending (lines 484-487) and
  risk 4, which are where the omission misleads. "Exit 1 and no page" was already in cut K and in A′ before it.
- **Fix:** in Q3-A, cut K and risk 4 say: "if a page already exists it is replaced by the one without the tray, and
  the banner that says the last rebuild failed is not shown". In Q3-A′ say: "an existing page is kept, with the
  failure banner". A third form is worth offering: go tray-less only when no page exists yet, and otherwise keep
  the old page and exit 1. The recommendation should be re-argued against these facts.

### CL-3 — MINOR — the retry is described as unconditional; the code retries only for one kind of failure

- **Spec:** lines 308-309, "one retry with the seed page; if that also fails, a page without the tray"; line 484,
  "if the retry fails too"; line 312, "both generators already load `brief-compose.py`".
- **Code:** `gen-backlog-page.py`, `main`: the second `_compose` runs only when the composer's output contains the
  seed remedy and the seed file is in the tree. Any other failure goes tray-less with no retry.
  `gen-features-page.py:2367` runs the composer as a child process and never loads it.
- **Failure (ran):** the simulated composer failure of CL-2 went tray-less with no retry. A plan written from the
  text would retry every failure, so one hidden first error is replaced by the second one's message, and the
  backlog generator's behaviour changes when the function is shared.
- **Written by the round 2 fold:** the retry sentences, yes. "Already load" is older; the fold only rewrapped it.
- **Fix:** "one retry, made only when the composer says no page has a tray to lift; every other failure, or a
  missing seed page, goes straight to the tray-less ending". Say the features generator will have to load the
  composer, which cut J also needs for `served_root`.

### CL-4 — MINOR — the hook text: more than one sentence is false without the hook, and "installed" is not defined

- **Spec:** cut K, lines 313-315; item 9, lines 156-158.
- **Code:** `gen-features-page.py:1308-1312`. After "the regen hook rebuilds it when one changes" the same
  paragraph says a merge "fires no hook. That section — and only that one — can lag".
- **Failure:** a plan that swaps the one named sentence meets item 9 and still ships "only that one can lag" to a
  project where nothing rebuilds the page and every section can lag. Separately, "installed" could mean the hook
  file exists or that `.claude/settings.json` runs it; this repository has both, a new project could have either.
  `check-explain-waves.py:790` already runs this generator's suite on a tree with the hook file removed, so a
  suite case that reads the hook from the tree would turn that wave-1 check red. That reader is not listed.
- **Written by the round 2 fold:** cut K's paragraph no; item 9's wording yes.
- **Fix:** name the whole passage, from "Five of this page's six sources" to "this timestamp is how you tell", as
  what changes; define "installed" by one test; have item 9 also refuse "only that one"; list the wave-1 target.

### CL-5 — MINOR — item 10 sets aside "the whole provenance line", which is two elements, one holding the hook sentence

- **Spec:** lines 169-171.
- **Code:** date, commit and dirty mark are in the chrome bar (`page_chrome.provenance`). The PR count is in
  `<p class="built">` (`gen-features-page.py:1308-1312`), with a second timestamp to the minute and the hook
  sentences.
- **Failure:** set aside only the chrome bar and the comparison fails whenever the two builds fall in different
  minutes. Set aside the paragraph that holds the PR count, and a build that wrongly tells this repository "no
  hook, run this command" passes; no other item checks that the hook sentence stays here.
- **Written by the round 2 fold:** yes (lines 167-171).
- **Fix:** name the values set aside: the chrome bar's date, commit and dirty mark; the `Built` timestamp; the PR
  count. Say that the hook sentence in that paragraph is compared.

### CL-6 — MINOR — cut J behaviour 5 holds only from the project's top folder

- **Spec:** line 271, "the project's own `docs/explainers` is missing: it is created after the page builds, exit 0".
  Behaviour 3 states the top-folder condition; behaviour 5 does not.
- **Code:** `brief-compose.py`, `served_root`: the exception needs `own.parent.parent` to equal the current folder.
- **Failure (ran, with the backlog generator, which has the behaviour cut J copies):** from a subfolder of the
  project it exits 2, "names no directory"; from the top it creates the folder and exits 0. A plan case for
  behaviour 5 run from elsewhere is red with `served_root` "used as it stands" (line 261).
- **Written by the round 2 fold:** no.
- **Fix:** add "when the command runs from the project's top folder; from anywhere else it is refused as in 4".

### CL-7 — MINOR — cut L does not list its mutation manifest

- **Spec:** lines 343-348. Cuts J, K, M and N each name the manifests they touch; cut L names none.
- **Code:** `scripts/mutations/check-features.json` has four mutations whose quoted text lies in the block cut L
  rewrites (`check-features.py`, `main`, the two `try` blocks): the two for "G9: an unreadable threads file is
  CANNOT RUN", "G2: main does not read the threads file's names", and "G2: an unreadable answers file is passed
  over".
- **Failure:** re-indenting or guarding those reads unbinds a mutation, which CI reports as a harness failure; the
  1.5 h does not mention it.
- **Written by the round 2 fold:** partly (it extended this reader list).
- **Fix:** add the manifest to cut L's readers, as a two-file edit.

## Checked and found sound

- **`key_link` (cut M):** the direct callers listed are all of them, and what each place in the features generator
  draws for a refused link matches the table, the link to the word `None` included. The four modules that load
  the generator are the four listed.
- **`SERVED_ROOT_PAGES` (cut J):** read by `generated_page`, `make_own_root` and, through `generated_page`,
  `mark_pages`; no other reader. The two named `regen-pages.py` cases are as described. The mutations on these
  functions do not quote the list. The regen hook and its guard hold no output path.
- **`served_root`'s symlink rule** is as behaviour 3 states it.
- **Loaders of `check-features`:** the eight listed; `gen-goals-page` and `check-goal-status` reach it through
  `check-anchors`. The five other readers of the two goal-tree files are the five listed.
- **Cut L's two suite cases** each remove one file with the other present, so they keep their expectation. Item 7's
  nine rows agree with `main`'s order of checks and exit codes.
- **Ran in the scratch world:** finding 3 (exit 1, then the page under `<HOME>/explainers`), the first line of
  finding 4, the six and four links of finding 5. Every other link on that page is a `#` link. Rows 1-4 each have
  their id on the backlog page, so item 5's second build is reachable.
- **Ran here:** 80 of 80, 132 of 132, 38 of 38. The simulated `explain-wave-3` subset closes with `0 gaps`; only
  the three components lie outside wave 2; mutation counts are 101, 81 and 17; `FLOOR`, `CUTOFF` and `SUBDIRS` and
  the inventory's hours are as stated.
- **Prices:** the parts add to 17.0; less L and N is 12.0; Q2-C 15.5; Q4-B 14.5; Q6-B defers 5.0.
- **Q1, Q2, Q4, Q5, Q6:** options state what the owner gets.

## Not checked

- The tray round trip (item 4): the driver is on an unmerged branch and was not run.
- Finding 6's suite results in a fresh world, and what lies behind the two crashes.
- A page with specs, plans or decisions under its nodes (`/src/…` links): my tree had none, as the spec's had none.
- The suites of the five other files item 10 names, and how the scripts outside the subset behave with a goal-tree
  file missing.
- Every hour in §3, as argument. Only the sums were checked.

VERDICT: NOT CONVERGED
