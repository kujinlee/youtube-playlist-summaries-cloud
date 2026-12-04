Reviewed head: d624d41c4084257318b72cfe9719313cf3b31b69

# transcript-page — adversarial code review, round 1, Claude half

Subject: `git diff 0a9abace d624d41c` (12 files, +1043), reviewed in worktree `review-tp-r1-cl` (detached at d624d41c).
Live probe: `EXPLAINER_SERVE_PORT=7421`, `TRANSCRIPTS_PROJECTS_DIR=<scratchpad>/tp-xss/projects` (synthetic fixture only), stopped with `--stop` (rc 0). `git status --porcelain` empty afterwards.

## Findings

### B1 — BLOCKER — transcript content runs script in the page (stored XSS via marked)
- **Where:** `scripts/transcript_browser.py:454-455` (the page's `render()`: `d.innerHTML=marked.parse(el.textContent,…)`), fed by `md()` at `scripts/transcript_browser.py:153-155`. `md()` is used for assistant replies (`:291`), owner prompts over 160 characters (`:287`), Agent/Task prompts (`:182`) and SendMessage bodies (`:184`).
- **Why:** the server escapes the text into `.mdsrc`, but the browser reads it back with `textContent`, which UNescapes it, and gives it to marked. marked v12 has no sanitiser (the `sanitize` option was removed in v8), so raw HTML and `javascript:` URLs pass through to `innerHTML`.
- **Evidence 1 (vendored marked, run under node):**
  - `<img src=x onerror=alert(document.domain)>` → `<img src=x onerror=alert(document.domain)>`
  - `[click](javascript:alert(1))` → `<p><a href="javascript:alert(1)">click</a></p>`
  - `<details open ontoggle=alert(1)>` → unchanged
- **Evidence 2 (end-to-end, live server on 7421, Playwright):** one synthetic transcript line, an assistant reply quoting a fetched page:
  ```
  {"type":"assistant",...,"message":{"content":[{"type":"text","text":"The fetched page said: <img src=x onerror=\"document.title='PWNED-'+document.domain;fetch('/transcripts/refresh',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({days:1})}).then(r=>document.body.dataset.pwn=r.status)\"> and [link](javascript:alert(1))"}]}}
  ```
  On GET /transcripts, after the section was opened: `document.title == "PWNED-127.0.0.1"`, the payload's same-origin `POST /transcripts/refresh` returned **200** (`body.dataset.pwn == "200"`), `.md img[onerror]` was present, and the reply's link was `href="javascript:alert(1)"`.
- **Trigger is wider than "open a section":** `run()` (`:466`) calls `render(s)` on EVERY section that matches a search, so typing a common word runs every matching payload without opening anything.
- **What it can reach on 127.0.0.1:7391:** its own Origin passes `cross_site()`, so it can (a) read every page the server serves, including `/transcripts` itself (all transcript text for the last N days), and send it anywhere — there is no CSP, and an `<img>` or a `no-cors` fetch to any host works; (b) `POST /questions` — per `cross_site()`'s own docstring a question SPENDS a model run that reads the repository, so this is a prompt-injection path into an agent; (c) `POST /regenerate` (the allow-listed generators); (d) `POST /transcripts/refresh` (proved above). `/__stop` needs this start's token, so it cannot stop the server.
- **Who writes the payload:** anything quoted into a reply, an Agent prompt or a SendMessage body: web pages, file contents, tool output that an agent repeats, another session's text.
- **Fix:** sanitise after marked. Either vendor DOMPurify (pinned, MIT) and write `d.innerHTML=DOMPurify.sanitize(marked.parse(…))`, or `marked.use({renderer:{html:(t)=>escape(t.text??t)}})` plus link and image renderers that drop any href or src whose scheme is not `http`, `https`, `mailto` or `#`. As a second layer, send a CSP on `/transcripts` that blocks exfiltration: `default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'`. Add a case that RUNS the page's JS (node, with the vendored marked) over the hostile line above and asserts that no `on*=` attribute and no `javascript:` href survives.

### H1 — High — the escaping case cannot see the markdown path, and the page JS has no case at all
- **Where:** the case "render: the owner's text is ESCAPED" at `scripts/transcript_browser.py:555-556`; its fixture is `:500-501`.
- **Evidence (hand mutations, self-test run after each, file restored after each and checked with `cmp`):**

  | # | Mutation | Self-test |
  |---|---|---|
  | M1 | `md()` returns `<div class="mdsrc">{text}</div>`, with no `html.escape` (`:155`) | **GREEN 22/22** |
  | M2 | the `or d.get("isSidechain")` filter is dropped (`:211`) | **GREEN 22/22** |
  | M3 | `markIn` stops escaping `&<>` before `innerHTML` (`:462`) | **GREEN 22/22** |

  M1 removes server-side escaping from every reply, long prompt, Agent prompt and SendMessage body, and stays green. The hostile fixture is 50 characters and comes from the owner, so it only reaches the `title` path, which is escaped separately. M3 shows that no client-side line is tested, which is how B1 shipped green.
- **Fix:** add the hostile fixture as an assistant reply AND as an owner prompt over 160 characters, and assert the `.mdsrc` body is escaped. Add the JS-level case from B1. Add a sidechain record to the fixture and assert it is absent.

### M1 — Medium — the shipping declaration ships the module without the marked.js it needs, and contradicts the server's own docstring
- **Where:** `docs/marketplace/shipping-sets.json` (`packages.comprehensibility.installed_files` gains `scripts/transcript_browser.py`; component `transcript-browser`), and `scripts/explainer-serve.py` `_transcript_module` docstring: "it is this repository's private tooling, not part of the server a plugin ships, so a copy of the server without it still starts".
- **Evidence:** `installed_files` contains `scripts/explainer-serve.py`, `scripts/fixture_git.py` and now `scripts/transcript_browser.py`, but no `scripts/vendor/marked.min.js`. `build()` raises CannotRun when `MARKED` is missing (`:320-321`), so in an installed plugin `/transcripts` is always 500 "the vendored marked.js is missing". The lazy-import ImportError fallback, which the server case "a server copy WITHOUT transcript_browser.py" tests, can never be reached in a shipped copy. The new edge `explainer-serve.py -> transcript_browser.py` is what forces the module into the closure.
- **Fix:** decide which it is. If it ships, add `scripts/vendor/marked.min.js` (and DOMPurify, after B1) to `installed_files` and to the component's `files`, and correct the docstring. If it is private tooling, keep it out of the package, say so in the declaration, and correct the docstring and the closure accounting to match. Shipping a reader of `~/.claude/projects` in a public plugin is a decision for the owner, not a registration detail.

### M2 — Medium — other agents' messages are labelled as the owner's words
- **Where:** `sections()`, `scripts/transcript_browser.py:242-247`.
- **Evidence (from reading the code; not run):** a user record whose string content starts with `<teammate-message …>` matches none of `<local-command`, `<command-`, `<task-notification` or `Another Claude session`, so it falls to `kind, text = "owner", c`. It then gets the 💬 icon, counts in "N from you" (`:277`), and passes the "only sections that start with your message" filter (`:465`). Agent messages can carry untrusted tool content (see B1), and this page then attributes that content to the owner.
- **Fix:** classify `<teammate-message` (and any other string that begins with a harness tag) as `event`. Add a fixture record of that shape and a case that asserts its section is not `owner`.

### L1 — Low — search highlighting corrupts the text it highlights
- **Where:** `markIn`, `scripts/transcript_browser.py:462`.
- **Evidence (from reading the code; not run):** the regex runs over the ALREADY-escaped string. Searching `lt`, `gt` or `amp` over text that contains `<`, `>` or `&` matches inside the entity: `&lt;` becomes `&<mark>lt</mark>;`, which displays as `&lt;` instead of `<`. It cannot create a tag, because a `<` can only come from `<mark>`. So this is a display bug, not a script vector.
- **Fix:** split the raw `n.data` on the regex, and build the result with `createTextNode` plus `createElement('mark')`. No `innerHTML`.

### L2 — Low — one dangling symlink or unreadable `.jsonl` fails the whole page
- **Where:** `load()`, `scripts/transcript_browser.py:195-199`.
- **Evidence (live, 7421):** a dangling symlink `ffffffff-dangling.jsonl` gave 500 `FileNotFoundError …`. A `chmod 000` copy gave 500 `PermissionError …`, and the served page's bar showed "REFRESH FAILED … NOT fresh". This is loud and correct per FAIL LOUD, but one stray file blocks every refresh.
- **Fix:** catch `OSError` per file, skip it, and name the skipped files in the bar and in the 200 body, so it stays loud.

### L3 — Low — `ensure_ignored` fails OPEN when git cannot run
- **Where:** `scripts/transcript_browser.py:106-112`.
- **Evidence (from reading the code; not run):** `_git_out` maps `OSError` and a timeout to rc 128. If git is missing or times out, `rc == 128` and `inside == 128`, so `rc == 1 or inside == 0` is False and the write goes ahead, even for `--out docs/x.html`. The default path is still protected by the self-ignoring marker.
- **Fix:** refuse unless `rc == 0`, or unless rev-parse's stderr explicitly says "not a git repository".

### L4 — Low — the server's transcript cases leak a temp directory per run
- **Where:** `scripts/explainer-serve.py` `_transcript_cases`: `td = pathlib.Path(_tf.mkdtemp(prefix="transcripts-"))` is never removed.
- **Evidence:** it is created on every `--self-test`, and nothing deletes it. It holds synthetic fixtures under TMPDIR only, never git.
- **Fix:** use `tempfile.TemporaryDirectory()` around the cases, or `shutil.rmtree` in a `finally`.

## The claims, item by item

- **(1) Untrusted content:** REFUTED. See B1. The other contexts hold: the section title, banners, tool labels, `tool_view` and tool results all go through `html.escape`. Tool results are rendered as `<pre>`, not markdown. No transcript data sits inside a `<script>` (only marked.js, with `</script` neutralised). The bar's error message is escaped. Search highlighting cannot inject a tag (L1 is display only).
- **(2) Git leakage:** HOLDS. `.cache/` is in the root `.gitignore` (`.gitignore:64`), and `ensure_ignored` writes a `*` marker into `.cache/transcripts`. The `.tmp` file is written in the same ignored directory. `.serve.log` is ignored (`.gitignore:178`). After the live probe, `git status --porcelain` was empty, and `--ignored` showed only `.cache/`, `docs/explainers/.serve.log` and `__pycache__`. The fixtures in both self-tests are synthetic. Bound: I did not read every line of `scripts/mutations/transcript_browser.json`.
- **(3) Origin, lock and path handling (live, 7421):**

  | Probe | Result |
  |---|---|
  | No Origin | 200 (the documented bound) |
  | `null` | 403 |
  | `http://127.0.0.1:7422` | 403 |
  | `http://localhost:7421` | 403 |
  | Same origin | 200 |
  | days `1.5` | 400 |
  | days `"2"` | 200 |
  | days `true` | 400 |
  | days `1` | 200 |
  | days `30` | 200 |
  | days `31` | 400 |
  | days `0` | 400 |
  | days `" 3 "` | 200 |
  | days `1e1` | 400 |
  | `[1]` | 400 |
  | `notjson` | 400 |

  The lock is released in `finally` on every path, and a crash leaves at most a `.tmp` file in the ignored directory, because `os.replace` is atomic and a GET never serves a half-written page. I did not reproduce a live concurrent refresh (the fixture builds in under a second); the 409 is covered only by the unit case. Symlinked and unreadable files: see L2.
- **(4) Self-test cases fail when their claim is broken:** REFUTED for 3 of 3 hand mutations (H1). The 13 manifest mutations are all killed.
- **(5) Registrations:** the edge pin is HONEST. I re-derived the edges with the branch's own `exec_edges` over three `git archive` extracts. Base 0a9abace gave 381 / a7e95e4c9de44f0b, and current local `origin/master` (0c68872e, which has moved past the f7f0bb6b named in the comment) also gave 381 / a7e95e4c9de44f0b. d624d41c gave 384 / 2448549aa33683a6. The diff is exactly the 3 edges named in the comment, with 0 lost. The mutation pin (13) matches 13 killed. The population row and the 22- and 444-case docstrings match the suites. The sweep-cost row is labelled an estimate. The `installed_files` change is not honest about what it ships (M1).

## rc table

| Command | rc | Result |
|---|---|---|
| `python3 scripts/transcript_browser.py --self-test` | 0 | 22/22 |
| `python3 scripts/explainer-serve.py --self-test` | 0 | 444/444, 2m06s |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/transcript_browser.py` | 0 | 13 mutations, 13 killed, 0 survivors (diagnostic slice) |
| `python3 scripts/check-shipping-sets.py --self-test` | 0 | 214/214 |
| Hand mutations M1, M2, M3 (`transcript_browser.py --self-test`) | 0 each | all GREEN, so not caught |
| Live server on 7421: start and `--stop` | 0 / 0 | |

## NOT RUN
- A live concurrent-refresh race producing 409 (only the unit case covers it).
- A live check of M2 (teammate-message classification), L1 (highlight corruption) and L3 (git unavailable): code-read only.
- A full read of `scripts/mutations/transcript_browser.json` for real transcript text.

VERDICT: NOT CONVERGED
