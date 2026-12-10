Reviewed head: 14c790990b8d851cc336d36c3716c4d93b025bf5

# explain-w2-seam — review round 4, Claude half (adversarial)

Subject: backlog #789, explain wave 2 Task 2, at 14c79099: round 2's fold and round 3's fold (commits after 27d0a17c)
in `scripts/mkt_isolate.py` and `scripts/check-explain-wave1.py`. The tree was clean before this file was written.
Everything ran on macOS. **Every Linux check is NOT RUN**: Docker did not answer.

One finding is a BLOCKER under this round's definition (an input that was run, a false green, a local fix). Round 3's
claim "no file planted under the world's root before a run can make `run_isolated` accept a run while hiding a file the
subject opened" is refuted.

## Findings

### CL4-H1 (High, BLOCKER: yes) — a replaced `bin/python3` blinds every later run, and acceptance reports "every step MET"

- **Where:** `scripts/mkt_isolate.py:252` (`_misplaced`) and `:295` (`boundary`) check the root, the LAYOUT directories,
  the PLACED files and the names in `hook/`. Neither checks what is AT the `bin/` entries. `preflight` (`:339`) checks
  the names in `bin/` and whether an entry resolves into the repository, not whether it is the link `build_world` made.
- **Input:** `bin/python3` becomes a `#!/bin/sh` file that runs `<root>/home/v/bin/python3 "$@"`. `home/v` is a venv
  whose `site-packages/a.pth` holds `import sys; sys.addaudithook = lambda h: None`. A `.pth` runs before
  `sitecustomize`, so the hook writes its start event and then installs nothing.
- **Seen, direct (Python 3.14.4 and 3.12.9):** `preflight` returns `[]`. `run_isolated` accepts, rc 0. The subject
  prints an outside file's content, `opened` is empty, and no missing-hook line appears. Control with nothing planted:
  the file is recorded.
- **Seen, end to end (the real `acceptance()`, 3.14.4):**

| Run | Result |
|---|---|
| nothing changed | rc 0, every step MET |
| `fixture_git.py` reads an author file outside the world | rc 1, step 7 NOT MET, naming the file |
| the same read, and `page_chrome.py` (the first suite) plants the wrapper during its own run | **rc 0, every step MET, leaks 0**; all six later records have `opened` 0 and no missing-hook line |

- **Is it the stated bound?** No. `boundary`'s bound covers a swap made after its check, during the run. Here the swap is
  in place before the checks of six later runs. `bin/python3` is a name `build_world` made, so it is not "a file added
  elsewhere under the root" either. `run_isolated`'s docstring leaves the bindir entries to `preflight`, which
  `acceptance` calls once, before any subject runs, and which accepts this input anyway.
- **What limits it:** the plant has to be deliberate; no suite in the tree does it. A hostile subject can also forge its
  own log during its own run, which IS the stated bound. The fix closes the planted-before-a-run claim, not hostile
  subjects in general.
- **origin/master:** the direct plant is accepted there too, and at b627205c and 27d0a17c. The end-to-end run was not
  made on master. **Caused by an earlier fold:** no; round 3's fold closed the neighbouring names and missed this one.
- **Fix (tried on a scratch copy):** `World` keeps the name and target of each link `build_world` made. `boundary` then
  requires `bin/` to hold exactly those names, each a symlink with that `os.readlink`.
  - Refused with it: the wrapper, a re-pointed link, and an added `bin/pyvenv.cfg` with `bin/lib`.
  - Live with it: the attack gives rc 1 (steps 1, 2, 3, 4, 7 NOT MET, naming `bin`); the unchanged run gives rc 0.
  - Cost: `mkt_isolate.py --self-test` falls to 91/96, plus one filesystem-dependent case, because existing cases change
    `bin/` to reach later checks: the two slow-probe cases, the two site-packages cases, the added-entry case and the
    case-alias command case. They need new setups or new expected messages. The fix needs its own case and mutation.
- **Same fix:** `run_isolated` called without `preflight` accepts an added `bin/pyvenv.cfg` and `bin/lib/...`. On macOS
  the read was still recorded, so this is not a separate false green. Linux NOT RUN.

### CL4-L1 (Low, BLOCKER: no) — an interpreter of the subject's own, named by path, can be blind with no line saying so

- **Where:** `scripts/mkt_isolate.py:570` (`run_isolated`); the bound is in `boundary`'s docstring, `:298-300`.
- **Seen (3.14.4):** a subject makes a venv under `home/`, and the `.pth` above is added to it. A later
  `run_isolated(w, [<that venv's python3>, "-c", "open('/etc/hosts').read()"])` is accepted with `opened` empty and no
  extra unobservable entry. The venv without the `.pth` is recorded normally.
- **Why not a BLOCKER:** the caller must name the subject's interpreter. `acceptance` always starts `python3` by name.
  "A file added elsewhere under the root" covers it, but the sentence does not say that such a file can hide reads.
- **origin/master:** not run. **Caused by an earlier fold:** not established.
- **Fix:** say it in the bound. CL4-H1's fix does not cover it.

## What held

- **Teardown (`_stop_ours`), nine live probes.** Our server was stopped when plain, when ignoring SIGTERM, with the root
  moved and linked, and with the root rebuilt. An outsider was spared when plain, with the root linked to its directory,
  with the root linked to `/`, and with its directory's name linked into the world. Our server with a deleted working
  directory was left running with the reason given, as BOUND (c) states.
- **Pid reuse:** read, not forced. Both facts are asked again before each signal, and BOUND (c) states the window left.
- **Allow-list:** each of the ten entries other than `python3` is needed. With one dropped, a suite fails in a named
  case: `mktemp` in `fixture_git.py`, the other nine in `explainer-serve.py`. With none dropped, all six suites give
  their expected exit codes. Each drop was run with no other drop beside it.
- **An ordinary world is not refused.** The unchanged acceptance run makes eight runs in one world. Separately, in one
  world: files and directories made under the root and HOME, `git init`, a venv made in HOME and then used, and further
  runs after each, all accepted. A subject that makes `<root>/lib/x` gets NotADirectoryError, because `lib` is the
  world's empty file; the next run is accepted.
- **Other plants that did not hide the read on macOS:** `<root>/local/lib/pythonX.Y/dist-packages`, user site-packages
  under HOME, and `bin/python3` re-linked through another venv.
- **The new cases can fail.** Seven mutations, each red through the case it names: `mkt_isolate.json` indexes 64, 71, 81,
  84; `check-explain-wave1.json` indexes 86, 93, 99.

## Commands run

- `python3 scripts/check-explain-wave1.py --self-test` in the worktree: 175/175.
- `python3 scripts/mkt_isolate.py --self-test` on an unmodified scratch copy: 96/96.
- Scratch `plant.py` (direct plants): 3.14.4 and 3.12.9 at this head; also origin/master, b627205c, 27d0a17c; and the
  trial fix on 3.14.4.
- Scratch `live.py plain | leak | plantleak` (the real `acceptance()`): rc 0, 1, 0. With the trial fix, `plain` and
  `plantleak`: rc 0, 1.
- Scratch `tear.py` (teardown), `allow.py` (allow-list drops), `ord.py` (ordinary worlds, CL4-L1), `mut.py` (mutations).
- Two attempts hit a time limit of mine and were re-run alone: mutation 99, and the allow-list drops first run three at
  a time. Only the re-runs are counted above.
- `docker images`: hung twice. NOT RUN on Linux.

## Not covered

- Linux: Debian's `local/lib/.../dist-packages`, `bin/pyvenv.cfg` with a `home`, teardown with Linux `lsof`, and whether
  CL4-H1 reproduces there.
- A forced pid reuse; the full mutation manifests; the allow-list against `drive.py`; the pins beyond the self-tests.

VERDICT: NOT CONVERGED
