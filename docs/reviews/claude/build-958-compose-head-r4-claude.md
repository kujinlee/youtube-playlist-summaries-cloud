Reviewed head: 8378878a13969a81941d62a4c5e07f3855bb5a80

# Backlog #958 and #959, round 4, Claude half

Subject: `git diff ab5a8ba71 HEAD`, most of all 73c17ee69 and 54768fc65. "Old" below is the scripts of ab5a8ba71.
Interpreters run: 3.14.4, 3.12.12, 3.12.9, 3.13.3.

Suites, HOME in a scratch folder, Python 3.14.4, all exit 0: page_markup 336/336, brief-compose 347/347,
ask_answerer 138/138, check-page-types 89/89, check-explainer-inventory 45/45.

## Findings

### CL-1 — MINOR — FIX-INDUCED: yes (54768fc65 wrote the sentence)

**The stated bound on hidden declarations is narrower than what happens.**

- **Where:** `scripts/page_markup.py`, docstring of `unread_declaration` (lines 933-934); the same bound in the module
  docstring of `scripts/check-page-types.py` (line 57).
- **What it says:** on 3.12.9 a raw `<style>` or `<script>` tag inside the title can hide a second declaration.
- **Input:** `<title>TITLE</title><meta name="page-type" content="topic"><meta name="subject" content="concept">BODY<meta name="subject" content="bogus">`,
  with BODY `<style>p{}</style><p title='a'>it's</p><p>]]></p>`, and TITLE one of:
  1. `The <a title='x tag` (a tag with a quote that is never closed)
  2. `The <![CDATA[ block` (a marked section)
- **What happens:** `unread_declaration` returns None for both on 3.12.9, so the second subject is not refused. The old
  code refused both. The page, the fragment and the compose paths all accept them (each title was also run with a body
  suited to it).
- **Also:** 3.13.3 hides the same inputs, and the `<style>` and `<script>` ones. The sentences name only 3.12.
- **What should happen:** the sentence should cover any raw markup in a title that an old html.parser reads as a tag or a
  section, and any Python whose html.parser reads a title's text as markup, not only 3.12.9.
- **Why only MINOR:** 3.12.12 and 3.14.4 refuse every one of these inputs. The composer escapes the title it is given, and
  the escaped title hides nothing. The value read is the head's, `concept`, which is the right one. The class was ruled in
  round 3; only its extent is misstated.

### CL-2 — MINOR — FIX-INDUCED: yes (54768fc65 wrote the sentence)

**The list of when a fragment is not asked leaves out one reason.**

- **Where:** `scripts/check-page-types.py`, docstring of `subject_problems` (lines 497-499).
- **Input:** a topic page with a clean head and the body `<p>x</p><![foo[ x`, beside a fragment with a stray `historical`
  declaration, on 3.12.9 or 3.13.3.
- **What happens:** the page is refused because html.parser cannot read it (`page_problems` says so), not for one of its
  four declarations, and the fragment is not asked. On 3.12.12 and 3.14.4 the page is read and the fragment is refused.
- **What should happen:** the docstring should add "or cannot be parsed". Nothing is passed by this: the page is red.

## Held

**Claim 1, nothing refused before is accepted now, outside the class in CL-1.** Old and new were compared on 14 paths: a
page on and off the legacy list, the fragment of a topic, walkthrough and untyped page, a compose (new, generated, over a
legacy page), a replaced page, and five inventory forms.

| Corpus | Python | Documents | Refused before, accepted now |
|---|---|---|---|
| Every pair of placements (head, body, `<template>`, `<noscript>`, `<svg>`, comment, script, style, title, textarea and others) of each of the four names, once, twice, and with a second value, on three base pages | 3.14.4 | 68,400 | 0 |
| Random markup, seed 7, no repeated attribute | 3.12.12 | 6,000 | 0 |
| The same | 3.12.9 | 6,000 | 47 documents, all with raw markup in the title: 36 a `<style>` or `<script>`, 11 other markup |

- Some of those 47 hold no stray declaration at all: the old code refused them because the old parser swallowed a good head.
- An earlier trial of 2,000 random documents that repeated attributes did show documents accepted now. Every example I read
  had a repeated attribute, which round 1 ruled. I read the printed examples, not all of them.
- One inventory form (`inv_hist`, a page listed as historical with no banner) was refused by both on every document, so it
  shows nothing. The form with the banner was not constant in the 68,400 and showed no loosening there.

**Claim 2, the command works end to end.** A scratch repository held this head's scripts, `docs/backlog.md`,
`docs/features.md` and `docs/explainers`, with `origin/master` set to its base commit.

| Branch adds | Exit | Said |
|---|---|---|
| nothing | 0 | 0 problems |
| a clean topic page and its fragment | 0 | 0 problems |
| a page with a second subject in the body | 1 | names the page and `subject meta ('concept', 'PR #9')` |
| a clean page whose fragment has a stray `walks` | 1 | names the fragment and `walks meta ('docs/a.md')` |
| a page whose declarations are all in the body | 1 | names the page and `page-type meta ('topic')` |
| a `historical` mark inside a `<template>` | 1 | names the page and `historical meta ('old')` |

**Claim 3, a title that starts with `-` is handled or refused.** On the real command line, `-x y`, `-`, `-5`,
`-5 things` and `--slug x` compose with that exact title. `-x`, `--`, `-h`, `--slug`, `--self-test`, `--title=z` and
`-<b>&` exit 2 with "argument --title: expected one argument" and write nothing. `--title=-x` composes. Through
`ask_answerer.compose_with_brief_compose`, old and new answer the same for `-x`, `-x y`, `--slug` and `plain`; `-x` is
refused with that message and no file is written.

**Claim 4, no real page is newly refused.** Over the 134 HTML files under docs/explainers, 46 of them fragments, old and
new gave the same type, walks, subject, historical mark, declaration, inventory mark and compose answers, on 3.14.4 and on
3.12.9. `unread_declaration` found nothing in any. `check-page-types.py --base origin/master` and
`check-explainer-inventory.py` both exit 0 in this worktree.

**Claim 5, the fragment case goes red.** Each mutant ran on a scratch copy of `scripts/`. The copy had no
`docs/features.md`, so the suite ended early in every run, the unmutated control included; the control failed no named case.

| Mutant in check-page-types | Named case that failed |
|---|---|
| only a topic page's fragment is asked (named in the brief) | the fragment case, on its last two inputs |
| no fragment is asked (named in the brief) | the fragment case, on all six inputs |
| mine: the fragment check reads the page's text | the fragment case, on all six inputs |
| mine: no `continue` after a refused fragment | 5.5, a refused fragment named twice |
| mine: a ValueError from a fragment is dropped | 5.5, a refused fragment not named |
| mine: `declaration` ignores `unread` | seven "backlog #959" page cases |

**Claim 6, the rest of the changed sentences are true as run**, on all four interpreters:

- A page's fragment is asked for its subject and for a stray declaration, and nothing else: a fragment whose page-type
  differs from its page's is not refused.
- A fragment is not asked when its page has a stray or refused declaration, or when its page's subject is unreadable,
  missing or not allowed, or when it has no page. It is asked when the page's subject names an unknown row.
- A declaration inside a `<title>` or `<textarea>` is refused on 3.12.9 and 3.13.3, not on 3.12.12 and 3.14.4, and read on none.
- The `<style>` and `<script>` titles hide a second declaration on 3.12.9; 3.12.12 and 3.14.4 refuse it.
- The fragment case asks six inputs, the last two for a walkthrough page and an untyped legacy page.

## Not checked

- 3.12.10, 3.12.11 and any 3.13 after 3.13.3: not installed here, and no network was used. So "later 3.12 patches refuse
  it" is shown for 3.12.12 only.
- Which 3.12 patch CI resolves: ci.yml says `'3.12'`; I read no CI log.
- The full 68,400 documents on any Python but 3.14.4.
- `--built`, the generated pages, and the mutation manifests (`check-plan-code.py --mutate` was forbidden).
- The part of the check-page-types suite after the early end, for the six mutants.

VERDICT: CONVERGED
