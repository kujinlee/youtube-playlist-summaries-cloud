Reviewed head: 933e9347873c2c933b240d98bfe62be2bf053ed5

# Round 3 — `build-811-t5` — Claude half (adversarial)

Subject: `git diff e236fcee..HEAD`, attention on the round-2 fold `git diff c4423d76..HEAD`. Spec: plan `## Task 5`.
Backlog #823–#829 are context only and are not re-reported here.

## How the probes were run

A scratch world outside the repository (`$SCRATCH/r3poc/w`): `home` (origin `https://github.com/owner/repo.git`),
`clone2` (the same origin), `plain` (origin `ssh://git@example.invalid/o/r`), and one repository per configuration
under test. The probe imports `scripts/ci-capacity.py` from this worktree and asks two things per command:
`_parsed_starts(command, None, cwd, Home.of(home))` (SILENT = no counting start, GATED = a counting start of home,
UNKNOWN = `UnknownDestination`), and the end-to-end `hook(...)` answer at `limit=1` with a `run_of` that raises on
any call (so `silent` means the hook printed nothing). Every `git` the gate ran went through a PATH shim that logged
its argv. What git ITSELF does with each configuration was measured with git 2.49.0 by running the push against
`http.proxy=http://127.0.0.1:9` / a `GIT_SSH_COMMAND` that echoes its arguments, so the destination is printed and
nothing leaves the machine. No `gh`, no network.

## Round 2's fixes — what holds

| Fix | Probe | Observed |
|---|---|---|
| R2-CX-B1 relative project dir | `CLAUDE_PROJECT_DIR` = `.`, `./`, `plain`, `~/x`, empty, unset, from a foreign repo holding a marker `ci-capacity.sh` | each: one NOT RUN stderr line, rc 1, marker NOT run. Holds |
| R2-CX-B2 GH_REPO prefix / `env` | `GH_REPO=owner/repo gh pr create --fill` and `env GH_REPO=…` from `plain` and from a non-repo dir | GATED pr-create, deny at the limit. Holds |
| R2-CX-B3 second clone | `git push origin feat` in `clone2`; `git -C clone2 push …` and `cd clone2 && git push …` from home; explicit `https://github.com/owner/repo/` from `plain`; `-o ci.skip` | GATED, deny. Holds |
| R2-CX-B3 foreign different remote | `git push origin feat` in `plain` | silent; shim log shows only `git -c core.fsmonitor= … -C <home> …` calls (the config read is `config --file <f> --no-includes` run in home). Holds |
| R2-CX-B3 redirect keys | self-test row 35 (insteadOf, pushInsteadOf, pushurl, include.path, includeIf) | UNKNOWN deny. Holds (see F5 for its false-deny side) |
| R2-CX-B4 override per start | `ALLOW_CI_OVER_CAPACITY=1 git push origin feat && git -C clone2 push origin feat` from `plain`; `(ALLOW…=1 git -C clone2 push …) \|\| git -C clone2 push …` | deny in both (second start un-overridden). Holds, by the per-segment attachment in `_starts` (`scripts/ci-capacity.py:1900`) which does not depend on the separator |

## Findings

### F1 — BLOCKER: `GIT_DIR` (prefix, `env`, `export` in an earlier segment) from a foreign or non-repository cwd admits a push to home's remote silently
`scripts/ci-capacity.py:1482-1485` (`_read_git`'s outside-home branch) and `:1671` (`_gh_place`). The outside-home
branch decides from `cwd`'s repository and never looks at the environment the segment or the chain sets; the
`ctx.exact`/`_env_clean` machinery that makes `GIT_DIR=… git push` doubt INSIDE home is bypassed.

| cwd | command | gate | git 2.49 actually pushes to |
|---|---|---|---|
| plain | `GIT_DIR=<clone2>/.git git push origin feat` | SILENT | `https://github.com/owner/repo.git` (measured) |
| norepo | same | SILENT | same |
| plain | `export GIT_DIR=<clone2>/.git; git push origin feat` | SILENT | same |
| plain | `env GIT_DIR=<clone2>/.git git push origin feat` | SILENT | same |
| norepo | `GIT_DIR=… GIT_WORK_TREE=<clone2> git push origin feat` | SILENT | same |
| home | `cd <plain> && GIT_DIR=<clone2>/.git git push origin feat` | SILENT | same |
| plain | `GIT_DIR=<clone2>/.git gh pr create --fill` | SILENT | gh's git reads clone2 |

(`git --git-dir=… push` is GATED in every form tried — the global-option rule catches it; only the environment route
is open.) This is the fold's own NOT RUN, and it meets the BLOCKER definition. **Fix:** for a start outside home,
any `GIT_*` or `GH_REPO` assignment in the segment prefix (including after `env`), any `export`/`declare`/`typeset`/
`set -a`/`source`/`.`/`eval` or non-literal command word earlier in the chain, or a `GIT_DIR`/`GIT_COMMON_DIR`/
`GIT_WORK_TREE` in the hook's own environment, is `UnknownDestination` (or better, F6's doubt-of-home) — never `[]`.

### F2 — BLOCKER: destinations git takes from configuration that `Home.reaches` does not model
`scripts/ci-capacity.py:2571-2578`. `reaches` collects only `remote.<name>.url`. Measured with git 2.49:

| repository config | command | gate | git pushes to |
|---|---|---|---|
| origin elsewhere, `branch.feat.pushRemote=https://github.com/owner/repo.git` | `git push` | SILENT | `https://github.com/owner/repo.git` |
| origin elsewhere, `remote.pushDefault=git@github.com:owner/repo.git` | `git push` | SILENT | `git@github.com:owner/repo.git` |
| no remote config, `.git/remotes/origin` = `URL: https://github.com/owner/repo.git` | `git push` and `git push origin feat` | SILENT | `https://github.com/owner/repo.git` (git warns "nominated for removal" but uses it) |
| no remote config, `.git/branches/origin` = the URL | `git push origin feat` | SILENT | same |

(`branch.<b>.remote` holding a URL is the same mechanism; not separately run.) **Fix:** read `branch.*.pushremote`,
`branch.*.remote` and `remote.pushdefault` values; one that is not a configured remote's name is a URL and goes
through `_repo_key`; a non-empty `<common>/remotes/` or `<common>/branches/` directory is `UnknownDestination`.

### F3 — BLOCKER: URL forms that reach GitHub but `_repo_key` reads as "no repository"
`scripts/ci-capacity.py:1307,1326`, consumed at `:2578`. A `None` key is treated as "elsewhere", so:

| remote / argument | gate |
|---|---|
| `git push https://x:tok@github.com/owner/repo.git feat` from `plain` (a token URL — userinfo with a password) | SILENT |
| origin `ssh://git@ssh.github.com:443/owner/repo.git` (GitHub's documented SSH-over-443 host) | SILENT |
| origin `git@gh-work:owner/repo.git` (an `~/.ssh/config` Host alias for github.com, the usual two-account setup) | SILENT |

The third is undecidable from data. **Fix:** in `reaches`, a destination whose key is `None`, or whose path is home's
`owner/repo` under a host that is not provably another forge, is `UnknownDestination`, not "elsewhere"; strip a
password from userinfo before keying (it does not change the repository).

### F4 — BLOCKER: `export GH_REPO=<home>` in an earlier segment is not seen
`scripts/ci-capacity.py:1640-1650`. `_gh_repo` reads the segment's own prefix and the HOOK's `os.environ` only.
From `plain`: `export GH_REPO=owner/repo; gh pr create --fill` → SILENT; `export GH_REPO=owner/repo && gh pr create
--fill` → SILENT. The brief named this form. **Fix:** the same chain rule as F1 (an `export`/`declare`/source/eval
earlier in the chain makes a foreign `gh` start unknown), or track `export GH_REPO=` through `_starts` the way `cd`
is tracked. LOW side note, not run: the hook's `os.environ` is Claude Code's, which need not equal the Bash tool's
shell (a `GH_REPO` exported by `~/.bashrc` reaches the command but not the hook).

### F5 — MEDIUM: deny-as-unknown fires on ordinary work in unrelated repositories, below capacity
`scripts/ci-capacity.py:2565-2569, 1499, 2669`. `UnknownDestination` → `starts="unknown"` → `_answer_of` CANNOT →
deny, whatever the capacity. Observed (`limit=1`, nothing in flight is irrelevant — the run reader is never called):
- an unrelated repository with `remote.origin.pushurl=no_push` (a common fork setting), `git push origin feat` →
  deny "its git configuration sets remote.origin.pushurl";
- `git push -u "$R" feat` in `plain` or in a non-repository → deny "a word of it is an expansion".
The redirect check fires on the KEY's presence even when its value can be read as data and names somewhere else.
**Fix:** read `pushurl` values like `url` values, and apply `insteadOf`/`pushInsteadOf` rewrites as data; keep
UNKNOWN only for `include*` and unparseable values; and see F6 for the cost of an unknown.

### F6 — MEDIUM (design): an unknown destination is a CANNOT, not a counting start of home
`scripts/ci-capacity.py:2669-2671`. A start that REACHES home from another clone is gated by home's state
(`[_doubt("push")]`, `:1485`), but one whose destination is merely UNKNOWN is denied outright. Treating an unknown
destination as a doubt-start of home (gated with home's capacity, reservation written) gives the same protection and
denies only at the limit, which is what makes the fail-closed design below affordable.

## Is the hole class finite and closed? (the design answer)

**No — it is not closed, and the current design cannot close it.** Each round has enumerated one more input git or
gh uses to pick a destination (cwd → `-C` → remotes of the clone → redirect keys → GH_REPO prefix), and every
input not yet enumerated defaults to SILENT. This round found five more inputs in the same class (the environment,
`pushRemote`/`pushDefault`, legacy `remotes/`/`branches/` files, unkeyable URLs, chain-level `export`) without
looking hard; ssh Host aliases are not decidable from data at all. The direction of the default is the defect.

**The proposed inversion removes the class.** Gate by destination, and make "silent" require a PROOF of elsewhere
from an allowlist: a clean environment along the whole chain (no `GIT_*`/`GH_REPO` assignment, export, env, source,
eval, and none inherited); a repository found by the filesystem read; destination-bearing config limited to known
keys whose values are all parsed (`remote.*.url`/`pushurl`, `branch.*.remote`/`pushRemote`, `remote.pushDefault`,
with `insteadOf` applied as data); no `remotes/`/`branches/` files; and every candidate URL keyed to a host that is
not GitHub and a path that is not home's. Anything else is UNKNOWN — and, per F6, an unknown is gated with home's
capacity rather than denied, so an unmodelled input becomes a deny only at the limit instead of a silent hole. That
set is finite and closed by construction: a new git feature produces a false gate, never a bypass. The residual is
the ssh-alias case, which becomes a false deny at the limit for a non-GitHub alias — acceptable and overridable.

## Mutations (hand-applied in scratch copies made by `git archive HEAD`, each run of the full self-test)

Control (unmutated copy): 657/657, rc 0. 16 entries of the 35 new/rebound, each with its anchor occurring exactly
once, each rc 1 with its named `expect` case among the FAIL lines exactly once:

| # | entry (abridged) | FAIL lines | expect hit |
|---|---|---|---|
| 1 | a push outside home never compared with home's remote | 3 | 1 |
| 2 | a push's repository word is ignored | 1 | 1 |
| 3 | a destination built by an expansion read as no word | 1 | 1 |
| 4 | a redirecting key is not refused | 2 | 1 |
| 5 | a word that is no remote's name not read as a URL | 1 | 1 |
| 6 | remote URLs compared as spelled | 1 | 1 |
| 7 | a linked worktree's commondir not followed | 1 | 1 |
| 8 | an unreadable configuration read as empty | 1 | 1 |
| 9 | a GH_REPO assignment prefixing gh not read | 1 | 1 |
| 10 | gh's repository is -R only | 1 | 1 |
| 11 | any start's override passes every start under the lock | 1 | 1 |
| 12 | the hook's override is ANY start's | 1 | 1 |
| 13 | on an unknown destination ANY start's override passes | 1 | 1 |
| 14 | a segment's override not attached to its starts | 8 | 1 |
| 15 | a push replaces whatever its origin's destination (r2-rebound) | 20 | 1 |
| 16 | (check-run-hook) M28 / manifest CI28 entry — inspected, not run: the manifest mutates the CI28 case's input to `project=None`, killed by its `want_err` "(.) is not an absolute"; the hook-side mutant M28 is internal to `check-run-hook.py` | — | — |

Pins: `scripts/mutations/ci-capacity.json` 299 = `expected_mutations.py:2564` 299; `check-run-hook.json` 51 =
`:2137` 51. `ci.yml` shard list 1..49, `ci-capacity.json` `heavy_jobs_per_heavy_run` 50 (verify + 49), self-test
row 9 pins 50/51 — consistent with 22f4cb19's rule. `sweep-costs.json` prices ci-capacity at 66 s with 299
mutations. `--fit` FITS with 1% schedule headroom (7640 s vs 7680 s).

## Commands

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 657/657 (24 s) |
| `python3 scripts/check-run-hook.py --self-test` | 0 | 187/187 |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS, schedule 1% / other 6% to spare, 49 shards |
| probe `$SCRATCH/r3poc/probe.py` (38 commands) | 0 | table above; F1–F5 rows |
| git 2.49 destination probe `$SCRATCH/r3poc/probe-git.sh` | 0 | F1/F2 "git pushes to" column |
| 15 hand mutants, `$SCRATCH/r3poc/mut.py` | — | each rc 1, expect hit 1 |

## NOT RUN

- The override under a capacity REFUSAL for `;`, `||` and subshell separators end-to-end (row 38 covers `&&`; the
  attachment code is separator-independent, and the CANNOT path was probed for `&&` and `( … ) ||`).
- `branch.<b>.remote` holding a URL (same git mechanism as `pushRemote`, not separately run).
- Whether the Bash tool's shell environment differs from the hook's `os.environ` (F4 side note).
- `--fail-hook` against any of the new foreign shapes.
- The remaining 19 of 35 new/rebound mutation entries; the check-run-hook manifest entry was inspected, not run.
- Real `gh` behaviour with `GIT_DIR` (inferred from gh shelling out to git; not executed — no `gh` per the brief).

VERDICT: NOT CONVERGED
