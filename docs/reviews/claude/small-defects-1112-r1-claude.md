Reviewed head: 1346fc196f7b9a719cc45c1941b40ad7cc80b9c8

Started 2026-12-31 19:19 PST. Subject: `git diff w4-t13-and-defects...HEAD`. "Master" is `origin/master` at e3186da90.

## Findings

### CL1-1 — MINOR (origin/master raised too) — a lone surrogate still makes the capture and the restore raise

Place: `scripts/compaction-state.py`, `_child` (the `write_text` to `--out`), and `clean` of `scripts/session-state.py`, which keeps a surrogate.
Claim refuted: C, and the heading of the new cases, "a damaged file of one agent stops neither its next capture nor its restore".
What is true: JSON holds `"\ud83d"`, `json.loads` gives a lone surrogate, and writing it as UTF-8 raises `UnicodeEncodeError`, so the child exits 1. Five places, found with generated content: a receipt's `session`, a receipt's `nonce`, the `nonce` of the snapshot's keys line, and a transcript's prompt as a string or as a text block.

Run through the real hook modes in a made-up folder, with one good prompt and one that ends in `\ud83d`:

    # PRE-COMPACTION SNAPSHOT — NOT CAPTURED — CANNOT RUN, capture exited 1 · session S-1

and with a receipt whose `session` is `"\ud800"`:

    NO CAPTURE for this session can be shown — NOT CAPTURED: the print exited 1.

The transcript form is the one that matters: one such prompt costs the whole capture (pull requests, ledger, worktrees, every other prompt), and each later capture while that prompt is in the part read. A program that cuts text by UTF-16 units writes such a line; I did not look for one in a real transcript. The failure is said, and master does the same, so it is no regression.
Smallest fix: write the child's output with `errors="replace"`, and the same in `write_in`; one case with a prompt that ends in `\ud83d`. Or file it.

### CL1-2 — MINOR (origin/master raised too) — nesting that can be read but not turned into text still stops the restore

Place: `scripts/compaction-state.py`, `render_print`: `clean(r.get('session'), 60)` and `clean(sk.get('nonce'), 40)`.
What is true: on Python 3.14.4 a list nested up to 116,207 deep is read by `json.loads`, and `str()` of it raises from somewhere between 70,000 and 90,000. The real print child, for 90,000 and for 110,000:

    90000 receipt.session (1, 'RecursionError: Stack overflow (used 16352 kB) while getting the repr of an object')
    90000 snapshot.nonce  (1, 'RecursionError: Stack overflow (used 16352 kB) while getting the repr of an object')

The same on master. Not seen on Python 3.12 at 900 to 9,000. No person will meet it. The cases use only 200,000, which is never read.
Smallest fix: `parse_receipt` requires `session` to be a string, and a keys line whose `nonce` is no string is not readable.

### CL1-3 — MINOR — a transcript line passed over for its nesting is not said, where master said that the words were not captured

Place: `read_transcript`, `except (ValueError, RecursionError): continue`.
Claim E asks whether the capture now lacks something without saying so: yes. With a transcript of a good prompt, a line nested 200,000 deep and a second good prompt, the capture shows the two good prompts and nothing about the line. Master printed `OWNER'S WORDS: NOT CAPTURED — CANNOT RUN, RecursionError: Stack overflow ...`. The new behaviour is that of every torn line before, the backlog row states it, and it saves the other prompts, so the trade is right; only the count is missing.
Smallest fix: count the lines passed over and name the count in the owner's section.

### CL1-4 — MINOR — the reason given for a bad time is not the reason

Place: `parse_receipt` and `earlier_whole`.
A receipt dated 1e999 is refused with "receipt.json has no nonce and time", and it has both. An earlier whole capture dated 1e999, NaN or 2^62 was refused by master with "it is -inf s old (shown from 0 to under 1800 s)", which pointed at the time; it now says "its keys line is not a whole capture's of this session", which is false of it. The row says "refused with the reason". Nothing bad is shown and nothing good is hidden.
Smallest fix: "has no nonce, or no time this machine can show", and the same words at `earlier_whole`.

### CL1-5 — MINOR (the base fails alike) — with a space in TMPDIR, 8 of the 518 cases of the waves suite fail

Place: `scripts/check-explain-waves.py --self-test`; not a line of this change.
What is true: `TMPDIR="<scratch>/with space/"` gives `510/518 self-test cases passed`, rc 1, twice. The suite of `w4-t13-and-defects` in a clone gives `509/517`, with the same 8 names: #1107 (a program compiled once), behaviour 11 twice, #1016 CX-2, r1 CL-4, r2 CX-3, r1 CL-2 / step 6, and wave 4's new project. The #1107 case shows one cause: a path cut at its space (`.../with', 'space/fixture-tmp-...`).
Row 1018 speaks of a long path only, and that holds: a TMPDIR of 185 characters gives `518/518`. So closing it is right; the space is another defect.
Smallest fix: file it. No change to this branch.

## Held

- **A.** Real sockets: a full queue held throughout says held at wait 1 and wait 0; a free port at wait 0 says free; let go at 0.9 or 1.0 s of a 1 s wait says free. Let go after the last try (1.1, 1.3 s) says held, as on master. Stand-in errors: success, reset, EMFILE, EHOSTUNREACH and a timeout end in "held", only a refusal in "free". No held port was turned free. With a clock that never moves and a wait above 0 the loop does not end, nor does master's; the real clock is monotonic.
- **B.** The mutation to 0.05 s is red through its case; the unchanged suite is green at load averages of 9 to 28. By reading: if `accept` raises, the thread ends and the case is red. The `finally` loop has no limit of its own: it ends because each look connects. Were looks unable to connect (no descriptor left), it would not end; I did not produce that.
- **C.** 1,755 generated damages of the five files: nothing raises on head but what CL1-1 and CL1-2 name. Master also raised on 200,000 nested, on 1e999, NaN, Infinity, 2^62 and on 400-digit times; all gone. No form of a mark raises.
- **D.** 200,000 random values: each that `is_time` accepts can be shown. A good receipt and a good whole capture are still shown; among the inputs where neither tree raised, no bad capture is shown that master refused. Only the wording is off (CL1-4).
- **E.** RecursionError is now caught at three JSON reads; what is lost unsaid is CL1-3.
- **F.** 518/518 with a TMPDIR of 185 characters. With a space: CL1-5, as on the base.
- **G.** All 12 new or changed mutations were run in private clones: `selected 12, measured 12, not ok 0`; each `expect` names one case, and it is red. `check-plan-code.py --anchors .`: every anchor resolves once, 126 manifests, 11690 entries, each count equals its pin. compaction-state.py: 252/252 here and in a folder with no `.git`.
- **H.** 518 and 252 cases, as the docstrings say; pins 226 and 429. `check-sweep-growth.py` is OK against both bases. The row's 281 s is 8 x 25 + 3 x 27: against `w4-t13-and-defects` only 201 s are needed, as that branch lowers the price of compaction-state.py to 15 s, but against `origin/master` 8370.6 of 8372 s are used, so the 281 cannot be cut. The rows 1018, 1112 and 1113 match what I measured, but for "refused with the reason" (CL1-4).
- **I.** By place, in `scripts/`:
  - `_still_answers`, the added last try: not a loosening. A port says free only on a refusal, as before.
  - `let_go_late`, five looks for one: not a loosening; it asks for more.
  - `read_transcript`, `_keys`, `parse_receipt`, the RecursionError catches: not a loosening of a gate. Nothing unreadable is accepted; in `read_transcript` one failure that was said is now unsaid (CL1-3).
  - `is_time` in `parse_receipt` and `earlier_whole`: not a loosening; it refuses more.
  - The manifests, the pins and the growth row: not a loosening. Counts rise and the re-anchored mutation still dies.

## Not checked

- **B, G:** Linux and root: nothing was run there. Python 3.12 was used for the generated damages of C only.
- **B:** the 0.05 s and 5 s waits beyond the suite's own runs.
- **F:** the 306-character TMPDIR the row names, and the old expectation put back.
- **D:** captures of real sessions: not opened, as the brief forbids.
- **C, CL1-1:** whether a real transcript ever held a lone surrogate.
- While I worked, a session hook showed me one line on the Codex half (a helper thread can hang). I had already judged B; the sentence on the `finally` loop was written after it.
- A, E, H and I: nothing left open.

VERDICT: CONVERGED
