<!-- codex-review: model=gpt-6.1-sol -->

**Three findings. The redesign’s fifth stop condition is reached by CX-2.** The repository remains unchanged.

**CX-1 — BLOCKER — `scripts/mkt_isolate.py`, `_reached` / `_hook`. FIX-INDUCED: no; present in `58f103ab8`.**

A concurrent cwd change can make an outside listing pass the leak check.

Exact input: create an inside directory containing `IN` and an outside directory containing `OUT`. Start in the inside directory, then run:

```python
stop = threading.Event()

def toggle():
    while not stop.is_set():
        os.chdir(inside)
        os.chdir(outside)

t = threading.Thread(target=toggle)
t.start()
answer = os.listdir(".")
stop.set()
t.join()
```

The hook resolves `"."` before the directory listing occurs. Another thread can change cwd between those operations.

Both Python versions produced a real `RunRecord` with:

- `rc == 0`
- `stdout == '["OUT"]\n'`
- the listing recorded as the world’s HOME
- `foreign_paths(...) == []`

The check should report the outside directory or an unresolved listing.

Evidence: [one_race.py](/tmp/listing-r4.XPiSfs/one_race.py). After the other tests finished, sequential reruns reproduced it on trial 1 with 3.12.9 and trial 0 with 3.14.4: [3.12 output](/tmp/listing-r4.XPiSfs/race-alone-3.12.log), [3.14 output](/tmp/listing-r4.XPiSfs/race-alone-3.14.log). The same probe using the hook from `58f103ab8` also reproduced it on both versions. No resolver replacement or log manipulation is involved.

**CX-2 — MAJOR — [`mkt_isolate.py:98`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/mkt_isolate.py:98), `_reached`. FIX-INDUCED: yes, `0b3cc3d48`.**

The exact-type test invokes user code:

```python
type(x) in (str, bytes)
```

Tuple membership uses equality, so this calls a custom metaclass’s `__eq__`.

Exact listed value:

```python
class DomainType(type):
    def __eq__(cls, other):
        raise RuntimeError("domain class comparison")

class FD(metaclass=DomainType):
    def __index__(self):
        return fd

fd = os.open(".", os.O_RDONLY)
```

For both `os.listdir(FD())` and `os.scandir(FD())`, the unhooked program lists the empty directory successfully. With the hook, each operation raises `RuntimeError("domain class comparison")`.

This object honestly returns its descriptor. It neither deceives the record nor replaces a resolver function. The hook should classify it as unresolved and preserve the listing’s answer. This difference falls outside the `read_audit` bounds.

Evidence: [meta_probe.py](/tmp/listing-r4.XPiSfs/meta_probe.py), run on 3.12.9 and 3.14.4. The pre-redesign hook preserves both answers and records UNKNOWN. A scratch identity-comparison variant also preserves both answers.

This refutes the exact-type implementation and reaches the fifth redesign stop condition: another finding caused by the latest fix, following round 3’s fix-induced CL-4.

**CX-3 — MINOR — [`mkt_isolate.py:535`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-tool-lows-1224/scripts/mkt_isolate.py:535), `read_audit` docstring. FIX-INDUCED: yes, `0b3cc3d48`.**

The suggested `str(x)` conversion fails for two of the three named subclass families.

Exact inputs in an empty world:

```python
class B(bytes): pass
class I(int): pass

x = B(os.fsencode(os.getcwd()))
y = I(os.open(".", os.O_RDONLY))
```

`os.listdir(x)` and `os.listdir(y)` succeed. `os.listdir(str(x))` and `os.listdir(str(y))` raise `FileNotFoundError`: those conversions produce a bytes representation and a decimal filename respectively.

The advice should identify the appropriate primitive conversion for each family. Evidence: [extra_c.py](/tmp/listing-r4.XPiSfs/extra_c.py), run on both versions.

## Held

The required suites **were run**, with temporary HOME and TMPDIR:

| Suite | Python 3.12.9 | Python 3.14.4 |
|---|---:|---:|
| `push-command.py` | 355/355 | 355/355 |
| `strace-measure.py` | 46/46 | 46/46 |
| `check-usage-pace.py` | 450/450 | 450/450 |
| `mkt_isolate.py` | 111/111 | 111/111 |

The first loaded 3.14 `mkt_isolate` run had one probe-classification failure; its isolated rerun passed 111/111. `explainer-serve.py` passed 573/573 on 3.14, and subsequently 573/573 in a 3.12 scratch world with `ACCEPT_ALLOW`.

**A — Each redesign stop condition:**

| Stop condition | What I ran or inspected | Result |
|---|---|---|
| A fix requires listed-value methods or state between listings | Metaclass probe and scratch identity-comparison variant | Not observed; CX-2 can be avoided without either. |
| A current world program gets an exact-type false alarm | All nine `_shipped_suites` on both versions | No UNKNOWN listing recorded. |
| Self-test fails on either version, or another case changed | Both self-tests; commit diff | Both ultimately green; only the designated cases changed. |
| New block is longer | Compared `_reached` against `0b3cc3d48^` | Function shrinks from 18 to 15 non-trailing lines; set and import also disappear. |
| Consecutive fix-induced finding | Prior ruling plus CX-2 reproduction | **Observed.** |

**B — Reentrancy and concurrency:** [reentrant.py](/tmp/listing-r4.XPiSfs/reentrant.py) exercised the value families, including lying subclasses, under four listing threads, five forks while another thread listed, signal handlers that listed, signal handlers that listed and raised, and listing finalizers. Both versions completed without an outside path becoming inside in those stable-directory probes. The handler exception reached the program in all 100 attempts per version. Concurrent cwd changes separately refute B through CX-1.

**C — Preserving answers and errors:** the shipped 18-answer comparison passed on both versions, as did its targeted exception-handling mutation check. Additional invalid-value probes checked negative and overflowing descriptors, regular-file descriptors, NULs, surrogates and long paths. CX-2 supplies the new, unbounded behavioral difference.

**D — Existing programs:** repository searches identified `check-explain-waves.py` and `mkt_stage.py` as the other world callers. I ran all nine suites returned by `_shipped_suites` on both versions:

`ask_answerer`, `backlog_vocab`, `brief-compose`, `check-docs`, `explainer-serve`, `fixture_git`, `gen-backlog-page`, `page_chrome`, `page_markup`.

No run recorded an unreadable-listing false alarm. Python 3.12’s `page_chrome` result was 241/242 with and without the hook; the same unterminated-script case fails in both. Results: [3.12](/tmp/listing-r4.XPiSfs/worlds-3.12.log), [3.12 corrected allow-list reruns](/tmp/listing-r4.XPiSfs/world-repeat-3.12.log), [3.14](/tmp/listing-r4.XPiSfs/worlds-3.14.log).

**E — Two breaks per changed case:** targeted scratch runs used the real case bodies, with marker-writing child programs.

- `kinds`: accepting subclasses and asking an unused `__index__` each made it red, through classification and question-count differences respectively.
- Signal case: catching every exception and converting the handler exception into caught `ValueError` each made it red because the program lost its exception.
- Each of the **44 rows** independently went red when its recorded path was corrupted. No row was unable to fail. Returning cwd also killed every subclass/unknown row; it correctly leaves exact-type rows green because this fixture sets cwd to their actual directory.

Both versions were exercised: [3.12 evidence](/tmp/listing-r4.XPiSfs/e-3.12.log), [3.14 evidence](/tmp/listing-r4.XPiSfs/e-3.14.log).

**F — Mutations and accounting:** all 12 new or changed manifest entries made their named case red in targeted scratch execution, including the re-anchored unknown-event mutation. The manifest contains 104 entries and the pin is 104. `--anchors .` passed. `check-sweep-growth.py --base ab5a8ba71` measured **249.5 seconds**, covered by the three rows’ **250 seconds**. No `--mutate` command was run.

**G — Prose:** reviewed the changed comments, docstrings, mutation descriptions, pin note and backlog row. CX-2 contradicts the exact-type guarantee; CX-3 identifies incorrect conversion advice. The local CI configuration supports #1058’s Ubuntu/Python-3.12 self-test description.

The timing and schema loosenings answered below are the trades already approved by the rulings.

## Not checked

- Actual Linux `/proc/self/fd` execution: this machine is macOS; no Linux environment was acquired.
- Full staged-package acceptance and live `claude` installation/validation. The nine suites ran from existing source in real scratch worlds; live CLI operations were excluded by the safety rules.
- #1058’s historical claim about every previous build/review and its prediction about the first hosted CI run. Those cannot be established from local files without the prohibited network access.

## Loosening answers
LOOSENING-CHECK 997444eb5e3e: not a loosening
LOOSENING-CHECK d18811e2ebab: finding: the overlap case permits wall-clock pauses beyond the old 1.25 s cap when modeled deadlines hold
LOOSENING-CHECK a97b94f9424c: finding: the overlap case permits wall-clock pauses beyond the old 1.25 s cap when modeled deadlines hold
LOOSENING-CHECK b6a5e5fa6b70: finding: the overlap case permits wall-clock pauses beyond the old 1.25 s cap when modeled deadlines hold
LOOSENING-CHECK d753ec8a11de: finding: the overlap case permits wall-clock pauses beyond the old 1.25 s cap when modeled deadlines hold
LOOSENING-CHECK fe9b138f8790: finding: the overlap case permits wall-clock pauses beyond the old 1.25 s cap when modeled deadlines hold
LOOSENING-CHECK 1b477853972b: finding: the overlap case permits wall-clock pauses beyond the old 1.25 s cap when modeled deadlines hold
LOOSENING-CHECK 0a0b5f014d42: finding: the escaped-descendant case permits elapsed time of 5 s or more when recorded wait budgets hold
LOOSENING-CHECK 54328c8c1ec5: not a loosening
LOOSENING-CHECK b6e291fe7751: finding: the reader accepts well-formed list events that master rejected as unknown events
VERDICT: NOT CONVERGED
