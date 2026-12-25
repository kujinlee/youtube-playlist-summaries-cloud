# Page titles and head declarations (backlog #958 and #959): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-958-compose-head
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: declaration-gates
    disposition: fixed
    summary: "a second or invalid declaration in a committed page's body was refused by the page-type gate and is now accepted"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: title-round-trip
    disposition: fixed
    summary: "a non-breaking space in a title becomes a plain space on the next answer"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: unread-declaration
    disposition: fixed
    summary: "the docstring says the first declaration is returned, the code goes by kind and not by position"
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: declaration-gates
    disposition: fixed
    summary: "the page-type gate and the inventory gate accept body declarations they refused before"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: stamp
    disposition: fixed
    summary: "the stamp can be written where the head reader does not read it, and is then written again on each run"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: test-binding
    disposition: fixed
    summary: "no composer case holds a declaration after the closing style tag"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: test-binding
    disposition: fixed
    summary: "four mutants stay green, in the head token, the title decode, the title escape and the ASCII flag"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: head-reader
    disposition: fixed
    summary: "attribute references are decoded by the text rule, against the comment"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: unread-declaration
    disposition: fixed
    summary: "the refusal takes the last of a repeated attribute while the reader takes the first"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: false
    component: title-round-trip
    disposition: fixed
    summary: "the same as CX-2, and an old title of one non-breaking space becomes empty"
```

Both halves ran all three suites (332/332, 345/345, 137/137). Every finding is accepted. None is fix-caused (first round).

**CX-1 and CL-1 are one defect: High.** Codex gave it BLOCKER, Claude MAJOR. A gate is looser than before, which is what
the brief called a BLOCKER; no page of the 301 real ones is affected, the composer still refuses these fragments, and a
browser does not read them either. High is enough to stop the change until it is fixed.

**What the fold must do.**

1. The two gates over committed pages, `check-page-types.py` and `check-explainer-inventory.py`, refuse a page for which
   `page_markup.unread_declaration(page, page)` answers. The rule stays in one place; the gates only call it. Claude ran
   that call over the 301 real pages and it answers for none. Every row of the table in CL-1 becomes refused again.
2. `unread_declaration` reads a repeated attribute as the reader does (the first counts), and its docstring says what
   order it answers in. **Declined in it:** making this refusal the same on every Python for a declaration inside a
   title or a text area. It only ever refuses, such a declaration is read by nobody, and a second tokenizer for it is
   what this row set out to avoid. The docstring states that bound.
3. `stamped` refuses, and says why, when its mark does not read back.
4. A title: decode, test the DECODED text for emptiness, and join on ASCII white space only.
5. CL-5: limit the sentence; the code stays. No valid declaration depends on it.
6. The cases of CL-3 and CL-4, each red on the reviewer's mutant. For the ASCII flag, use a tag or a name that only
   Unicode case folding accepts.

The pull request says that the refusal, unlike the four readers, can still differ between Python versions.
