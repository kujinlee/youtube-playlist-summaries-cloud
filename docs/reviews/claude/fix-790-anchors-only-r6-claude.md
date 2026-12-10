Reviewed head: a5e558c2ad1724bd54946f280ab51e2a071e964e

# Round 6 — `fix-790-anchors-only` — Claude half (adversarial), the branch as it would merge

**Subject:** `git diff origin/master...HEAD`, mainly the final `.githooks/pre-push` and `anchors_ci_problems`. Only
review documents changed since `a7c63217`.

**Result:** claims 1 and 2 are refuted, each by a narrow input. Claim 3 held. Claim 4 fails where it rests on 1 and 2.
Every ordinary push I tried was judged correctly.

| Finding | Severity | BLOCKER | In one line |
|---|---|---|---|
| CL6-M1 | MEDIUM | yes | a relative `--work-tree` from a subdirectory makes the hook read another tree: one push passes unbound, correct ones are refused |
| CL6-M2 | MEDIUM | yes, by js-yaml; GitHub's parser not tested | W-1 can be mere text inside an earlier step's quoted string, and the reader returns `[]` |
| CL6-L1 | LOW | yes by the literal wording; same kind as the declined CL4-L1 | a correct push that spells `--git-dir` or `--work-tree` in another letter case is refused |
| CL6-L2 | LOW | no | U+2028 and U+0085 are line breaks to libyaml but not to the reader or js-yaml |

## Findings

### CL6-M1 — MEDIUM — BLOCKER: yes

**Where:** `.githooks/pre-push:44` (`top=$(git rev-parse --show-toplevel)`), and the reason given at line 22.

**What is wrong:** when the push starts inside the work tree, git moves to the top before it runs the hook, but it
passes a relative `GIT_WORK_TREE` on unchanged. The hook then resolves that value from the new directory. With
`--work-tree=..` from a subdirectory, `--show-toplevel` inside the hook names the PARENT of the pushed tree. Recorded by
a probe in the hook: `pwd=T/good GIT_WORK_TREE=.. top=T`.

**Input 1, a push that passes with an unbound anchor** (`hook3.py`, W1 and W3):
- **World:** repository `P`, whose working tree resolves, and a nested tree `P/copy`, whose anchor is unbound. The
  unbound manifest was committed from `P/copy`, so the pushed commit carries it.
- **Command:** from `P/copy/scripts`, `git --git-dir=../../.git --work-tree=.. push …`. `git rev-parse --show-toplevel`
  with the same arguments and directory names `P/copy`.
- **Observed:** rc 0, the ref landed, "1 entries read under T/P". With `--work-tree=..` alone: the same.
- **Control (W2):** the same push with absolute paths is refused by the toplevel check.

**Input 2, correct pushes that are refused** (`hook2.py`, V1, V2 and V6): a clean checkout `good`, pushed from
`good/scripts` with `GIT_DIR=../.git GIT_WORK_TREE=..`, with the same values as flags, or with `--work-tree=..` alone.
- **Observed:** rc 1, "cannot tell which working tree … top T, whose own git dir is unresolved".
- **Controls:** an absolute `GIT_WORK_TREE`, a relative one from the top or from the parent, and a plain push from the
  subdirectory all land.

**Why MEDIUM:** input 1 is CL4-M1's a2 with a relative path, so it gets that finding's severity and its literal BLOCKER
reading. It needs an unusual command, and CI's W-1 step reads the commit and would catch it.

**Fix:** if the hook's physical directory is strictly inside `top`, git has already moved, so that directory is the
top. Before the two checks:

```bash
_cwd=$(pwd -P); _tp=$(cd "$top" 2>/dev/null && pwd -P) || _tp=""
case "$_cwd" in "${_tp:-/nonexistent}"/?*) top=$_cwd ;; esac
```

I ran this on a scratch copy of the hook (`hook3.py fixed`), together with CL6-L1's fix. All 12 pushes gave the wanted
result: W1–W3 refused, V1, V4 and V6–V8 landed, and CL4-M1's a1 and a2 and the other-checkout push were still refused.
The self-test was not run against that copy.

### CL6-M2 — MEDIUM — BLOCKER: yes, by the js-yaml comparison

**Where:** `scripts/check-plan-code.py:2514` and `:2530` (`anchors_ci_problems`). The docstring at `:2465` says it fails
closed on a continuation.

**What is wrong:** the reader finds W-1 by its lines and does not know whether an earlier quoted scalar is still open.
If it is, W-1 is text in that string and no such step exists. The closing quote gives this away only when it falls on a
line the reader assigns to W-1. On a comment-looking line, or on the next dash line, it is never compared.

**Input** (`ci2.py`, case A): the real `ci.yml` with one line added on each side of W-1.

```yaml
      - run: 'echo
      - name: check-plan-code anchors (every manifest)
        run: python3 scripts/check-plan-code.py --anchors
      # '
```

**Observed:**
- **Reader:** `[]`.
- **js-yaml 3.14.2:** loads the file. `verify` has 134 steps, and NONE runs `--anchors`. It emits the warning
  "deficient indentation".
- **libyaml (Ruby):** loads it, with no such step.
- **Same result:** case B (the string is a `name:`) and case C (the string closes on the next line, `- end"`).
- **Control G:** closing the quote on a line of W-1's own is reported UNREADABLE.

**What limits it:**
- **GitHub's own parser was not tested.** The string's lines are indented less than the YAML specification requires.
  js-yaml only warns, and a stricter parser would reject the whole workflow, so the run would not pass.
- **I found no version with conformant indentation.** Four attempts to hide W-1 in a `runs-on` or `timeout-minutes`
  string, and one at a deeper indent, were all reported.
- It is very unlikely to happen by accident.

It is a BLOCKER by the standard used for CL4-B1 (the reader says `[]`, js-yaml says the step does not run). It is
MEDIUM, not HIGH, because of the open question about GitHub's parser.

**Fix, not built:** report UNREADABLE when a structural line in `verify` before W-1 opens a quoted value and does not
close it on that line. Nested values (`env:`) need it as well as the step's own keys. No step's own key in the real
`verify` does this today (`diff3.py`); nested values were not counted. If GitHub is shown to reject such a file,
stating the bound is enough.

### CL6-L1 — LOW — BLOCKER: yes by the literal wording

**Where:** `.githooks/pre-push:54` and `:56`, the two string comparisons.

**Input** (`hook2.py`, V7 and V8, on this Mac's case-insensitive disk): for a clean checkout `T/good`,
`git --git-dir=T/GOOD/.git --work-tree=T/good push …`, and the same with the case changed on the tree instead.

**Observed:** both rc 1. V7 fails the git-dir check and V8 the toplevel check, although each pair of paths is one
directory. Plain pushes from a directory typed in another case land, as does `-C`.

**Why LOW:** it fails closed, prints both paths, and is fixed by typing the real case. CL4-L1, also a correct push
refused, was declined on those grounds.

**Fix:** compare with `-ef` (the same file) instead of `!=`. Run on the scratch copy above: both land.

### CL6-L2 — LOW — BLOCKER: no

**Where:** `scripts/check-plan-code.py:2474` (`ci_text.split("\n")`).

**Input** (`ci.py`, `LS-if` and `NEL-if`): `runs-on: ubuntu-latest # x<U+2028>    if: false`, and the same with U+0085.

**Observed:** the reader returns `[]`. js-yaml agrees with it: the text is a comment. libyaml breaks the line there and
reads `if: false` as a key of `verify`. Which one GitHub follows was not tested.

**Fix:** report a workflow containing U+0085, U+2028 or U+2029 as UNREADABLE.

## The four claims

1. **The hook — refuted** by CL6-M1 and CL6-L1. `hook.py` made 40 real pushes, and 38 gave the expected result; the
   other two are those findings. The 38 include the main checkout, subdirectories, linked worktrees, a worktree of a
   bare repository, a `.bare` layout, a separate git dir, a submodule, symlinks, shell aliases, `CDPATH`, and
   `core.worktree` given by `-c` or by environment.
2. **The CI reader — refuted** by CL6-M2. **X5-L1 is not worse than recorded:** a plain multi-line value cannot contain
   `key: value` (both parsers reject the file), so it can hide neither a setting nor W-1. A key of the job itself sits
   at indent 4, where every line is compared.
3. **`--anchors` against `--mutate` — held.** Both call `load_manifests` and `anchor_problems`. Over 400 generated
   worlds, 351 with anchor problems and 18 with manifest problems, `--anchors` printed every problem that
   `mutate_delivered` reported, and never returned 0 when it reported one.
4. **The stated bounds — accurate except in two places.** The hook's comment infers the pushed tree from
   `--show-toplevel`, which CL6-M1 breaks, and the reader's "fails closed" does not cover CL6-M2. The bounds on `on:`,
   earlier steps, bare repositories and the working tree match the code.

## Commands run

| Command | Result |
|---|---|
| `python3 scripts/check-plan-code.py --self-test` | 658/658 passed |
| `python3 scripts/check-plan-code.py --anchors .` | rc 0, 113 manifests, 8253 entries |
| `python3 scripts/check-sweep-growth.py` | rc 0, growth 414.1 s, allowance 417 s |
| `hook.py` | 40 pushes to a throwaway bare remote, 2 unexpected |
| `hook2.py`, `hook3.py`, `hook3.py fixed` | CL6-M1 and CL6-L1, their controls, and the fix on a copy |
| `ci.py`, `ci2.py` | the reader against js-yaml 3.14.2 and libyaml |
| `diff3.py` | `--anchors` against `mutate_delivered`, 400 worlds |

The scripts are in the session scratchpad, `f790-r6-claude/`. Each throwaway repository ran the hook through its own
`hooks/pre-push`, which execs the reviewed file. `ALLOW_PLAN_LEAK=1` was set, so the plan-leak half was not tested.

**Not checked:** GitHub's own YAML parser, any git but 2.49.0, Linux, the mutation slice for `check-plan-code.py`, and
whether CL6-M1 was caused by an earlier fix.

VERDICT: NOT CONVERGED
