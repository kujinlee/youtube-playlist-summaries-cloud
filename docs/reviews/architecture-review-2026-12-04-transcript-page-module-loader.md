# Architecture review (Phase 6) — the transcript page's `module-loader` component (side job `transcript-page`, PR 699)

Reviewed head: 8f38edbf4f3e6eb8b32409643c52d7211ab32dbc

Convened 2026-12-04 on THRASHING. Review round 5 found a BLOCKER caused by the CI fix `ee16c612`; review round 6
found two BLOCKERs caused by round 5's fold `4fb39f7c`. All three are in one component: `_transcript_module` and the
`"transcripts"` registration in `scripts/explainer-serve.py`. No code is changed by this review. `CONTEXT.md` and the
sixteen ADRs in `docs/adr/` were read; none decides how this server loads code, so none is reopened. Nothing under
`.claude/plans/` was read. Every probe input was synthetic; no transcript text was read.

> **Verdict: state the threat model; do not redesign the loader again.** Both round-6 BLOCKERs need an actor who can
> create or swap files inside `scripts/`. That actor can already rewrite `explainer-serve.py`, and the server's own
> plain imports already have both holes on master (measured, §1). "Code loaded from outside `scripts/`" is not a
> boundary this server has. The review briefs named it as a BLOCKER class with no actor attached, and the folds
> accepted that frame. **BLOCKERs under the stated threat model: none.** The loader at `4fb39f7c` stays as it is.

## 1. The threat model

### Who can place a symlink or a `.pyc` in `scripts/` or `scripts/__pycache__`

| Actor | Can write `scripts/`? | Evidence |
|---|---|---|
| The user, and any process running as the user (an agent, an editor, `git`) | Yes | `ls -ld scripts scripts/__pycache__`: both `drwxr-xr-x`, owned by the user |
| Another local account | No | same listing: no group or other write bit |
| A request to the server (a browser page, a local client on 127.0.0.1) | No route found | see below |
| The repository's own content (a merged PR) | Yes, and equally able to edit the server | `git ls-files -s scripts` shows no tracked symlink (mode 120000) today |

A request cannot write under `scripts/`. The handler's writes outside the self-test are the questions file under
`ROOT` (`explainer-serve.py:3248`), the record store (`:1778-1787`), the tree lock (`:2285`) and a page copy
(`:2346`). The transcript module writes only under `.cache/transcripts` (`transcript_browser.py:61`). Bound: this is
a search for write calls in two files, not a proof about every generator a Refresh press can run.

So the only actors who can stage either round-6 input are the user's own processes and the repository's own
content. Both can edit `scripts/explainer-serve.py` directly.

### What that actor can already do, measured

The server loads three sibling modules with plain imports, before any registration is read
(`explainer-serve.py:124-127`: `sys.path.insert(0, …)`, then `import ask_answerer`, `page_chrome`, `page_markup`).
Plain imports have no containment check at all. Probe script:
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/p6tp-probe.py`, run from the worktree root.

| Probe | Input | Result |
|---|---|---|
| 1 | a copy of the head's server in a temp `scripts/`, with `ask_answerer.py` a symlink to a file outside it | `rc=0 outside code ran=True` |
| 2 | a plain `import mod` with `scripts/__pycache__` a symlink to an outside directory holding a matching `.pyc` | `loaded='OUTSIDE bytecode'` |

Probe 1 is round 5's finding and probe 2 is round 6's second BLOCKER, both reproduced through code that is on master
and that no round has called a defect. `ask_answerer.py` is not new in this PR.

The page runner has the same race as round 6's first BLOCKER, and it is already ruled on. The Refresh handler checks
containment and then execs (`explainer-serve.py:3148`, then `REGEN_EXEC` below it), and the comment above it says:

> ⚠ ACCEPTED RESIDUAL: a swap in the instant between this check and the exec … is not caught. It is accepted:
> whoever can write scripts/ can already rewrite this server's own code, so the window grants nothing that access
> lacks. (`explainer-serve.py:3144-3146`; the same text is on master at `:2906-2908`.)

The runner is also a Python subprocess whose own imports use the bytecode cache, so round 6's second input reaches
it too.

### Plainly

**The briefs defined a BLOCKER broader than the system's boundary.** Round 5's review says so in its own words: "the
brief lists 'the registration loader able to import code from outside scripts/ (symlink …)' as a BLOCKER." That
sentence names an outcome and no actor. A reviewer told to refute it correctly takes the strongest actor available,
which is a same-user process. This is the same cause that
`docs/reviews/architecture-review-2026-11-08-regen-runner-threat-model.md` §5 recorded for the page runner: no
written threat model, so each round found the next swap.

The real boundary of this server is the REQUEST: nothing a client sends may choose what code runs or what file is
read. The registration holds that boundary. The name comes from a file in `scripts/`, never from a request, and it
must be a bare `.py` name (`explainer-serve.py:455-460`).

**In scope:** anything a request can cause; and accidents (a registration naming a file that is absent, a module
that fails to load, a name that is a directory).

**Out of scope, stated and not defended:** a process running as the user that creates, swaps or links paths under
`scripts/` or `scripts/__pycache__`, at any time.

Round 5's check stays, for one reason only: it gives the transcript module the same rule the runner has. It is not
a claim of race-freedom, and its docstring must stop reading like one.

## 2. Can a redesign remove the class?

Measured first: what `check-shipping-sets.py` does with each spelling (`python_loads`, probe 3 in the same script).

| Spelling in the server | Edges read | Unresolved |
|---|---|---|
| `try: import transcript_browser` / `except ModuleNotFoundError` | `scripts/transcript_browser.py` | none |
| `if importlib.util.find_spec(…): import transcript_browser` | `scripts/transcript_browser.py` | none |
| `importlib.import_module('transcript_browser')`, guarded | `scripts/transcript_browser.py` | none |
| `import_module` of a name read from the registration | no edge to the module | the load line |
| the head's form: `spec_from_file_location` of the registered path | no edge to the module | the load line |

The builder's claim is confirmed: a guarded import is an edge. That is by decision, not by oversight
(`check-shipping-sets.py:86-87`, "NO LOAD IS OPTIONAL"; `closure` at `:1104-1106`).

| Candidate | What it removes | What it costs | New surface |
|---|---|---|---|
| **(a)** guarded plain import, plus a declared optional form in the checker | the custom loader and all its cases | reverses a prior Phase 6 ruling: `optional_edges` is "retired and refused" (`check-shipping-sets.py:168-170`, refusal at `:866-868`) | a second way to ship a file that loads what the package omits, which is the gap that ruling closed |
| **(b)** run the module as the runner is run (a subprocess per request) | nothing: check-then-exec is the runner's accepted residual, and the child still reads the bytecode cache | the module's in-process state (its build lock, last error, its CSP and Origin answers) moves across a process boundary | a new argv and output protocol |
| **(c)** fd-relative open, no symlinks, compile from bytes | both round-6 inputs, for this ONE file | new low-level code, cases and mutations, with the mutation sweep already at its limit (`ee16c612` raised it 65 to 70 minutes with the fit naming 66) | a loader that claims containment while the server's own imports at `:124-127` have none; the next round finds those (the module's own sibling imports, `transcript_browser.py:738` and `:1093`, are in its self-test only) |
| **(d1)** keep the head's loader; write the threat model; record the round-6 inputs as out of scope | the CLASS OF FINDING, by removing the claim that produced it | one comment block and one docstring edit | none: no behaviour changes, so there is no fix for a next round to find a defect in |
| **(d2)** ship `transcript-browser` inside the `explain-wave-1` subset and import it plainly | the component itself | changes the subset the wave-1 spec declares (`docs/marketplace/components.json:726-739`); that moves a goal, so it is the owner's | the wave-1 package gains `scripts/vendor/marked.min.js` |

Only (d2) removes the loader. Only (d1) and (d2) end the thrash, because (a), (b) and (c) each leave a claim that a
same-user writer can refute through the next door.

## 3. The loosening: a registration with both `runner` and `transcripts`

**Intended.** Master accepts exactly `{"runner"}` (`git show master:scripts/explainer-serve.py`, line 425:
`set(data) == {"runner"}`). The head accepts `runner` plus an optional `transcripts` and still refuses every other
key and a registration without `runner` (`explainer-serve.py:440-441`; cases at `:5180-5181`). The shipped
`scripts/explainer-pages.json` carries both keys, and the feature cannot be registered otherwise. The commit message
of `ee16c612` states it. This is the feature's own schema change, not a side effect.

One thing it leaves open is already filed as R5-CL-I1: `transcripts` accepts any bare `.py`, where the runner must
carry a marker. Under §1 that is an accident-class question (a wrong name loads the wrong module), not a boundary.

## 4. Recommendation

**(d1).** Keep `_transcript_module` exactly as `4fb39f7c` left it. Write the threat model of §1 into the server.
Record R6-CX-B1 and R6-CX-B2 as out of scope under it, not as BLOCKERs and not as fixed.

**Falsifier.** The recommendation is wrong if any principal can write a path under `scripts/` or
`scripts/__pycache__` and CANNOT write `scripts/explainer-serve.py` or the three modules it imports. Concretely, any
one of these observations:

- a request to the server that creates or replaces a file under `scripts/`;
- an install where the script files are read-only to a principal that can still write the directory or its
  `__pycache__` (a shared or system-wide install);
- the server run by a different account than the one that owns `scripts/`.

Each would make containment a real boundary. The fix then is (c) applied to EVERY load, the plain imports included,
not to this one loader.

## 5. For the coordinator

1. **No loader change.** Do not dispatch a fold for R6-CX-B1 or R6-CX-B2. `_transcript_module` stays as at
   `4fb39f7c`.
2. **Comment.** Above the containment check in `_transcript_module`, add the runner's ACCEPTED RESIDUAL, widened to
   name three things: a swap between the check and the load, the bytecode cache, and sibling imports. Cite this
   review. Edit the docstring line "the RESOLVED path is what loads" so it claims parity with the runner, not
   race-freedom.
3. **Threat model in one place.** Add the In scope / Out of scope paragraph of §1 to the module docstring of
   `explainer-serve.py`, and make both ACCEPTED RESIDUAL comments point to it rather than restate it.
4. **Round 6 record.** In `docs/reviews/coordinator/transcript-page-r6-coordinator.md`, change R6-CX-B1 and R6-CX-B2
   from `fixed` to the out-of-scope disposition the recorder accepts, with a line citing §1. Answer both
   LOOSENING-CHECK lines as intended, citing §3 and the cases at `explainer-serve.py:5180-5181`.
5. **Briefs.** Any later review brief for this server names the BLOCKER class with its actor: "a REQUEST causes code
   to load or a file to be read outside its allow-list". A same-user swap finding is recorded as out of scope under
   §1, not fixed.
6. **File, do not build:** (d2) as a backlog row for the owner (should wave 1 ship the transcript browser?), and a
   note on R5-CL-I1 that §1 makes it accident-class.

## 6. Not written down until now

The page runner's threat model was written on 2026-11-08, but only as a comment at one call site and in a review
document. The server as a whole had none, so a new loader in the same file was reviewed against the strongest actor
again. Step 3 puts it where the next brief will be written from.
