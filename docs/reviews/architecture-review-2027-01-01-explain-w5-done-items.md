# Architecture review (Phase 6, very narrow): the done items of the explain wave 5 spec (`explain-w5-spec`, backlog #1147)

**Verdict: REDESIGN, design (b): keep the worlds table, finish it, and take the second list out of G3.** The table
of round 3 is right and stays. It removes the cause of 8 of the 23 findings that hit a done item, and of neither of
the two that armed this review (G3, rounds 2 and 3). Three things are still said twice or nowhere: what the page root
holds before a run, the values a card must show (§1's table and G3's own list), and the pages a card links to. Design
(b) is 24 lines for 24 and four one-clause edits. After it, a finding is declined unless it is of cause W or D below.

**Subject:** §3 and §4 of `docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md` at `67ea2923f`; the three
rulings and four reviews, READ in full. **Armed by** `check-review-decision.py` (RUN: "thrashing: 'G3' carried
fix-induced findings in r2 and r3"). **Runs:** one scratch folder outside the repository, now deleted. A "world" is
the spec's test project; the "page root" is the folder its pages go to. No world or page was built: the rest is READ.

## 1. Every finding on a done item, by cause
38 findings in three rounds; 26 hit a done item; both halves found three of them (CX1-2 = CL1-1, CX1-4 = CL1-4,
CX1-7 = CL1-7), so 23 distinct. CL1-14 is counted for its G3 part. The other 12 hit §1, cuts, hours or questions.
| Cause | Findings | Count | The worlds table of round 3 |
|---|---|---|---|
| **W** a test project or start state that an item left out or described alone | CX1-1, CX1-6, CL1-3, CX1-4, CL1-11, CL1-12, CX2-1, CX2-4, CL3-1, CL3-2, CL3-3 | 11 | prevents 8; not CX1-1 (an earlier goals page), CX2-1 (which absent folder), CL3-3 (half: the list of page names stays) |
| **P** a failing condition, inside one item, that passes a wrong build or fails a right one | CX1-2, CX1-5, CX1-8, CX1-9, CX2-2, CX2-3 | 6 | prevents none |
| **D** an item that repeats §1's table in its own words | CL1-14, CL3-4, CL3-5 | 3 | prevents none |
| **E** a list of cases where a rule was meant | CX1-7, CL1-10, CL3-6 | 3 | prevents none |

**The coordinator's claim.** The round 3 ruling says CL3-1, CL3-2, CL3-3 and CL3-5 "have one cause". True of the
first two, half true of CL3-3. CL3-5 is not a world fault: G3 forbade a value "on the other node's card" while §1
says one commit shows on both cards; the repair that counted was an exception in G3's own sentence. Of the ten
done-item findings of rounds 2 and 3 the table prevents three (CX2-4, CL3-1, CL3-2). G3's two fix-made findings are
CX2-2 (P) and CL3-5 (D). **So there is a second cause, D, and it sits in G3**, which took six findings: two W, one
P, three D. Its list "Their differences cover: …" is a hand copy of the goals page column of §1's table, and a round
that corrected §1 had to correct G3 too, or missed it (CL3-4: "G3 observes it nowhere").

## 2. Three designs against the four causes
| Design | W (11) | P (6) | D (3) | E (3) |
|---|---|---|---|---|
| **(a) as it is**: one worlds table, items name the worlds, each item keeps its own lists | 8 prevented, 3 still possible | still possible; caught only by a reviewer who builds a wrong build | still possible: three places say what a card shows | still possible |
| **(b) the table finished, one list**: start states in the table; G3 cites §1's column and holds no list; G5 states the link rule and no page names | 11 prevented | 1 prevented (CX2-2: "differs in any row" is a whole-set test); 5 still possible | 3 prevented | still possible: G4's words and G6's rows are lists by nature, and a new case is a new row |
| **(c) items say the property only; the plan owns worlds, exits and commands** | none prevented: all 11 move to the plan's review | the same: moved | 3 prevented | moved |

(c) empties the spec of the observation that makes an item fail, which the house rule on gates asks for. A full
grid of item against (world, page root) is (b) drawn larger: G6's thirteen rows each change a world.

## 3. Where the present text still says one thing twice
1. **The values a card shows: three places.** §1's table; the worlds table: "The two worlds differ in every value §1
   says the goals page shows"; G3: "Their differences cover: the record's status; its count of amendments; …". G3's
   list has no document names and no "no spec" (those are in its FAILS IF), and names the pair's state only "once from
   a plan and once from a spec alone". §1 names six states for a pair and four for a milestone. Nothing requires
   each to appear, so a build that draws "⏸ parked" as "🟠 current" passes G3 if no example pair is parked (READ).
2. **What the page root holds before the run: two items, and not the table.** G2: "the instrument puts a marked file
   there first, or none". G6: "changes a byte of an earlier `goals.html` … Each refusing row is observed both ways".
   The table's three states (absent, empty, full) have no goals page in them. This is CX1-1 and CX1-5 again, unguarded.
3. **The topic page belongs to both axes, so they do not combine.** G3 lists "the topic page link" as a difference
   between used 1 and used 2. The page reads topic pages from the page root (`page_markup.subject_pages(EXPLAINERS)`
   in `main` of `gen-goals-page.py`, [T11]). RUN on a scratch folder: one topic page is found for its node; an absent
   and an empty folder give `({}, [])`. So "used 1, page root empty" (G5) either has no topic page, and is not the
   used 1 of G3, or is not empty. G3 names no page root state at all, and G6 names none either.
4. **The pages a card links to: four places.** Cut I; the table ("full: it holds the backlog page, the features page
   and the goal tree"); G5's rule ("a link to a page that is not in the page root is left out"); G5's first clause
   ("a link to `/features`, `/goal-tree` or `/backlog-table`"). CL3-3 was the clause falling behind the rule.
5. **An absent page root: two meanings** (CX2-1). The table's "absent", and R13's "an absent folder other than the
   project's own `docs/explainers` (that one is made: G2)"; the table does not say the variable is set. G2 also
   holds a fact about a world: "(the data file is not committed, since a card names its commit)".

## 4. Is G3 too large? Yes
It holds two promises, and its FAILS IF observes one. No clause fails when the conventions page is absent, or is
silent on rows R10 and R11 or on what the pull request line counts. G1 fixes the subset at 25 components and does
not say where the file goes; wave 4 put `scripts/goal-tree-conventions.md` among the files of component `goal-tree`
(READ: `docs/marketplace/components.json`). The split is G3a and G3b, so that every "G3" elsewhere still points right.

## 5. The replacement, ready to paste
**In place of lines 87 to 98** (the sentence, the table, the page root paragraph; 12 lines become 13):
> **The worlds and their start states are described here and nowhere else;** an item names them and adds none. Each
> is the world of wave 4 plus `gen-goals-page`, with `EXPLAINER_SERVE_ROOT` naming its own `docs/explainers`.
>
> | World | What it holds |
> |---|---|
> | **bare** | the three templates, no spec, plan or record, no data file |
> | **bare with the smallest data file** | the same, and the smallest data file the backlog page accepts [T5], not committed, since a card names its commit |
> | **used 1**, **used 2** | built from the examples of the conventions page (G3a) and from nothing else. Each has two nodes with documents, a topic page about one of them, and a data file whose `roots` and `depends` name nodes of its own; one pull request touches documents of **both** nodes, the others one node's. The texts of the documents differ enough that git's `--follow` does not take one for another [T12]. **Coverage, said once:** every value and every state word in the goals page column of §1's table is on a card of one of the two worlds, and the two worlds differ in every row of that column |
> | **here** | this repository |
>
> The page root of a world is **absent**, **empty**, or **full**: it holds the backlog page, the features page and the goal
> tree, built first. A used world's topic page lies in the page root [T11]: there "empty" means that page alone. Before
> a run the page root holds **no goals page**, or **an earlier one** that the instrument marked.

**In place of lines 116 to 127** (G3; 12 lines become 11):
> **G3a. A shipped page says how to write the lines the goals page reads.** `scripts/goals-page-conventions.md` is a
> file of component `gen-goals-page`, as wave 4 shipped one with the goal tree.
> FAILS IF the file is not in the world; or a row of the goals page column of §1's table has no example in it; or
> used 1 and used 2 cannot be built from its examples alone; or it does not say what the page shows for G6 rows R10
> and R11, in the words those rows print; or it does not say what the pull request line counts (§5, row 2).
>
> **G3b. A card shows what the project's documents say.** Observed in used 1 and used 2, page root full. For each node
> the instrument holds what that column says its documents give (its last row is G5's), written apart from the generator.
> FAILS IF a node's card differs from that in any row (a missing side says "no spec" or "no plan"; the pull request on
> both nodes is on both cards, with the N that counts both); or holds a value of the other node; or the coverage of
> the worlds table is not met; or a node with documents shows "a name only".

**Four one-clause edits.** G2: "(the instrument puts a marked file there first, or none)" becomes "(observed from
both start states)", and its last parenthesis goes (the table has it). G5, first clause: "a link to `/features`,
`/goal-tree` or `/backlog-table`" becomes "a link to a page that is not in the page root". G6: "Each refusing row is
observed both ways" becomes "from both start states", and its first line gains "page root full". §4, row G: "G3a,
G3b, G6 rows R10 and R11". **No observation is lost:** each entry of G3's list is a cell of §1's column (READ, cell by cell).

## 6. What stays imperfect, and what would show this wrong
No design removes P or E. A P finding is a slip inside one sentence; only a reviewer who builds a wrong build finds
it, and after round 4 the round cap files it. §1's table becomes load-bearing: a wrong cell there is a wrong test.
**Wrong if:** round 4 or the plan's review finds a W or D finding against the new text: a start state no table row
names, or a value written in two places that disagree. Then the table is not the cause and (c) is next.
**NOT RUN:** a world, a page, the instrument, any suite, `check-docs.py` on the pasted text; whether two worlds can
hold all six pair states and four milestone states; whether a topic page in the page root changes cut E.
