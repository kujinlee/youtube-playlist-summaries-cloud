# Architecture review (Phase 6, narrow): when a prompt of the owner is lost, and what says so (backlog #1129, backlog #1130)

**Verdict: REDESIGN, design (d).** `_prompt_text` rewrites a text only when it is ONE slash command's wrapper and nothing else; every other text is shown as it is. A human turn with text then always gives a prompt, so the state both rounds tripped on (a turn counted as read whose text came out empty) cannot exist, and the count needs no second meaning. It is the smallest design that ends the class, because it removes the state and not a report of it; (a) is smaller and ends only the two inputs already found.

**Subject:** `scripts/compaction-state.py` at `ab9c48ef8`: `owner_items` (`text_turns`), `_prompt_text`, `withhold_pasted`, `_queued_turn`, the NOT EXTRACTED line of `owner_section`, their cases and manifest entries. **Armed by** CX2-1 (round 2) and CX3-1 (round 3), each caused by the repair before it. The shared wait, the answers and the order of prompts were not looked at. **Runs:** a copy of the commit's `scripts/`, `.claude/hooks`, `.claude/settings.json` and `.github/` in one temporary folder, now deleted. The 27 states of section 1 were given to the head's text and to the changed copy, each as records through `owner_items` and `owner_section`. **Counted** on 12-30 over the 7 main-thread transcripts of this project, by the script's own functions, no text printed: 273 human turns with text (202 typed, 71 queued), 4 of them a command wrapper.

## 1. Every way a turn with text is neither shown nor named
| State | At the head | Right? What tells the reader | Real, of 273 |
|---|---|---|---|
| 1. No `origin`, or another kind, and NO turn of that form is human | not shown | Right. The NOT EXTRACTED line names the form and the count | 2,942 such turns beside 202 human ones |
| 2. The same, beside one human turn of that form | not shown, not named | Right for other agents' turns. A change that hides `origin` on SOME turns is silent: bound | not told apart |
| 3. A flag set or `null` (`isMeta`, `isSidechain`, `isCompactSummary`), another session, a `tool_result` block | not shown, not counted | Right, fails closed (round 2 XM1, round 3 Xr8). Nothing tells: bound | 0 human |
| 4. Queued, but not `commandMode: prompt`, or flagged inside the attachment | not shown, not counted | Right. Nothing tells | not counted |
| 5. No text at all (an image alone) | not shown, not counted | Outside "a turn with text". Nothing tells: bound | 1 |
| 6. A second record with an id already taken | not shown | Right: one message in two forms. If the words differ, the first in the file is shown: bound | 0 |
| 7. **Empty command name, with or without words (CX2-1, CX3-1)** | not shown, "none in the window read" | **Wrong.** Nothing tells | 0 |
| 8. **A command with words outside its wrapper, or prose that quotes one** | shown as `/x`; the words are gone | **Wrong**, and silent. Not found by a round yet | 0 |
| 9. **A command whose arguments do not close, or hold a paste with no end** | shown as `/x`; the words and the paste notice are gone | **Wrong**, and silent. The case of line 1820 asserts it (`"/c"`) | 0 |
| 10. A paste, one block or ambiguous, also around or inside a wrapper | shown, the block withheld and said | Right | 2, 0 ambiguous |
| 11. Wider than `ITEM_WIDTH` | cut, ends in `…` | Right | 17 |
| 12. Older than the last 12, or past the size budget | counted in the heading (`last N of M`, `cut for size`) | Right, but when ALL are cut the next line says "none in the window read": **untrue** | not counted |

## 2. The designs, on those states
| Design | Ends | Leaves | Cost |
|---|---|---|---|
| (a) an empty command hands back the text | row 7 | rows 8 and 9: the turn is counted as read and its words are gone, the same question a third time | 1 line changed, 1 case |
| (b) count the prompts extracted; the line says "no prompt was read" | the untrue reason of CX2-1 | row 7 beside one prompt that WAS read is silent; rows 8, 9; the lost words stay lost | the line's text, 4 literals, 1 manifest anchor |
| (c) count and name human turns that came out empty | row 7 is named | the words are named, not shown; rows 8, 9; a third count and a second line to keep true | about +8 lines, 2 cases, 1 new entry, so 1 retired |
| **(d) rewrite only a text that is one wrapper and nothing else** | rows 7, 8, 9: nothing but the wrapper's own tags and a paste is ever dropped | a command in an odd shape is shown raw, tags and all (seen, not lost) | code 4 lines to 9; no count, no line, **no manifest entry added or retired** |

## 3. The change (applies with `patch -p1`; the changed copy was compared byte for byte with the applied one)
```diff
--- a/scripts/compaction-state.py
+++ b/scripts/compaction-state.py
@@ -144,0 +145,5 @@
+  ⛔ A HUMAN TURN WITH TEXT ALWAYS GIVES A PROMPT (r3 CX3-1, architecture review 2026-12-30): only a text that is ONE slash
+  command's wrapper and nothing else is rewritten, as `/name args`; any other is shown as it is, its paste withheld. So the
+  count of human turns is the count of prompts read, less a second record of one id (the first in the file is shown).
+  BOUND, not to be found again: a human turn is neither shown nor named when it holds no text (an image alone), carries a
+  flag or a tool result, or when only SOME turns of a form lost `origin`. A fourth wrapper element shows commands raw.
@@ -406 +411,2 @@
-    """A slash command reads as `/name args`, not as its XML wrapper; a pasted block is not shown."""
+    """A text that is ONE slash command's wrapper and nothing else reads as `/name args`; any other is handed back as it
+    is, so a text with words never comes out empty (r3 CX3-1). A pasted block is not shown in either."""
@@ -408,2 +414,6 @@
-    name = _between(text, "command-name")
-    return text if name is None else f"{name} {_between(text, 'command-args') or ''}".strip()
+    name, rest = _between(text, "command-name"), text
+    for tag in ("command-message", "command-name", "command-args"):
+        start = rest.find(f"<{tag}>")
+        end = rest.find(f"</{tag}>", start) if start >= 0 else -1
+        rest = rest[:start] + rest[end + len(tag) + 3:] if end >= 0 else rest
+    return text if not name or rest.strip() else f"{name} {_between(text, 'command-args') or ''}".strip()
@@ -554 +564 @@
-        L += pro or ["- none in the window read"]
+        L += pro or ([] if prompts else ["- none in the window read"])
@@ -1823 +1833,3 @@
-                                     "<command-name>/c</command-name> <command-args>open")] == [many_names, "/a", "/b x\ny", "/c"],
+                                     "<command-name>/c</command-name> <command-args>open")]
+          == [many_names, "/a", "</command-name><command-name>/b</command-name><command-args> x\ny </command-args>",
+              "<command-name>/c</command-name> <command-args>open"],
@@ -1862,3 +1874,15 @@
-    case("#1130: a human turn with no words in it is no lost form: nothing says that no turn is human",
-         [safe(lambda k=k: lost_form(dict(typed("<command-name></command-name>", "01"), origin={"kind": k}))) for k in ("human", "new")],
-         [([], False, False), ([f"### Prompts: {NC} — NOT EXTRACTED, 1 user"], False, True)])
+    odd = ("<command-name></command-name> save the draft", "<command-name> </command-name><command-args></command-args>",
+           "<command-message>x</command-message>\n<command-name>/x</command-name>\n<command-args>PR 9</command-args>",
+           "<command-name>/x</command-name> merge it now", "do <command-name>/x</command-name><command-args>a</command-args>",
+           '<command-name>/x</command-name><command-args>do <pasted_content id="a">SECRET', "<command-name>/x</command-name>")
+    case("⭐ r3 CX3-1: only a text that is ONE command's wrapper and nothing else reads as `/name args`; any other is shown as it is",
+         [_prompt_text(t) for t in odd],
+         [odd[0], odd[1], "/x PR 9", odd[3], odd[4], "<command-name>/x</command-name><command-args>do [pasted content and EVERYTHING "
+          "after it, 29 chars — not shown: the paste's boundary is ambiguous]", "/x"])
+    case("⭐ r3 CX3-1: a human turn with text always gives a prompt, so nothing says 'none'; one of another origin is still NAMED",
+         [safe(lambda k=k, t=t: lost_form(dict(typed(t, "01"), origin={"kind": k}))) for k in ("human", "new") for t in odd[:2]],
+         [([], True, False), ([], True, False)] + [([f"### Prompts: {NC} — NOT EXTRACTED, 1 user"], False, True)] * 2)
+    case("prompts that are all cut for size are said to be cut, and no line beside that says 'none'",
+         owner_section([("10-28 10:00", "p" * 380)] * 5, [], {"user": [5, 5]}, None, 400).splitlines()[-2:],
+         ["- none paired in the window read",
+          f"### Prompts (last 0 of 5 in the window read, newest last; 5 more {NC} here (cut for size))"])
```
**Tried on the copy.** Self-test at the head: 238 of 238. With the change: **240 of 240**, exit 0 (3 cases in, 1 out). The 3 new cases are red on the head's text: `_prompt_text` gives `''`, `''`, `/x`, `/x a` for the first, second, fourth and fifth text, and the size case gets "none in the window read". All 27 states: the word in the pasted block is in no output, before or after. 200 kB of openers after a command: 0.001 s. Every one of the 203 manifest edits is still found exactly once. Three mutants of the manifest, run whole on the changed copy, went red in the case they name: "pasted content is shown as the owner's own words", "#1129 r1: a prompt read from one form hides that the other form's are lost", "#1130: a message there in both forms is counted twice". **The fourth hunk** (`owner_section`) and the last case are separable: they repair the untrue line of row 12, which is not the thrashing. **No entry binds the new clause.** If one is wanted: `["return text if not name or rest.strip() else", "return text if not name else"]`, expecting the first CX3-1 case; it must then replace an entry, and which one is the coordinator's choice.

## 4. What stays imperfect
The docstring lines of the diff state it (BOUND, not to be found again): a human turn is neither shown nor named when it holds no text, carries a flag or a tool result, or when only some turns of a form lost `origin`; of two records with one id only the first is shown. Not in those lines, because it is marked where it happens: a shown prompt is cut at `ITEM_WIDTH` with `…`.

## 5. What would show this verdict wrong
- A real transcript in which the owner's slash command holds something outside `command-message`, `command-name` and `command-args`. Commands would then read as raw text: nothing is lost, but the rule would need that element's name. Here: 4 of 4 are the plain shape.
**NOT RUN:** the mutation sweep; the other 200 manifest entries; `check-plan-code.py --anchors`, `pre-ci-gates.py` and the sweep-growth check (the copy is not a repository); Linux; the subagents' transcripts.
