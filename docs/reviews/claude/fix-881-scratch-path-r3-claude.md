Reviewed head: 14897bce930caf43650fce5f9cdef3352de2f600

# backlog #881 (`fix-881-scratch-path`) — review round 3, Claude half

Base `21cc64a0`; round 2's fold is `fa90fe4f..14897bce`. Mandate: try to REFUTE the fold. Scratch work was done in
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r881r3/` (a `git archive HEAD` copy for the mutants).

## What was run

| Check | Result |
|---|---|
| `python3 scripts/check-stalled-work.py --self-test` | 336/336, rc 0 |
| `/usr/local/bin/python3.12 scripts/check-stalled-work.py --self-test` | 336/336, rc 0 |
| `python3 scripts/check-sweep-growth.py --base 21cc64a0` | OK, growth 122.7 s within the 123 s allowance, rc 0 |
| `python3 scripts/check-reference-namespace.py --base 21cc64a0` | OK, rc 0 |
| `python3 scripts/check-docs.py` | OK, rc 0 |
| `python3 scripts/check-ratchet-contract.py` | OK, rc 0 |
| `python3 scripts/check-selftest-counts.py --only scripts/check-stalled-work.py` | verified, rc 0 |
| every edit anchor in `scripts/mutations/check-stalled-work.json` occurs exactly once | 219 mutations, 222 edits, 0 off-count |
| the new mutation, applied by hand on a copy | rc 1, `335 passed, 1 FAILED`, the one failing case is exactly the named r2 case |
| `resolve_scratch` driven with built inputs (unset, "", relative, not a directory, " ", `--scratch` set, no `--hook`) | table under R3-CL-M1 |
| the harness: Claude Code 2.1.336's binary (`~/.local/share/claude/versions/2.1.336`), read with `mmap` + `re` | `Lqa`, `$H`, `bbi`, `BC`, `Oa` quoted under R3-CL-M1 |
| three unpinned variants of the new line, applied on the copy | 1 killed, 2 survive (R3-CL-L1) |

## Findings

### R3-CL-M1 (MEDIUM) — the harness does NOT read `CLAUDE_CODE_SCRATCHPAD_DIR` as given; the hook does, so the fold's "nothing is guessed" is false and a rejected override that is a directory hides the real scratchpad silently

Caused by round 2's fold. `scripts/check-stalled-work.py:1529-1530`:

```python
    if a.hook and scratch is None and os.environ.get("CLAUDE_CODE_SCRATCHPAD_DIR", ""):  # backlog #881 r2 R2-CX-M1
        return Path(os.environ["CLAUDE_CODE_SCRATCHPAD_DIR"])
```

and its docstring (`:1525-1527`) calls that value "the harness's explicit path, so nothing is guessed". The installed
harness (2.1.336) honours the variable only under six conditions, and otherwise falls through to the derived path:

```js
bbi=".artifact-work";function Lqa(){let e=s.CLAUDE_CODE_SCRATCHPAD_DIR;return e&&$H()&&m(e)&&d(e)===e&&!e.endsWith(i)&&a(e)===bbi&&!vSt(e)?e:void 0}
function $H(){let e=t();return(e.entrypoint==="local-agent"||e.entrypoint==="local_agent")&&!e.childSession}
function BC(e=W()){ ... h=Lqa()??(Ao()===null?null:Oa(e,se(bH(),e,Ltt))) ... }
```

So the harness uses the override only when the session's entrypoint is `local-agent` and it is not a child session,
the value is absolute (`m`), already normalised (`d(e)===e`), has no trailing separator, its last component is
`.artifact-work`, and `vSt` rejects it. In every other case, including every ordinary CLI session like this machine's,
`Lqa()` is `undefined` and the harness uses `Oa`'s derived path, the one `pick_scratch` models. The hook skips all
six conditions. Driving `resolve_scratch` (`CLAUDE_CODE_TMPDIR=/T`, `CLAUDE_PROJECT_DIR=/p/q`, session `S`):

| `CLAUDE_CODE_SCRATCHPAD_DIR` | flags | hook reads | harness 2.1.336 uses |
|---|---|---|---|
| unset | `--hook` | `/T/claude-501/s/751394550461/scratchpad` | the same (derived) |
| `""` | `--hook` | the same derived path | the same |
| `rel/scratchpad` | `--hook` | `rel/scratchpad` (relative to the hook's cwd) | derived (`m` fails) |
| `/nonexist/x` | `--hook` | `/nonexist/x` → NOT CHECKED note | derived (basename is not `.artifact-work`) |
| `/tmp` | `--hook` | `/tmp`, a real directory, no note | derived |
| `" "` | `--hook` | `" "` (relative) | derived |
| `/ov` | `--hook --scratch /given` | `/given` | n/a |
| `/ov` | no `--hook` | `None` | n/a |

Empty vs unset, `--scratch` winning and the non-hook path all behave as the brief says. The failure is the
rejected-but-set case. A realistic route: `$H()` excludes child sessions, but a child of a `local-agent` session
inherits the parent's environment, `.artifact-work` directory included. There the harness uses the child's derived
scratchpad and the hook reads the parent's existing `.artifact-work`. The child's unfolded halves are then never read,
and because the directory exists, no NOT CHECKED note appears. That is the silent shape R2-CX-M1 was raised to remove,
now reachable through the fix. A non-directory value fails loud (the NOT CHECKED note), so only a value that is a
directory is silent. The backlog #881 row (`docs/backlog.md:859`, "a non-empty `CLAUDE_CODE_SCRATCHPAD_DIR` is read
as given, before any guess") is true of the code. It does not say that the harness may ignore the value.

Show it: the binary quote is from
`python3 -c 'import mmap,re; m=mmap.mmap(open("/Users/kujinlee/.local/share/claude/versions/2.1.336","rb").fileno(),0,access=mmap.ACCESS_READ); print(m[m.find(b"bbi=\".artifact-work\""):][:300])'`.
The table comes from importing the script (registered in `sys.modules`) and calling `resolve_scratch` with
`parse(["--hook"])`.

Fix, smallest first: (a) accept the override only when the checks a hook can make all hold, i.e. absolute,
`os.path.normpath(v) == v`, no trailing separator, basename `.artifact-work`. Otherwise derive as before and emit a
note that the override was ignored, the way the harness ignores it. (b) Also scope the bound: the entrypoint and
child-session conditions are not visible to the hook (is `CLAUDE_CODE_ENTRYPOINT` in its environment? unverified), so
write that bound into the docstring and the backlog row. Add a case for a set but rejected override, e.g. an existing
directory not named `.artifact-work`, asserting that the derived scratchpad is read.

### R3-CL-L1 (LOW) — two conjuncts of the new line are pinned by no case: `--scratch` over the override, and `--hook` only

Caused by round 2's fold (the line is new). I applied each variant to the copy and ran `--self-test`:

| variant of `:1529` | result |
|---|---|
| `"CLAUDE_CODE_SCRATCHPAD_DIR" in os.environ` (an empty value counts as set) | killed: 3 cases fail (`--hook derives the session scratchpad…`, `hook_output derives…`, `⭐ #881 --hook reads a SHORT-layout…`) |
| drop `scratch is None` (the override beats `--scratch`) | survives, 336/336 |
| drop `a.hook and scratch is None` (the override applies with no `--hook`, and beats `--scratch`) | survives, 336/336 |

The docstring's order (`--scratch`, else under `--hook` the override) is therefore unwitnessed on both points. It
does no harm today, because the code is right, but a refactor could break it without any case failing. Fix: one case
that sets the override AND `--scratch`, and one that sets the override without `--hook`, each asserting the path
that was read. Each case would kill one of the two surviving variants.

### R3-CL-L2 (LOW) — `pick_scratch`'s new bound describes a miss the code cannot produce

Caused by round 2's fold (the bound was rewritten), and the backlog row repeats it. `scripts/check-stalled-work.py:1015-1018`:
"so if a short-layout directory nevertheless exists for the session, the hook reads THAT one, reports nothing about
the project-slug one, and can miss unfolded reviews there with no NOT CHECKED note". `pick_scratch` returns
`legacy if exists(legacy) else short`, with `exists = os.path.lexists` (`:1539-1540`). An unfolded review in the
project-slug directory means that directory exists, so it is the one read. I built both directories, with a review
in the project-slug one: `pick_scratch` → `legacy`. The short path is read only when nothing is at the project-slug
path, and then there is nothing there to miss. The real divergence when the short mode is off is the opposite: the
hook may READ stale halves in a short directory that the harness no longer uses (extra lines, not a silent miss),
until the harness creates the project-slug directory. `Oa`'s other unmodelled branches (`it(e)===null`, the short
path's parent being "other", `Vu()`) also return the legacy path and fall in the same place. The bound overstates the
risk rather than hiding one, hence LOW. Fix: say "may report halves from a short directory the harness does not use;
it cannot miss halves in the project-slug directory, because any file there makes it the one read".

## Question 3 — does `hook_env`'s `CLAUDE_CODE_SCRATCHPAD_DIR=""` hide a regression?

No. It is the setting that KILLS the empty-counts-as-set variant above: 3 existing hook cases fail under it. Without
it, an ambient override in CI or on a developer's shell would decide those cases. The new case sets the variable
explicitly through `os.environ.update(hook_env, …)` and restores `saved` in a `finally`. The mutation manifest's
expectation (only the named r2 case) matches the hand run exactly.

VERDICT: NOT CONVERGED
