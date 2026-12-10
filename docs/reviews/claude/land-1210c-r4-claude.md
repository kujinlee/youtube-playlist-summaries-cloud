Reviewed head: 5ff9c7ac398f6f383d461bb8c6ef94c84367e764

# land-1210c, round 4, Claude half

Base: `f80fc68e`. Last code change: `aec4dc794`, the fix for round 2's X2-M1. No High or Medium finding. Two Lows; neither is a BLOCKER.

## Findings

### CL4-L1 (Low, BLOCKER: no): a module in the world's root that broke the probe is no longer a refusal

- **Where:** `scripts/mkt_isolate.py`, the Python probe (lines 405-440) as called by `run_isolated` (line 580).
- **Input I ran:** build a world, write `importlib.py` in its root, then call `run_isolated(world, ["python3", "-c", "print('ran')"], world.home, 10)`. Three bodies: empty, `raise SystemExit(3)`, and one that prints `[]`.
- **What happens:**

| Body of `importlib.py` | base f80fc68e | this head |
|---|---|---|
| empty | CannotRun: cannot verify the world's sys.path (JSONDecodeError) | OK, the command runs |
| `raise SystemExit(3)` | CannotRun, the same (JSONDecodeError) | OK, the command runs |
| prints `[]` | CannotRun, the same (ValueError) | OK, the command runs |

- **What should happen:** what the head does is right. Base refused only because its own probe imported the subject's module. The head lists the root and does not import from it, so the subject's code no longer runs inside the check.
- **Why it is listed:** it is an input master refused and the branch accepts. Round 3 recorded that the module no longer runs, not that the refusal goes with it.
- **Base the same:** no. **Caused by the last fold:** no; the version before it (`4c4d2a305`) also accepts a root `importlib.py`.
- **Suggested fix:** none.

### CL4-L2 (Low, BLOCKER: no): through `batch-ci.py`, the hook's new success line takes room from a plan-leak refusal

- **Where:** `.githooks/pre-push`, with `_git` in `scripts/batch-ci.py` (line 831), which keeps the first 300 characters of a failed git command's stderr.
- **Input I ran:** the real `--anchors` output for this worktree (193 characters) followed by a one-hit report from `check-plan-leak.report`, given to `batch-ci._git` through a stub `run`. No push was made.
- **What happens:** without the anchors line, the message holds the whole one-hit report (156 characters). With it, the message still says `plan-leak` and still names the file, line and commit of the first hit, but the plan file's name is cut. From arithmetic, not run: later hits, and the closing "Blocked: ..." advice, fall outside the 300 characters.
- **What should happen:** the refusal is readable in full. The refusal itself stands: git's exit code is unchanged, so this is not a false green.
- **Base the same:** no, the anchors step is new in the hook; the cut in `batch-ci.py` is old. **Caused by the last fold:** no.
- **Suggested fix:** keep the LAST 300 characters in `_git`, or print the anchors line only on failure. It can be filed.

## (a) The X2-M1 fix

I called `run_isolated` with a 5 s timeout on base, on the version before the fix, and on this head:

| Content of the world's root | base | before the fix | this head |
|---|---|---|---|
| nothing added | OK | OK | OK |
| ordinary content: `repo/` with a dist-info inside, a note, `pkg/`, `m.py`, `.venv`, dist-infos under tmp/ and home/ | OK | OK | OK |
| 20,000 plain files | OK, 0.2 s | OK | OK, 0.2 s |
| `.egg-link`, `.pth` | OK | OK | OK |
| root of mode 0300 | OK | OK | OK |
| 3,000 dist-infos | CannotRun, 0.9 s | OK | WorldFault, 0.7 s |
| dist-info with a non-UTF-8, empty or folded Name; `X.DIST-INFO` | CannotRun | OK | WorldFault |
| `x.dist-info` linked to itself | CannotRun | OK | WorldFault |
| a FIFO at `x.dist-info/METADATA` | CannotRun after 5.0 s | OK | CannotRun after 5.0 s |
| modules named json, email, importlib, csv, zipfile, sitecustomize, usercustomize, encodings | CannotRun, `importlib` ran | OK | OK, none ran |

- No ordinary content I tried is refused. No wait went past the timeout. Every distribution I tried that base refused is refused again.
- The FIFO row is a bound, not a finding. The subject caused it, yet it is reported as CannotRun (the machine's failure) and not WorldFault. It is still a refusal, as on base.

## (b) The joined changes

- `check-page-types.py --base f80fc68e` in this worktree: rc 0, 0 problems. It states that generated pages were NOT CHECKED, because `--built` was not given.
- `check-plan-code.py --anchors`: rc 0, 115 manifests, 8669 entries.
- The hook with `batch-ci.py`: CL4-L2. The hook reads the working tree of the checkout that sends, not the commits sent; this bound is documented.
- From reading only, no finding: the CI steps (anchors on every event; page-types `--base` on PRs only, with its self-test unconditional; full history in verify), the acceptance teardown in `check-explain-wave1.py`, the answered-ask read in `goal-tree.py`, `suite_port` and `patient_identity` in `explainer-serve.py`, and `main` in `check-publishability.py`.

## (c) Mutations

Thirteen, run in a scratch clone. The land-1210c round documents name only mkt_isolate 91 and 92 as run. I did not establish which ones the individual branches' own rounds ran. Numbers are positions in each manifest, as my runner counts them. In every run the suite exited 1 and the case (or every case) the entry names was red.

| Manifest | Entry | Red cases | Mutation |
|---|---|---|---|
| check-page-types | 17 | 2 | 11.10: a refused registration is read as no generated types |
| check-page-types | 36 | 1 | 12.5: text outside the link is not seen |
| check-page-types | 62 | 1 | 12.2: a section tag is cut at 4000 characters |
| check-explain-wave1 | 86 | 1 | the directory under lsof's name is taken for the process's own |
| check-explain-wave1 | 95 | 3 | a WorldFault at a subject's step is CANNOT RUN |
| mkt_isolate | 63 | 16 | a boundary the world itself broke is the instrument's failure |
| mkt_isolate | 64 | 1 | a probe the machine failed is the world's fault |
| mkt_isolate | 81 | 3 | a name added to the hook directory is not looked at |
| mkt_isolate | 86 | 3 | what is at the links in bin is not looked at |
| brief-compose | 167 | 2 | a page whose name has no date can be picked as the newest tray page |
| brief-compose | 171 | 3 | a red case's detail is never printed |
| brief-compose | 174 | 2 | composing from a broken seed page aborts the suite |
| check-stalled-work | 224 | 4 | the id is not compared, only the status word |

## What I ran

- Unmutated self-tests in the clone, all rc 0: mkt_isolate 103/103, check-page-types 64/64, brief-compose 313/313, check-publishability 190/190, check-explain-wave1 176/176, check-stalled-work 346/346.
- The thirteen mutations. My first runner crashed on entries that name several cases (mkt_isolate 63, brief-compose 167, check-explain-wave1 95, check-stalled-work 224). Those crashes are not counted; the results above are from the corrected runner.
- The root-content probes, the `importlib.py` probe and the 300-character measurement.
- The two gates under (b).

## Not run

- The full mutation sweep, `check-selftest-counts` over all scripts, `check-guard-coverage`.
- The self-tests of `explainer-serve.py` and `goal-tree.py`, and the Node suites.
- A real `batch-ci.py` run through the hook, or any push.
- `check-page-types.py` with `--built`, or over a page newly composed by the joined `brief-compose.py`.
- A live `--acceptance` run of `check-explain-wave1.py`.
- A METADATA file linked to `/dev/zero`.

## Loosening answers

LOOSENING-CHECK 69cbec3b63d0: not a loosening
LOOSENING-CHECK be9f7eea1822: not a loosening
LOOSENING-CHECK c121c404dc1d: not a loosening
LOOSENING-CHECK ca2995261953: not a loosening
LOOSENING-CHECK 2c6140bd11ed: not a loosening
LOOSENING-CHECK 710153e6d071: not a loosening
LOOSENING-CHECK 4edff20cde59: not a loosening
LOOSENING-CHECK 8b9a269aec8f: not a loosening
LOOSENING-CHECK c05abe7c5fd1: not a loosening
LOOSENING-CHECK 4530c4de920a: not a loosening
LOOSENING-CHECK aab544d46eff: not a loosening
LOOSENING-CHECK b25ac3356b45: not a loosening
LOOSENING-CHECK 6aceefee1ffc: not a loosening
LOOSENING-CHECK e3a500d3caf8: not a loosening
LOOSENING-CHECK e08221a77eb7: not a loosening
LOOSENING-CHECK fcb4a6237095: not a loosening
LOOSENING-CHECK 6622a7e963b7: not a loosening
LOOSENING-CHECK 67d8eefa80c1: not a loosening
LOOSENING-CHECK c5042e378922: not a loosening
LOOSENING-CHECK 935d7b887b81: not a loosening
LOOSENING-CHECK c3facdd688b1: not a loosening
LOOSENING-CHECK 30f34806ee7f: not a loosening
LOOSENING-CHECK 5a3131553b32: not a loosening
LOOSENING-CHECK 6c547e42750f: not a loosening
LOOSENING-CHECK 168e2ea0850e: not a loosening
LOOSENING-CHECK 8b9a69e52a30: not a loosening
LOOSENING-CHECK a178456bcaec: finding: after a silent first try that outlasts the old wall-clock deadline, the identity is asked again and a later answer is accepted (intended by backlog #914; declined as X3-L1 in round 3)
LOOSENING-CHECK 7b95b8aa2d37: not a loosening
LOOSENING-CHECK 2aa15d04fbc1: not a loosening
LOOSENING-CHECK 2084ccd15b0d: finding: after a silent first try that outlasts the old wall-clock deadline, the identity is asked again and a later answer is accepted (intended by backlog #914; declined as X3-L1 in round 3)
LOOSENING-CHECK e91306cc57c5: not a loosening
LOOSENING-CHECK cc5153891081: not a loosening
LOOSENING-CHECK 899175edf2d9: not a loosening
LOOSENING-CHECK 720aff601057: not a loosening
LOOSENING-CHECK f5ec88cd3b25: not a loosening
LOOSENING-CHECK ca35bba72531: not a loosening
LOOSENING-CHECK 681cce7bebdd: not a loosening
LOOSENING-CHECK 05901d760727: not a loosening
LOOSENING-CHECK aeaf002f9311: not a loosening
LOOSENING-CHECK b656c159019c: not a loosening
LOOSENING-CHECK b6e291fe7751: not a loosening
LOOSENING-CHECK 34ac488aa891: not a loosening
LOOSENING-CHECK b7a5e5f3e167: not a loosening
LOOSENING-CHECK cd5fc684658e: not a loosening
LOOSENING-CHECK bff4bb2e719a: not a loosening
LOOSENING-CHECK 2e105314c1ac: not a loosening
LOOSENING-CHECK b84f461b0ce6: finding: a world whose root holds a module such as importlib.py that broke master's probe was refused and now runs, because the probe no longer imports from the root (CL4-L1, Low, no fix needed)
LOOSENING-CHECK 9eed7ee6ee3d: not a loosening
LOOSENING-CHECK 674a7ce78708: not a loosening
LOOSENING-CHECK edc3c79675c3: not a loosening
LOOSENING-CHECK f8e6bf87b21a: not a loosening
LOOSENING-CHECK c30c45a5cd2a: not a loosening
LOOSENING-CHECK 75cb24487c5b: not a loosening
LOOSENING-CHECK b828a7d37a57: not a loosening
LOOSENING-CHECK 886f4e5efc85: not a loosening
LOOSENING-CHECK ac58c1c933d1: not a loosening
LOOSENING-CHECK d79a9d257dbd: not a loosening
LOOSENING-CHECK ed4b27352e99: not a loosening
LOOSENING-CHECK 1799fddf7180: not a loosening
LOOSENING-CHECK 40fbd120dfd2: not a loosening
LOOSENING-CHECK 3b063e4fa910: not a loosening

VERDICT: CONVERGED
