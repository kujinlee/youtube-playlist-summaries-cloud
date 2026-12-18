# Ship the harness to the public bar, or first only to your next project?
The marketplace inventory's D1 checkpoint has fired: reaching the public bar (a stranger can install and use each piece) costs at least 3× more than "ready for my next project" for 22 of the 33 phase-1 components, about 96 hours against about 21 in total. The plan stops here for you (owner step H4, Task 21 of `docs/superpowers/plans/2026-11-11-marketplace-inventory.md`), and the harness-ships-elsewhere goal cannot finish its inventory until you choose.

⚠ The hours are the inventory's own estimates (`docs/marketplace/inventory.json`, written per component in November), NOT measured costs. They can be off; the ratio between the two bars is the part the checkpoint relies on.

Per component, public-bar hours / next-project hours (ratio):
- 8×: brief-compose 8/1, session-state 4/0.5, check-dashboard-entry 4/0.5
- 6×: skill-dashboard 6/1, explainer-serve 3/0.5, regen-pages 6/1, gen-goals-page 6/1, contract-explainer-delivery 3/0.5, gen-work-lines 3/0.5, check-features 3/0.5, check-anchors 3/0.5, hook-dispatcher 3/0.5
- 5×: gen-features-page 5/1, goal-tree 10/2
- 4×: gen-backlog-page 8/2, ask-answerer 4/1, hook-regen-backlog-page 2/0.5, contract-handoff-path 2/0.5, contract-corpus-search 2/0.5, agent-watchdog 2/0.5, check-goal-status 2/0.5, check-docs 2/0.5
- 2×: skill-explain-topic 1/0.5, backlog-status 0.5/0.25, check-reference-namespace 0.5/0.25, gen-status-ask-page 0.5/0.25
- 1×: hook-regen-features-page, hook-regen-goals-page, hook-regen-pages 0.5/0.5 each; page-chrome, page-markup, check-page-links, fixture-git 0.25/0.25 each

**Decide:** which bar phase 1 ships to
- B: drop to "my next project" first, and revisit the public bar once a real second project has used it [recommended: about a fifth of the cost, and a real second user tests the harness better than a guess at a stranger's needs]
- A: keep D1, the public bar, for every phase-1 component

## Answer
B — my next project first (owner, chat, 2026-12-18 15:47: "I recommend the next project first. -> do this").
This re-affirms the answer already recorded 2026-11-23 21:31 as Human step H4 of
`docs/superpowers/plans/2026-11-11-marketplace-inventory.md` (the bar is "my next project", with the ≤1 h
exceptions listed there). The ask was written in error: `check-inventory.py` keeps exiting 3 after H4 is answered,
because it has no way to read the recorded answer — filed as its own backlog row.
