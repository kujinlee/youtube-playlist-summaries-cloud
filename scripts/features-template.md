# Feature map

Copy this file to `docs/features.md` in your project, replace the example nodes, and add your own.
`scripts/gen-features-page.py` renders it as one page, `features.html`: a card for each node, with its
open backlog rows, its decisions and the changes that named it.

**How a node is written**

- **A trunk** is a second-level heading in capitals. It groups nodes. Give it a slug and one sentence
  that says what the group is for.
- **A node** is a third-level heading: one lower-case name with hyphens, unique in the file. It is a thing
  the project does for somebody, not a file or a folder.
- **state** is `built`, or `absent` for a necessary feature that does not exist yet. An absent node also
  has an `expected-because` line, which says why it is needed.
- **for** is one sentence: who it serves and what it gives them.
- **areas** lists the backlog tags the node claims, for example `(docs) (onboarding)`. Every tag used in
  `docs/backlog.md` is claimed by one node. A node that claims `(site)` also gets the rows tagged
  `(site/search)`, unless another node claims that longer tag.

The example below claims every tag of `scripts/backlog-template.md`, so the two files work together as
they are.

## READER SITE
slug: reader-site
for: A small site that welcomes a new reader and lets them search.

### welcome-screen
state: built
for: Tells a new reader what the project is for and where to start.
areas: (onboarding)

### setup-notes
state: built
for: Gives a new reader the commands to install the project and run it.
areas: (docs)

### site-pages
state: built
for: Lets a reader search the site and print what they find.
areas: (site)
