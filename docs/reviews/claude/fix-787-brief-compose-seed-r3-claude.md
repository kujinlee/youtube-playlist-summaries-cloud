Reviewed head: 8367629c91f6491d335d46aaffab0782009e035c

# Review: fix-787-brief-compose-seed, round 3, Claude half

Code at `0c374fc6`, against base `f80fc68e`. Two Low findings, no BLOCKER. The declined FIFO input is not re-raised.

## Findings

### C3-L1 — Low. When the newest explainer page cannot be read, the reason names the seed fragment instead

- **BLOCKER:** no. The cases are red and the exit code is 1.
- **Where:** `scripts/brief-compose.py:913` (`step = f"the seed cannot be composed from {SEED_FRAGMENT}"`), reached by the
  strict read of the newest page at `:901`.
- **Input I ran:** in a scratch copy, `docs/explainers/2099-01-01-topic-new.html` = a real page with a tray plus the byte
  `0xff`, then `--self-test`.
- **What happens:** exit 1, 310/313, no abort, and the reason is
  `the seed cannot be composed from scripts/fixtures/seed-page.fragment.html: 'utf-8' codec can't decode byte 0xff in
  position 61924 …`. The fragment is healthy, and the page that is broken is named nowhere. `newest_tray_page` reads with
  `errors="ignore"`, so it picks such a page. For an unreadable page, or a directory with a page's name, the same wrong
  prefix appears, but the operating system's own message then names the right path.
- **What should happen:** the docstring at `:908-909` says "The reason names the file, because a decoding error does not."
  That is true for the two seed files and false for this third input.
- **Base:** has no reason text (from reading). **Caused by the previous fold:** yes; the prefix and the sentence are absent
  at `b57490b9`.
- **Suggested fix:** say "the seed cannot be composed from SEED_FRAGMENT and the newest dated page in docs/explainers", or
  name the page that was picked.

### C3-L2 — Low. Outside the source repository one case is skipped without a word

- **BLOCKER:** no. The exit code is 4 there, never 0, and nothing that ran is misreported.
- **Where:** `scripts/brief-compose.py:4779-4788`. The case "a repository with no tray-bearing page has no seed …" is in the
  `else` branch, and the NOT RUN loop lists only the three shipped-seed cases.
- **Input I ran:** the scratch copy without `docs/marketplace/components.json`, then `--self-test`.
- **What happens:** 308/308, "4 cases NOT RUN", exit 4. 308 + 4 = 312, not 313. Comparing the case names with a full run
  leaves exactly this one neither run nor reported.
- **What should happen:** it runs. It uses only a directory the suite creates, so it does not need the source repository.
- **Base:** the same omission (299/299 with the same case absent). **Caused by the previous fold:** no.
- **Suggested fix:** move the case above the `if`. The list of expected NOT RUN cases in `check-explain-wave1.py` does not
  change. The new #787 cases, which do run everywhere, already cover that the repository argument is read.

## What I attacked and could not break

- **A case passing on a broken seed.** Each seed file missing, not UTF-8, empty, a directory, and unreadable: ten runs. All
  313 cases ran each time. A broken fragment turns exactly 3 cases red, a broken page exactly 4, each with a reason. With
  both files missing, or both empty, 5 are red, so two broken values never compare equal into a pass.
- **The wide `except` in `_tried`.** It returns text starting `raised:`. Each assertion that uses it wants `0`, `False`, or
  page content, and no tried input satisfied one by accident.
- **Ordinary behaviour against the base.** Nine invocations of `main` on both versions, with the provenance stamp fixed: the
  default compose, `--exclude`, `--out` over a served page, `--source`, an untyped refusal, `--replaces`, a mistyped root,
  an unset root, `--reship-seed --out`. Return value, both streams and the hash of every file are identical.
  `seed_now` still equals the shipped seed byte for byte.
- **Restored values.** After a normal in-process suite, and after a `KeyboardInterrupt` raised inside each of the two
  regions that replace a global, `extract_tray`, `REPO`, the working directory and the environment were the originals.
- **The documented link bound.** A linked `docs` and a linked `docs/explainers`: refused from the project's top directory
  with nothing written outside; followed from a subdirectory and from a directory above. A linked root with another name
  is followed from the top directory.
- **Older mutations near the change.** 21 entries this branch did not edit (8, 9, 130 to 134, 136, 138 to 140, 142 to 151,
  by position in the manifest) and the 3 it re-anchored (135, 137, 141) each turned red every case they name. All 183 edits
  in the manifest match their file exactly once.

## What I ran

- `python3 scripts/brief-compose.py --self-test` in the worktree: 313/313, exit 0; again as the control in the scratch copy.
- A scratch harness for the broken seed files, the mutations, the consumer-project mode on head and base, and the broken
  newest page; a second script for the base comparison, the links and the restored values.
- `python3 scripts/check-explainer-delivery.py` and `python3 scripts/check-docs.py`: exit 0 each.
- **Discarded runs.** My first three harness runs overlapped on one scratch copy and changed each other's files. I stopped
  them, restored the copy, added a lock, and used none of their results. Everything above comes from later runs, one at a
  time, that started from a copy `git status` reported clean.

## Not run

- The other older mutations, and the new ones apart from the three re-anchored entries (round 2 ran ten of the new ones).
- The race the bound describes, a directory swapped for a link during a compose: round 1 ran it, I did not.
- `check-explain-wave1.py --run`, `check-selftest-counts.py`, `check-fixture-variation.py`, Python 3.12, and Linux.

VERDICT: CONVERGED
