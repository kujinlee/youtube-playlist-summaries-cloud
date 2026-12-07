<!-- codex-review: model=gpt-6.1-terra -->

No findings in the subject commit. The requested full self-test returned **rc 0: 775/775 cases passed**.

The scratch wrapper probes gave these results. Each tuple is `(return code, stdout, python marker created)`:

| Mutation | Named leg | Real wrapper: green | Mutated wrapper: red |
|---|---|---|---|
| Test inverted | absent | `(0, "", False)` | `(0, "", True)` |
| Test removed | absent | `(0, "", False)` | `(0, "", True)` |
| Argument replaced by Git lookup | ambient | `(0, "", True)` | `(0, "", False)` |

I also ran Task 11 from three scratch repository copies with the respective wrapper edits. Each returned rc 1 and row 31 showed the named leg red. The unmodified scratch control returned rc 0, with 38/38 cases passing. The edited-wrapper runs also reported the mutation anchors as unbound, as expected after replacing the anchor in the wrapper itself.

The loop checks that the anchor occurs exactly once; zero or two occurrences produce `UNBOUND`. Each leg passes its `hook` argument to `wrap31`, and each named mutated outcome differs from its `want31` entry. The copied wrapper intentionally calls a `python3` stub, which records invocation without opening the script path; the real-wrapper control checks that this mechanism works. The separate launcher leg reaches the real script.

The ambient leg passes both `GIT_DIR` and `GIT_COMMON_DIR` in the subprocess environment. The Git-lookup mutant’s ambient result confirms that the child sees the alternate repository.

The new subprocesses are synchronous and bounded, and their fixture files are under the temporary directory. I found no leak in the code inspection. Twenty scratch wrapper invocations took 0.792 seconds; this is evidence that the added calls are inexpensive, though it is not a direct before-and-after measurement of full-suite time.

| Command or command group | rc |
|---|---:|
| Worktree status, HEAD and subject diff inspection | 0 |
| `python3 scripts/ci-capacity.py --self-test` | 0 |
| Row 31 and subject pin inspection | 0 |
| Local master comparison for flagged lines | 0 |
| Scratch wrapper mutation probes | 0 |
| Process and worktree status inspection | 0 |
| Scratch Task 11 control | 0 |
| Twenty-invocation timing probe | 0 |
| Scratch Task 11 altered wrappers: inverted / removed / Git lookup | 1 / 1 / 1 |
| Scratch-run orchestration | 0 |

NOT RUN: a direct before-and-after full-suite timing comparison; an OS-level file and process leak trace; network and GitHub checks as instructed. The plan file was not read.

## Loosening answers
LOOSENING-CHECK 94e7789b4831: not a loosening
LOOSENING-CHECK 3b6098eeb037: not a loosening
LOOSENING-CHECK 0c8641f78035: not a loosening
LOOSENING-CHECK c9cda2baaa9d: not a loosening
LOOSENING-CHECK 366e733a0ae1: not a loosening
LOOSENING-CHECK 4c25fae2ce41: not a loosening
LOOSENING-CHECK 8f6e72a4fdeb: not a loosening
LOOSENING-CHECK 4fb97990b607: not a loosening
LOOSENING-CHECK 0a7b2b02f908: not a loosening
LOOSENING-CHECK e5af00d4d80e: not a loosening
LOOSENING-CHECK fd9ed2a2f79f: not a loosening
LOOSENING-CHECK d904e994e208: not a loosening
LOOSENING-CHECK 4adb8241fbb6: not a loosening
LOOSENING-CHECK 480ad2bbf9f6: not a loosening
VERDICT: CONVERGED
