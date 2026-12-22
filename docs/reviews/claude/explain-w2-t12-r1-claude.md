Reviewed head: 1afaec4c3a49337b4c54f4aa2cbf499946e278c0

# explain wave 2, plan Task 12: round 1 (Claude half)

Scope: `git diff 59f3796ef...HEAD` (one build commit, 1afaec4c3). This covers the no-backlog refusal, `ITEM_HEADER`,
the seed retry, `scripts/backlog-template.md`, the shipping-set registrations, the twelve new cases, the five
mutations, and the W-5 pin.

## What was run (head 1afaec4c3, macOS, machine under load)

| Check | Result |
|---|---|
| `gen-backlog-page.py --self-test` | 337/337 passed, rc 0 |
| `regen-pages.py --self-test` | 167/167 passed, rc 0 |
| `check-explain-waves.py --self-test` | 244/244 passed, rc 0 |
| `check-explain-waves.py --wave 2 --run` | 11 met, 1 not met (`w2-suites-fresh`, Task 13's), 1 not run (`w2-tray-on-first-page`, Task 15's). `w2-no-backlog-refusal` MET. rc 1 is the ratchet: some MET targets are outside `--require` in a bare run |
| W-5's exact command (`--require` … `,w2-no-backlog-refusal`) | rc 0: 11 met, 1 not met, 1 not run, every required target MET |
| `brief-compose.py --self-test` | 343/343 passed, rc 0 |
| `check-plan-code.py --anchors .` | every anchor resolves once, 121 manifests, 9674 entries, rc 0 |
| `check-shipping-sets.py --closure … components.json` (whole set and `--subset explain-wave-2`) | 0 gaps on both |
| The template appears in every shipping-set list that holds `scripts/gen-backlog-page.py` (JSON walk) | yes, both lists (`installed_files` and the component's `files`) |
| The 4 new gen-backlog-page mutations, each applied to a git-archive copy, with only its named case run | all 4 KILLED (rc 1, `[FAIL]` on the named case). The unmutated control is the 337/337 run |
| The real `docs/backlog.md` built at base 59f3796ef and at head, each in its own archive copy (temp HOME and root) | both `960 rows, 581 open`. Head lifts the tray from the seed and base goes trayless; that is the intended change. `ITEM_HEADER`'s pattern is the same literal as both regexes it replaces, so parse is unchanged |
| The shipped template as `docs/backlog.md`, with no `docs/backlog-page.json` | rc 0, `5 rows, 4 open, Ask tray lifted`, no `⚠` line |

Edge inputs, each run in an archive copy with `--out` into a temp dir:

| Input | rc | Result |
|---|---|---|
| dangling symlink at `docs/backlog.md` | 2 | refusal ("does not exist"), nothing written |
| whitespace-only file | 2 | refusal ("is empty") |
| ` \| # \|` with a leading space | 2 | refusal ("holds no item table") |
| `\xff\xfe` before the header line | 2 | refusal, but it says "holds no item table" when the file has one (L1) |
| a non-UTF-8 byte inside a row, header fine | **1** | **Traceback** (`UnicodeDecodeError`), nothing written (L1, pre-existing) |
| file mode 000 | **1** | **Traceback** (`PermissionError` inside `backlog_refusal`), nothing written (L1) |
| `\| # \|` only inside a code fence | 0 | a 0-row page (L2) |
| CRLF header and separator, no rows | 0 | a 0-row page (behaviour 5's shape) |

## Findings

### M1 (MEDIUM): a composer that fails to import now crashes the generator; before, it gave a trayless page

`scripts/gen-backlog-page.py:5516-5518`:

```python
if (composed.returncode != 0 and (REPO / "scripts/brief-compose.py").is_file()
        and _brief_compose().SEED_REMEDY in composed.stderr + composed.stdout):
    seed = REPO / _brief_compose().SEED_PAGE
```

Whenever the first compose fails, for any reason, this code loads `brief-compose.py` into the generator's own process
(`exec_module`). Suppose the composer failed because it cannot be imported: a syntax error while someone is editing it,
an exception at module level, or an import the generator does not share. Then the same exception is raised here,
inside a `try/finally` that has no `except`. The generator dies with a traceback and rc 1, and it writes no page.

**Verified.** In two archive copies, base 59f3796ef and head, `scripts/brief-compose.py` was replaced with
`raise RuntimeError("composer broken at import")`. Each copy then ran `gen-backlog-page.py --out <tmp>/p.html` with a
temp HOME:
- base: rc 0, `wrote …/p.html (960 rows, 581 open)`, the page is on disk, and the composer's traceback is printed
  indented under "WITHOUT the Ask tray".
- head: rc 1, a top-level `Traceback … RuntimeError: composer broken at import`, and no page.

This breaks the "NOT silent, and NOT fatal" contract stated in the comment under it, and plan behaviour 10's intent:
when the composer fails, the page is trayless, the composer's message is shown, and rc is 0. `--out` is the path
the regen hook's validation run takes (`.claude/hooks/regen-backlog-page.sh`, `VAL=$(… --out "$VDIR/…")`). So during
an edit of `brief-compose.py`, every backlog validation would report "your edit of the backlog FAILS the backlog
generator", with a traceback that has nothing to do with the backlog. A composer that loads but lacks `SEED_REMEDY` or
`SEED_PAGE` fails the same way (`AttributeError`). That last case was not run, but it is the same line. The composer
is also executed twice, once for each attribute.

**Fix shape:** load the composer once, inside `try/except Exception`. If it cannot be loaded, make no retry and keep
the trayless path, with its message. Add a case: a stand-in composer that raises at import gives rc 0 and a
trayless page.

### L1 (LOW, mostly pre-existing): an unreadable or non-UTF-8 backlog still gives a traceback

- `backlog_refusal` (`scripts/gen-backlog-page.py:5377-5390`) calls `BACKLOG.read_text(...)` with no guard. With file
  mode 000 it raises `PermissionError`, giving rc 1 and a traceback. This is new code, but base also tracebacked on the
  same input, in `main`'s read.
- `backlog_refusal` reads with `errors="replace"`, and `main`'s later `BACKLOG.read_text()` does not. So a file with a
  valid header and a bad byte in a row passes the refusal, then raises `UnicodeDecodeError` (rc 1, traceback). If the
  bad bytes come before the header, the refusal says "holds no item table" about a file that has one.
- The plan's table does not list these inputs, so this is not a gate breach. A one-line `except (OSError,
  UnicodeDecodeError)` refusal would close the class.

### L2 (LOW, informational): a `| # |` header only inside a code fence passes the refusal and gives a 0-row page, rc 0

Verified: rc 0, a 0-row page with the tray. This follows `parse`'s documented position that fences are not special
(`block_error`'s docstring), and behaviour 5 makes a header with no rows rc 0 on purpose. Recorded as a bound, not as
a defect.

### L3 (LOW, UNVERIFIED by a run): the hook's remedy text is wrong for this refusal

If an edit leaves `docs/backlog.md` empty or prose-only, the hook's validation run gets rc 2 and prints
"your edit of the backlog FAILS…", then the last four lines of the run (which include the `REFUSED:` line), then
"If this is a coverage refusal, add the item to a group in docs/backlog-page.json". That last line is the wrong
advice here, but the refusal line is printed and the channel is loud (exit 2, stderr). Found by reading
`.claude/hooks/regen-backlog-page.sh`; not run.

## Brief items with no finding

- **rc 2 collision.** rc 2 already meant a `served_root` refusal or a `PageDataError`. Every caller treats any
  non-zero rc the same way, so nothing reads 2 as a different meaning:
  - `regen-pages.py` passes the rc through, writes `.regen-failed`, and prints `NOT rebuilt (exit 2)`. Its own
    `CANNOT_CHECK` is 75.
  - Refresh in `explainer-serve.py` (`_regenerate`, `:4072`) answers 500 with the tail of stderr.
  - The hook exits 2 on stderr.

  The hook's mtime arm requires `[ -f "$SRC" ]`, so a project with no backlog never runs the generator from the hook.
  No caller skips the refusal silently.
- **A refusal writes nothing.** Behaviours 1–4 and 11 assert `made == []`. My edge runs also left the out directory
  empty. The refusal is decided before `out.parent.mkdir`.
- **The seed retry.** The match uses the composer's own `SEED_REMEDY` constant, so a reworded message that keeps the
  constant still matches. In `brief-compose.py`, only the two missing-tray refusals (`:849`, `:858`) contain it.
  The retry is a single `if`, so it cannot loop, and behaviour 10 asserts exactly two calls. The seed is
  `REPO / SEED_PAGE`, from the project's own composer. The "without tray" lines are accurate when the seed is absent,
  when the retry fails, and when `brief-compose.py` does not exist (the `is_file` guard; the rc is non-zero and no
  remedy is read). The exception is M1.
- **Template.** It builds clean, and a stranger's copy works. No row title collides with this repository's backlog
  (behaviour 7).
- **W-5.** `w2-no-backlog-refusal` is MET in `--wave 2 --run`. `no_backlog_rule` goes NOT MET when there is a
  traceback, when the template path is missing, on another rc, and on rc 0 (`check-explain-waves.py:2512` case,
  green). The W-5 mutation's expected case is the renamed behaviour 1 case.
- **Counts.** Self-test 337, matching the docstring. The manifest has 139 entries, matching `expected_mutations.py`.
  check-explain-waves is 169.

VERDICT: NOT CONVERGED
