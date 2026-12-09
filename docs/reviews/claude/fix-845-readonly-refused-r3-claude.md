Reviewed head: cca2db44828fc4ee0d2818e535ddbc0987026bf8

# backlog #845 (CI capacity hook refuses read-only commands): round 3, Claude half

Branch `fix-845-readonly-refused`, base `2734ac8d`, head `cca2db44`. The mandate was to REFUTE that the branch is
correct. In particular, I tried to refute the coordinator's regrade of R2-CX-B1 (BLOCKER→LOW) and to find a
command that base counts and head admits ([]) which can start CI.

Verdict line (the recorder reads the last line): CONVERGED. No BLOCKER, HIGH or MEDIUM; four LOW findings.

## Method

- I loaded both versions of `scripts/ci-capacity.py` with importlib from copies in the scratchpad: `base_cc.py`
  (from `git show 2734ac8d:…`) and `head_cc.py`. Each ran `classify(c, None, [], [], run, resolve=False)`.
- **Differential fuzz:** 15,960 generated commands. The generator combined assignments ahead of a command,
  `$()`/backtick/`${}` expansions, `git -c`, `git --exec-path`, `git -C`, aliases, `fetch --upload-pack`,
  `ext::` and `file://` URLs, redirects (`>`, `>>`, `2>`, `>/dev/fd/3`, `exec 3>`), subshells, `coproc`,
  heredocs (quoted and unquoted, `cat` and interpreter), `&&`, `||`, `|`, `|&` and `;`. Each was placed around a
  `gh pr view 7` / `gh run list` proof.
  - Head raised on no command.
  - 5,798 commands count at base and are [] at head. I bucketed every one of them. Each is a trigger-free git read
    from the allow-list (`log/show/diff/status/rev-parse/fetch` with listed options), or an inert/data-proof command
    (`echo cat grep awk ls cd date test`, wrappers, a quoted `cat` heredoc, `cat <(echo …)`) beside a proof.
- **Dangerous variants that all still COUNT at head:**
  - pipes and writes: `| sh`, `| bash`, `xargs sh`, `> x.sh`, `tee x.sh`, `>> ~/.bashrc`, `2>x.sh`,
    `>/dev/fd/3`, `exec 3>`;
  - awk: `system(`, a `|` or `>` inside the program, `"cmd" | getline`, `awk --`;
  - shell forms: `( … )`, `(sh)`, `exec sh`, `coproc`, `|&`, `command -v`;
  - heredocs: `$(…)` in an unquoted `cat` heredoc, `python3 heredoc | sh`, `python3 heredoc > x.sh`;
  - gh: `git status; gh workflow run x` (a dispatch), `git status && gh pr view 7 | sh`.
- **Probes on the r2 wording** (`p2.txt`):
  - A quoted `cat` heredoc whose body names `gh pr view $N` or `$0` is still `['unread']` at head. This is the
    fail-safe refusal the r2 row wording now states (R2-CX-L1), and it is correct.
  - `python3 - <<'EOF'` with `os.system("$(gh workflow run x)")` is [] at head and `['unread']` at base. This is the
    quoted-delimiter interpreter skip. The plain `os.system("gh workflow run x")` form was ALREADY [] at base, so the
    skip adds no capability the §5.4 interpreter-body bound did not already cover.
- **Empirical git checks** in a scratch repo:
  - `git log --author -- --output=X` and `git log --since --` fail with `fatal: Option '--author' requires a value`,
    rc 128, and write no file.
  - With macOS BWK awk 20200816, `awk '{print}' -f evil.awk` treats `-f` as an INPUT file ("can't open file -f").

## The regrade of R2-CX-B1: an attempt to refute it

The claim to refute: head admits a command whose extra segment can do something the bare forms admitted at base
could not.

1. **A git read must be trigger-free.** `_rule_holds` returns `not has_trigger(s.text) and (_inert(…) or
   _git_read(…)) or _data(s)`. `classify` returns [] early on trigger-free text, so every git-read segment head
   admits is, by itself, a command base also classifies []. The new r2 case pins exactly this for `git status`,
   `git status --short` and `git diff`.
2. **Can the extra segment change what the `gh` proof reads?** `_git_read` allows no `-C`, `-c`, `--git-dir`,
   `--exec-path`, `--work-tree`, alias or env assignment (`_assigns_ahead` refuses the whole command). A fetch
   operand cannot hold `:`, so there is no refspec into another ref namespace, no `ext::` and no URL. `fetch`
   updates remote-tracking refs and objects only. The proof is `gh`, and it reads REMOTE state (PRs, runs), not
   the local refs.
3. **Can the segment run a program the COMMAND names?** The adversarial forms all still count: `--upload-pack`,
   `-c core.fsmonitor=…`, `-c diff.external=…`, `--exec-path`, `--ext-diff`, `--textconv`, `--output`. The only
   programs reachable are named by repository configuration or planted earlier: fsmonitor, a diff/textconv
   driver, `reference-transaction` on fetch, `post-index-change` on status/diff, or an earlier `PATH` entry.
   Those are equally reachable by the bare `git status` that base already admits. That is the stated bound.
4. **Can it write outside `.git`?** Not through any option the allow-list admits. A hook or driver can, but that is
   item 3's bound again.

I could not refute the regrade, so I agree with LOW. Head's extra admitted segments reach nothing the bare forms
at base did not; the danger lives in configuration, which neither version can see.

## Findings

- **R3-CL-L1: the r2 bound case's name claims more than it asserts.** The case "backlog #845 r2 bound: a bare git
  read holds no trigger and classifies [] (a configured program is out of reach)" asserts only
  `(has_trigger(c), cl(c)) == (False, [])`. The parenthetical "a configured program is out of reach" is a bound
  (something the classifier CANNOT see), and no assertion witnesses it. Fix: drop the parenthetical from the name,
  or reword it as "(the bound: …)", so the name says only what the case asserts.
- **R3-CL-L2: no manifest mutation targets the r2 bound case.** The property holds through `classify`'s early
  return. My ad-hoc mutant (`has_trigger` returns True for text starting `git status`) turns the case red, so the
  case CAN fail. But nothing in `scripts/mutations/ci-capacity.json` proves that on each sweep. Filing it is
  enough; a mutation is optional.
- **R3-CL-L3: the awk `-f` behaviour after the program is measured on BWK awk only.** `awk '{print}' -f evil.awk;
  gh pr view 7` is [] at head. macOS awk treats the trailing `-f` as an input file, so it is safe here. gawk is
  not installed, so its behaviour is UNMEASURED. POSIX says options come before the program, so gawk should agree,
  but this is not measured. The awk comment says "nothing its TEXT names", which is true of what `_awk_inert`
  checks but silent on this argv form. Fix if you want certainty: refuse an `-f`/`--file` word anywhere in an
  awk segment.
- **R3-CL-L4: an unchanged comment's wording is narrower than the r2 bound.** `_git_read`'s older comment still
  says these subcommands "write nothing outside `.git` (fetch: its refs and objects; status: the index)". That is
  true of git itself, but a hook can write anywhere. The r2 BOUND comment directly beside it covers this ("a hook").
  A reader of the first sentence alone could miss it. Fix: add "git itself" to the first sentence.

None of these four changes what the classifier admits.

## Can each new case fail? Hand-applied mutants

Each mutant was applied to a COPY (`r845cl3/tree/scripts/ci-capacity.py`), then I ran `--self-test --part t3b`
and restored the copy. A `cmp` against the worktree confirmed the restore after each batch.

| Mutant | Source | Expected case(s) | Result |
|---|---|---|---|
| `b845 r1 -- does not end a git read's options` | manifest | r1 (second command) | RED, 292/293 |
| `b845 r1 a fetch operand may be any word` | manifest | r1 negative 13th, 14th | both RED, 290/293 |
| `b845 awk system() is not a run` | manifest | negative 10th, 25th | both RED, 290/293 |
| `b845 the data proof does not hold the whole-command rule` | manifest | (third), (fifth) | both RED, 289/293 |
| `has_trigger` treats bare `git status` as a trigger | ad hoc | r2 bound case | RED, 290/293 |
| fetch allow-list admits `--upload-pack` | ad hoc | r1 negative 12th | RED, 291/293 |
| `_git_read` strips a leading `-c k=v` | ad hoc | r1 negative 10th | RED, 291/293 |

Clean baseline for the same part: 293/293.

**Manifest integrity:**

- 405 mutations (380 at base, 25 new), and every edit anchor occurs exactly once in the head file.
- I collected case names by running every `--part`: 896 relay lines, 896 distinct names.
- All 405 mutations' `expect` entries name an existing case; 0 name no case.

## Gates on the head (`cca2db44`, clean worktree)

| Gate | Result |
|---|---|
| `ci-capacity.py --self-test` | **896/896 passed**, rc 0. The declared count "896 cases" matches |
| `check-sweep-growth.py --base 2734ac8d` | OK: growth 2,875.0 s, covered by the 2875 s allowance (1 row), rc 0 |
| `check-reference-namespace.py --base 2734ac8d` | OK: no bare `#N` in 15 surfaces, rc 0 |
| `check-docs.py` | Documentation integrity OK, rc 0 |
| `check-ratchet-contract.py` | ratchet contract OK (73 guards), rc 0 |
| `gen-backlog-page.py --self-test` | 253/253 passed, rc 0 |
| manifest: anchors exactly once / expects name a case | 405/405 / 0 missing |

Scratch evidence: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r845cl3/` (`diff.py`,
`diff.out`, `probe.py`, `p2.txt`, `mutrun.py`, `adhoc.json`, `selftest.out`, `allparts.out`, `names.jsonl`).

VERDICT: CONVERGED
