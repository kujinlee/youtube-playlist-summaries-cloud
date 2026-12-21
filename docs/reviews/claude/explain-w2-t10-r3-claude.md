Reviewed head: 89010ce663555dc7d6d736ad8ef354d4d43eb002

# Round 3 — `explain-w2-t10` — Claude half (adversarial)

Scope: `git diff origin/master...HEAD`, explain wave 2 plan Task 10 (cut F): the build (342862f13), the r1 fold
(4201370c2) and the r2 fold (cd18b9ca1). This round looks mainly at the r2 fold. Codex sat this round out
(alternation).

## Gates run (at this head, in this worktree unless marked "copy")

| Command | Result |
|---|---|
| `gen-backlog-page.py --self-test` | 315/315 passed, rc 0 |
| `regen-pages.py --self-test` | 156/156 passed, rc 0 (also 156/156 in a git-archive copy) |
| `check-explain-waves.py --self-test` | 244/244 passed, rc 0 |
| `check-explain-waves.py --wave 2 --run --require <ci.yml W-5 list>` | 9 met, 4 not met, 0 not run, rc 0 |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once (121 manifests, 9656 entries) |
| `check-shipping-sets.py --self-test` | 241/241, rc 0 (includes pin 458 / `fa96baf576e4da67`) |
| `check-selftest-counts.py` | 108 scripts verified, rc 0 (includes regen-pages' 156) |
| `check-sweep-growth.py --base origin/master` | growth 275.4 s, allowance 277 s from 4 rows, OK |

## Focus answers

**(1) The hooks.**
- **Absent data file.** Not stale and no crash. The case `_t10_absent` covers it: with the page newer, nothing runs;
  with backlog.md newer, it regenerates. A mutation in the copy that makes an absent file read as stale
  (`[ -e "$DATA" ] || return 0` in `stale`) goes red on that case: got `[(0, True), (0, True)]`.
- **Unreadable data file.** `stat` still reads its mtime. The generator refuses the file, and the refusal writes
  the MARK signature, so the next unrelated tool call does not rerun it. This was not run end to end and is
  UNVERIFIED, but it is the same path as an invalid file, which IS tested.
- **Symlinked data file.** See L2: the hook reads the link's own mtime, not its target's.
- **The trigger arm.** `*/docs/backlog-page.json` matches that name in any directory, for example another worktree.
  The existing backlog.md and generator arms have the same shape. `git ls-files` has exactly one
  `backlog-page.json`, so in this repository the only cost is a spurious regeneration. Not a finding.
- **gen-backlog-page's hook-line extraction** still reads the right line. Exactly one line matches
  `echo "$OUT" | awk` (`grep -cF` = 1), and the four awk cases pass.

**(2) PAGE_SOURCES.** `/_stale` (`explainer-serve.py`, the `/_stale` handler) filters sources through `watchable`
(`is_file()`). So an absent data file is skipped, and a page with all its sources absent gives `max(())` →
ValueError → "fresh". The new fixture case checks three verdicts for each page: stale (and names the data file),
fresh when the data file is older, and fresh when it is absent. The pages that read the data file are
gen-backlog-page and gen-goals-page (grep over `scripts/gen-*.py`); `goal-tree.py` and `gen-features-page.py` do not
read it. Nothing is missing.

**(3) The new self-test cases. Each one was mutated in a git-archive copy, never in this tree.**

| Hand mutation (hook) | Result | The case that went red |
|---|---|---|
| case arm drops the data file | 155/156 | "a VALID edit NAMING docs/backlog-page.json regenerates … (the case arm, alone)" |
| `sources_sig` drops the data file | 155/156 | "docs/backlog-page.json NEWER than the page … (the mtime arm, alone …)" |
| goals hook arm drops the data file | 155/156 | "an edit NAMING docs/backlog-page.json rebuilds /goals …" |
| absent data file read as stale (mine) | 155/156 | "an ABSENT docs/backlog-page.json …" |
| the refusal's `tail -4` relay dropped (mine) | 155/156 | "an INVALID docs/backlog-page.json … relayed on stderr" |
| no existence check | survives, 156/156 | see L1 |

- **Isolation holds.** `run_backlog_hook_t10` and `run_hook_493` copy the hook into a `mkdtemp` world. The hook's
  `REPO` comes from `BASH_SOURCE` (so it is the temp world, not the real repository), and `HOME` is
  `<world>/home`. The data-stale fixture is its own `mkdtemp`. None of them can reach the real `~/explainers` or
  the real repository.

**(4) Counts and pins.**
- **Mutation counts.** gen-backlog-page 122 → 132, regen-pages 82 → 84, check-explain-waves 166 → 167. All three
  match `expected_mutations.py`.
- **The 6 regen-pages entries** (the 2 new ones and the 4 re-anchored) were each applied in the copy. Each went red
  with its named `expect` case among the failures (6/6).
- **Sweep-growth arithmetic.** 10 × 22.2 + 30 + 2 × 11.7 = 275.4 s, against rows of 178 + 30 + 45 + 24 = 277 s. The
  `explain-w2-t10-r1` row correctly covers r1's 2 mutations that had no row.

**(5) Claimed r1/r2 fixes.**
- **CL-B1:** the anchors resolve, and the W-5 target is required and MET.
- **CL-M1/M2:** the gbp suite is green and has the CL-M2 cases.
- **CX2-M1:** fixed, as verified in (3).

No regression found.

**(6) The surviving "no existence check" mutation.** See L1. It is an **equivalent mutant on BOTH platforms**, not a
GNU-only hole. That makes it an acceptable stated limit, but the reason the fold gives for it is wrong.

## Findings

### L1 — LOW — `.claude/hooks/regen-backlog-page.sh:90-95`: the existence check's stated rationale is false, and the "GNU-side hole" does not exist

**What the fold says.** The comment says that without the guard, BSD `stat -f` on a missing file "would fall into
the GNU branch and print them twice, or nothing". The r2 coordinator doc calls the surviving mutation a fall-through
"GNU-side [that] cannot be seen on this machine".

**What I measured.**
- **On macOS:** BSD `stat -c` is an unknown flag and prints nothing, so the output is just the two mtimes.
- **On GNU** (`ubuntu:24.04`, coreutils 9.4, run in Docker): `stat -f %m a b c` does not fail early. `-f` means
  `--file-system` and takes NO format argument, so `%m` is read as a FILE NAME. It prints file-system blocks for
  `a` and `b` on stdout, then exits 1. `stat -c %Y` then prints the mtimes of the files that exist. With the data
  file missing, the output is the same with or without the guard.
- **Either way:** no platform produces "twice" or "nothing". The guard is dead defensive code, and no case, portable
  or not, can kill the mutation, because it changes no output anywhere.

**Fix.** Correct the comment and the bound, or drop the guard. Do not file a portable case.

### L2 — LOW — `.claude/hooks/regen-backlog-page.sh:94-95`: a symlinked data file is timed by the LINK's mtime, while `/_stale` and the generator follow it

**The mismatch.**
- **The hook:** BSD `stat -f %m` and GNU `stat -c %Y` both use lstat unless given `-L`.
- **`/_stale`:** `source_mtime` uses `path.stat()`, which follows the link.

**Verified.** A link touched to 2020 pointing at a target touched to 2026: `stat -f %m link` = 1577865600, while
`os.stat(link)` = 1767254400.

**Failure scenario.** `docs/backlog-page.json` is a symlink to a file elsewhere, and an edit goes to that target
through Bash. The `/_stale` banner lights, but the hook's mtime arm never fires, so the page is not rebuilt and the
edit is not validated. The comment at line 90 treats links explicitly, so the case was considered, but only for
dangling links. This is rare: the tracked file is a regular file.

**Fix.** Use `stat -L` in both branches; the existing `[ -L ]` arm still covers the dangling case.

### L3 — LOW, pre-existing, outside this task — `.claude/hooks/regen-backlog-page.sh:95` (and `page_m` at :108): on GNU/Linux `sources_sig` emits file-system statistics, so the PM-4 failure marker never matches

**What happens.** As measured in L1, `stat -f %m …` on GNU prints file-system blocks for each existing source and
then fails, so `sources_sig` is those blocks plus the mtimes. The "Free:" block counts changed between two calls in
my Docker run (256107655 → 256107654).

**The consequences.**
- On Linux, the MARK written after a failure is never equal to the next `sources_sig`. The PM-4 loop the marker
  exists to stop (every tool call reruns the generator after a refusal) comes back.
- `[ "$m" -gt … ]` also errors on the non-numeric tokens.

**Scope.** This predates Task 10; the two-source line had the same `stat -f %m` first. The human is on macOS, so
this is out of scope for this round. I suggest filing it as a backlog row (put `stat -c` first behind a
`stat --version` probe, or use `python3 -c os.stat`).

**Verification.** The GNU half was verified in Docker. The end-to-end MARK loop on Linux is UNVERIFIED.

## Verdict

No BLOCKER, HIGH or MEDIUM. The r2 fold does what it claims. Each new case is killed by removing the behaviour its
name claims, the counts and pins agree, and no case touches the real `~/explainers` or the real repository.

VERDICT: CONVERGED
