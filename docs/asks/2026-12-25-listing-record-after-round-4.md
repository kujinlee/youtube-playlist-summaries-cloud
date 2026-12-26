# Do we land the directory-listing record with its known gap written in the backlog, or fix the gap first?
The isolation tool now also records which directories a program lists; its redesign says that a second round in a row with a fault caused by its own fix goes to you, and that has happened (two small faults, plus one older gap that needs a program with two threads).

**Decide:** what happens to the listing record (backlog #893) after review round 4
- Land it as it is, with the three findings open as backlog #1061: today nothing records listings at all, so every one it catches is a gain [recommended]
- Fix the two small faults and write the gap down as a limit first, then one more review round
- Leave the listing record out, and land only the other three fixes of that branch

## Answer
Land it as it is, with the three findings open as backlog #1061. The owner chose this on a selection card, 2026-12-25 08:58 PST.
