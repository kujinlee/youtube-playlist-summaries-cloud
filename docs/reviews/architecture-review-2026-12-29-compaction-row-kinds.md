# Architecture review: which transcript rows tell the compaction hook the size and the model (backlog #1118)

Reviewed head: 406e553680f848d994f3203b1cefef50d2b76159

Component: in `scripts/check-compaction-boundary.py`, `scan` (keys `ctx`, `model`, `switched`), `SWITCH_STARTS`, `FAILED_CALL`, their readers in `evaluate`, the docstring on L and W, and the "#1118" cases. The script at this head is that of `ba4ff6737`. Read first: `CONTEXT.md` (it has no term for this component), ADR-0014 (a guard's `main` is drivable: every case below goes through `main`), and the arming condition. No ADR is re-argued. The owner's setting of 200,000 and forced limit of 300,000 stand.

Everything "counted" was counted on 12-29 16:30 over the 1,350 transcript files of this project (7 main-thread files, 1,343 subagent files, 965,147 rows, 0 unparsable), by keys, type, subtype, model and usage. No message text was printed; two constants were compared with the start of a text.

## 1. The rows that bear on size or model

| Kind of row | Main thread | Sidechain | Gives |
|---|---|---|---|
| Reply: `assistant`, a real model id, usage above 0 | 48,122 | 115,646 | the size and the model of the call just made |
| `assistant`, model `<synthetic>`, usage 0, `isApiErrorMessage` false, `closesQuietTurn` true | 94 | 0 | nothing: the harness's own end of a quiet turn |
| `assistant`, model `<synthetic>`, usage 0, `isApiErrorMessage` true, an `error` field | 2 | 3 | nothing: a failed call. The `error` values are `rate_limit` (2), `authentication_failed` (2), `server_error` (1) |
| `attachment` of type `model`, with `identity.modelId` | 695 | 2,344 | the model in use, named by the harness |
| `user` row whose text begins as the `/model` command, or as its "Set model to" line | 1 and 1 | 0 | a switch happened; no model id in a field |
| `system` row that begins so | 0 | 0 | never written here; today's code reads it |
| `system`, `compact_boundary` | 687 | 1,004 | the size before it is no longer the size |
| `api-request`, with `params.model` | 22,872 | 58,406 | the model of a call, written when the call is sent, so after the offer |

Not on disk at all: a reply with a usage and no model name (0 of 163,768), a real-model row marked as an error (0), a real-model row with a usage of 0 (0), a `<synthetic>` row without the `isApiErrorMessage` key (0 of 99).

**The model notice is the row today's code does not read.** Of the 695 in the main thread, 695 name the model of the next reply. They are written at a session's start (7), after each compaction (687) and after the one switch (1). At that switch (2026-12-24, `claude-opus-5-5` to `claude-opus-5-6`) the two text rows came first, the notice came with the next prompt 14.8 s later, and the call was sent 3.8 s after the notice.

**Which of them come between the last reply and an offer.** Before the 687 compactions of the main thread: a tool result (560), a prompt or notification (118), a quiet-turn row (1), a switch (0), a failed call (0), a model notice (0). The model of the reply before each compaction and of the reply after it was the same 687 times of 687. Before 1,918 logged offers that could be placed in a transcript (of 2,722; the log does not tell a subagent's offer from the main agent's): a quiet-turn row 47 times, a model notice 5, a compaction mark 5, a switch 0, a failed call 0.

**The model called next, tested on every call.** Over the 25,908 calls of the main thread, the model named by the last reply was not the model that replied 1 time (the switch). With the model notice read as well: 0 times. Today's note would have put the limit at 200,000 before 92 calls: 89 after a quiet-turn row, 2 after a failed call, 1 after the switch. In all 92 the model that replied was a 1M model, so the note was wrong 92 times of 92.

## 2. What each wrong answer costs

**Early (a compaction taken while an agent runs).** The coordinator's context is replaced by a lossy summary in the middle of work; that is the defect the hook exists for, and it is what master does on every offer at the owner's setting (2,515 of the 2,722 logged offers were `allow-ceiling`). It is recoverable, and it is the common case: a coordinator ends a turn quietly because an agent is running, so the quiet-turn row is the last assistant row at the next offer. Round 3 measured 73 of the 94 with an agent or Monitor open.

**Late (a hold past the limit of the model called next).** It needs a model that takes 200,000 while the hook believes 1M. The next call is then refused as too long. What Claude Code does after that is NOT MEASURED: no such row is on disk. The hook does not wedge: `/compact` is always allowed, and so is an offer after 5 quiet minutes or once the signal clears.

**At the limit on a 1M model.** With the owner's setting the hold ends at 300,000, which is 30% of 1M, so the limit is never near. The risk is only that "1M" is wrong. It is documented, not measured: no model in this project has been called above 176,561 tokens (main thread 173,574), because master never held. The first hold above 200,000 will be the first observation.

**How likely.** Early by a quiet-turn row: 47 of 1,918 placed offers today, and more once sessions stay in the range from 160,000 to 300,000. Late by a switch: 1 switch in 25,908 calls, between two 1M models, and none near an offer; the main thread has only ever called `claude-opus-5-5` and `claude-opus-5-6`. Late by a failed call: it cannot be, a failed call changes no model.

## 3. Thrashing, in one design

It is thrashing in one design, not unrelated edges. `scan` keeps one answer ("the model called next") in two places: `model`, set by a reply, and a yes-or-no note `switched` that means "do not trust `model`". Every kind of row that is not a plain reply then needs its own decision on the note: does it set it, clear it, or leave it. Round 1 added the note for two text rows. Round 2 found a row that cleared it wrongly (CX2-1) and a row type with no case (CX2-2). The fold added a second meaning to the same note (a failed call). Round 3 found that this meaning was taken from the row's name, not its fields (CL3-1), that its clauses had no cases (CL3-2), and that the text no longer matched (CL3-3). A fourth kind of row would cost a fourth condition.

**Does a failed call say anything about the model called next? No.** The row names no model. After both failed calls in the main thread the same model replied. The reason given in round 2 ("the failure may be a prompt that was too long") is not witnessed: the 5 failed calls on disk are a rate limit, a sign-in failure and a server error. A rate limit is most likely exactly when agents are running, which is when the hold matters.

**Does the switch note earn its place? No, and a better source exists.** It reads message text at two prefixes in two row types, one of which has never been written. It gives 200,000 whatever the new model is, so it was wrong at the only switch on disk. And the harness writes the new model's id in a field of its own row before the call. Reading that row gives the right limit for the new model, in both directions, with no note to set or clear.

## 4. The designs compared

| Design | Makes impossible | Opens | Lines, cases, mutations |
|---|---|---|---|
| (a) today | none | CL3-1 stands: 89 of 92 noted calls are quiet turns | none |
| (b) the note set only when `isApiErrorMessage` is not false | CL3-1 | keeps the note and both its meanings; a rate limit still ends the hold; CL3-2 and CL3-3 need 2 cases and about 3 mutations more | about +12 lines, +2 to 3 cases, +3 mutations (97) |
| (c) a `<synthetic>` row gives nothing | CL3-1, CL3-2's first clause | the note stays for the switch, so CX2-1's question stays | about -2 lines, 1 case rewritten, mutations 94 |
| (d) one function names the kind (reply, switch, neither), `scan` acts on the kind | CL3-1; the next kind of row is one line in one place | with "switch" still read from text it keeps the note, CX2-1's question and the unwritten system row | about +10 lines, cases as (c), mutations 94 to 96 |
| (e) (c) or (d) without the note, the bound said in text | CL3-1, CL3-2 (first clause), CX2-1, CX2-2 | reopens CL-1 and CX-1 (round 1, Blockers) with words only | about -25 lines, -5 cases, mutations 84 |
| **(f) chosen: (d) with the kinds found in answer 1, and no note** | CL3-1, CL3-2, CX2-1, CX2-2; CL-1 and CX-1 answered by behaviour | a switch with no notice before the offer is judged by the old model until the first reply (a stated bound, late only from a 1M to a 200k model); the notice's shape is the vendor's | script +66 -59 lines; cases 122 to 120 (6 out, 4 in); mutations 94 to 89 (10 out, 5 in) |

(f) is one function, `row_gives`, that returns what one row gives: a reply gives the size and the model, the model notice gives the model, every other row gives nothing. `scan` keeps the last size and the last non-empty name. `SWITCH_STARTS`, the key `switched` and the two lines of `evaluate` that read it are deleted. Where (f) fails (no notice written), it behaves as (e); it is never worse than (e).

Run through `evaluate` in a scratch project and a scratch HOME, an agent open, a 1M reply at 250,000 first; the same at W 200,000 and W 300,000:

| Rows after the reply | Today | Patched |
|---|---|---|
| none | held | held |
| a quiet-turn row | **allowed** | held |
| a failed-call row (`rate_limit`) | **allowed** | held |
| a model notice naming a 200k model | **held** (limit 1M) | allowed (limit 200,000) |
| a model notice naming another 1M model | held | held |
| the `/model` text rows, then a notice of a 1M model (the switch on disk) | **allowed** | held |
| the `/model` text rows and no notice | allowed | held: the stated bound |
| the `/model` text rows, then a reply by a 200k model | allowed | allowed |

## 5. Decision: CHANGE

The patch below was applied to a copy of this head outside the repository. `--self-test` there: 120 of 120, rc 0 (122 before). Each of the 89 remaining mutations was applied by hand to that copy, one at a time, and the self-test run: all 89 went red through the case they name (`check-plan-code.py --mutate` was not run). Every remaining anchor occurs once in the patched script.

| Finding | Answer |
|---|---|
| CL3-1 | A `<synthetic>` row gives nothing, however it is marked. The case tries three marks (quiet turn, error, none) and the hold stays in each. |
| CL3-2, the model stays | The limit now hangs on `model` alone, so a changed model changes the verdict; the case also reads W from a `modelSettings` entry that only the real model has. Mutation "a `<synthetic>` row is read as a reply". |
| CL3-2, an unnamed row changes the size | The case sends an unnamed reply at 301,000 and asserts the logged size and the forced verdict. Mutations "a reply that names no model gives no size" and "a row that names no model replaces the model". |
| CL3-3 | Both sentences now say "the last row that names the model". |

| New case (all through `main`) | The mutation that turns it red |
|---|---|
| the model is the one the LAST naming row names: a model notice after a reply, a reply after a notice | "the harness's model notice is not read" |
| what is no model notice names nothing: another attachment, no id, a sidechain row, the text of /model | "any attachment that carries an identity names the model" |
| a reply that names no model (absent, empty, a list) gives its size and keeps the model | "a reply that names no model gives no size"; "a row that names no model replaces the model" |
| a `<synthetic>` row gives nothing, however it is marked: the size, the model and its own setting stay | "a `<synthetic>` row is read as a reply" |

Removed with the note: 6 cases (the switch by text, the reply that ends it, the unnamed row that does not, the failed call, text that only contains a switch, a switch in the parent's transcript) and mutations 83 to 88 and 90 to 93 of the manifest (counted from 0). The subagent rule itself keeps its own case and mutation.

For the fold, outside this patch: row 1118 of `docs/backlog.md` says twice that a switch and a `<synthetic>` row are "allowed early" and that the limit is then 200,000; both sentences must say what the docstring now says. The fold also owes `check-plan-code.py --anchors .` and the sweep-growth record, which should fall (5 mutations fewer).

### The patch

```diff
--- a/scripts/check-compaction-boundary.py
+++ b/scripts/check-compaction-boundary.py
@@ -16,7 +16,7 @@
                        hook that blocks on its own error would wedge the session. The reason goes to the log.
     allow-ceiling      context >= the ceiling: min(1.5 x W, 90% of the model's context limit L). The hard bound: a
                        signal that never clears (a stale sentinel, a lost notification) delays compaction to here and
-                       no further. L comes from the model of the last assistant message (`native_limit`, backlog
+                       no further. L comes from the last row that names the model (`row_gives`; `native_limit`, backlog
                        #1118): 1M for Opus 4.7 and later, Sonnet 5 and later, Fable, Haiku 5.5, and any `claude-` id
                        ending `[1m]`. DOCUMENTED (Claude Code's model configuration page, read 2026-12-29), NOT
                        MEASURED per model. So a W of 200k on such a model holds up to 300k, the owner's decision of 2026-11-06
@@ -26,12 +26,15 @@
                        with no `[1m]` in its id is compacted early. An id of another shape (a cloud provider's
                        spelling, absent) keeps the older rule: the SMALLEST documented window that can
                        hold W, 200k else 1M; ⚠ at a W above 200k that is LATE if the model takes only 200k.
-                       A `/model` SWITCH after the last usage (`scan`) makes L 200k until an assistant usage that names
-                       a model: the model called next is not the one named, and a cancelled `/model` errs early. ⚠ BOUND: a
-                       switch the transcript does not record, or records before the old model's last usage, is not
-                       seen. Built from recorded rows; NOT OBSERVED live.
-                       A FAILED CALL's row (model `<synthetic>`, usage 0) is not a reply: size and model stay, and L is
-                       200k until a real reply, as after a switch.
+                       TWO kinds of row name the model (`row_gives`): a REPLY, and the harness's MODEL NOTICE (an
+                       `attachment` row of type `model`, `identity.modelId`). A `/model` SWITCH is read from that notice, so
+                       L is the NEW model's own. MEASURED 12-29: all 695 notices in the main thread name the model of the
+                       next reply; the 1 switch on disk wrote one with the next prompt, 3.8 s before the call. ⚠ BOUND:
+                       a switch with no notice before the offer is judged by the old model until the first reply; with
+                       the old one 1M and the new one 200k that hold is LATE. NOT OBSERVED live.
+                       A row whose model is `<synthetic>` is no call's reply and gives NOTHING: size and model stay. Of
+                       the 99 on disk (12-29), 94 are the harness's own end of a quiet turn and 5 a failed call (rate
+                       limit, sign-in, server); none says anything about the size or the model.
                        `CLAUDE_CODE_DISABLE_1M_CONTEXT` makes L 200k for every model. The hook
                        reads it from its OWN environment; that Claude Code passes it on to a hook is NOT MEASURED. Its
                        documented value is 1; anything but empty, 0, false, no or off counts as set (the early side).
@@ -92,8 +95,8 @@
 
 W, READ, NEVER HARD-CODED. In precedence order: `CLAUDE_CODE_AUTO_COMPACT_WINDOW`; then the project's
 `.claude/settings.local.json`, `.claude/settings.json`, and `~/.claude/settings.json`, each read as
-`modelSettings[<model>].autoCompactWindow` before the top-level `autoCompactWindow`, where <model> is the last
-assistant message's model. The first file that SETS it decides; a file that exists but does not parse, or a value
+`modelSettings[<model>].autoCompactWindow` before the top-level `autoCompactWindow`, where <model> is the one that
+last row names. The first file that SETS it decides; a file that exists but does not parse, or a value
 outside 100000..1000000, is CANNOT RUN (the effective value is then unknown). ⚠ This precedence is the documented
 settings order, NOT MEASURED for this key; `--autocompact` on the command line cannot be seen from a hook at all.
 
@@ -153,8 +156,8 @@
 END_TYPES = ("idle_notification", "shutdown_response")
 
 NOTE_RE = re.compile(r"<task-notification>(.*?)</task-notification>", re.S)
-SWITCH_STARTS = ("<command-name>/model</command-name>", "<local-command-stdout>Set model to")   # the two rows of a switch
-FAILED_CALL = "<synthetic>"   # the model name of the row written for a failed call; its usage is 0 (98 of 98 measured 2026-12-29)
+NO_CALL = "<synthetic>"   # the model name of a row the harness wrote itself; 99 on disk 12-29: 94 end a quiet turn, 5 a failed call
+MODEL_NOTICE = "model"    # the attachment type that names the model in use (695 of 695 name the next reply's, 12-29)
 TEAM_RE = re.compile(r'<teammate-message teammate_id="([^"]+)"[^>]*>(.*?)</teammate-message>', re.S)
 EXPIRES_RE = re.compile(r"expires in (\d+)m")
 # The explainer QUESTION WATCHER (explainer-delivery.md §5), judged by EXACT TEMPLATES (r2, backlog #537). It waits on
@@ -211,18 +214,31 @@
     return m.group(1).strip() if m else None
 
 
+def row_gives(d: dict) -> tuple[int | None, object]:
+    """(the context size, the model) that ONE transcript row gives; None for what it does not give. PURE. The only place
+    a row's kind is judged for the size and the model (#1118): a REPLY (an assistant row with a usage, whose model is not
+    `NO_CALL`) gives both; the harness's MODEL NOTICE gives the model; every other row gives nothing."""
+    m = d.get("message") if isinstance(d.get("message"), dict) else {}
+    u, a = m.get("usage"), d.get("attachment")
+    if d.get("type") == "assistant" and isinstance(u, dict) and m.get("model") != NO_CALL:
+        return sum(int(u.get(k) or 0) for k in
+                   ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")), m.get("model")
+    if d.get("type") == "attachment" and isinstance(a, dict) and a.get("type") == MODEL_NOTICE:
+        return None, a["identity"].get("modelId") if isinstance(a.get("identity"), dict) else None
+    return None, None
+
+
 def scan(lines: list[str]) -> dict:
     """Read transcript records IN ORDER into what the decision needs. PURE.
 
-    -> {"ctx", "model", "switched", "last_at", "malformed", "agents": {tool_use_id: state}, "monitors": {tool_use_id: state}}.
-    `last_at` is the newest ACTIVITY (`ACTIVITY_TYPES`), `ctx` the last assistant usage, `model` the last one a usage row
-    named; a failed call's row (`FAILED_CALL`) gives neither. `switched`: after the row that named `model` came a failed call, or a user or
-    system row whose own text BEGINS as a `/model` switch does, so `model` may not be the one called next (#1118). `malformed` counts records
+    -> {"ctx", "model", "last_at", "malformed", "agents": {tool_use_id: state}, "monitors": {tool_use_id: state}}.
+    `last_at` is the newest ACTIVITY (`ACTIVITY_TYPES`); `ctx` is the last size and `model` the last non-empty name that a
+    row gave (`row_gives`, #1118). `malformed` counts records
     that are not a JSON object — the caller fails open on any, since one may be the completion that clears a signal
     (r1 Codex 5; measured 0 in the coordinator's 74,195 lines, so this costs nothing in practice). `lines` holds whole
     records only: `read_tail` drops a cut first line. Completion evidence is read only from non-assistant records, so
     the model quoting a notification is not one."""
-    out = {"ctx": None, "model": None, "switched": False, "last_at": None, "malformed": 0, "agents": {}, "monitors": {}}
+    out = {"ctx": None, "model": None, "last_at": None, "malformed": 0, "agents": {}, "monitors": {}}
     agents, monitors = out["agents"], out["monitors"]
     for line in lines:
         if not line.strip():
@@ -241,19 +257,12 @@
             out["last_at"] = at
         m = d.get("message") if isinstance(d.get("message"), dict) else {}
         content = m.get("content")
-        own = d.get("content") if d.get("type") == "system" else content
-        if d.get("type") in ("user", "system") and isinstance(own, str) and own.startswith(SWITCH_STARTS):
-            out["switched"] = True
+        size, named = row_gives(d)
+        if size is not None:
+            out["ctx"] = size
+        if isinstance(named, str) and named:   # a row that names no model keeps the last one named
+            out["model"] = named
         if d.get("type") == "assistant":
-            u = m.get("usage")
-            if m.get("model") == FAILED_CALL:
-                out["switched"] = True   # not a reply: the size and the model stay
-            elif isinstance(u, dict):
-                out["ctx"] = sum(int(u.get(k) or 0) for k in
-                                 ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
-                if isinstance(m.get("model"), str) and m["model"]:   # a row that names no model ends no switch
-                    out["model"] = m["model"]
-                    out["switched"] = False
             for x in content if isinstance(content, list) else []:
                 if not (isinstance(x, dict) and x.get("type") == "tool_use"):
                     continue
@@ -525,8 +534,6 @@
         # a subagent's payload names its PARENT's transcript, so the model read there is not the one compacting
         subagent = bool(str(payload.get("agent_id") or "").strip())
         native = native_limit(None if subagent else scanned["model"], env.get(ENV_NO_1M))
-        if scanned["switched"] and not subagent:   # the model called next is not the one read
-            native = CONTEXT_LIMITS[0]
         top, limit = ceiling(w, native)
         rec.update(ctx=scanned["ctx"], w=w, ceiling=top, limit=limit,
                    ceiling_by=("no-headroom" if top <= w else "1.5W" if top == int(CEILING_FACTOR * w) else "limit"),
@@ -1176,7 +1183,7 @@
     case("main --hook: reads the payload from stdin, prints the BLOCK decision, exits 0",
          (rc, decision(printed)), (0, "block"))
 
-    def offers(rows, env=None, w=200_000, after=(), sizes=None, **extra):
+    def offers(rows, env=None, w=200_000, after=(), sizes=None, home=None, **extra):
         """Each (model, ctx) offered at W with an agent running, through main(): stdin, a transcript file (that row,
         then the lines of `after`) and the scratch HOME's settings. -> [(rc, the decision or the snapshot's word, verdict, ceiling, ceiling_by)];
         the logged size of each goes to `sizes`."""
@@ -1184,7 +1191,7 @@
         for model, ctx in rows:
             d, payload, snap = world([asst(T0, ctx, model=model, uses=[A]), *after], settings=None, armed=False)
             (d / "home/.claude").mkdir(parents=True)
-            (d / "home/.claude/settings.json").write_text(json.dumps({"autoCompactWindow": w}))
+            (d / "home/.claude/settings.json").write_text(json.dumps(home or {"autoCompactWindow": w}))
             rc, out = _drive_main(json.dumps({**json.loads(payload), **extra}),
                                   {"CLAUDE_PROJECT_DIR": str(d), "HOME": str(d / "home"), **(env or {})}, T0 + 30, snap)
             rec = json.loads((d / ".claude" / LOG_NAME).read_text())
@@ -1211,39 +1218,43 @@
     SET = "<local-command-stdout>Set model to `Haiku 4.5` and saved as your default for new sessions</local-command-stdout>"
     SAID = note(T0 + 20, "go on")
     BIG = [("claude-opus-5-6", 250_000)]
+    OLD, NEW = "claude-haiku-4-5", "claude-fable-5-2"   # a 200k model and another 1M one
 
-    def system(text):
-        return json.dumps({"type": "system", "subtype": "local_command", "timestamp": stamp(T0 + 5), "content": text})
-    case("⭐ #1118 main --hook: a /model switch after the last usage is judged by 200k — both rows, either alone, a system row",
-         lambda: [offers(BIG, after=[*rows, SAID])[0] for rows in (
-             [note(T0 + 5, CMD), note(T0 + 5, SET)], [note(T0 + 5, CMD)], [note(T0 + 5, SET)], [system(SET)], [system(CMD)])], [NO_ROOM] * 5)
-    case("⭐ #1118 main --hook: an assistant row after the switch ends it: a 1M model is held again, a 200k one is not",
-         lambda: [offers(BIG, after=[note(T0 + 5, CMD), note(T0 + 5, SET), SAID, asst(T0 + 25, 250_000, model=m)])[0]
-                  for m in ("claude-fable-5-2", "claude-haiku-4-5")], [HELD, NO_ROOM])
+    def notice(model, kind="model", **more):
+        return json.dumps({"type": "attachment", "timestamp": stamp(T0 + 5), **more,
+                           "attachment": {"type": kind, "identity": {"modelId": model}}})
+    case("⭐ #1118 main --hook: the model is the one the LAST naming row names — a model notice after a reply, a reply after a notice",
+         lambda: [offers([first], after=[*rows, SAID])[0] for first, rows in (
+             (BIG[0], [notice(OLD)]), (BIG[0], [notice(NEW)]), ((OLD, 199_000), [notice(NEW)]),
+             (BIG[0], [notice(OLD), asst(T0 + 6, 250_000, model=NEW)]), (BIG[0], [notice(NEW), asst(T0 + 6, 199_000, model=OLD)]))],
+         [NO_ROOM, HELD, HELD, HELD, NO_ROOM])
+    case("⭐ #1118 main --hook: what is no model notice names nothing — another attachment, no id, a sidechain row, the text of /model",
+         lambda: [offers(BIG, after=[row, SAID])[0] for row in (
+             notice(OLD, kind="queued_command"), notice(None), notice([OLD]), notice(""), notice(OLD, isSidechain=True),
+             json.dumps({"type": "attachment", "timestamp": stamp(T0 + 5), "attachment": {"type": "model", "identity": OLD}}),
+             note(T0 + 5, CMD), note(T0 + 5, SET), result(T0 + 5, "tB", SET))], [HELD] * 9)
 
-    def unnamed(model):
-        row = json.loads(asst(T0 + 25, 250_000))
+    def unnamed(model, ctx=301_000):
+        row = json.loads(asst(T0 + 25, ctx))
         row["message"].pop("model", None)
         row["message"].update({} if model is None else {"model": model})
         return json.dumps(row)
-    case("⭐ #1118 main --hook: a usage row that names no model (absent, empty, a list) does not end a switch; one that does, ends it (W 300k)",
-         lambda: [offers(BIG, w=300_000, after=[note(T0 + 5, SET), SAID, *rows])[0] for rows in (
-             [unnamed(None)], [unnamed("")], [unnamed(["claude-opus-5-6"])],
-             [unnamed(None), asst(T0 + 26, 250_000, model="claude-fable-5-2")])], [NO_ROOM] * 3 + [HELD_450])
-    def failed_call():
-        sizes, lost, back = [], asst(T0 + 25, 0, model="<synthetic>"), asst(T0 + 26, 250_000, model="claude-opus-5-6")
-        got = [offers([("claude-opus-5-6", ctx)], w=w, after=after, sizes=sizes)[0] for ctx, w, after in (
-            (250_000, 300_000, [lost]), (460_000, 300_000, [lost]), (250_000, 300_000, [lost, back]), (250_000, 200_000, [lost]))]
+
+    def unnamed_reply():
+        sizes = []
+        return [offers(BIG, after=[unnamed(m)], sizes=sizes)[0] for m in (None, "", [OLD])], sizes
+    case("⭐ #1118 main --hook: a reply that names no model (absent, empty, a list) gives its size and keeps the model",
+         unnamed_reply, ([FORCED] * 3, [301_000] * 3))
+
+    def not_a_call():
+        sizes, mark = [], lambda **keys: json.dumps({**json.loads(asst(T0 + 25, 10, model="<synthetic>")), **keys})
+        rows = (mark(isApiErrorMessage=False, closesQuietTurn=True), mark(isApiErrorMessage=True, error="rate_limit"), mark())
+        own = {"modelSettings": {"claude-opus-5-6": {"autoCompactWindow": 200_000}}}
+        got = [offers(BIG, after=[row, SAID], sizes=sizes)[0] for row in rows]
+        got += offers([("claude-opus-5-6", 300_000)], after=[rows[0]], sizes=sizes) + offers(BIG, after=[rows[0]], sizes=sizes, home=own)
         return got, sizes
-    case("⭐ #1118 main --hook: a failed call's row (`<synthetic>`, usage 0) keeps the real size and is judged by 200k until a real reply",
-         failed_call, ([NO_ROOM, NO_ROOM, HELD_450, NO_ROOM], [250_000, 460_000, 250_000, 250_000]))
-    case("⭐ #1118 main --hook: text that only CONTAINS a switch is none — a tool result, a quotation, a sidechain row",
-         lambda: [offers(BIG, after=[row, SAID])[0] for row in (
-             result(T0 + 5, "tB", CMD), result(T0 + 5, "tB", SET), note(T0 + 5, f"the log says {CMD} and {SET}"),
-             json.dumps({**json.loads(note(T0 + 5, SET)), "isSidechain": True}))], [HELD] * 4)
-    case("⭐ #1118 main --hook: a switch in the PARENT's transcript does not change a subagent's offer (W 300k)",
-         lambda: offers(BIG, w=300_000, after=[note(T0 + 5, SET), SAID], agent_id="aq1")
-         + offers(BIG, w=300_000, after=[note(T0 + 5, SET), SAID]), [HELD_450, NO_ROOM])
+    case("⭐ #1118 main --hook: a `<synthetic>` row gives nothing, however it is marked — the size, the model and its own setting stay",
+         not_a_call, ([HELD] * 3 + [FORCED, HELD], [250_000] * 3 + [300_000, 250_000]))
 
     print(f"\n{ok}/{ok + fail} self-test cases passed")
     return 0 if fail == 0 else 1
--- a/scripts/mutations/check-compaction-boundary.json
+++ b/scripts/mutations/check-compaction-boundary.json
@@ -1089,149 +1089,84 @@
     ],
     "expect": [
       "⭐ #1118: the documented 1M ids, a dated one and a [1m] suffix are 1M"
-    ]
-  },
-  {
-    "name": "the CALL SITE is severed: a model switch is noted and not passed on",
-    "file": "scripts/check-compaction-boundary.py",
-    "edits": [
-      [
-        "if scanned[\"switched\"] and not subagent:",
-        "if False:"
-      ]
-    ],
-    "expect": [
-      "⭐ #1118 main --hook: a /model switch after the last usage is judged by 200k — both rows, either alone, a system row"
-    ]
-  },
-  {
-    "name": "a switch in the parent's transcript judges a subagent's offer",
-    "file": "scripts/check-compaction-boundary.py",
-    "edits": [
-      [
-        " and not subagent:",
-        ":"
-      ]
-    ],
-    "expect": [
-      "⭐ #1118 main --hook: a switch in the PARENT's transcript does not change a subagent's offer (W 300k)"
-    ]
-  },
-  {
-    "name": "an assistant usage does not end a model switch",
-    "file": "scripts/check-compaction-boundary.py",
-    "edits": [
-      [
-        "                    out[\"switched\"] = False\n",
-        ""
-      ]
-    ],
-    "expect": [
-      "⭐ #1118 main --hook: an assistant row after the switch ends it: a 1M model is held again, a 200k one is not"
     ]
   },
   {
-    "name": "a row that only contains a switch counts as one",
-    "file": "scripts/check-compaction-boundary.py",
-    "edits": [
-      [
-        "own.startswith(SWITCH_STARTS)",
-        "any(t in own for t in SWITCH_STARTS)"
-      ]
-    ],
-    "expect": [
-      "⭐ #1118 main --hook: text that only CONTAINS a switch is none — a tool result, a quotation, a sidechain row"
-    ]
-  },
-  {
-    "name": "only the command row of a switch is read",
-    "file": "scripts/check-compaction-boundary.py",
-    "edits": [
-      [
-        "(\"<command-name>/model</command-name>\", \"<local-command-stdout>Set model to\")",
-        "(\"<command-name>/model</command-name>\",)"
-      ]
-    ],
-    "expect": [
-      "⭐ #1118 main --hook: a /model switch after the last usage is judged by 200k — both rows, either alone, a system row"
-    ]
-  },
-  {
-    "name": "a system row's switch is not read",
+    "name": "a known 200k model is given the guess from the setting",
     "file": "scripts/check-compaction-boundary.py",
     "edits": [
       [
-        "in (\"user\", \"system\") and isinstance(own",
-        "in (\"user\",) and isinstance(own"
+        "in NATIVE_1M_ONLY else CONTEXT_LIMITS[0]",
+        "in NATIVE_1M_ONLY else None"
       ]
     ],
     "expect": [
-      "⭐ #1118 main --hook: a /model switch after the last usage is judged by 200k — both rows, either alone, a system row"
+      "⭐ #1118 main --hook: W 300k — a 200k model is never held; a 1M model, and an id no rule can parse, are held to 450k"
     ]
   },
   {
-    "name": "a known 200k model is given the guess from the setting",
+    "name": "the harness's model notice is not read",
     "file": "scripts/check-compaction-boundary.py",
     "edits": [
       [
-        "in NATIVE_1M_ONLY else CONTEXT_LIMITS[0]",
-        "in NATIVE_1M_ONLY else None"
+        "isinstance(a, dict) and a.get(\"type\") == MODEL_NOTICE:",
+        "isinstance(a, dict) and False:"
       ]
     ],
     "expect": [
-      "⭐ #1118 main --hook: W 300k — a 200k model is never held; a 1M model, and an id no rule can parse, are held to 450k"
+      "⭐ #1118 main --hook: the model is the one the LAST naming row names — a model notice after a reply, a reply after a notice"
     ]
   },
   {
-    "name": "a usage row that names no model ends a model switch",
+    "name": "any attachment that carries an identity names the model",
     "file": "scripts/check-compaction-boundary.py",
     "edits": [
       [
-        "                if isinstance(m.get(\"model\"), str) and m[\"model\"]:",
-        "                out[\"switched\"] = False\n                if isinstance(m.get(\"model\"), str) and m[\"model\"]:"
+        "isinstance(a, dict) and a.get(\"type\") == MODEL_NOTICE:",
+        "isinstance(a, dict):"
       ]
     ],
     "expect": [
-      "⭐ #1118 main --hook: a usage row that names no model (absent, empty, a list) does not end a switch; one that does, ends it (W 300k)"
+      "⭐ #1118 main --hook: what is no model notice names nothing — another attachment, no id, a sidechain row, the text of /model"
     ]
   },
   {
-    "name": "a system row's switch is read by the confirmation prefix only",
+    "name": "a reply that names no model gives no size",
     "file": "scripts/check-compaction-boundary.py",
     "edits": [
       [
-        "isinstance(own, str) and",
-        "isinstance(own, str) and not (d[\"type\"] == \"system\" and own.startswith(SWITCH_STARTS[0])) and"
+        "isinstance(u, dict) and m.get(\"model\") != NO_CALL:",
+        "isinstance(u, dict) and m.get(\"model\") and m.get(\"model\") != NO_CALL:"
       ]
     ],
     "expect": [
-      "⭐ #1118 main --hook: a /model switch after the last usage is judged by 200k — both rows, either alone, a system row"
+      "⭐ #1118 main --hook: a reply that names no model (absent, empty, a list) gives its size and keeps the model"
     ]
   },
   {
-    "name": "the context size is taken from a failed call's row",
+    "name": "a row that names no model replaces the model",
     "file": "scripts/check-compaction-boundary.py",
     "edits": [
       [
-        "            elif isinstance(u, dict):\n",
-        "                out[\"ctx\"] = 0\n            elif isinstance(u, dict):\n"
+        "        if isinstance(named, str) and named:   # a row that names no model keeps the last one named\n",
+        "        if d.get(\"type\") == \"assistant\" or named:\n"
       ]
     ],
     "expect": [
-      "⭐ #1118 main --hook: a failed call's row (`<synthetic>`, usage 0) keeps the real size and is judged by 200k until a real reply"
+      "⭐ #1118 main --hook: a reply that names no model (absent, empty, a list) gives its size and keeps the model"
     ]
   },
   {
-    "name": "a failed call's row does not put the limit at 200k",
+    "name": "a `<synthetic>` row is read as a reply",
     "file": "scripts/check-compaction-boundary.py",
     "edits": [
       [
-        "                out[\"switched\"] = True   # not a reply: the size and the model stay\n",
-        "                pass\n"
+        "isinstance(u, dict) and m.get(\"model\") != NO_CALL:",
+        "isinstance(u, dict):"
       ]
     ],
     "expect": [
-      "⭐ #1118 main --hook: a failed call's row (`<synthetic>`, usage 0) keeps the real size and is judged by 200k until a real reply"
+      "⭐ #1118 main --hook: a `<synthetic>` row gives nothing, however it is marked — the size, the model and its own setting stay"
     ]
   }
 ]
```

## Not checked

- The live order: that the harness writes the model notice BEFORE it offers the compaction of the next call. Seen once, as rows: notice with the prompt, call 3.8 s later. Whether a turn started by a notification, with no prompt, also writes it is not known.
- What Claude Code does when a call is refused as too long, and whether any 1M model takes more than 200,000 on this account: no call above 176,561 is on disk.
- A size read after a compaction mark and before the next reply is the size from before the compaction. 5 of 1,918 placed offers had such a mark; they are most likely subagents' offers judged by the parent's transcript. Outside the three findings; not patched.
- The 804 logged offers whose session has no transcript on disk, and which of the 1,918 were a subagent's.
- `check-plan-code.py --mutate`, `--anchors`, the sweep's time, CI, and the hook through `compaction-boundary.sh` (it chains a snapshot; `main` and `evaluate` were driven instead, in scratch folders).
- Sidechain rows were counted and not studied: `scan` skips them, and a subagent's offer does not use the model read.
- The vendor's list of 1M models, and the agent and Monitor signals: out of scope.

DECISION: CHANGE
