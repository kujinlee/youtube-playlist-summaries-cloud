Reviewed head: a67db317dd9f1abe1f801a05bd74d50a52c1482d

# Round 3 — `build-811-t3` — Claude half (adversarial)

Subject: `git diff 29e8e09a a67db317`. That is d1664fa2, the independent-build probes, and a67db317, the r2 fold
`_sends_home`. a67db317 amends 42988fe1. `git diff 42988fe1 a67db317` changes only 3 docstring lines in
`scripts/ci-capacity.py` (~line 26), which now cite hooks, credential helpers and `core.sshCommand` as plan P20's
not-seen class. The probes below ran on 42988fe1, whose code and cases are identical. The self-test was re-run on
a67db317: rc 0, 486/486. The docstring still says a cd is trusted "(only in a chain joined by `&&`)". R3-CL-B2
shows that this claim is not yet true of the code.
Every measurement below ran with real git 2.49 against local bare repositories in a scratch directory outside the
worktree. There were no GitHub or network calls. The one listener was a local loopback proxy that answered 404.

## Findings

### R3-CL-B1 — BLOCKER — the r2 fold made the cd-rule cases pass for an ambient reason, and two manifest mutations now survive

- **Where:** `scripts/ci-capacity.py:1718-1719` (the rule). `scripts/ci-capacity.py:2563` (the fixture's `w2` has no
  `origin`). `scripts/ci-capacity.py:2882` (the `dup` cases fifth, tenth and eleventh).
  `scripts/mutations/ci-capacity.json` (entries "a cd followed by ; or || still moves the directory" and "only the
  cd's own separator is read, not the rest of the chain").
- **Evidence:** I applied each mutation exactly as its manifest entry spells it to a scratch copy of HEAD:
  - `if moved and s.sep != "&&": cwd = None` → `if False:` gives **486/486 passed, rc 0**.
  - `moved = moved or _cd(s)` → `moved = _cd(s)` gives **486/486 passed, rc 0**.
  - The same first mutation on d1664fa2 gives 462/465: fifth, tenth and eleventh FAIL with `got [True, False]`.

  The cause: these cases `cd ../w2`, and `w2` is the clone whose `origin` was removed for row 15. Since 42988fe1,
  `_sends_home` cannot read origin's push URL there, so `replaces` is empty whatever the cd rule says. The cases
  cannot fail, and the mutation sweep should go red on the two entries above. A hand break of my own,
  `s.sep != "&&"` → `s.sep not in ("&&", ";")`, also passed 486/486.
- **fix_induced:** yes (42988fe1).
- **Fix:** point these cases at a clone that HAS a home origin and checks out a different branch than `w`. The fold
  already builds `wx`; give it the queried `origin` and check out `feat` while `w` is on another branch, or add a
  `w3` like that. Assert on `replaces` and `branch`, not only on `counts`. Then re-run the two mutations and confirm
  each goes red.

### R3-CL-B2 — BLOCKER — a `cd` reached through `|` or `||` is trusted, so the gate replaces one branch's run while git pushes another

- **Where:** `scripts/ci-capacity.py:1718-1719`. Only the cd's OWN separator and the separators after it are read.
  The operator BEFORE the cd is never read.
- **Evidence:** in the fixture, `w` is on `other`, `w2` (a clone of the same origin) is on `feat`, both branches have
  PRs, and runs 11 (feat) and 12 (other) are in flight. The command starts in `w`:

  | command | classify | bash (dry-run push, same tree) |
  |---|---|---|
  | `echo \| cd ../w2 && git push origin HEAD` | `push feat, replaces [11]` | `HEAD:refs/heads/other`, pwd stays `w` |
  | `true \|\| cd ../w2 && git push origin HEAD` | `push feat, replaces [11]` | `HEAD:refs/heads/other`, pwd stays `w` |
  | `echo x \| cd ../w2 && git push origin feat` | `push feat, sha of w2's feat, replaces [11]` | pushes `w`'s `feat` (645c768…, not w2's 4731ebf…) |

  A `cd` at the end of a pipeline runs in a subshell. A `cd` after `||` is skipped when the left side succeeds, and
  the `&&` that follows still runs. In the first two rows, run 11 is subtracted while git pushes `other`, which
  starts a new run for PR 6 and keeps run 12. This is the input the brief asked for: a non-empty `replaces` while
  git updates a different branch. Not fix-induced: 29e8e09a returns the same answers. But d1664fa2 claimed this
  class ("a cd is trusted only in an `&&` chain") and closed only half of it.
- **fix_induced:** no. It is an incomplete fix of the class in d1664fa2.
- **Fix:** in `_starts`, keep the previous segment's `sep`. A `cd` segment whose previous separator is `|`, `|&` or
  `||` sets `cwd = None`, and so does a `cd` that is not at pipeline depth 0. Add the three rows above as cases, in a
  fixture where the two clones' HEADs differ (see R3-CL-B1).

### R3-CL-H1 — High — `_repo_key` takes a host from after `#`, `?` or `\`, where git connects to the host before it

- **Where:** `scripts/ci-capacity.py:1205-1206`. The userinfo class `(?:[^@/]+@)?` admits `#`, `?` and `\`.
- **Evidence:** `_repo_key` maps `https://evil.com#@github.com/owner/repo`, `https://evil.com?@github.com/owner/repo`,
  `https://evil.com\@github.com/owner/repo` and `ssh://evil.com#@github.com/owner/repo` all to
  `github.com/owner/repo`, which EQUALS home. I ran `git ls-remote` through a loopback proxy:
  - `http://evil.example#@github.com/owner/repo` → the proxy saw `GET http://evil.example/`, `Host: evil.example`.
  - `http://evil.example?@github.com/owner/repo` → `Host: evil.example`.
  - (`\@` → `Host: github.com`, so that form is consistent.)

  So a `remote.origin.pushurl` of the first two forms gives a non-empty `replaces` while git pushes to another host.
  Rated High rather than BLOCKER because no tool writes such a URL; it must be typed by hand. By the brief's
  letter it is an input where the gate replaces a run it should count. The coordinator may raise it.
  `https://github.com:8443/...` also equals home, but a push to that port fails, so nothing updates.
- **fix_induced:** yes (42988fe1).
- **Fix:** make the URL grammar strict. Userinfo is `[A-Za-z0-9._~%!$&'()*+,;=:-]+@`, with no `#`, `?`, `\`, `/` or
  `@`. The host is `[A-Za-z0-9.-]+`. Any URL that fails the strict grammar is "as printed", which never equals
  home. Add the two proxy-confirmed forms as cases that replace nothing.

### R3-CL-M1 — Medium — `cd <relative>` ignores CDPATH

- **Where:** `scripts/ci-capacity.py:1747`.
- **Evidence:** I created `here/sub` and `alt/sub`, then from `here` ran `CDPATH=alt bash -c 'cd sub && pwd'`. It
  printed `…/alt/sub`. `_next_cwd` joins against the starting directory and gives `here/sub`. When both
  directories are clones (as in R3-CL-B2), the same wrong-branch replacement follows. Claude Code's shell sources
  the user's profile, so a CDPATH set there need not be in the hook's environment. An `os.environ` check is
  therefore not enough. I rate it Medium because it depends on the user's shell configuration. It is not
  fix-induced.
- **fix_induced:** no.
- **Fix:** trust a `cd` argument only when it starts with `/`, `./` or `../`, or is exactly `.` or `..`. Bash never
  consults CDPATH for those. Any other argument sets `cwd = None`.

### R3-CL-L1 — Low — nothing binds `ctx.start` to the directory where `gh` runs

- **Where:** `scripts/ci-capacity.py:1220` (`_home` reads `ctx.start`) and `scripts/ci-capacity.py:217-229`
  (`deadline_run` starts `gh` with no `cwd`, so it runs in the process's directory).
- **Evidence:** `_home` assumes `gh` resolves its repository in classify's `cwd`. In Task 3, `gh` runs in the gate
  process's own directory. These are the same only if the future hook passes its own cwd as classify's. Task 3
  has no caller yet, so this cannot be measured now. It is a lead for the hook task.
- **fix_induced:** yes (42988fe1).
- **Fix:** have the hook pass the directory it runs `gh` in as `start`, or run `gh` with `cwd=start`. Add one case
  in which the two differ.

## Probes that found nothing

- **URL forms:** `ssh://git@github.com:22/o/r.git`, `git@github.com:O/R`, a trailing `/` or `.git/`,
  `http` vs `https`, `user:tok@` credentials, `git://` and scp-like forms all give one key. `www.github.com`,
  `gitlab.com`, `file://`, local paths, `//` and `/./` paths, and two-line answers all differ from home. A
  two-line `--all` answer cannot fullmatch to a one-URL key, because the newline is kept in `path`.
- **gh resolution:** `gh-resolved` set to `owner/repo` (not `base`) on origin is refused, as is gh-resolved on two
  remotes. An empty GH_REPO is treated as unset, which matches gh.
- **Directory forms:** `-C` chains, `cd .. && cd w2`, `cd x || true && push` (now doubt), and `cd x & push` (doubt)
  all behave. `--git-dir`, `--work-tree` and assignment prefixes were already doubt.
- **Same directory and environment:** `_sends_home` reads where the push resolves (`git -C cwd`) and under the gate's
  environment. That is the same environment only modulo R3-CL-M1's profile point.
- **The three clauses the fold called unobservable:**
  - `ctx.start is None`: start=None forces every push cwd to None, so `_read_push` returns doubt first. Unreachable.
  - `rc == 0` in `_home`: a failed `get-url` prints nothing, and `_repo_key("")` is None. Equivalent.
  - `rc != 0` in `_sends_home`: an empty answer has key None, which never equals a non-None home. Equivalent.
  - All three are confirmed equivalent.
- **The 20 new manifest entries** (5 from d1664fa2, 15 from the fold): all target production code. 18 name a case
  that kills them, judged by inspection plus my runs. The two in R3-CL-B1 do not.
- **Hand breaks** (scratch copies outside the repository):
  - Drop the GH_REPO check → rc 1, the GH_REPO case FAILS.
  - Drop `.lower()` in `_repo_key` → rc 1, the URL-form cases FAIL.
  - Let `;` keep a cd → rc 0, **survives** (R3-CL-B1).

## Commands

| Command | rc |
|---|---:|
| `python3 scripts/ci-capacity.py --self-test` (HEAD) | 0 (486/486) |
| `python3 scripts/check-plan-code.py --self-test` | 1 (602/605). The 3 FAILs are `node_modules/typescript` and `node_modules/markdown-it` missing from this review worktree (HARNESS_TREE), an environment gap unrelated to the subject |
| mutation "a cd followed by ; or \|\| still moves the directory", on HEAD | 0 (survives) |
| mutation "only the cd's own separator is read", on HEAD | 0 (survives) |
| the first of those mutations on d1664fa2 | 1 (killed, 462/465) |
| hand break 1: GH_REPO check removed | 1 |
| hand break 2: `;` keeps a cd | 0 (survives) |
| hand break 3: `.lower()` removed | 1 |
| bash dry-run pushes for R3-CL-B2 (local bare origin) | 0 |
| loopback-proxy `git ls-remote` for R3-CL-H1 | 128 (expected 404; the request line is the evidence) |

## NOT RUN

- The full mutation sweep (`check-plan-code.py --mutate`), and `--only scripts/ci-capacity.py`. Only the two
  entries above were applied by hand.
- `check-plan-code.py --self-test` in a tree that has `node_modules`, so its 3 failures are unverified against a
  full tree.
- The real `gh` resolution (`gh repo view` and the like). It needs the network and was replaced by reading gh's
  documented order.
- SSH host aliases (out of scope per the brief), and the `GH_HOST` environment variable.

VERDICT: NOT CONVERGED
