<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX-1 — BLOCKER: concurrent builds can remove a newly installed tray

[gen-features-page.py — `write_page`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t3/scripts/gen-features-page.py:1427)

**Claim A:** Two runs cannot cause a page with a tray to lose it.

**Evidence:** `kept` is sampled before composition and never checked again. In an isolated threaded probe, both runs observed no page; the successful composer installed a page with all tray markers, then the failed composer used its stale `kept = False` and replaced it with `trayless`. Both calls returned success. The final file contained `trayless`.

**Fix:** Serialize builds targeting the same page, including the read of its existing state and both renames. Add a deterministic concurrent regression case.

### CX-2 — MAJOR: the printed copy command fails from a subfolder

[gen-features-page.py — `main`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t3/scripts/gen-features-page.py:2979)

**Claim C:** The one printed copy command works where the user stands.

**Evidence:** In an isolated project, invoking the generator from `scripts/` with `docs/features.md` missing exited 2 and printed `cp scripts/features-template.md docs/features.md`. Running that exact command from the same folder exited 1: `scripts/features-template.md` did not exist relative to that folder.

**Fix:** Print a shell-quoted command with paths resolved relative to the caller, or absolute source and destination paths. Test both missing files from a subfolder, including a path containing spaces.

### CX-3 — MAJOR: an undecodable existing page is treated as safe to replace

[gen-features-page.py — `_keeps_tray`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t3/scripts/gen-features-page.py:1378)

**Claim A:** A non-UTF-8 page is preserved on a failed composition.

**Evidence:** The function decodes with `errors="replace"`, then treats missing markers as proof that the page has no tray. An isolated probe with bytes `b'\xffno known markers'` returned `False`; a failed compose can consequently replace that file and report success. The generator has not established what the undecodable file contains.

**Fix:** Decode strictly and treat `UnicodeDecodeError` like an unreadable page. Add an end-to-end case asserting unchanged bytes, exit 1 and the `FAILED` line.

### CX-4 — MAJOR: output-directory creation bypasses the failure reporter

[gen-features-page.py — `write_page`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t3/scripts/gen-features-page.py:1427)

**Claim A:** An unwritable output folder ends with exit 1 and one page-naming `FAILED` line.

**Evidence:** `page.parent.mkdir(...)` precedes the `try`. In an isolated probe, placing a regular file where the output’s parent should be raised `FileExistsError` out of `write_page`, instead of returning a reason for `main` to report. Permission failures at that operation take the same unguarded path.

**Fix:** Include directory creation in the guarded operation and route its error through the normal `FAILED` reporter. Exercise an unwritable parent and a file in the parent path.

### CX-5 — MAJOR: shared bytecode can conceal a box’s edited script

[gen-features-page.py — `_root_bytecode`, `_root_run`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t3/scripts/gen-features-page.py:1503)

**Claim G:** A box’s edits are always what its child imports.

**Evidence:** The harness distributes timestamp-based `.pyc` files before `prep` edits scripts. Python accepts one when source size and integer modification time match, even if the contents differ. In an isolated reproduction, I compiled `value = 1`, copied its cache, changed the equal-length source to `value = 2` while retaining the timestamp, and imported it with `PYTHONDONTWRITEBYTECODE=1`; the result was `1`. That can make a case or mutation exercise the wrong script.

**Fix:** Do not supply cached bytecode for scripts a preparation can change, or use checked hash-based caches and verify them. Add a same-size, same-second edit case.

### CX-6 — MINOR: the re-anchored composer-working-directory mutation conflates two changes

[gen-features-page.json — cut J composer mutation](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t3/scripts/mutations/gen-features-page.json:1194)

**Claims E and G:** The re-anchored mutation still tests the behavior in its name.

**Evidence:** The mutation simultaneously adds `cwd=ROOT` and replaces the normalized `env` with `os.environ`. The case uses a relative root. The latter edit alone makes that root relative to the changed working directory; with the normalized absolute environment retained, changing only `cwd` does not establish the failure the case asserts. Thus a red result does not show that the named working-directory change was detected.

**Fix:** Split the mutations and give each an observation that fails for that edit alone, or rename and scope the combined mutation to the behavior it actually tests.

## Held

- **A:** The ordinary private-file path validates the composed page before replacing an existing tray page, and its `finally` removes the private folder on normal returns. This does not hold for the race and error paths in CX-1, CX-3 and CX-4.
- **B:** The shared `seed_retry` rule permits one retry only for a nonzero result naming the remedy and an existing seed; the code has a trayless success path when there is no tray to protect. I did not independently run every first-build variant.
- **C:** Each missing input is refused with one command, but the command is not portable to the caller’s folder (CX-2). After copying the template beside a project’s own backlog, G7 can refuse unclaimed areas without naming the area or remedy. That is unhelpful, but the spec explicitly does **not** claim that a faulty tree is named to the user; P7 preserves existing behavior, so I do not classify that G7 message as a defect of this task.
- **D:** The implementation makes the composer’s root, output and excluded page absolute; the fragment name follows the output stem. The nine-setting and symlink comparisons are present, but I did not independently run the complete matrix.
- **E:** `seed_retry` is shared and the two backlog mutations were re-anchored. I did not establish behavioral equivalence for every previous backlog input or run its full suite; CX-6 concerns the separately re-anchored features mutation.
- **F:** The changed rendering removes the specified legend and self-test text, and marker equality is asserted. I did not independently inspect every rendered word in both project worlds.
- **G:** CX-5 and CX-6 refute the claimed reliability of the cases and the working-directory mutation.
- **H:** The template appears in both shipping-set locations and the component map; `WAVE3_REQUIRED` and W3-2 match in the diff. The growth row and price record their estimate and basis. I did not verify their measured timings or all pinned counts.

## Not checked

- **A:** I did not kill a running build, test actual permission-denied filesystem access, or exhaust symlink and directory output cases.
- **B:** I did not run the full retry matrix or browser tray interaction.
- **C:** I did not run the printed backlog-template command from every caller location.
- **D:** I did not independently run all nine settings or compare every refusal.
- **E:** I did not run the full backlog suite or its older mutations.
- **F:** I did not run a full rendered-page comparison against both worlds.
- **G:** I did not run every new or changed mutation.
- **H:** I did not run the wave command, CI, the mutation sweep, or independently measure suite cost. The stated known omissions remain outside the findings.

## Loosening answers
LOOSENING-CHECK ad436a24ec02: not a loosening
LOOSENING-CHECK baa69b4c7a3a: not a loosening
LOOSENING-CHECK 3feb3da29a36: not a loosening
LOOSENING-CHECK 2a9333afb5e1: not a loosening
LOOSENING-CHECK 44e70b3973e0: not a loosening
LOOSENING-CHECK afb3cbbd2361: not a loosening
LOOSENING-CHECK 1341662a562e: not a loosening
LOOSENING-CHECK 0e7d89764938: not a loosening
LOOSENING-CHECK a5885f8c50fb: not a loosening
LOOSENING-CHECK 61b56fe3b641: not a loosening
LOOSENING-CHECK 19efb041721d: not a loosening
LOOSENING-CHECK 06627db15ea6: not a loosening
LOOSENING-CHECK c456985faff0: not a loosening
LOOSENING-CHECK aff564c769bf: not a loosening
LOOSENING-CHECK be92a3e27dba: not a loosening
LOOSENING-CHECK 95401cfe3864: not a loosening
LOOSENING-CHECK 6173ce8611ea: not a loosening
LOOSENING-CHECK 171db387e22d: not a loosening
LOOSENING-CHECK dadc22d91520: not a loosening
LOOSENING-CHECK 8e848fca6f4d: not a loosening
LOOSENING-CHECK 2fe84b13c761: finding: a failed composer can now produce a successful trayless page when no existing tray is detected
LOOSENING-CHECK 4ab5416b2f92: finding: a failed composer can now produce a successful trayless page when no existing tray is detected
LOOSENING-CHECK b66219c58705: finding: a nonzero composer result or missing composed page can now produce a successful trayless page when no existing tray is detected
LOOSENING-CHECK 96613b592f68: finding: a failed composer can now produce a successful trayless page when no existing tray is detected
LOOSENING-CHECK 437bb6c3b8aa: finding: a failed composer can now produce a successful trayless page when no existing tray is detected
LOOSENING-CHECK f2f0cfbe5168: finding: a failed composer can now reach the wrote line when no existing tray is detected
LOOSENING-CHECK 745c369921b3: not a loosening
LOOSENING-CHECK 76be454c645b: not a loosening
LOOSENING-CHECK f7860de9e033: not a loosening
VERDICT: NOT CONVERGED
