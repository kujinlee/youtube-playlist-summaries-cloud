# Architecture review 2026-12-24: the listing record in `scripts/mkt_isolate.py`

Phase 6, convened on thrashing by the round 3 ruling
(`docs/reviews/coordinator/build-tool-lows-1224-r3-coordinator.md`). One component: the audit hook that records
which directory a program listed (`_reached`, `_BUSY`, `_hook` inside `SITECUSTOMIZE`), and its readers
(`read_audit`, `foreign_paths`, and `scripts/check-explain-waves.py` through `RunRecord.opened`).

Examined at commit `e623a2c02` of branch `build-tool-lows-1224`. Every number below was produced by running code
on this Mac (Darwin) with Python 3.12.9 and Python 3.14.4, in a temporary HOME. No code was edited: each candidate
shape was tried by replacing the `_reached` block in memory and running the script's real self-test and real
worlds on it. **The Linux branch (`/proc/self/fd`) was NOT RUN by this review.**

## Summary

**Verdict: REDESIGN, and a small one. The new shape is shorter than today's code.**

The three rounds each found one more way that resolving a path *inside the hook* goes wrong. All of them come
from two things the hook does today, and neither is needed:

1. **It asks the listed value questions** (`isinstance`, then the value's own `__fspath__`, `startswith`,
   `__index__`). A value that answers differently the second time, or lies, is recorded as another directory.
2. **It keeps state and catches everything** (the per-thread set `_BUSY`, and `except Exception`). The set can be
   left holding a thread for ever; the catch swallows an exception the program itself raised.

The recommended shape removes both: **the hook resolves a value only when its type is exactly `str`, `bytes`,
`int` or `None`; anything else is recorded as "could not be read", which the leak check treats as foreign. It
keeps no state, and it catches only the three errors the resolve itself can raise.** With that, the hook calls no
method of any listed value, so "asking a second time" cannot be written, and there is no set to leave stuck.

What it costs, measured: a program that lists through a `str` or `bytes` or `int` *subclass* gets a false alarm
even when the directory is in the world. No program a world runs today does that (1056 listings across the six
suites, every one an exact type), and the standard library never does it on its own.

Two things the redesign does not remove, and which must be written down as bounds rather than chased:
a deadline raised by a signal handler **as an `OSError`** (for example `TimeoutError`) while the hook is resolving
is still lost about half the time in a tight listing loop; and a program that replaces `os.lstat` with a function
that itself lists a directory now gets a `RecursionError`.

## Evidence

### What each round found, and what it has in common

| Round | Finding, by what it is | Came from the previous fix? |
|---|---|---|
| r1 | A listing through a descriptor, through a link followed by `..`, or through a link deleted afterwards, was not recorded as the directory reached | no |
| r2 | An object that answers a different descriptor when asked twice is recorded as the wrong directory | yes |
| r3 (CL-1) | A `str` or `bytes` subclass that lies about its own text is recorded as another directory | yes |
| r3 (CL-2) | A program's own exception, raised by its signal handler while the hook resolves, is swallowed by `except Exception` | yes |
| r3 (CL-3) | An interrupt while the hook resolves leaves the thread in `_BUSY` for ever; every later listing is then foreign | yes |
| r3 (CL-4) | The case "never asks a second time" stays green if the hook asks and throws the answer away | yes |

The code, `scripts/mkt_isolate.py:95-119`:

    _BUSY = set()    # the threads inside `_reached`
    def _reached(x):
        me = _thread.get_ident()
        if me not in _BUSY:
            _BUSY.add(me)
            try:
                if x is None or isinstance(x, (str, bytes)):
                    path = _os.fsdecode(_os.path.realpath("." if x is None else x))
                ...
            except Exception:
                pass
            finally:
                _BUSY.discard(me)

### (a) Exact types only: does an ordinary program list through a subclass?

**No, on both versions.** Two measurements.

*The standard library.* 42 ways of listing a directory were traced with an audit hook that printed the type of
the listed value: `os.listdir` and `os.scandir` given a `str`, `bytes`, `pathlib.Path`, a `PosixPath` subclass,
`None`, a descriptor and a `DirEntry`; `os.walk`; `os.fwalk`; `glob` (with `root_dir` and `dir_fd`);
`Path.iterdir`, `glob`, `rglob`, `walk`; `shutil.copytree`, `rmtree`, `make_archive`; `tempfile.TemporaryDirectory`;
`pkgutil`; `filecmp`; `compileall`; `tarfile`; `unittest` discovery; the import system; `importlib.metadata` and
`importlib.resources`; `http.server`. Every event carried an exact `str`, `bytes`, `int` or `None`, identically
on 3.12.9 and 3.14.4. A path object never reaches the hook: the event carries what its `__fspath__` returned.
The only values that were not exact: `os.listdir(True)` (a `bool`; Python itself warns and the call fails with
`NotADirectoryError`), and a `str` subclass that a program passes itself (`os.walk` then passes it on for the top
directory only).

*The programs a world runs today* (the suites `scripts/check-explain-waves.py` runs: `page_chrome.py`,
`page_markup.py`, `fixture_git.py`, `explainer-serve.py`, `ask_answerer.py`, `brief-compose.py`), traced on 3.14.4:
**1056 listings, all exact `str` or `int`.** Only processes that inherited the tracer are counted. This run was
not repeated on 3.12.

In a real world, on both versions, the exact-type shape gives:

| Listing | Today | Exact types |
|---|---|---|
| a lying `str` subclass holding an outside path (CL-1) | **nothing found** | foreign ("could not be read") |
| a lying `bytes` subclass holding an outside path (CL-1) | **nothing found** | foreign |
| a path object whose `__fspath__` returns the lying `str` (CL-1) | **nothing found** | foreign |
| an honest `str` subclass, directory inside the world | nothing found | **foreign: a false alarm** |
| `os.walk` from an honest `str` subclass, inside | nothing found | **foreign: a false alarm** |
| `pathlib` inside: `listdir`, `iterdir`, `glob`, `walk` | nothing found | nothing found |
| `pathlib` outside: `iterdir` | the outside directory | the outside directory |
| `shutil.rmtree`, `TemporaryDirectory`, `os.fwalk`, `glob(dir_fd=)`, inside | nothing found | nothing found |
| a `bool` as a descriptor | foreign | foreign |

So exact types turn the silent miss into a loud alarm, and the price is a false alarm for a subclass nobody uses.

### (b) Record the raw value, let the reader resolve later: what is lost?

**Everything round 1 added.** Run on both versions, with identical results:

| Listing of an outside directory | Resolved when it happens | Resolved later by the reader |
|---|---|---|
| through a link deleted afterwards | foreign | **inside (missed)** |
| through a link pointed elsewhere afterwards | foreign | **inside (missed)** |
| through a descriptor, closed afterwards | foreign | **a number that means nothing** |
| relative path, the working directory renamed afterwards | foreign | foreign |
| a link followed by `..`, the link still there | foreign | foreign |

This shape is rejected. It would reopen the round 1 finding, and a descriptor cannot be read later at all.

### (c) Drop `_BUSY`: does the resolve raise a listing event at all?

**No.** On both versions, `os.path.realpath` raises no audit event of any kind, and `fcntl.fcntl` raises only
`fcntl.fcntl`. Tried with: `None`, absolute and relative paths, `bytes`, a link followed by `..`, a missing
path, a link loop, a NUL, a lone surrogate, an empty string, a 6000-character path, a descriptor, a closed
descriptor, `-1`, `2**31`, `2**70`, a file's descriptor and a deleted working directory.

So `_BUSY` guards exactly one thing: a program that has **replaced** a function the resolve calls (`os.lstat`)
with one that itself lists a directory. No script under `scripts/` does that except the script's own case
(`mkt_isolate.py:1160`).

Without the set, measured in a real world on both versions: that program gets a `RecursionError` from its
listing (with the set it gets its answer, and one foreign entry). And CL-3 disappears, because there is nothing
to be left in. It was reproduced first: with today's hook, 3000 alarm deadlines around a loop of listings left
the thread in the set in **every** run, on both versions, and the next listing of a directory in the world was
recorded as "could not be read".

### (d) Narrow the except clause: which errors can the resolve itself raise?

**Exactly three:** `OSError` (a closed descriptor; `None` or `.` when the working directory was deleted),
`ValueError` (a NUL in the path; a negative descriptor; a lone surrogate, as `UnicodeEncodeError`), and
`OverflowError` (`2**31`, `2**70`; it is not a `ValueError`). Same on both versions.

Does the narrow clause let a handler's exception through? A loop of listings with 3000 alarm deadlines, counting
deadlines whose exception never reached the program:

| Hook | handler raises its own `Exception` subclass | handler raises `TimeoutError` |
|---|---|---|
| none | 0 (3.12), 0 (3.14) | 0, 0 |
| today's | 1002, 122 (and the thread stuck, so the count is cut short) | 59, 123 |
| **exact types, no set, three errors (recommended)** | **0, 0** | **1501, 1329** |
| the same, and an `OSError` without an `errno` is re-raised | 0, 0 | 277, 300 |
| every kind through a descriptor, no `realpath` | 0, 0 | 0, 0 |

The remaining loss for `TimeoutError` has two sources: the narrow clause itself (`TimeoutError` is an `OSError`),
and `posixpath.realpath`, which has its own `except OSError` around `os.lstat`. The second is the standard
library's and no clause of ours reaches it.

The one handler that raises in the programs a world runs today raises its own class
(`scripts/explainer-serve.py:4641-4643`, `raise _Stop()`), which the recommended shape passes in full.

A deterministic form of CL-2 exists, which matters for the build list: a program whose own `os.lstat` sends the
process `SIGALRM` and whose handler raises its own exception. Today's hook: the listing returns and the
exception is lost, on both versions. Recommended shape: the exception reaches the program, on both versions.

### (e) The written bound alone: which r3 findings does it answer?

The bound is: *the record is about ordinary programs. A program that means to deceive it can simply write
`audit.jsonl` itself.*

| Finding | Answered by the bound alone? |
|---|---|
| CL-1, the lying subclass (and r2's object that answers twice) | **Yes.** Only a deceiving program builds one. |
| CL-2, the swallowed handler exception | **No.** A deadline by signal is an ordinary program. |
| CL-3, the thread left in `_BUSY` | **No.** Ctrl-C during a listing is ordinary. |
| CL-4, the case that cannot fail | **No.** It is a defect in a test, not in what the hook covers. |

So the bound alone is not enough, and it is also not needed for CL-1 once types are exact. It is still worth
writing, because it is what stops the next round from finding a fourth deceiving value.

### The recommended shape on the real self-test

Run on both versions (the unchanged script: 111 of 111 on 3.12.9):

- **109 of 111 green**, the same two red on 3.12.9 and 3.14.4.
- Red 1, the r2 case "the hook never asks a listed value a second time": its four rows for an `int` subclass
  with a replaced `__index__` are now foreign. This is the intended change.
- Red 2, the r1 case "resolving a listing cannot call the hook again": the program stops itself with exit 7.
  This is the case that pins `_BUSY`.

### The descriptor shape, measured and not recommended

Opening every listed path (`os.open` with `O_DIRECTORY`) and asking the system for the descriptor's path loses
no handler exception at all, and never calls `os.lstat`. It has three costs, all measured: a **missing** or
**unreadable** directory in the world, listed inside a `try`, becomes a false alarm (an ordinary thing to do:
`os.walk` and `glob` do it silently); each listing adds an `open` line to the log; and that extra `open` event
goes through the hook's `open` branch, whose `abspath` calls the program's `os.getcwd`. Fixing the first needs a
fallback, which makes the code longer than today's.

## Recommended shape and ordered build list

    # The directory a listing reached, resolved as it happens. Only a value whose type is exactly str, bytes, int
    # or None is resolved: the hook calls no method of a listed value. Anything else is recorded as not readable.
    def _reached(x):
        try:
            if x is None or type(x) in (str, bytes):
                return _os.fsdecode(_os.path.realpath("." if x is None else x))
            if type(x) is int and hasattr(_fcntl, "F_GETPATH"):
                path = _os.fsdecode(_fcntl.fcntl(x, _fcntl.F_GETPATH, bytes(1024)).split(b"\0")[0])
            elif type(x) is int:
                path = _os.readlink(f"/proc/self/fd/{x}")
            else:
                path = ""
            if _os.path.isabs(path):
                return path
        except (OSError, ValueError, OverflowError):
            pass
        return "/mkt_isolate: a directory was listed and its path could not be read"

`import _thread` and `_BUSY` go. `_hook`, `read_audit`, `foreign_paths` and `check-explain-waves.py` do not
change. This is the block that was run above; it is 16 lines where today's is 20 plus the set and the import.

**What it misses.** (1) A handler's exception that is an `OSError`, `ValueError` or `OverflowError`, landing
inside the resolve. (2) A program that replaces a function the resolve calls: one that lists gets a
`RecursionError`, one that raises anything but the three errors gets that error from its listing. The `open`
record on master already behaves this way for `os.getcwd` (measured: a program whose `os.getcwd` raises
`RuntimeError` gets it from `open('f')`, both versions). (3) The two bounds round 2 wrote stay as they are.

**What it costs.** A false alarm for a listing through a subclass of `str`, `bytes` or `int`.

**How CL-4 is answered: both ways.** The question becomes impossible, since the hook calls no method of the
value. And the case counts: each row's program prints how many times its object was asked, and the case compares
that with the same program run with `-I` (no hook). Measured today, with and without the hook, on both versions:
an object with `__index__` 2, an `int` subclass 0, a path object 2 (one per call, `listdir` and `scandir`).

### Build list (8 steps, test-first, each on Python 3.12 and 3.14)

1. **Change the r2 case** ("never asks a listed value a second time"). New title: a value that is not exactly
   `str`, `bytes`, `int` or `None` is foreign, and the hook asks it nothing. Rows for the `int` subclass expect
   foreign, inside and outside. Add rows: an honest `str` subclass; a lying `str` subclass; a lying `bytes`
   subclass; a path object whose `__fspath__` returns the lying `str`. Every row whose value has a method of its
   own prints its count, and the case compares it with the `-I` run. Run it: red on the lying rows and the `int`
   subclass rows.
2. **Add the signal case**: a program whose own `os.lstat` sends itself `SIGALRM`, handler raising the program's
   own exception; expect the exception to reach the program. Run it: red (the listing returns).
3. **Replace the `_reached` block** with the one above; remove `import _thread` and `_BUSY`. Steps 1 and 2 go
   green.
4. **Retire the r1 recursion case** ("resolving a listing cannot call the hook again") and mutation entry 100
   ("a listing made while the hook resolves one is resolved in turn, without end"). There is no code left for
   either to guard.
5. **Mutation entries.** Reword 102 to "a listed value is resolved when it is a subclass of `str`, `bytes` or
   `int`" (`type(x) in` back to `isinstance`), dying in the step 1 case. Reword 103 to "the hook asks a value it
   will not resolve for its descriptor and drops the answer", dying in the step 1 case by the count. Add one:
   "the hook catches every exception again" (`except Exception`), dying in the step 2 case. Keep 101; check that
   it still dies in the "changes neither answer nor error" case. Entries 93 to 99 are unchanged. Run each with
   `check-plan-code.py --mutate . --only mkt_isolate.py`, never the full sweep.
6. **Write the bounds** in the `read_audit` docstring, next to the two from round 2: the record is about ordinary
   programs; a subclass is foreign; the three errors and what a handler loses; a replaced `os.lstat`.
7. **Move the pins**: the case count in the script's docstring (`# 111 cases`), the manifest count in
   `scripts/mutations/expected_mutations.py`, a row in `scripts/sweep-growth.jsonl`, and
   `check-plan-code.py --anchors .`.
8. **Run** the self-test on both versions and the checks `ci.yml` runs, then one review round.

## What is not decided

1. **A subclass is foreign, even an honest one in the world.** Recommendation: yes. The alternative is to trust
   a value's own methods, which is the class being removed. If a real program ever trips it, the alarm names the
   listing and the program can pass `str(x)`.
2. **The record is about ordinary programs, not one that means to deceive it.** Recommendation: write it. It has
   been the working rule since the round 2 ruling declined two findings on that ground, and it is written
   nowhere.
3. **Retire the recursion guard, or keep `_BUSY`.** Recommendation: retire. Keeping it keeps CL-3, which cannot
   be closed while the set exists: an interrupt can land between any two instructions. A replaced `os.lstat`
   that lists a directory was found nowhere under `scripts/`.
4. **Re-raise an `OSError` that has no `errno`** (it cut the `TimeoutError` loss from about 1400 to about 290 in
   3000). Recommendation: no. It does not reach zero, it makes the round 1 "descriptor cannot be read" case red
   (its stand-in raises a bare `OSError`), and it is one more rule for a reviewer to find the edge of.
5. **The descriptor shape.** Recommendation: not now. Take it up only if a real program in a world loses a
   deadline, and then with the fallback for a missing directory designed first.
6. **Listed directories and opened files share one list** (`RunRecord.opened`), and a listing is resolved as it
   happens while an open is recorded as text. Recommendation: leave it, and say so in the docstring; splitting
   the list is a change to every reader for no finding.
7. **The Linux branch has never been run by anyone in this branch's reviews.** Recommendation: file it as its
   own backlog row; it needs a Linux machine, not a redesign.

**Decided in this component and written nowhere** (the question Phase 6 always asks): items 2 and 6 above; that
"could not be read" counts as foreign because a loud false alarm is the safe direction; that the hook may change
neither a program's answer nor its error, which today is held only by a case title; and that no program a world
runs replaces a function the resolve calls, which is an observation about today's suites, not a rule.

## Stop condition for the redesign's own review

The redesign has failed, and the next step is the owner's and not another fold, if its review observes any of:

- **A finding that needs the hook to call a method of a listed value, or to keep state between two listings,**
  in order to be fixed. That is the removed class coming back.
- **A program a world runs today gets a false alarm** from the exact-type rule (a listing in the world recorded
  as "could not be read"), on 3.12 or 3.14.
- **The self-test is not green on both versions**, or a case other than the two named above had to change.
- **The new block is longer than the one it replaces.**
- **A second consecutive round with a finding caused by that round's own fix** in this component.

A finding that falls inside a written bound (a deceiving program; an `OSError` deadline; a replaced `os.lstat`;
the two round 2 bounds; Linux) is answered by pointing at the bound, and does not count as a round.
