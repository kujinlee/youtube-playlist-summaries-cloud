# Architecture review (Phase 6) — which repository a start belongs to (`repo-trust`, backlog #811 S1 Task 5)

**Subject:** component `repo-trust` of the PreToolUse CI capacity hook in `scripts/ci-capacity.py` at `2959fef4`:
`Home` (`holds`, `names`, `reaches`), `_foreign_config`, `_gitdir_of`, `_push_remote`, `_gh_repo`, `_gh_place`, the
two silent exits in `_read_git` and `_read_gh`, and `UnknownDestination` with the hook's deny-as-unknown branch.

**Armed by:** THRASHING. Rounds 2 and 3 of `build-811-t5` each carried findings caused by the previous round's fix in
this component (r1 fold `eee4f961` "trust decided per start"; r2 fold `933e9347` "the gate guards home's remote from
any clone, GH_REPO"; r3 found holes in both).

**Read first:** `CONTEXT.md` (no term for this component; nothing conflicts), `docs/adr/` 0001–0016 (none governs
the destination of a push; ADR-0014 governs how the fold is tested; none is re-litigated here), the round documents
`docs/reviews/{claude,codex,coordinator}/build-811-t5-r{1,2,3}-*.md`, the plan
`docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` (P18, P19, Task 3 step 5, Task 5, *Bounds*).

**Tagging:** **[M]** = measured in this review by running it. **[I]** = inferred from reading. Every PoC ran in a
scratch world outside the repository, with local bare "remotes", a fake `gh`, and no network call (the probe's fake
runner refuses fetch, push, ls-remote, pull and clone; it refused 0, because none was attempted).

---

## Conclusion

1. **The hole class is not finite under the current design, and it is not closable by enumeration.** [M] The
   reader stays SILENT when it concludes a start goes "elsewhere", and it reaches that conclusion by re-implementing
   git's and gh's destination resolution from a subset of their inputs. One pass of this review found **7 further
   silent holes** beyond round 3's (below), each a different input git or gh honours.
2. **Recommended: remove the "elsewhere" conclusion entirely (option A).** A spelled start whose place is not
   positively HOME is kind `unread`: counted, refused at the limit with the override named, admitted below the
   limit with no reservation. The reader keeps only the POSITIVE identification of home, whose miss falls to
   `unread`, the safe direction. No destination is read, so there is nothing left to mis-read.
3. **Measured cost on this project's own history: 0 of 5,801** distinct trigger-bearing Bash commands change their
   answer once linked worktrees are identified as home (they are, by `Home.holds`). Below the limit option A never
   denies and never writes a reservation, by construction.
4. **The goal does not move.** The plan's P18 already says a spelled start counts unless one of two named proofs
   holds; "it is in another repository" is not one of them. The silent foreign exit was an unwritten THIRD proof
   added during the build. Removing it returns the code to the plan. No OWNER DECISION is needed; two consequences
   are listed under *For the owner's information* because they are visible behaviour.

---

## Diagnosis — why each fix induced the next finding

The reader has exactly two exits that turn a spelled start into no start at all:

- `_read_git`: `if cwd is not None and ctx.home is not None and not ctx.home.holds(cwd):` then
  `if not ctx.home.reaches(cwd, _push_remote(...)): return []`
- `_read_gh`: `other, cwd = _gh_place(rest, cwd, ctx, prefix)` then `if other: return []`

Both answer a NEGATIVE ("this does not reach home's remote") by reading inputs. A negative proven by enumeration is
only as complete as the list, and the list here is git's whole configuration and environment surface plus gh's.
Each round added the inputs the previous reviewer named; each addition was correct; the next reviewer named others.
Round 2's own answer to an unreadable input, deny as unknown, then produced round 3's F5: a deny BELOW capacity,
which the plan nowhere allows. That is the thrash: the two failure directions (silent bypass, deny below the limit)
are traded against each other by one threshold, the size of the enumerated list. [I]

This is the shape memory records as *proving a negative by interception cannot terminate*, and the plan already
met it once in this same file: P18 inverted the COMMAND reader for the same reason. The repository reader was
built afterwards in the un-inverted shape.

---

## Q1 — the inputs that decide a destination, and which the code models

"Truth" was read from git itself with `git ls-remote --get-url` (resolves, never connects). [M] for every row
marked so. "Silent at the limit" means the hook printed nothing with one heavy run in progress and limit 1.

| # | Input git or gh honours | Modelled at `2959fef4`? | Current answer at the limit |
|---|---|---|---|
| F1 | `GIT_DIR` as a prefix, inherited, or exported | no | **silent — hole** [M] |
| F1 | `--git-dir` option | yes (doubt) | deny [M] |
| F2 | `branch.<b>.pushRemote` | no | **silent — hole** [M] |
| F2 | `remote.pushDefault` | no | **silent — hole** [M] |
| F2 | legacy `.git/remotes/<name>` file | no | **silent — hole** [M] |
| F2 | legacy `.git/branches/<name>` file | no | **silent — hole** [M] |
| F3 | URL with a token, `ssh.github.com:443`, ssh `Host` alias | no (`_repo_key` misses) | **silent — hole** [M] |
| F4 | `GH_REPO` exported earlier, or set only in the Bash shell | partly (prefix only) | **silent — hole** [M] |
| F5 | `remote.<n>.pushurl` (even `no_push`), a `$VAR` remote word | yes, as UnknownDestination | **deny below AND at the limit** [M] |
| N1 | `branch.<b>.remote` holding a URL | no | **silent — hole** [M] |
| N2 | repository-local `url.<base>.insteadOf` | yes, as UnknownDestination | deny at any capacity [M] |
| N3 | GLOBAL `url.<base>.insteadOf` (`GIT_CONFIG_GLOBAL`, `~/.gitconfig`) | no | **silent — hole** [M] |
| N4 | `GIT_CONFIG_COUNT` / `GIT_CONFIG_KEY_n` / `GIT_CONFIG_VALUE_n` | no | **silent — hole** [M] |
| N7 | `remote.<n>.vcs` (a remote helper chooses the transport) | no | **silent — hole** [M] |
| N14 | `git config remote.origin.url <home>; git push` in one command | no | **silent — hole** [M] |
| N15 | `gh workflow run` in a non-repository directory, `GH_REPO` inherited | no | **silent — hole** [M] |
| N17 | `HOME=<dir> git push` (another global configuration) | no | **silent — hole** [M] |
| — | `GIT_CONFIG_SYSTEM`, `XDG_CONFIG_HOME`, `GIT_CONFIG_PARAMETERS`, `-c` on argv, `includeIf` in a global file, `GIT_SSH_COMMAND`, `core.sshCommand`, `~/.ssh/config` `HostName`/`ProxyCommand`, `credential.helper`, `http.proxy`, `GH_HOST`, `GH_CONFIG_DIR`, gh's `hosts.yml` and `gh repo set-default`, a gh alias, a git alias, a `pre-push` hook | no (not run; listed from the manuals) | [I] |

Seven new holes (N1, N3, N4, N7, N14, N15, N17) in one sitting, none a variation of another, is the measurement
that the list has no visible end. The last row is the reason it cannot have one: several of those inputs
(`ProxyCommand`, a remote helper, a credential helper, a hook) are PROGRAMS, so the destination is whatever they
do. The class is not finite. [M for the seven; I for "cannot terminate"]

---

## Q2 — the inversion, specified and measured

Three designs ran over the same 68 cases (16 round-3 PoCs, 18 new, 28 ordinary unrelated work, 6 controls), below
the limit and at it:

- **CURRENT** — `2959fef4`.
- **P-local** — the inversion as round 3 proposed it, with one "provably elsewhere" proof: every candidate
  destination is a local path. Prototype predicate `proves_local`: the command keeps the exact context; no `GIT_*`
  beyond a harmless list and no `GH_REPO`/`GH_HOST` in the environment; a literal remote word; no legacy remote
  files; every configuration key (repository AND global) on an allowlist; no `url.*` rule; every candidate URL has
  no colon or is `file:///`.
- **A** — no elsewhere proof at all.

| Case group | CURRENT at the limit | P-local at the limit | A at the limit |
|---|---|---|---|
| Round-3 F1, F2, F3, F4 (13 cases) | silent (hole) | deny | deny |
| Round-3 F5 `pushurl=no_push` | deny, and deny BELOW the limit | silent (proved local) | deny; silent below |
| Round-3 F5 `git push -u "$R" feat` | deny, and deny BELOW the limit | deny; silent below | deny; silent below |
| New N1, N3, N4, N7, N14, N15, N17 | silent (hole) | deny | deny |
| New N18: `gh pr create` in a local-only repository, `GH_REPO` set only in the Bash shell | silent (hole) | **silent (hole in the proof)** | deny |
| Scratch repository pushing to a local bare path (O1–O9, O11, O19–O23, O28) | silent | silent | **deny** |
| Push to another GitHub repository, GitLab, another host; `gh -R other/thing` (O12–O16) | silent | deny | deny |
| `git add && git commit && git push` to a local bare path (O10) | silent | deny (a commit ends the exact context) | deny |
| Home push with no open pull request (controls) | silent, correctly | same | same |
| Any of the above BELOW the limit | — | never denied, no reservation | never denied, no reservation |
| Foreign push at the limit with `ALLOW_CI_OVER_CAPACITY=1` | — | admitted | admitted |

All [M]. Three results decide the design:

1. **Both inversions remove every round-3 PoC as a class**, not one by one: neither reads the input the PoC
   abused in order to stay silent. F5 goes too, because nothing is denied as unknown any more.
2. **P-local still has a hole after one pass (N18)**, in the gh half: gh's target is decided by the process
   environment of the Bash shell, which the hook cannot see. So gh can carry no elsewhere proof at all. P-local for
   `git push` alone had no hole in this pass, but keeps about 80 lines of configuration reading whose own
   allowlist is the next review's surface, and it already fails on the commonest ordinary shape (O10).
3. **A's only measured cost is the local-bare-remote rows**, at the limit, with the override available.

### False-deny rate on real work

Corpus: every Bash tool call in this project's session transcripts (1,023 files, 2.6 GB): 13,404 calls passed a
text prefilter, 8,681 held a trigger, **5,801 distinct** by tool-use id. Each ran through CURRENT and through A
with home judged by path text. [M]

| CURRENT → A | Commands |
|---|---|
| counts → counts | 1,618 |
| none → none | 1,079 |
| unread → unread | 3,093 |
| **none → unread (the only change)** | **11** |

All 11 are pushes of HOME's own branches from session scratch directories (`git -C <dir> push origin <branch>`,
`cd <dir> && git push`). The one directory that still exists is a LINKED WORKTREE of home (`.git` is a `gitdir:`
link into home's `worktrees/`), which the real `Home.holds` identifies as home by device and inode; the path-text
judgement over-counted. [M for that one; I for the other two directories, which are gone and have the same name
shape.] So the measured count of commands in this corpus that targeted a repository other than home is **0 of
5,801** (95% upper bound about 0.05%). 43 commands carried `gh -R/--repo`; 32 named home and the rest are test
fixture text inside other commands. [M]

- **Below the limit:** false-deny rate 0, by construction; `unread` writes no reservation (P19), so unrelated work
  is not throttled either.
- **At the limit:** A refuses any spelled start outside home. On this corpus that is 0 additional commands. On the
  synthetic unrelated-work set it is 28 of 28, each passing with the override.

One lived data point on what an inverted gate costs when it IS hit: this repository's own push hook refused three
of this review's Bash commands because their text mentioned a push beside a `(` or a heredoc. Each cost one
rewrite. [M] That is the price shape A adds for unrelated repositories at the limit, and only there.

---

## Q3 — does the inversion move the goal?

No. The plan lines:

- P18: "A segment whose text SPELLS a start ... COUNTS unless Task 3 step 5 PROVES it starts nothing. What is
  neither read as a start nor proven is kind `unread`: `counts=True`, `branch=None`, refused at the limit and,
  since P19, never reserved."
- P19: "An `unread` start is REFUSED AT THE LIMIT and writes NO reservation below it ... the ordinary refusal text
  naming `ALLOW_CI_OVER_CAPACITY=1`."
- Design: "The hook is a best-effort choke point ... a push inside another script, an alias, a git hook, the web
  page, another clone, another machine and a scheduled run are NOT covered."
- *Bounds*: "The reservation covers one clone. Another clone, another machine and the web page are covered only by
  S1b."

Task 3 step 5 names two proofs (a read-only gh allowlist; `batch-ci.py` without `--push`). Task 5 says nothing
about other repositories: a search of the plan for "foreign", "unrelated", "elsewhere" and "another repository"
finds only the two bound sentences above and two unrelated lines. [M] So:

- the SILENT foreign exit (commit `33e913a6`, "the hook answers nothing in another repository") is a third proof
  the plan does not contain;
- deny-as-unknown below the limit (r2 fold) contradicts P19's "below the limit ... admitted";
- "the gate guards home's remote from any clone" (r2 fold) EXCEEDS the plan's bound, which leaves another clone
  to S1b.

Option A removes all three and is the plan's stated behaviour. [I, from the quoted lines]

### For the owner's information (not a blocking decision)

1. A push or `gh` start typed for an UNRELATED repository is refused while home is at its limit, and passes with
   the override. Measured frequency in this project's history: 0 of 5,801.
2. A second CLONE of home loses its reservation: today it is a counted doubt that reserves; under A it is `unread`
   (still refused at the limit, not reserved below it). The plan's *Bounds* already assigns that case to S1b.

If either is unwanted, the alternative is P-local for `git push` only (never gh), accepted with its residual
surface. This review does not recommend it: nothing in the measured history needs it.

---

## Q4 — can a redesign remove the class entirely?

The class exists because the hook predicts, from text, what a program will do. Gating on what actually reaches
GitHub removes prediction altogether, and **the plan already holds that mechanism: S1b**, the server-side
concurrency group (its Task 10 probe has not run), with Task 8's "more heavy runs than the limit" line as the
lagging check. A new trigger-side mechanism inside S1 would duplicate S1b. [I]

So the right weighting is the opposite of the last three rounds: the hook is the plan's best-effort layer, and its
repository reader should be the SMALLEST thing that is safe, not the most precise. Option A is that. It closes the
silent-bypass class at the hook; S1b closes what no hook can see. Nothing here asks to change an ADR.

---

## Recommended design — the fold brief

**Rule.** For a spelled start, the reader asks one question: *is this place positively home?* Yes → read it
precisely, as today. Anything else, including "cannot tell" → `[_unread()]`. There is no third answer and no
exception type.

"Positively home" is unchanged and stays: the effective directory is held by home (`Home.holds`, device and inode
of home's worktree roots); or a `gh -R/--repo` value that `Home.names` returns True for. A wrong "home" over-counts
(a reservation for a push that went elsewhere); a missed "home" is `unread`, still counted. Both directions are
safe, which is why this half may stay enumerated.

**Functions to change in `scripts/ci-capacity.py`:**

| Symbol | Change |
|---|---|
| `_read_git` | the `not ctx.home.holds(cwd)` branch returns `[_unread()]` unconditionally; no call to `reaches` or `_push_remote` |
| `_read_gh` / `_gh_place` | `_gh_place` returns only "home, with this cwd" or "not home"; "not home" yields `[_unread()]`, never `[]`. `-R` naming home keeps today's precise path. `GH_REPO` is no longer read to conclude "elsewhere" (it may only ever ADD home) |
| `Home.reaches`, `_foreign_config`, `_gitdir_of`, `_push_remote` | delete |
| `UnknownDestination` and the hook's `except UnknownDestination` branch | delete; the hook has no deny that is not `decide`'s |
| `_repo_key`, `_gh_repo_key`, `Home.of`, `Home.holds`, `Home.names` | keep |
| module docstring, *Bounds* | state: outside home every spelled start is `unread`; another clone and another repository's CI are not distinguished |

**Cases to add (each asserted at the limit AND below it; ADR-0014: drive the hook's `main` path, not a helper).**
At the limit: deny whose text names the override. Below: empty output AND the reservation file byte-identical.

- F1 `GIT_DIR=<home>/.git git push` from a foreign directory; inherited; exported earlier in the command.
- F2 `branch.<b>.pushRemote`; `remote.pushDefault`; legacy `remotes/` file; legacy `branches/` file.
- F3 token URL; `ssh.github.com:443`; ssh host alias; token URL as the remote word.
- F4 `export GH_REPO=<home>` then `gh pr create`; `GH_REPO` present only in the Bash shell.
- F5 `pushurl=no_push` and `git push -u "$R" feat`: **below the limit, no deny** (the assertion round 3 asked for).
- N1 `branch.<b>.remote` URL; N3 global `insteadOf`; N4 `GIT_CONFIG_COUNT`; N7 `remote.<n>.vcs`; N14 `git config
  remote.origin.url` then push; N15 `gh workflow run` in a non-repository directory; N17 `HOME=` prefix; N18 gh in
  a local-only repository.
- One IDENTITY case over an independent literal list of foreign worlds (not the code's own set): for each, at the
  limit, the answer is deny. This is the class case; the rows above are its named members.
- Controls: a linked worktree of home outside home's directory is HOME (precise read, reservation written); the
  override admits a foreign start at the limit and writes nothing; `gh -R <home>` from a foreign directory is read
  as home.

**Mutations that must die:**

| Mutation | Dies by |
|---|---|
| the foreign branch of `_read_git` returns `[]` | every F1–F3, N1–N17 git case at the limit |
| the not-home answer of `_read_gh` returns `[]` | F4, N15, N18 at the limit |
| `_unread()` → `_doubt("push")` outside home | any below-limit case (reservation file changed) |
| `Home.holds` → `False` | the linked-worktree control |
| `Home.names` → `None` | the `gh -R <home>` control |
| re-adding any `raise` on the foreign path | F5 below the limit |

Editing notes: manifest entries anchored in the deleted code (`scripts/mutations/ci-capacity.json`, the entries
quoting `ctx.home.reaches`, `raise UnknownDestination(`, `_repo_key(u) == self.repo`, `return not
ctx.home.reaches(cwd, None), None`) go with it, so this is a two-file edit and the pinned mutation count changes.
Run the all-manifest anchor resolve after.

**Size.** A net deletion: about 130 lines of reader and their cases leave; about 20 cases arrive. [I, estimate]

---

## Stop condition

The class is closed when BOTH hold:

1. **Structural:** between `_parsed_starts` and `decide` no function reads a remote URL, a configuration key, or a
   destination environment variable in order to return no start. Observable: outside `Home.of`/`Home.names`, the
   words `remote.`, `pushurl`, `insteadof`, `GH_REPO`, `GIT_DIR` do not occur in the reading path.
2. **Behavioural (the falsifier):** a generated set of foreign worlds (random configuration keys, environment
   prefixes, URL forms, legacy files, in a directory home does not hold) run through the hook at the limit yields
   deny for every one. **A single silent answer at the limit for a spelled start outside home reopens the class.**
   A single deny below the limit does too.

If a later round finds a hole in the POSITIVE half (a start in home read as not home), that is not this class: it
falls to `unread` and is still counted.

---

## What this component decided that is not written down

1. **A third proof.** "A start in another repository starts nothing here" was added as a silent exit; the plan's
   proof list has two entries. This is the root of the thrash.
2. **"The gate guards the remote, not the checkout."** Stated only in a round document and a docstring; the plan's
   *Bounds* says the opposite about another clone.
3. **A deny below the limit exists** (deny-as-unknown). The plan has no such answer for a spelled start.
4. **The hook's own environment stands for the Bash shell's.** `GH_REPO` and `GIT_*` are read from the hook
   process; a variable exported inside the command, or by a sourced file, is invisible. Under option A this stops
   mattering; it should still be one sentence in *Bounds*.
5. **The override is the agent's exit for unrelated work.** True today for every `unread` command; never said.

Under option A, 1–3 cease to exist and 4–5 become one *Bounds* sentence each.

---

## Verification — what this review ran, and what it did NOT

- RAN: 68 cases × 3 designs × 2 capacities through the real `--hook` code path of `2959fef4` with a fake runner
  and a fake `gh`; git's own resolution (`ls-remote --get-url`) for each hole's truth; the corpus extraction and
  the CURRENT-versus-A differential over 5,801 commands.
- A and P-local ran as monkeypatched PROTOTYPES of `_read_git`/`_read_gh`, not as built code. The fold's own cases
  are the proof for the built reader.
- NOT RUN: the script's `--self-test`, the mutation sweep, and any gate, against a changed tree (nothing in the
  tree was changed). The inventory's last row (system and XDG configuration, ssh configuration, credential and
  remote helpers, gh's host file and aliases) is from the manuals, not measured.
- The corpus is ONE owner's history of ONE project. It bounds this project's cost; it says nothing about a
  project whose agents routinely push to several repositories.
- Scratch sources (not in the repository): `p6rt-src/` (`world.sh`, `proto.py`, `probe.py`, `cases.json`,
  `mine.py`, `classify.py`, `diffcorpus.py`) in the session scratchpad.
