Reviewed head: 0463b1d39dc06ff58a40bed310e6bc696d18832b

# Explain wave 3, Task 5 — review round 1, Claude half

Reviewed: `git diff 9a2dd8af8..0463b1d39` against the plan's Task 5 and the spec's P2 to P6.
Method: the real command twice (one accepted, one interrupted), the self-test once, and `accept_wave3` called with
16 stand-in worlds, generators and drivers, plus 9 altered copies of the module held in memory. No file here was changed.

## Findings

### CL-1 — MAJOR — `scripts/check-explain-waves.py`, `accept_wave3` (steps 1 and 4), `first_page_faults`

**Claim refuted:** A and B: rc 0 only when every step was met, on what a new reader gets.

**What is true.** The first page's tray is never looked at. Step 1 judges the page built after the copy command, but
`first_page_faults` does not read `id="qbox"`. Step 4, `w3-tray-on-first-page`, calls `tray_seen`, which builds again
and drives that page. By then step 2 has built the features page several times in the same folder and left
`backlog-table.html` and a `goal-tree.html` there. So a first page with no tray is accepted when a later build has one.
P4 is about "that first page", "the page of P2", and P2 starts from an empty page root.

**Evidence.** A stand-in generator whose first features page has no `qbox`, and whose later ones have it:

    STEP 1 w3-no-tree-refusal: MET — exit 2 naming docs/features.md, and its one copy command leads to the page
    ...
    STEP 4 w3-tray-on-first-page: MET — qbox, one POST to /questions, ✓ Sent, ...
    acceptance: rc 0 — accepted: every step MET

This is a false success by construction. It is MAJOR and not BLOCKER because it takes a generator that fails only on its
first build: I did not see the shipped generator do that, and the separate target `w3-tray-on-first-page` builds in a
fresh world. The generator does treat a first build differently (the seed-page retry), so the case is not idle.

**Fix.** Judge the tray on the page step 1 made: at the least, `id="qbox"` in `seen["after"]["html"]`, NOT MET when
absent. Better, serve and drive that page before the links step adds other pages. Add a case with the stand-in above.

### CL-2 — MINOR — `w3_tray_rule`, `w3_refresh_rule`, `dead_links`, as `accept_wave3` uses them

**Claim refuted:** C, and the docstring: CANNOT RUN "is any step that could not read its subject".

**What is true.** `request` returns `(None, "no HTTP response: …")` when no answer came. The rules read that as a wrong
answer, so the step is NOT MET, rc 1.

**Evidence.** Stand-ins where the request got no response:

    STEP 5 w3-no-runner-refresh: NOT MET — POST /regenerate answered None, not 400; ...: no HTTP response: timed out
    acceptance: rc 1 — NOT MET: step 5; the run stopped there
    STEP 4 w3-tray-on-first-page: NOT MET — GET /features answered None: the tray was not driven
    acceptance: rc 1

For the links I read the code only: `dead_links` has the same "answered None" branch. No false acceptance follows.

**Fix.** In the three `_seen` functions, raise `NotRun` with the text when the status is None. If a server that never
answers is meant to be a failure of the page, say so in the docstring instead.

### CL-3 — MINOR — `_w3_accept_cases`, the case "however the acceptance ends, …"

**Claim refuted:** H: a case's name claims only what it shows.

**What is true.** Two parts of the name are not tested.

- "However the acceptance ends": no run in the case ends by an exception or a Ctrl-C. Moving the removal of HOME out of
  `finally`, to after the loop, leaves all 10 acceptance cases green.
- "No server is left on its port": only `free`, the port of the accepted run, is probed. The runs `tray-fails` and
  `no-driver` pick their own ports, which nothing records or probes.

The code itself is right in both respects (see E); only the cases are short.

**Fix.** Add a run whose driver raises `KeyboardInterrupt`, and assert that HOME is gone. Give each run in the case a
recorded port and probe them all. Otherwise narrow the name.

### CL-4 — MINOR — `accept_world`

**Claim refuted:** E: whatever ends the run, the temporary HOME is gone.

**What is true.** `iso.build_world` is called outside the inner `try` that removes HOME. The real `build_world` makes
`home/` first and then writes links and files, so a failure part way (a full disk, a Ctrl-C) leaves HOME behind.

**Evidence.** A `build_world` that makes `home` and then raises `OSError("disk full")`: `CANNOT RUN: OSError: disk full`,
rc 2, and `world/home` is still there. It is an almost empty folder inside the caller's own folder, so little is lost.

**Fix.** Put `build_world` inside the `try` and remove `wd / "world" / "home"` on failure.

## Held

- **A**, apart from CL-1. Not accepted: a generator that raises NotRun (rc 2), an empty page (rc 1), a driver that cannot
  run (rc 2), no HTTP response (rc 1). A generator or driver returning None, or raising ValueError, raises out of
  `accept_wave3`; `accept_main` turns any exception into CANNOT RUN, rc 2. By reading: empty rows, nodes or slugs are NotRun.
- **B**, apart from CL-1. The real command, in a folder whose path has a space: rc 0, five steps MET, 45 held words
  printed, 13 s. The copy command is run as printed, and only when it equals the one worked out here.
- **C**, apart from CL-2. A run stopped by a verdict names the failing step and no later one. One ended by an exception or
  a Ctrl-C prints the steps already judged and the cause, and does not name the step it was in.
- **D.** Non-empty folder and a file: refused, rc 2, nothing written. Unwritable: rc 2, nothing in it. A missing nested
  path and a symlink to a missing folder are both made and used.
- **E**, apart from CL-4. SIGINT to the real command's process group during step 4: the three judged steps are printed, then
  `CANNOT RUN: KeyboardInterrupt`, rc 2; HOME gone, the caller's folder kept, no process of that world left. The
  caller's HOME and TMPDIR were empty after every run.
- **F.** `--port 7391` is refused before the folder is made. `free_port` compares with 7391 before it probes. A taken port
  leads to the next one (the suite's case, green).
- **G**, by reading the before and after. Wave 2's lines and refusals are the same. Two differences, neither harmful: a
  refused preflight or tree now removes HOME, and a finder's port is probed and replaced when taken. The two `free_port`
  cases still test their names.
- **H**, apart from CL-3. Each of the six new mutations, applied in memory, turned red the case it names. The three
  re-anchored edits say the same thing as before; all anchors resolve once (126 manifests).
- **I.** Self-test: `365/365 self-test cases passed`, 99 s. The manifest gained six entries, 270 to 276.
  `check-sweep-growth.py` is OK: 2,126.8 s predicted growth against 2127 s allowed.

## Not checked

- A: a real generator that hangs until its time limit; read only.
- E: a Ctrl-C during `build_world`, and SIGKILL, which no code can clean up after.
- F: I did not trace the network calls of the real run; that 7391 is never contacted is from reading and the cases.
- G: wave 2's real acceptance was not run before and after; its self-test cases were.
- H: the three re-anchored mutations were read, not applied.
- I: the 178 s was not re-derived by timing the mutations. The older mutations and `--wave 3 --run` were not run, as the brief says.

VERDICT: NOT CONVERGED
