<!-- codex-review: model=gpt-6.1-terra -->

**MEDIUM — An unlisted answer can still block the entire ask and page.** In [backlog_status.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/status-s2a-ask/scripts/backlog_status.py:589), an answer such as `- backlog #` followed by 5,000 digits and `: open` raises Python’s integer-conversion `ValueError` in both `read_answers` and `answered_rows`. The row need not exist or be listed. Because the ask is append-only, a later correction cannot clear the offending line; reading and applying the ask remain blocked. This violates the reader’s “never raises” guarantee.

For the tested ordinary malformed status and Item lines, the hold preserves the affected row and pending entry, writes other ready rows, and clears when a later valid line answers the same field. The supplied tests also cover bad lines for gone, decided, and unlisted rows. Both self-tests passed: **91/91** and **28/28**.

## Loosening answers
LOOSENING-CHECK 7936cb2e2728: not a loosening
LOOSENING-CHECK 66f81441f139: finding: A malformed line can be reported while other ready rows are written; a later valid line can also supersede it.
LOOSENING-CHECK 8aec231563ea: finding: Separate status and Item lines and Other answers are accepted, and other ready rows can be written despite a malformed line.
LOOSENING-CHECK 4a0fa7c40440: finding: Other ready rows are written despite an invalid status, and a later valid status supersedes the invalid one.
LOOSENING-CHECK 4eb6d9e62c67: finding: Other ready rows are written despite an invalid status, and a later valid status supersedes the invalid one.
LOOSENING-CHECK f28edde34cec: finding: Other ready rows are written despite an invalid Item, and a later valid Item supersedes the invalid one.
LOOSENING-CHECK 8f568d2d7f47: finding: Duplicate answers are accepted with the later answer winning per field.
LOOSENING-CHECK cc1193171924: finding: Duplicate answers are accepted with the later answer winning per field.
LOOSENING-CHECK 06cbab16cd7d: finding: Duplicate answers are accepted with the later answer winning per field.
LOOSENING-CHECK a141e652ed63: finding: Item answers can arrive separately and an extra Item answer on a row that does not require one no longer prevents its status from being written.
LOOSENING-CHECK e80eeefd08ad: finding: Item answers can arrive separately and an extra Item answer on a row that does not require one no longer prevents its status from being written.
LOOSENING-CHECK ce618bdfa61f: finding: Malformed and duplicate answers no longer refuse the entire ask; valid ready rows can be written.
LOOSENING-CHECK d091e9b162ed: not a loosening
LOOSENING-CHECK f2131e7c7636: not a loosening
LOOSENING-CHECK 18c772059adb: not a loosening
LOOSENING-CHECK ebd664f57a1d: not a loosening
LOOSENING-CHECK 377fb5bf8e65: not a loosening
LOOSENING-CHECK 8e06e2094ed9: finding: Other ready rows are written when a listed row has an invalid answer or an Item-part mismatch.
LOOSENING-CHECK 4dc0684f8461: finding: Other ready rows are written when a listed row has an invalid answer or an Item-part mismatch.
LOOSENING-CHECK ccf145f87b63: finding: Other ready rows are written when a listed row has an invalid answer or an Item-part mismatch.
LOOSENING-CHECK beb9b379f19f: finding: An Item-part mismatch no longer refuses the whole ask; other ready rows can be written.
LOOSENING-CHECK 8214f3a9da6e: finding: An Item-part mismatch no longer refuses the whole ask; other ready rows can be written.
LOOSENING-CHECK fbec6e020e28: finding: An Item-part mismatch no longer refuses the whole ask; other ready rows can be written.
LOOSENING-CHECK c448eaac1a1c: finding: A missing required Item leaves its row pending while other ready rows are written; an extra Item on a row that does not require it permits that row to be written.
LOOSENING-CHECK 9f7f8efcd099: finding: A missing required Item leaves its row pending while other ready rows are written; an extra Item on a row that does not require it permits that row to be written.
LOOSENING-CHECK 1c33b335dc54: finding: A missing required Item leaves its row pending while other ready rows are written; an extra Item on a row that does not require it permits that row to be written.
LOOSENING-CHECK 493472d35e6e: finding: A row with an extra Item answer can be written when it does not require an Item; other ready rows are written despite another row's mismatch.
LOOSENING-CHECK c5c67aa1375f: finding: A row with an extra Item answer can move to decided when it does not require an Item; other ready rows can move to decided despite another row's mismatch.
LOOSENING-CHECK 1c65cb07b5f3: finding: A row with an extra Item answer can move to decided when it does not require an Item; other ready rows can move to decided despite another row's mismatch.
LOOSENING-CHECK 4e12d67d6e6d: finding: Ready rows are reported and written despite another row's Item-part mismatch.
LOOSENING-CHECK 3a68c7b3099a: finding: Ready rows are written despite another row's invalid answer or Item-part mismatch, and later answers supersede earlier ones.
LOOSENING-CHECK 26492e16c715: not a loosening
LOOSENING-CHECK b90670250e00: not a loosening
VERDICT: HOLD
