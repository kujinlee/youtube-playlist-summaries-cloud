Reviewed head: 0f912ea740685b4634fbbe1754f4cefb7bcefc2f

# Round 8 — `comp-suite-s3-types` — Claude half

**Subject:** the r6 fold, `git diff 08aa73e4..8784e3ed`. It adds `head_lines` (split at LF, CRLF and a lone CR only), uses it at
`parse_status`, at `approval` and at goal-tree's needs-you re-read, adds case 9.12, rebuilds 9.10b, and adds 3 mutations (pin 40→43).

**Mandate:** try to refute that (a) the fold changes no reading on the real corpus, (b) the goal-tree call site behaves the same,
(c) each new mutation dies by the case it names, and (d) the self-tests pass.

**Result:** none of the four was refuted, and there is no BLOCKER. The findings are one Low (a test gap) and two Info. Past the
round cap, so all three are reported, not folded.

## Findings

### CL8-L1 — Low — BLOCKER: no — the goal-tree call site of `head_lines` is pinned by no case and no mutation

- **Where:** `scripts/goal-tree.py:2169` (`needs_from_documents`, the re-read used when `state is None`).
- **What is missing:** the three new mutations all sit in `scripts/check-goal-status.py`. Nothing in `scripts/mutations/*.json`
  anchors on the goal-tree line; the only `head_lines` hits in that folder are the check-goal-status ones. No goal-tree self-test
  case puts a Unicode separator into a Status value either. The only separator bytes in the file are at `:10587`, in the unrelated
  `after_record` case.
- **Why it matters:** reverting the line to `text.splitlines()` changes what is reported. Probe input:
  `"# X\n\n**Status:** 🟠 waiting needs-you on the owner\n"`.
  - `parse_status` (new) returns `(None, "🟠 is ambiguous …")`, so the document reaches the re-read.
  - With `head_lines`, `NEEDS_WORDS` hits the value, so a "names the owner's wait but does not parse" problem is raised.
  - With the `splitlines` revert, the value ends at U+2028 and becomes `"🟠 waiting"`. `NEEDS_WORDS` misses, and no problem is raised.
- **Not run:** I did not run that revert as a mutation against the 765 goal-tree cases, because the brief forbids editing tracked
  files. "Survives" is therefore inferred from the missing case, not measured.
- **Effect today:** none on the real corpus. Zero corpus files differ (see (a) below).
- **Fix:** add a goal-tree case for a malformed `🟠 …  needs-you` Status that expects the problem line, plus a mutation in
  `scripts/mutations/goal-tree.json` that reverts `:2169` to `splitlines` and names that case.

### CL8-I1 — Info — BLOCKER: no — `parse_status` now reads a state across a separator, in the safe direction only

- **Where:** `scripts/check-goal-status.py`, `parse_status`, where `rest = m.group(1).strip()` and `_norm(rest[1:]).strip()`.
  `str.strip()` removes U+2028, `\x0c` and the other separators.
- **Concrete results, old (08aa73e4) → new:**
  - `**Status:** 🟠 needs-you`: `(None, ambiguous)` → `('needs-you', None)`.
  - `**Status:** ✅ shipped`: `(None, empty)` → `('shipped', None)`.
  - `**Status:** ✅ APPROVED by the owner 2026-12-03`: approval `None` → `None`, while `parse_status` now says `shipped`.
- **Why this is not a BLOCKER:** under CommonMark these separators sit on the Status line, so reading the state there matches the
  r6 rule. `approval` does not strip and matches literal spaces, so it stays the stricter reader. The docstring claim "parse_status
  is LOOSER … never the reverse for 🟠" still holds.
- **Fuzz:** I ran 1,508,597 generated documents of up to 5 parts, built from Status/marker/token/time/punctuation fragments and all
  eight separators. 0 of them were approved by the new reader but not by the old one. The new reader is stricter on the token or
  equal everywhere except the X7-L2 line-count edge, which those inputs cannot reach.
- **Fix:** none needed. At most, one line in the `head_lines` docstring saying a separator inside the value is whitespace to
  `parse_status` and a token-ender to nobody.

### CL8-I2 — Info — BLOCKER: no — one more `splitlines` line reader in the same function

- **Where:** `scripts/goal-tree.py:2174`, `head = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "")`.
- **What it does:** this is the needs-you item's title. Given `Intro # Title`, it takes `Title` as the heading, which CommonMark
  would not.
- **Why it is only Info:** it sets display text and never decides a state or an approval.
- **Fix (optional):** use `re.split(r"\r\n|\r|\n", text)`, or a `cgs` helper without the `n` bound. Named because the r6 fix was
  meant as a class fix ("search for the class").

## Mandate items

- **(a) Real corpus: NOT REFUTED.** I compared `parse_status`, `approval` and the raw `STATUS_LINE` value group, old (08aa73e4) vs
  new (HEAD).
  - Corpus: every tracked `*.md`, 4,547 files. Each was read two ways: `read_text` (universal newlines) and raw `bytes.decode`
    (no newline translation).
  - Result: **0 differences**. 150 Status lines, 8 approvals.
  - 12 files contain a Unicode separator, all under `docs/reviews/`, and none of them changes. No file contains a CR.
- **(b) Goal-tree call site: NOT REFUTED on the corpus.** Its expression is identical to the one compared in (a), and the value
  group is identical across all 4,547 files. Untested, though: see CL8-L1.
- **(c) Mutations: 43/43 killed, each attributed to the case it names, 0 survivors.** The three r6 rows (41–43) all die by 9.12.
- **(d) Self-tests:** `check-goal-status.py --self-test` passed 73/73, and `goal-tree.py --self-test` passed 765/765.

## Commands run

- `git rev-parse HEAD` → `0f912ea740685b4634fbbe1754f4cefb7bcefc2f`.
- `git diff 08aa73e4..8784e3ed` (the code, the mutations and the pin).
- `git show 08aa73e4:scripts/check-goal-status.py` and `git show HEAD:…` into the scratchpad, then the scratch comparator
  `s3-r8/cmp.py` → `files=4547 (x2 read modes) diffs=0 status_lines=150 approved=8 files_with_unicode_seps=12 files_with_CR=0`.
- Scratch probe `s3-r8/probe.py` → the CL8-L1 and CL8-I1 results above; `fuzz total 1508597 new-only approvals 0`.
- `python3 scripts/check-goal-status.py --self-test` → `73/73 self-test cases passed`. The CANNOT RUN / Permission denied lines
  above it are the self-test's own fixtures.
- `python3 scripts/check-goal-status.py` → `goal status OK — 76 of 216 document(s) declare a state`.
- `python3 scripts/goal-tree.py --self-test` → `765/765 self-test cases passed`, rc 0.
- `python3 scripts/check-plan-code.py --mutate . --only scripts/check-goal-status.py` → `43 mutation(s), 43 killed, 43 attributed to
  the case each names, 0 survivor(s)`, rc 0.
- `grep` over `scripts/mutations/*.json` and `scripts/goal-tree.py` for `head_lines` and separator literals → the basis of CL8-L1.

VERDICT: CONVERGED
