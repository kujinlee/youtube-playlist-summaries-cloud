# Backlog

Copy this file to `docs/backlog.md` in your project, delete the example rows, and add your own.
`scripts/gen-backlog-page.py` renders it as one browsable page, `backlog-table.html`.

## How a row is written

- **A table opens with a declared header**, exactly one of the two below; any other table is refused:
  `| # | Item | Touches | Size | Bundle | Status |` (under `## Items`), or `| # | Item | Status |`
  (under `## Found during testing`). A header row is followed by its `|---|` separator line.
- **`#`** is a bare whole number, unique in the file — no ⭐, no `#`, no leading space.
- **Item** opens with a bold title (`**…**`), then the description. It ENDS with a kind marker:
  `⟦kind: story⟧`, `⟦kind: task⟧` or `⟦kind: defect⟧`. A row that belongs under another adds
  `· part of: backlog #N`, naming a row of this file.
- **Touches** names what the work changes. **Size** is free text; a size holding `design`, `decision`
  or `study` says the row waits on that, not on the work.
- **Bundle** is a run of `(tag)` groups, for example `(docs) (onboarding)`; a `/` inside a tag makes a
  family, `(site/search)`. The page's filter is built from these tags.
- **Status** starts with one word: `open`, `parked`, `needs-you` (it waits on a person) or `done`
  (the only closed one). Write `done ✅` to close a row. Anything after the word is free prose.

## Items

| # | Item | Touches | Size | Bundle | Status |
|---|---|---|---|---|---|
| 1 | **Sketch the welcome screen a new reader lands on** — one page that says what the project is for and where to start. ⟦kind: story⟧ | the landing page | M | (onboarding) | open — the first draft is next |
| 2 | **Write the three-step setup note for the welcome screen** — install, configure, run, each with the command to type. ⟦kind: task · part of: backlog #1⟧ | the setup note | S | (onboarding) (docs) | open |
| 3 | **Search box drops a query that holds an accented letter** — typing `café` returns nothing. ⟦kind: defect⟧ | the search box | S + decision | (site/search) | needs-you — which spelling rules should a match follow? |
| 4 | **Pick a colour scheme for printed pages** — on hold until the welcome screen settles. ⟦kind: story⟧ | the print style | M + design | (site/print) | parked |

## Found during testing

| # | Item | Status |
|---|---|---|
| 5 | **The example rows above are placeholders** — replace them with your own; this row shows the shorter table. ⟦kind: task⟧ | done ✅ — the template was copied |
