# Architecture review: the mark of a compaction that has begun (backlog #1106)

Reviewed head: 69593cb194532db1107ccdd8b20b0f86f0d4b02f

Component: `leave_mark`, `live_since`, `remove_marks`, `take_mark` and THE MARK in `scripts/compaction-state.py`, the filter `.claude/hooks/compaction-warn.sh`, and their cases. Everything "run" below ran in a clone of this head in a temporary folder, with `CLAUDE_PROJECT_DIR` set to it: macOS (APFS), Python 3.14; the stand-alone runs also in `yps-py312-ci` (Linux, 3.12).

## 1. What it must tell, to whom, and what each wrong answer costs

It must tell ONE agent, the one whose context is being compacted, at its next tool call, before the switch. The backlog row's own failing observation asks for no more: "a compaction whose preparation is followed by a tool call reaches the switch without that line".

| Wrong answer | Cost | Closed by |
|---|---|---|
| never told | the whole feature: the handoff file is as old as the agent's last thought of it (1 to 17 minutes of work) | each mark is a file of its own, removed only by the call that read it |
| told to another agent | that agent is interrupted or writes a handoff that is not its own, AND the owner's mark is used up, so the owner is never told | the owner part of the name, compared whole (`name.partition(OWNER_END)[0] != mine`) |
| told twice | the same note, about 110 words, a second time in the context; the agent updates the file once | nothing, and nothing is needed (answer 3) |
| a dead mark left | 1 ms more per tool call (the hook's header: 12 ms with no mark, 13 ms with another session's); no Python, no telling | the owner's next call or restore, which removes every dead one |

Only the first two are worth code. Rounds 1 and 2 found the first; round 3 found the third.

## 2. Thrashing in one design, or unrelated edges?

Thrashing in one design, at one line: which call takes a mark. Round 1 (CX-1): one name for each owner, read and then unlinked, so a mark left between the two was lost. Its fix, a claim by rename, caused round 2's CX2-1: a claimed name hides a fresh mark while it is given back. Its fix, a name for each mark and a bare `unlink`, caused round 3's CL3-1: two unlinks of one name can both succeed. Each fix bought "exactly one call tells" with another exclusive step, and each exclusive step had an edge. The proposed fix of CL3-1 is a rename again. CL3-2 and CL3-3 are not part of this: other functions, not caused by these fixes.

The faults changed kind on the way. Rounds 1 and 2 LOST a mark. Round 3 only repeats one. The structure of round 2 already makes the loss impossible; what is left to argue about is a demand nobody is hurt by.

## 3. Must exactly ONE call tell? No.

Run, two threads behind a barrier, one name, 3000 rounds: bare `os.unlink` both succeed 2838 times on macOS and 0 on Linux; `os.replace` to two names both succeed 0 times on both. `take_mark` at this head, 2000 rounds: both told 299 on macOS and 0 on Linux; NONE told 0 on both. So every race that is left tells more, never less.

| | (a) today plus a rename before the unlink | (b) at least once | (c) no removal by the tool-call hook |
|---|---|---|---|
| makes impossible | CL3-1 | CL3-1 stops being a fault: it is the stated bound | CL3-1, if the "told" file is made with `O_EXCL` (not measured) |
| CX-1, CX2-1 | stay closed (by the names, not by the rename) | stay closed | stay closed |
| new edge | a `.taken-*` file after a kill; a folder in `.marks` is renamed before its unlink fails; a third exclusive step at the line that thrashed | none: no code changes | a second file for each mark with its own cleanup; the shell must read it, or Python starts at every call for 30 minutes (196 ms each). With expiry alone the agent is told at every call |
| code | +5 lines | 0 | not built: more state than (a) |
| cases | +2, one red only by chance (8 % a round on macOS, never on Linux) | 1 renamed | new |
| mutations | 1 anchored again, 1 or 2 new at 6.54 s each, with 0.2 s of allowance left | 2 `expect` names | new |

(b) is chosen. (a) is sound as far as I can see, but it spends code, a chance-driven case and sweep time to save 110 words, on the line where two such steps have already failed. The case is NOT weakened to "at least one": in every order it can drive (the second call between two steps of the first) exactly one still tells, and its two mutations still go red. Only its name stops claiming this for calls that truly overlap. Run with two mutants applied at once ("a mark another call took first is told a second time", "the oldest of an agent's marks gives the time"): 195/197, the two renamed cases red under their exact new names. The note to the agent loses "This is said once."; "with no further notice" stands in the sentence before it.

## 4. What else can be deleted

- **The cleanup when a mark is left** (`remove_marks(dfd, now)` in `leave_mark`), with its case and its mutation: YES. After a mark is left, its owner's next call, or its restore, runs `take_mark`, which removes every dead mark. Run without the line: a dead subagent mark and an unreadable one are both gone after the owner's call (macOS and Linux). Until then a dead mark costs 1 ms a call. It also takes PreCompact out of the set of processes that remove marks, and frees 6.54 s of sweep.
- **The older form without `+`**: YES, the words only. No line of code is for it: `partition` and the shell's `${n%%+*}` leave such a name whole. It was never on master: `git grep '\.marks' origin/master -- scripts/compaction-state.py .claude` finds nothing; it was born in 367799762 and retired in 20b53950f, both on this branch. The main checkout's `.marks` folder was empty when I looked. The docstring sentence, one fixture line and five words of a case name go.
- **The clock slack**: NO. Without the test for a future time, `warning` formats any number: `time.localtime(1e30)` raises OverflowError (run), after the mark is already removed. With the test and without the slack, a hook that began 5 s before a mark was left removes it as "future", and its owner is never told (the case "a mark left while a hook that began a few seconds EARLIER").
- **The dot files**: NO. A mark is written under a dot name and renamed, so no reader sees half a mark and removes it as unreadable. The removal of dot files 30 minutes old could go (the shell's `*` does not match them, run), but that saves two lines and leaves files that nothing else deletes.
- **Removal by the restore**: NO. Without it the agent is told "has begun" after the switch.

## 5. Decision: CHANGE, by deleting

Four files, 18 lines added and 39 removed. In `compaction-state.py`, 12 added and 20 removed; of running code, one line and one sentence of the note go, and nothing is added. Run on the patched clone: 197/197 (198 less the deleted case); `check-plan-code.py --anchors .` clean; `check-sweep-growth.py` covered; `bash -n` on the hook. The Python and shell part, with no context lines:

```diff
diff --git a/.claude/hooks/compaction-warn.sh b/.claude/hooks/compaction-warn.sh
--- a/.claude/hooks/compaction-warn.sh
+++ b/.claude/hooks/compaction-warn.sh
@@ -2 +2 @@
-# PostToolUse and PostToolUseFailure, every tool: tell the agent ONCE that an automatic compaction of its context has
+# PostToolUse and PostToolUseFailure, every tool: tell the agent that an automatic compaction of its context has
diff --git a/scripts/compaction-state.py b/scripts/compaction-state.py
--- a/scripts/compaction-state.py
+++ b/scripts/compaction-state.py
@@ -84,5 +84,7 @@ A restore removes its own agent's marks: every one it finds, for the compactions
-old, dated in the future (over CLOCK_SLACK) or unreadable is removed by the next call that starts Python: an agent's own mark, a
-restore, or a later automatic compaction. One of the older form, with no `+<random>`, is read and removed like any other.
-  ⚠ BOUNDS: an agent that makes no tool call before the switch is not told. Of two calls of one agent at once, the one whose
-unlink succeeds tells; if two marks lay there, each call can take one, and both tell. A process killed between unlink and answer
-loses that one warning. The hook starts Python for a mark unless it can PROVE it is another agent's (its ids are not in the
+old, dated in the future (over CLOCK_SLACK) or unreadable is removed by the next call that starts Python: an agent's own mark or
+a restore.
+  ⚠ BOUNDS: an agent that makes no tool call before the switch is not told. Calls of one agent that OVERLAP tell AT LEAST once,
+and each of them can tell: each can take one of two marks, and on APFS two unlinks of one mark can both succeed (measured 12-28:
+2838 of 3000 on macOS, 0 of 3000 on Linux). A second telling costs a few lines of context; an exclusive take was tried twice
+and each time lost a mark (review rounds 1 and 2), so none is made. A process killed between unlink and answer loses that one
+warning. The hook starts Python for a mark unless it can PROVE it is another agent's (its ids are not in the
@@ -748 +749,0 @@ def leave_mark(home: Path, session_id: str, agent: str | None, now: float) -> st
-        remove_marks(dfd, now)   # here too: the shell filter starts no Python for a mark that is another agent's
@@ -814 +815 @@ def warning(home: Path, agent: str | None, began: float, event) -> str:
-            f"further notice, and what you do from here on may be missing from it. {todo} This is said once.")
+            f"further notice, and what you do from here on may be missing from it. {todo}")
@@ -2789 +2790,2 @@ def _self_test_body() -> int:
-        case("⭐ #1106 r2: of two calls of one agent at once exactly ONE tells, and the mark the other took is no failure",
+        case("⭐ #1106 r2: a second call of one agent that runs between two steps of the first: ONE tells, and the mark the other "
+             "took is no failure",
@@ -2795 +2796,0 @@ def _self_test_body() -> int:
-        (marks / "S-two").write_text(json.dumps({"epoch": 20030.0}))   # the older form: one name for each agent
@@ -2799 +2800 @@ def _self_test_body() -> int:
-        case("⭐ #1106 r2: each mark is a file of its own; one call takes ALL of its agent's, one of the older form too, and tells once, "
+        case("⭐ #1106 r2: each mark is a file of its own; one call takes ALL of its agent's and tells once, "
@@ -2802 +2803 @@ def _self_test_body() -> int:
-             (["S-gone"] + ["S-two"] * 4 + ["S-two-b", "S-two.aq1"], True, None, ["S-two-b", "S-two.aq1"]))
+             (["S-gone"] + ["S-two"] * 3 + ["S-two-b", "S-two.aq1"], True, None, ["S-two-b", "S-two.aq1"]))
@@ -2838,9 +2838,0 @@ def _self_test_body() -> int:
-        leave_mark(one, "S-dead", "a1", 20000.0)
-        elsewhere = root / "other-project"
-        elsewhere.mkdir()
-        leave_mark(elsewhere, "S-dead", "a1", 20000.0)
-        hook("--snapshot", one, "S-next", fresh, child=dies, trigger="auto")
-        case("#1106 r1: a compaction that leaves its own mark removes the dead ones, so they do not wait for a call that starts "
-             "Python; another project's marks are not its own to remove",
-             (left_marks(), len(os.listdir(elsewhere / marks.relative_to(one)))), (["S-next"], 1))
-        clear_marks()
```

The rest is mechanical, and was applied in the same runs:
- `scripts/mutations/compaction-state.json`: the entry "#1106 r1: a compaction that leaves its mark removes no dead one" is deleted; the two `expect` lines that name the "two calls" case and the two that name the "each mark is a file of its own" case take the new names, exactly as the cases spell them (each is one string in the manifest, two pieces in the source).
- `scripts/mutations/expected_mutations.py`: `"scripts/compaction-state.py": 145` becomes 144, with the reason in its comment.

**CL3-1** is closed by this text, and its rename is NOT folded. **CL3-2** (`put_snapshot`) and **CL3-3** (`live_since`, and the entry "#1106 r1: another agent's unreadable mark is live") are untouched: their fixes fold as the round 3 review wrote them. The pin they start from is 144, and the freed 6.54 s is theirs to use.

## Not checked

- A real compaction by the harness, and whether it starts the hooks of parallel tool calls together.
- The self-test on Linux and in CI: only the stand-alone thread and cleanup runs were made in the container.
- The other two entries whose `expect` was renamed ("a mark another call took first is a failure", "a session takes the marks of every owner whose id begins with its own"): the names match by text, the mutants were not run. No sweep was run.
- Option (c) was reasoned, not built. `O_EXCL` under overlap on APFS was not measured.
- Whether the harness shows two identical notes or one. The cost in answer 1 assumes two.
- The 1 ms for a dead mark is the hook header's figure of 12-28, not measured again.

DECISION: CHANGE
