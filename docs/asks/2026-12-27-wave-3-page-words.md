# Is every sentence on a new project's first features page true for a project that has nothing yet?
The features page works in an empty project, and every automatic check passed. One check needs a person: a script can
hold the page's fixed words to a list, but it cannot tell whether they are true or clear. Nothing else waits on this.

The page to read is `2026-12-27-first-features-page-of-a-new-project.html` on the local page server. Its fixed sentences:

- is information, not a gap in the page.
- python scripts/gen-features-page.py
- A necessary feature that does not exist has no spec, no row and no code; a page that only rendered what exists could never show it. The one-line
- A review attaches when its filename stem contains the node slug; a commit attaches when the slug, or two of its identifying words, appear in the subject. Neither can claim completeness — they are shown as links rather than as a count, so what matched is visible and judgeable.
- Derived from docs/features.md · nothing here is a second copy
- ; everything beneath it — gaps, decisions, specs, reviews, changes — is derived from declarations those fragments already carry.
- Feature tree · each line counts the open gaps its node is primary for · select a line to open its card
- is the only barrier to entry, and it is deliberately the only one.
- One folded card per node of the feature tree, indexed below.
- Open backlog rows, by trunk and severity — each row counted once, under its primary node ·
- This page is as old as that. Build it again with
- Two of the six sources are keyword matches, and are lower bounds.

The rest are labels such as Refresh, Theme and Send. The whole list is in `docs/marketplace/wave-3-acceptance.md`. One
fault is already known and has its own fix (backlog #1091): the row and section named "How a node is written".

**Decide:** are the page's own words right for a new project?
- Yes, they are true and clear enough [recommended]
- No, some are wrong or unclear (say which)

## Answer
A — yes, true and clear. The owner answered on a selection card on 2026-12-27 at about 10:45; the card linked the page
and said this choice records that they had read it and accepted its words. The one stray group, "How a node is
written", is removed by its own fix (backlog #1091).
