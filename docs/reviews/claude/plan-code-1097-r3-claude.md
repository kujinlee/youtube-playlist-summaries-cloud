Reviewed head: b6976ad7cdba51db8b3c4b232a05feeb57c624a1

Round 3, the Claude half alone. After `99a389ad1` only four files under `docs/reviews/` changed, so the code reviewed is that of `99a389ad1`.

## Findings

### CL3-1 — MINOR — `scripts/check-sweep-growth.py`, `entry_problems`: a second reader of the manifests, which does not name a manifest nested too deep

- **Ran:** a scratch clone with one real manifest replaced by 200000 nested brackets and committed, then `check-sweep-growth.py --base 57fb8e7e3`.
- **Saw:** rc 2, `CANNOT RUN — the measurement raised RecursionError: Stack overflow ... Treat this as NOT RUN.` No manifest is named. On the same tree `--anchors`, the shard plan and `sweep-costs.py --fit` all name `check-sentinel-meanings.json`.
- **Why:** `entry_problems` parses every manifest itself, before `load_manifests`, and catches only `ValueError`. Called directly it raises `RecursionError`; the catch-all in `run_check` turns that into rc 2. There is no traceback and no pass, hence Minor.
- Its docstring gives as its reason that "`load_manifests` calls `.get` on every entry, so `[null]` crashed it". Since backlog #1098 that is no longer true: `load_manifests` refuses `[null]` by manifest and entry number.
- **Smallest fix:** catch `(ValueError, RecursionError)` there and correct the docstring. Removing `entry_problems` is the larger option: `load_manifests` now checks what it checks.
- **Caused by the newest fold:** no. The file is not in this diff. Row 1098 speaks of the modes of `check-plan-code.py`, so the row stays true. Can be filed.

## Held

- **A.**
  - About 30 malformed shapes went through `anchors_main`, `plan_main` and `mutate_delivered` on a small fixture tree: lone surrogates in `name`, `file`, `edits`, `expect`, an unknown field and a key; NaN in several places; repeated keys; odd types of `file`; blank, newline and NUL texts; a byte order mark; an empty file; bad bytes; deep nesting; a 5000-digit integer. No traceback.
  - Four shapes (deep nesting, bad bytes, `[null]`, a surrogate replacement) also went end to end through `--anchors` (rc 1), the shard plan (rc 2, nothing written to the plan file), `sweep-costs.py --fit` (rc 2) and `check-sweep-growth.py` (rc 2). No traceback, no pass.
  - `expect` that is a surrogate, blank or holds a NUL passes `--anchors` and the plan, and `--mutate` then answers red with a printable line saying it matched 0 red cases. That is the docstring's stated rule.
  - A repeated key inside an entry is not noticed: JSON keeps the last value. The refusal applies to that value. Not a pass of anything unswept: the entry that is loaded is the one that runs.
  - `except (ValueError, RecursionError)` surrounds only the read and the parse of one file.
- **B.** The callers are `.githooks/pre-push` (any nonzero refuses the push) and a plain `run:` step in `ci.yml` (nonzero fails the job).
- **C.**
  - Two real red logs (runs 52048045427 and 51863358847, 9112 lines) have the form job, tab, step, tab, time, space, text on every line. The byte order mark was seen before the time on a job log's first line, "Current runner version", which is no quoted line. Colour codes occur and change nothing here.
  - `QUOTED_LINE` drops no line of either log, and `failures` still names the real reds in both: one control in the first, two mutations in the second.
  - One failure line built from each of the 11017 real `expect` values: every quoted line is dropped, in the job-log form and bare. Report lines in three forms built from the 11017 real names: none is dropped. No real name holds a line break.
  - Unusual line separators inside a failure line (form feed, U+2028, a lone CR and others) do not let an unquoted report line through.
  - Known bound, not a new finding: the tail printed after the quoted lines has no `> `, so a last failing case that quotes another file's report line is still read as a second failure. I ran it: origin/master's form of the report gives the same answer. Rounds 1 and 2 both recorded it.
- **D, E.**
  - 20 mutations of `check-plan-code` were run in scratch copies. Each anchor occurs once, and each goes red through the case it names: entry shape (7), decoding (2), `expect` (2), control report (3), the record files (2), both control diagnostics, "r1 F5b" and "#790 r1 CL-L2". The last one shows the rewritten case still protects the rc 2 path.
  - The 5 new `batch-ci` mutations were checked by running the four new cases alone under each: all 5 go red through the named case.
  - `check-plan-code.py --self-test`: 777 cases ran, 774 passed. The 3 failures are all "`node_modules` is missing" in my clone, which has none. The declared count, 777, is right.
  - Pins 563 and 193 match the manifests. The growth row is right: 44 x 35.0 + 5 x 26.7 = 1673.5, declared 1674; `check-sweep-growth.py` answers OK, covered.
- **F.**
  - Of the top-level statements of `check-plan-code.py`, the only one the selection reads that changed is `DATA_PATHS`. It gains exactly 11 keys, all record files in `docs/marketplace/`, and no existing key changed.
  - The selections of `57fb8e7e3` and of the head, each with its own sources, with and without a sample key, were compared for 126 tracked paths. Seven differ, all of them declared record files, each now selecting one script. The self-test's own case covers all 11.
- **G.** The three rows, the changed docstrings and the comments agree with the final code.

## Not checked

- The whole self-test of `scripts/batch-ci.py`: NOT RUN (too long for the limit). Its 265 `case(` calls were counted, not run.
- The other new or changed mutations of `check-plan-code` (31 of 51): NOT RUN by me. CI's sweep runs them.
- F by running covers 126 of 9068 tracked paths; the rest stands on the comparison of the code.
- An early-stop target with a WORKING stop and a surrogate `expect`. My fixture's stop did not work, so the harness refused it by name before the text was used. From reading, the text is passed as ASCII-escaped JSON.
- The reader audit behind the 11 declarations (which suites open these files) was not repeated; round 1 traced it.
- Three of my mutation calls passed the 270 s limit under the machine's load, moved to the background and overlapped on the same copies. I stopped them, restored the copies, discarded every result from the overlap and ran those mutations again one call at a time. Only the clean results are counted above.

VERDICT: CONVERGED
