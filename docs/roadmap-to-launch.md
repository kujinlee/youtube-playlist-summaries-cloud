# Roadmap to Launch — Cloud App

> ## ▶ Start here
>
> **This file is long and most of it is history.** The block that says *"read this first on a fresh
> session"* — `▶ NEXT ACTIONS` — sits about **two thirds of the way down**, which is not where a
> reader arrives. Search for `▶ NEXT ACTIONS` to reach it. Two things before you do:
>
> *(This paragraph stated an exact line count for about ninety seconds. Adding this block changed it,
> so the number was wrong in the commit that introduced it — in the very box arguing that state
> should be derived rather than recorded. A count nobody can check while reading is a cache; a
> fraction survives the file growing.)*
>
> **1 — Derive current state; do not read it out of this file.** These pages have twice recorded
> state that was already false: the deploy line said `v6` while a merged money-path fix sat
> undeployed, and prod ran **eight days** behind on a migration while every document read
> *"merged, done"*.
>
> ```bash
> git log --oneline -10                                       # what is merged
> flyctl releases --app youtube-playlist-summaries | head -3   # what is actually deployed
> for s in check-docs check-roadmap-consistency check-test-counts check-producer-enumeration; do
>   python3 scripts/$s.py >/dev/null 2>&1; echo "$s -> $?"; done
> ```
>
> ⚠ `check-test-counts` has **no freshness bound** — it will pass against a stale
> `jest-results.json`. Run `npm test -- --ci --json --outputFile=jest-results.json` first, or you are
> checking a memory.
>
> **2 — `▶ NEXT ACTIONS` is a candidate pool, not a plan.** Check every entry against `git log`
> before picking it up.
>
> **All three launch milestones (M1 Deploy, M2 Sync, M3 Acceptance) are closed** — each heading below
> carries its own status. Remaining work lives in [`docs/backlog.md`](backlog.md), where **every open
> row carries a severity marker** as of 2026-08-19.

The path from "all capabilities merged" to "a running, unified product." Created 2026-07-17, after the
reservation-release money-path slice merged (PR #22). This is the **milestone** roadmap (not the
per-feature dev backlog — that's `docs/backlog.md`, which covers local-app style enhancements).

**Where we are:** every cloud capability is built and merged — including **M2a cloud sync (PR #23, 2026-07-19)** — auth, playlist ingest, summary +
deep-dive generation, serving, downloads, sharing, cost guardrails, and the spend_ledger reserve→release
money path. What remains is turning that into a deployed, verified, unified app.

**Three milestones:** M1 Deploy → M2 Sync → M3 Acceptance. Hardening lives in the Parking Lot (post-launch).

---

## M1 — Deploy (the app goes live) 🚀
Turn merged code into a running app a real user can reach. Highest-leverage milestone.

- [x] **1.1 Live-Gemini verification** ✅ **DONE 2026-07-19 — `RELEASE_VERIFIED = true`.**
  Full evidence: `docs/reservation-release-live-gate.md` → *Verification record*. Three live runs via
  `npm run verify:gemini-release` against Tier 1 `gemini-2.5-flash`.
  - **Fact 1 MEASURED, decisive:** 3,193 live rejections, every one a typed
    `GoogleGenerativeAIFetchError status=429`, every one routed to `'release'` by the REAL
    classifier. Zero misclassifications. (A statusless `GoogleGenerativeAIError` was correctly
    kept — the conservative direction.)
  - **Fact 2 BOUNDED, not proven zero:** a controlled pair held successes at ~1,004 while raising
    rejections 197 → 2,996; input tokens moved only 2,013 → 2,714. "Billed like successes" predicted
    8,008 → **excluded by 3×**. Residual bound **≤0.25 input tokens/rejection (~$0.000000075)** vs a
    150¢ reservation. Exact zero is not measurable — the console reported 63K vs 118K output tokens
    for identical success counts.
  - **503 INFERRED, never observed** — a burst can only provoke 429. `RELEASE_STATUSES` still covers
    both; narrowing to `{429}` was considered and rejected because 503 is Gemini's *classic outage*
    response, i.e. the very case this gate exists to fix.
  - **User decision:** accept "bills nothing *material* relative to the reservation" rather than
    "exactly zero" — exact precision is short-lived against vendor pricing that changes. Durable
    answer = periodic recalibration, filed in the Parking Lot.
  - Regression: reservation-release 32/32 **twice with no DB reset**, full integration 65 suites /
    468 tests, 2450 unit, tsc clean.
  - ⚠️ **Still closed:** `CLOUD_TRANSCRIBE_FALLBACK_VERIFIED` (`lib/gemini.ts`) — a *different*
    premise (worst-case audio-fallback transcription cost), NOT verified by this session.
- [x] **1.2 Deploy config** *(written + `docker build`-validated 2026-07-17; image builds, 3.44 GB)*.
  `Dockerfile` (Node 22 + Playwright Chromium + `next build`), `.dockerignore`, `fly.toml` (web + worker
  process groups, HTTP on web only, `kill_timeout=120s`), runbook `docs/deploy.md`. Worker **graceful
  drain already existed** (SIGTERM/SIGINT → AbortController → clean loop exit, `worker/main.ts`); Node 22
  pinned per the supabase-js native-WebSocket finding. tsc clean. **Build finding:** `next build`'s
  static-generation phase OOMs at default heap → fixed with a build-layer `NODE_OPTIONS=--max-old-space-size=4096`
  (build machine needs >4 GB; the Fly remote builder does). Follow-up: 3.44 GB image (dev deps + Chromium)
  → compile worker to JS + prune dev deps later. **→ Done 2026-07-19 on branch `chore/shrink-deploy-image`
  (multi-stage + standalone + bundled worker), but the resulting SIZE is still unmeasured — `docker build`
  could not run in that session. See "Shrink the deploy image" under NEXT ACTIONS.**
  *Actual `fly deploy` is 1.3/1.4 (needs your accounts).*
- [x] **1.3 Provision prod infra** — ✅ **DONE 2026-07-21.**
  Prod Supabase project `uykwcybxqgewmbltroxf` (AWS `us-east-1`; **legacy JWT keys**, not
  publishable/secret — see Parking Lot). Secrets go into `fly secrets` at 1.4, not a file.
  - [x] **Migrations 0001–0021 applied + verified** (`supabase db push`; `migration list` shows
    local==remote through 0021). Post-apply checks all passed: the three RPCs `0021` recreates
    (`merge_video_data`/`persist_summary`/`update_video_annotations`) are callable under an
    authenticated JWT (grants survived the drop-recreate); `artifacts` bucket is private with both
    `storage.objects` policies; `exec_sql` is `anon=false authenticated=false service_role=true`.
  - [x] **RLS verified on every table** (`rls_on=true, rls_forced=true` for all 12). This mattered
    because **hosted Supabase auto-grants full DELETE/INSERT/UPDATE on public tables to
    `anon`/`authenticated`** — its standard permissive-grant model — which local `supabase start`
    does NOT do. So the prod grant list looks alarming (`ledger_audit` shows anon/authenticated with
    full privileges) but RLS is the real gate: `ledger_audit`/`spend_ledger` are `rls_forced` with
    `policies=0`, so session clients are denied while `service_role` writes via `BYPASSRLS`. The
    money-path guard test was already written to accept either a permission error OR zero rows, so it
    holds identically under prod's RLS-denial and local's missing-grant. **Anyone re-running the
    grant check and panicking: check RLS, not grants.**
  - [x] **Google OAuth configured 2026-07-21.** Client `yps-supabase`
    (`373870827220-ej77r0ako1q1h4ktvtm459idiu3eak6u`), redirect URI
    `https://uykwcybxqgewmbltroxf.supabase.co/auth/v1/callback`; Supabase Google provider enabled,
    Site URL + `/**` redirect set to `https://youtube-playlist-summaries.fly.dev`. **Nonce checks
    ON** in prod (local keeps them off). Real sign-in only testable once deployed (1.4).
  - Fly app **`youtube-playlist-summaries`** reserved (`fly apps create`); `fly.toml` app name + iad
    region set (PR #30).
- [x] **1.4 Deploy + smoke test** — ✅ **COMPLETE 2026-08-11** (all A + B items; see [`docs/m1.4-finishup-checklist.md`](m1.4-finishup-checklist.md)). **CORE DONE 2026-07-22; APP LIVE at
  https://youtube-playlist-summaries.fly.dev.** Deployed (Fly iad, image 471 MB, web+worker).
  Core journey VERIFIED live: OAuth sign-in → add playlist (`/api/jobs` → durable queue) → worker →
  Gemini → stored → **rendered summary with section timestamps**. Guardrail correctly capped spend
  (prod `daily_cap_cents` was 500¢ at deploy: 3 of 9 queued, 6 blocked — working as designed; **later
  raised to 5000¢, verified live 2026-07-23** so full playlists flow). Owner signup locked
  OFF after account creation. **3 cloud-run blockers found + fixed (PR #31, all build-time-vs-runtime):**
  NEXT_PUBLIC absent at build (→ [build.args] + fail-build guard); OAuth callback → 0.0.0.0:3000
  (→ x-forwarded-host); root page baked static-LocalApp at build (→ force-dynamic).
  **Redeploy 2026-07-29 (release v5):** shipped the share pre-warm fix (backlog #14, PR #37) —
  share-before-view no longer 503s. Post-deploy checks green: image 471 MB, `/dev-login`→404 (gate
  closed), `/login`→200. **Download verified working (user, 2026-07-28).** **Share-before-view
  VERIFIED working live against v5 (user, 2026-07-29)** — the link served once the owner minted it
  with the new code. Caveat surfaced: a tab open *across* the deploy runs stale JS and needed a hard
  refresh → filed backlog #16 (app-wide "new version available" banner); #15 removes the
  share-specific instance.
  **Redeploy 2026-08-11 (release v6) — 45 commits, the largest gap yet.** Shipped the two slices that
  were merged but protecting nothing: **#46 serve-path bounding** (PR #67 — its durability half lives
  in migrations `0024`/`0025`, so the app half alone would have been *worse* than either end state)
  and **PR #42 serial coherence** (whose migration `0023` had gone unapplied since 2026-08-03).
  Migrations pushed first; see *Prod schema reconciliation* below. Post-deploy green: `/login`→200,
  `/dev-login`→404 (gate closed), both machines on one digest, Next.js 16.2.6 booted, worker running,
  zero boot errors. Investigated and cleared: `/api/version`→401 not 404 — **no such route exists**
  (backlog #16 would add it) and the middleware auth-gates `/api/*` before routing can 404, which is
  the fail-closed direction.
  **Still to do in 1.4 → actionable checklist: [`docs/m1.4-finishup-checklist.md`](m1.4-finishup-checklist.md)**
  (a) ~~download~~ ✅ ~~share-before-view~~ ✅ (live, v5); (b) raise prod
  `daily_cap_cents` if the owner wants full playlists; (c) the 5 cloud-sync checks below.
  Original checklist retained:
  → add playlist → generate summary → view → download → share); fix any cloud-run blockers.
  **Cloud-sync verification (M2a) folds in here** — all 46 cloud-sync integration tests run against the
  LOCAL Supabase stack (`supabase/config.toml`: TLS disabled, pooler disabled, no network), so transient
  storage failures essentially never occur there. That is precisely the root-cause class M2a was built to
  survive, so it is untested by construction until a hosted project exists. Run these against real
  Supabase, in this order:
  **➜ These live in [`docs/m1.4-finishup-checklist.md`](m1.4-finishup-checklist.md) §B (B1–B5) and
  nowhere else.** This file used to carry a second, differently-worded copy of all five; it drifted, and
  on 2026-08-11 the copy still showed the serve-doc money item **ticked `[x]` as "CONFIRMED and FIXED"**
  while the checklist's B3 was failing against hosted infra. Two copies of a gate means one of them is
  lying and nobody can tell which. Status as of 2026-08-11: **B1 ✅ B2 ✅ B5 ✅ (by replacement),
  B4 ✅ (decided *tolerate*, then passed — PR #76), B3 ❌ FAILED — a real defect, see the checklist.**

### Prod schema reconciliation — 2026-08-11

**This document said prod was verified "through 0021". Prod was actually at 0022, and three
migrations were unapplied.** Read live via the read-only `claude_ro` role, not inferred from files.

- **`0022` had been applied out-of-band and recorded nowhere.** Harmless in itself — but the same
  blind spot is why **`0023` sat unapplied for eight days** after the serial-coherence slice merged
  (PR #42, 2026-08-03). Prod ran without the phantom-serial fix for that whole window and every
  document here read as "merged, done". **Reconciliation covers git and files; it does not and
  cannot cover live infrastructure.** The only defence is to read the running system, so a migration
  applied by hand must be recorded here *at the moment it is applied*.
- **`0023`/`0024`/`0025` applied 2026-08-11** (`supabase db push --linked`). `migration list` now
  reports local == remote for all 25.
- Safety was established against the live catalog *before* pushing, and re-verified after:
  `claim_video_slot` has **both** the 2-arg wrapper and the 3-arg form with identical return tables
  (so in-flight old instances keep resolving); `guardrail_config_lease_ttl_covers_serve` is present
  and `lease_ttl_seconds` is still **180** — above the 161 floor, so `0024`'s fix-up `UPDATE` was a
  no-op on prod (it was *not* local, which sat at 30 and refused the migration);
  `settle_serve_model(uuid, boolean) → boolean` unchanged, so `create or replace` succeeded.
- Live `guardrail_config` recorded for the next session: `daily_cap_cents=5000`,
  `magazine_est_cents=6`, `max_serve_attempts=5`, `summary_max_attempts=1`, `dig_max_attempts=2`.
- **The push printed a `pgdelta` certificate stack trace and still succeeded** — that is the CLI
  failing to cache its own local catalog snapshot, not a database error. It was treated as
  unproven either way and settled by querying `pg_catalog` directly.

**M1 done = a real URL a user can log into and use.**

---

## M2 — Sync (unify local + cloud, Stage 3) 🔗
The original two-project vision: local and cloud coexist, **newer-wins** reconciliation. Branch
`feat/stage3-cloud-sync` (off the M1 branch; rebase onto master once M1 merges).

**Decomposed (design approved 2026-07-17):**
- **M2a — this slice:** local→cloud push + cloud→local pull of **metadata + docs**, per-video newer-wins
  (`docVersion` → portable `contentGeneratedAt` → `contentHash`), **additive** deletes, Supabase-Auth login,
  local per-playlist sync manifest, manual **Cloud Sync** trigger. Spec:
  `docs/superpowers/specs/2026-07-17-stage3-cloud-sync-design.md`.
- **M2b — later slice (own spec):** image/slide-asset backfill (both directions), tombstone delete
  propagation, background/auto-sync, true-conflict loser-preservation.

  **M2b acceptance test (defined 2026-07-24, from a hands-on walk-through):** the concrete "done"
  scenario for the cloud-text → local-assets vision —
  1. **Cloud generates a dig-deeper** (against real or local Supabase). Per `dig-handler.ts:115` it is a
     *text-only slice*: `[[SLIDE:…]]` tokens are preserved **unresolved** (no images) — this is expected.
  2. **Sync carries the dig-deeper doc** cloud→local. **← the M2a gap this slice closes.** Today
     `sync-run.ts:128` copies **only the `summaryMd` blob** ("Keep ONLY artifacts.summaryMd"); the
     `digDeeperMd` blob (the "second artifact kind", deferred finding Claude-R2-M1) does NOT transfer.
     M2b must sync `digDeeperMd` (and other artifact blobs) between replicas, healing the pointer/blob
     split.
  3. **Local backfills slide assets** — resolve `[[SLIDE:…]]` → cropped video frames via ffmpeg
     (`lib/dig/slide-crop.ts`, `slides.ts`). Requires the **source video fetched locally** (backlog #8
     "downloadable video + ffmpeg"). This is the "images" step — they are **slide crops**, not
     AI-generated infographics.
  4. **Assets sync back** local→cloud so the cloud doc gains the images too (backfill *both directions*).
  **Done = a dig-deeper generated text-only on the cloud, synced to local, enriched with slide images
  locally, and those images propagated back to cloud.** The pieces exist in isolation (cloud dig-gen ✅,
  slide-crop code ✅); M2b is the connective tissue — dig-doc blob sync + orchestrated local video-fetch
  → ffmpeg backfill + asset sync-back.

- [x] **2.1 Brainstorm + spec** (M2a) — design user-approved; spec `…2026-07-17-stage3-cloud-sync-design.md`
  **v10 CONVERGED** (two-class model; commit bbc5991). **User-approved 2026-07-17.**
- [x] **2.2 Plan** — `docs/superpowers/plans/2026-07-17-stage3-cloud-sync-m2a.md` **v6 CONVERGED**
  (dual adversarial review, **6 rounds**, Codex + Claude independent; round 6 both 0 B/H/M; trend
  Blocking 4→0→0→0→0→0, High 3→5→2→1→1→0; commit 16ffb99). 14 TDD tasks. Reviews saved
  `docs/reviews/plan-cloud-sync-m2a-{codex,claude}-r{1..6}.md`.
- [x] **2.3 Implement** (subagent-driven-development) — all 14 TDD tasks committed, each per-task
  dual-reviewed clean. 2421 unit / 245 suites; cloud-sync integration 4 suites.
- [x] **2.3b Whole-branch dual review to convergence** — **CONVERGED at round 7** (both reviewers,
  independent; round 7 was a focused pass on the round-6 delta). Final: `15c32bd` + doc correction.
  Reviews `docs/reviews/whole-branch-cloud-sync{,-v2,-v3,-v4,-v5,-v6}-rereview-{codex,claude}.md` +
  `whole-branch-cloud-sync-v7-focused-{codex,claude}.md`.
  | Round | Findings | Fixed in |
  |---|---|---|
  | R1 | 1 Blocking + 2 High (WB-B1/H1/H2) | `32a164c` |
  | R2 | 2 High + 3 Med (H-R2-2 was a *regression from the R1 fix*) | `1f54c60` |
  | R3 | **1 Blocking** (B1) — Codex said CONVERGED, Claude caught it | `3bc8cc7` |
  | R4 | 3 High (H2 a *regression from the B1 fix*; H1/H3 pre-existing) | `66fe6e5` |
  | R5 | 1 High — found independently by BOTH reviewers — + dead-code removal + 1 Low | `12c850d` |
  | R6 | 1 defect filed High (Codex) / Low (Claude), adjudicated → fixed; 1 Medium | `15c32bd` |
  | R7 | focused pass on the R6 delta — **both reviewers CONVERGED**, 0 Blocking/High | — |
  Trend Blocking 1→0→1→0→0→0→0, High 2→2→0→3→1→1→0. Rounds 1–4 did not converge monotonically —
  each sharper prompt surfaced pre-existing defects earlier rounds walked past — then R5–R7
  converged: R5's single High was found by both reviewers independently, R6's sole defect was a
  severity dispute over a known issue, R7 found nothing. Root cause of
  B1/R4-H1/R4-H3 is one shared shape: *a value meaning "absent" is also what a failure produces*
  (`SupabaseBlobStore.get` swallows every error; `playlist_title ?? null`).
- [x] **2.4 Merge** — ✅ **MERGED to master 2026-07-19, PR #23, merge commit `d2bf143`** (52 commits, 86 files). Branch deleted.

**M2a deferred findings** (carried past the 2.4 gate deliberately — none blocking; revisit alongside the honest-blob-read slice):
- **Claude-R2-M1** — `transferClassA` leaves stale non-`summaryMd` artifact pointers on the loser
  (`sync-run.ts` artifacts deep-merge). Latent until a second artifact kind is populated.
- **Codex-R2-Med** — absent (`undefined`) companion scalars are not explicitly cleared on transfer,
  so a winner lacking `tldr`/`takeaways`/`tags` leaves the loser's stale values in place.
- **Claude-R3-M1** — `build-doc-html` derives `base` from `digDeeperMd` in preference to `summaryMd`,
  so when replica keys diverge (`serialNumber` is replica-local) the dig-deeper view serves the
  pre-sync summary. Stale-but-coherent; fix lives outside sync.
- **M-R7-1** — the companion freshness guard judges a CLOUD receiver against the LOCAL
  `GENERATOR_VERSION`. Correct for `copyToLocal` (local constant IS the receiver's); inert for
  `copyToCloud` under deploy/checkout skew, where the sender may still be shipped and 503 a
  rendering share. NOT a regression (the pre-guard code shipped unconditionally). Closing it needs
  the cloud to expose its effective `GENERATOR_VERSION` (no endpoint today, not carried in any synced
  artifact). Worth evaluating in that slice: the simpler rule *never overwrite a receiver matching the
  winner hash* may strictly dominate, since a sender envelope fresh by the sender's constant is not
  necessarily fresh by the receiver's.
- **L-R6-2** — `noop + shareNeedsOwnerServe: false` under-reports a matching-hash but
  version-skewed receiver model. Same family as M-R7-1: the sync run cannot fully reason about a
  remote serving environment's freshness. Condition predates the sync.

**M2a done = second device hydrates from cloud + local research publishes to the shared portal (minus
slide images); M2 done = full bidirectional incl. images.**

---

## M3 — Acceptance ✅ **CLOSED 2026-08-13**
*(The heading read "prove it end-to-end on the deployed app" and carried a ✅ while 3.1 was still
unticked — a premature mark nobody noticed. It is legitimate now, and the wording is narrowed:
3.2 proves the deployed app by hand, 3.1 proves the code automatically. See the amended
"M3 done =" line below for why those are different things.)*
- [x] **3.1 Browser-level Playwright cloud e2e** — full user journey (not mocks).
  ✅ **DONE 2026-08-13 — PR #98 (`8ba3183`). VERIFIED AGAINST: a LOCAL Supabase stack at `8ba3183`,
  NOT the deployed release.** 7 rungs: cloud dispatch, sidebar listing, ingest-with-no-reload
  (backlog #37), magazine HTML render, markdown download, sign-out. Runs unattended and measures that
  it spent nothing rather than asserting it.
  ⚠ **THE REQUIREMENT WAS AMENDED, NOT MET — and the amendment is the honest part of this tick.**
  This item originally read *"against the deployed URL"*. It is not, and cannot be automated that way:
  `/dev-login` is **404 in prod by design** (`lib/supabase/dev-login.ts` fails closed unless the flag
  is set AND the Supabase URL is local), and Google OAuth cannot be driven by Playwright. Automating a
  prod journey would need either a security regression or a hand-captured session that expires — so it
  could never be the unattended regression net this item exists to provide.
  **DECIDED 2026-08-13 by the user: M3 closes on the local suite.** The deployed-URL half is not
  abandoned; it is **backlog #41 (M3.1-B)**, a semi-manual read-only prod smoke, and it is explicitly
  a follow-on rather than a gate. **What this tick does NOT claim:** that any journey has been driven
  against production by machine. 3.2 is the manual evidence for the deployed release; 3.1 is the
  automated evidence for the code.
  **This is a TASK, not a gate — deliberately left with no falsifier clause.** Once the test exists the
  test *is* the standing claim; a clause here would be either vacuous — its whole content being that a
  failing test counts as failure — or a test-design spec smuggled into a checkbox. The thing genuinely
  missing is **which steps the journey has**, and that belongs in the test, where it is load-bearing.
  *(Written without the literal falsifier phrase on purpose: the detector is a regex over these lines,
  so even quoting the phrase as a bad example silences the flag. That happened on the first draft of
  this very note — the demonstration is left here rather than tidied away.)*
  ⚠ `check-gate-falsifiability.py` flagged this line for as long as it was open, and its baseline was
  **1** for exactly this item. **It is now 0 — because the task COMPLETED, not because anyone wrote a
  clause.** That distinction is the whole reason the baseline carried a comment; the comment has been
  updated rather than deleted, so the next person can tell a real gain from a silenced one.
- [x] **3.2 Real-render / regenerate checks — ✅ PASSED 2026-08-12. VERIFIED AGAINST: release v6** (web + worker, deployed 2026-08-11T15:47Z).
  **(a) Summary section-timestamp guarantee** — **INGEST ANY QUALIFYING VIDEO** as the owner, via a
  one-video playlist. **The subject is specified by PREDICATE, not by name:** public, not already in
  prod, and duration ≤ the live `guardrail_config.max_duration_seconds` (1800s as of 2026-08-12 —
  read it, do not trust this number). **FAILS IF**, in the generated **`.md`**, any `##` section lacks a
  ▶ whose start is unique and monotonically increasing — **or**, equivalently in the **HTML render**,
  any section title lacks a unique, monotonically increasing clickable timestamp.
  ⚠ **Name the surface — there are THREE, and they differ.** In the **`.md`** the ▶ is a literal marker.
  In the **summary magazine render** (`?type=summary`) there is deliberately NO ▶: DocVersion minor 2
  moved the timestamp into the section title as a muted link (`lib/doc-version.ts:9`;
  `lib/html-doc/render.ts:91` emits `data-start`). In the **dig-deeper render** the ▶ IS shown, as
  `▶ (m:ss)` beside a `dig deeper ▶` link (`lib/html-doc/render-dig-deeper.ts:287`). Checking the
  summary render for a literal ▶ reads correct output as a failure — which is how the first version of
  this clause was written, and "there is no ▶ in the rendered HTML" was how the second overcorrected.
  **The strongest form of this check is the dig affordance:** a section whose timestamp does not
  resolve gets no dig button, so "every section offers `dig deeper`" tests the guarantee's PURPOSE
  rather than its notation. VERIFIED on v6, 2026-08-12: 0:31 / 2:52 / 6:09, three sections, three dig
  links.
  **(b) Cloud dig-serve render** — open the one dug section in prod, **`fdquDw1IfmM`** (dug
  2026-07-23). **FAILS IF** that render returns non-200, zero bytes, or HTML with no dug content.
  **VERIFIED AGAINST:** the deployed release at the time of the run (`fly status`) — record it; a tick
  without it is a claim about code that may no longer be running.
  ⚠ **(a) spends** — a live Gemini summary call, ~8¢ — and it is the only way to test the **currently
  deployed** generator. Prod's nine summaries were generated 2026-07-22, *after* PR #21 shipped the
  guarantee on 2026-07-15, so reading an existing one is free but verifies a release that stopped
  running weeks ago: the A1/A2 staleness in [`portable-practices.md`](portable-practices.md) §4.
  **INGEST, not regenerate — this is forced, not a preference.** MEASURED 2026-08-12: all 9 prod videos
  are at DocVersion `{major:3, minor:3}`, which IS `CURRENT_DOC_VERSION` (`lib/doc-version.ts:10`);
  `needsResummarize` is true only when `stored.major < current.major` (`:15-17`); and `enqueue_job`
  carries `on conflict (owner_id, playlist_id, video_id, section_id, job_kind, job_version)`
  (`0018_enqueue_dig.sql:34`). Re-requesting an existing video at the same version therefore **joins
  the existing job** — no re-run, no re-charge. That is charge-once working as designed, not a gap.
  A NEW work target is the only path to a real generation, which is why (a) ingests rather than
  regenerates. It also keeps (a) away from `fdquDw1IfmM`, the only video in prod carrying a dig, whose
  summary must not be disturbed if (b) is to test the render rather than the aftermath of (a).
  *(This item was unrunnable TWICE in one afternoon, for two different reasons, and both are recorded
  because the pair is the lesson. **First**: it named `9nh8TQRcYD0`, which has ZERO rows in prod — a
  well-formed clause pointing at an unreachable subject, the B5 shape. **Second**: the correction said
  "regenerate `f8Hr_7FyKMQ`", an operation the cloud does not offer at an unchanged DocVersion. A gate
  needs a reachable SUBJECT and a possible OPERATION; checking the clause is falsifiable establishes
  neither. **Third**: the replacement named `9nh8TQRcYD0`, duration unverified — and an ingest attempt
  on 2026-08-12 returned *"Queued 0 · 9 too long (>30 min)"*, rejecting the very nine videos already in
  prod whose summaries were generated 2026-07-22. Production cannot currently re-create its own
  content; the cap tightened after that content was made (caps are tunable by design — ADR-0004).
  **So the item stopped naming a video.** The gate needs a NEW WORK TARGET that clears the live cap;
  which video that is carries no meaning, and each attempt to fix the name produced a fresh way to be
  wrong. Specify the subject by predicate, and read the cap live rather than copying it.
  **Checking that a clause is falsifiable is not the same as checking that its subject exists.**
  Enumerated rather than recalled: prod holds 9 videos, 1 playlist, 1 profile, 9 completed `summary`
  jobs and exactly 1 completed `dig`. Why this item earns a falsifier and 3.1 does not: it is a MANUAL
  check against production, the category that rots.)*

**M3 done = 3.1 (automated, against a local stack at `8ba3183`) + 3.2 (manual, against deployed
release v6).** ⚠ **AMENDED 2026-08-13.** It previously read *"3.1 and 3.2 both verified against the
same deployed release"*, and that is now false in a way worth stating rather than quietly editing:
**the two halves are verified against different things.** 3.2 exercised the running deployment by
hand; 3.1 exercises the code, unattended, on a local stack.

The gap that leaves is real and named: **no automated journey runs against production**, because none
can — see 3.1 for why, and backlog #41 for the semi-manual smoke that covers it. The alternative was
to leave M3 open indefinitely on a requirement that no amount of engineering could satisfy, which is
a worse kind of dishonesty than an amended sentence.

### What 3.2 measured, and what it found (2026-08-12, v6)

**(a) PASS.** Ingested a new 4-video playlist as the owner. `9nh8TQRcYD0` generated cleanly, with
sections at **0:31 / 2:52 / 6:09** — unique and monotonic — and **all three carrying a `dig deeper`
link**. The dig affordance is the strongest form of this check: a section whose timestamp does not
resolve gets no dig button, so it tests the guarantee's PURPOSE rather than its notation.

**(b) PASS.** The one dug section in prod (`fdquDw1IfmM`, dug 2026-07-23) renders in full — prose,
sub-headings, a slide-caption callout, `▶ (2:53)` with *show summary* / *ask AI*.

**Two real defects, filed:**
- **[backlog #36]** — a Korean-titled video's blob key is rejected by Supabase Storage AFTER the paid
  Gemini call, destroying the summary. Repeatable; 2 of the 4 videos in the test playlist were
  Korean-titled. 🔴 money path.
- **[backlog #37]** — a newly ingested playlist does not appear in the sidebar (3 existed, 1 listed).
  🟠 — needs no unusual input, so it reaches every user who ingests a second playlist.
  ✅ **FIXED, PR #91.** ⚠ **This entry as first written was wrong, and the error is the instructive
  part.** It said the work was *"unreachable without its URL"*. It is not: a hard reload lists all
  three, which was then measured against v6. The sidebar is a *sibling* of the content pane and is
  never keyed by `playlistId`, so the post-ingest `router.push` reconciles it rather than remounting
  it, and its sole `[userId]` fetch had already run at sign-in. **Client staleness, not data loss** —
  and the two causes this entry originally proposed (a read-path/caching fault, a null-title filter)
  were both excluded by one query showing three rows, one owner, three non-null titles. **Filed from the
  symptom**: the 🟠 severity survived, but what the entry said the defect DID was wrong, and of its two
  proposed mechanisms one was wrong outright and the other ("caching") was only right by accident, as
  a guess at the server. The observation "3 exist, 1 listed" is the part that survived contact with
  the code — which is the argument for filing observations and holding mechanisms loosely.

**Cost of the run:** 606¢ reserved, ~32¢ actual — about a quarter of it burned on #36's two failures.

**Why this belongs in the roadmap and not only in a review doc:** neither defect was reachable by the
test suite, two adversarial review rounds, or six ratchets. Each required a first-run user's *sequence*
— a non-English title, a second playlist, a rejected ingest. That is the argument for acceptance
testing, and it is the first time this project has run one against production.

*(A third item, "3.3 Final acceptance sign-off", was deleted 2026-08-12. It had no subject and no
observation — nothing that could be true or false — so it was ceremony, and adding a `FAILS IF:` to it
would have meant inventing a claim for the clause to attach to. Its only real content is the line
above.)*

---

## Process & documentation integrity (added 2026-07-30, PR #38)

Not a feature slice — this is the machinery that stops hard-won lessons from decaying.

- [x] **Phase 6 — per-milestone architecture review** adopted in `docs/dev-process.md`. First run:
  `docs/reviews/architecture-review-2026-07-30.md` — 7 composition findings + 4 verified defects
  (one on the money path). Per-task review is structurally blind to these.
- [x] **Finding #3 — `InMemoryBlobStore`.** The storage seam is now the test surface; the adapter
  models BOTH shipped `promote()` semantics because they genuinely disagree.
- [x] **CI** (`.github/workflows/ci.yml`) — `tsc`, the unit suite, the `service_role` confinement
  guard, and documentation integrity, on Node 22. Free (public repo). First run exposed that
  `npm test` was never hermetic: it silently required `ffmpeg`.
- [x] **Branch + PR is the standard path**, keyed on blast radius, not size.
- [x] **ADR-0005** — the hosted product never downloads YouTube video (ToS). Recorded because the
  decision lived only in a Draft spec and was misread by the very review that reads `docs/adr/`.
- [x] **`scripts/check-docs.py`** — ADR index drift, dangling ADR refs, broken living-doc links;
  advisory list of spec decisions never promoted. Code→ADR references went 0 → 2.
- [ ] **Triage the 22 spec docs** holding decision markers with no ADR (the advisory list).
      ⟳ **21 → 20 on 2026-08-24, and the mechanism is worth noting:** it dropped because ADR-0010's
      anchor headers gave one of those documents an `ADR:` line, so it is no longer untraceable.
      The header is doing the job the triage list exists to chase. `check-docs` derived the new
      count and refused the commit until this line matched it.
  ⚠ **This number is DERIVED, not typed** — `check-docs.py` computes the advisory list and fails if
  this line disagrees with it. It said **19** while the script printed **20** (2026-08-14), which is
  the same rot the test-count check exists to prevent, in a line whose entire content is a count.
  **Do not hand-edit it to silence a failure**; the script is the authority. If the sentence is ever
  reworded, the check fails loudly rather than passing on an unmatched pattern.
- [x] **Branch-rule enforcement** — `.claude/hooks/block-default-branch-push.sh` (PR #39). Denies a
  push to the default branch; allows it when no remote exists. 15 verified cases + proved live.
  The first mechanism here that *constrains* rather than reminds.
- [ ] **Backlog #18(b) — give `grill-with-docs` a trigger.** The rule for promoting decisions was
  never missing; the skill that applies it went dormant. **This is the open root cause.**
- [x] **README coverage** — CI, ADRs, roadmap/backlog links and the maintenance scripts (done by hand
  2026-07-30). **The check that keeps it true is NOT built** — see the open item below.
- [ ] **README-coverage check** in `scripts/check-docs.py`: every `scripts/*.py|*.sh` and every
  `.github/workflows/*.yml` must be mentioned in `README.md`. Fixing the content by hand does not
  stop it drifting again; only the check does.
- [x] **Roadmap internal-consistency check** — ✅ **BUILT 2026-08-12** (`scripts/check-roadmap-consistency.py`, in CI, `--self-test` 15/15). Verified against the real defect: run on master's roadmap before the fix it reports 5 findings; the first implementation matched cue and identifier on the SAME line and reported that same file CLEAN, because the sentence wraps — so it now scans paragraph units, with that exact shape pinned as a regression case. *replaces a rejected proposal.* The original idea was
  "fail if `master` moved N commits since the roadmap changed." **That would not have worked:** when
  measured on 2026-07-30 the roadmap *was* being edited regularly (PR #32 on 07-22, all M1 checkboxes
  current) — the rot was a **summary block inside an actively-maintained file**, still naming M1.3 as
  "the single remaining blocker" nine days after its own checkbox was ticked two screens above. A
  recency check reads green throughout. Build the consistency check instead: flag when a step named
  as blocking in *NEXT ACTIONS* has a `[x]` checkbox elsewhere in the file. Lesson: **staleness lives
  inside frequently-edited files; recency is the wrong signal.**
- [ ] **Shrink `docs/dev-process.md`** — it is always loaded via `CLAUDE.md`, and grew **347 → 412
  lines during a single session (2026-07-30)** — the same session that diagnosed *dilution* (rules
  present but unapplied) as its failure mode. `docs/process-rationale.md` already exists for
  evidence, yet 3 inline `**Why:**` narratives remain in the process doc. Move them; leave the
  operative rules scannable. **Guiding principle: every hard-won lesson should become a check, a
  checklist item, or a hook — prose is the fallback, not the default.** Of six mechanisms proposed
  on 2026-07-30, five went unbuilt and the only thing added was prose.

## Dev-infrastructure debt (NOT tied to any feature slice — survives every merge)

**⭐ 2026-09-18 — TWO NEW ITEMS FROM PR #318's REVIEW, and the first is LIVE IN PRODUCTION.**
Both are PRE-EXISTING, neither was introduced by #318, and both are deliberately NOT folded into it
on the round-2 reviewer's own disposition. Filed in `docs/backlog.md` the same turn.

- [ ] **backlog #139 — 🔴 a deploy kills the summary it interrupts AND keeps the money.**
  `fly.toml:45-46` promises the worker *"finishes the in-flight job"* on SIGTERM and `:49` buys 120s
  of grace for it. It does not: `shutdownSignal` is folded into the handler's signal, so the handler
  **aborts**, `fail_job` (`0008:152-156`) takes the `attempts >= max_attempts` branch, and with the
  MEASURED live `summary_max_attempts = 1` that is **`dead_letter` on the first interruption, every
  deploy** — with `billableSucceeded: true`, because `classifyGeminiFailure` returns `'keep'` once
  aborted. ⚠ A **design** call (drain vs abort-and-don't-charge-the-attempt), not a patch, and the
  complete fix is SQL — `claim_next_job` increments `attempts` with no un-claim.
  ⟳ **CORRECTED same day: deploy is ONE OF THREE triggers, and not the one that fires in normal
  operation.** `AbortSignal.any([wallClock, leaseLost, shutdownSignal])` means the handler also dies
  on a **10-minute wallClock timeout** and on **`leaseLost` — a SINGLE un-retried heartbeat error**
  (`heartbeat` throws on any PostgREST error; the caller is `.catch(() => leaseLost.abort())`, firing
  every 40s for the whole job). One transient network blip during a multi-minute summary kills the
  job and keeps the charge. ⚠ Fixing only SIGTERM leaves the other two — instance-not-class.
  ✅ **NO DATA CORRUPTION** (asked and answered): a pre-write abort check guards the irreversible
  sequence, status is monotonic in SQL (`0009:141`), and every reader gates on `'promoted'`, so a
  half-written row is invisible rather than broken. Residual is an orphaned staged blob only, and
  only if the process is SIGKILLed mid-sequence.
  **Exposure today is ZERO** (0 jobs in 30 days) → fix before real traffic, not immediately.
  **Falsifier:** SIGTERM a worker mid-summary; assert the job is not `dead_letter` and the ledger
  was not charged. Second falsifier for the corrected scope: make ONE heartbeat RPC fail during a
  job and assert the job survives.
- [x] **backlog #141 — ✅ CLOSED 2026-10-15, VERIFIED AGAINST RELEASE v11.** `fly.toml:72` carries `min_machines_running = 0` and the live config still reported `0` after the v11 deploy, which is this row's own falsifier run at the only moment it can be answered. ⚠ The row below is kept as written because the hazard it describes was real and is what the fix removed — ~~🟠 `fly.toml` and production disagree, and the next deploy silently reverts a
  live cost saving.** `fly.toml:42` says `min_machines_running = 1`; the running web machine says
  **0**, set via the Machines API on 2026-09-18 — deliberately NOT `fly deploy`, because the running
  image is from **24 Aug** while master has **177 commits** since, **6 touching shipped code** (M4's
  `0027` promotion, the #23 corrections feature), so a one-integer "config-only" deploy would have
  shipped a month of unreleased application code. ⭐ **The failure mode is SILENCE** — nothing breaks,
  no gate fires, ~$5/mo simply returns with no event to connect it to. One-line fix; it should ride
  inside #142, which touches the same file. ⚠ If #142 slips, do it alone — the trap is armed meanwhile.
  **Falsifier:** `fly.toml` says 0 AND the live config still reports 0 after the next deploy.~~ ✅ **RUN 2026-10-15 against v11: both report 0.**
- [ ] **backlog #142 — 🟡 wake-on-visit: CODE MERGED AND NOW DEPLOYED, BUT INERT. Not done.**
  ⟳ **2026-10-15 — this row said "not started" while the code had been on master since `e693f36a` (PR #322, 2026-09-19) and is, as of release v11, running in production.** It is still correctly UNTICKED, and the distinction is the point: the mechanism does nothing until the six commands in [`deploy.md`](deploy.md) § Step 5 create the `yps-worker` app, and **`yps-worker` does not exist** (`flyctl apps list`, 2026-10-15). ⛔ Do not close this row on the evidence that the code shipped. The one part that is NOT inert is the `kill_signal`/`kill_timeout` relocation, which took effect with the v11 deploy and is recorded with that release.
  Designed and agreed 2026-09-18; the Fly-side migration is not started and is blocked on nothing. Worker gains a private service +
  **Flycast** (routes through Fly Proxy, so autostart fires — `.internal` explicitly cannot, which is
  why the worker cannot wake today), the enqueue path pokes it best-effort, and the worker `exit 0`s
  when drained under `[[restart]] policy = "no"` so the machine returns to `stopped`.
  ⭐ **The worker stops ITSELF; the proxy is only allowed to START it** — Fly documents `soft_limit`
  but never promises an in-flight request blocks a stop, so a hold-the-request-open design would rest
  on unpromised behaviour. ⭐ **The poke is an optimisation, not a correctness requirement** — the job
  is durably in Postgres first, so a failed poke costs latency, never work.
  ⚠ Partly retires PR #318's cost argument (a worker that exits emits no idle traffic); #318's
  failure-domain fixes stand on their own.
  **Falsifier:** from both machines `stopped`, visit the site and request a summary — the worker must
  reach `started` with no human action and return to `stopped` after draining.
- [x] **backlog #140 — 🟢 collapse `SweepPolicy` to a single `run(fn)`.** ✅ **DONE 2026-09-18.**
  ⚠ **NOT "removes a finding by construction"** — that framing was the filing's, and two review
  rounds refuted it. Shipped as `sweepPolicyFrom(cursor)`: both rules written EXACTLY ONCE, no
  implementation holding either, which restores master's single-copy property rather than achieving
  impossibility. The honest bound is that the mistake is writable in **exactly one function IN THIS REPO — the
  minimum, not zero** (a caller-supplied `SweepPolicy` is a second, unobserved one — r3 Medium 1) — and it is caught **by a guard**, three tests, measured. Full account in
  `docs/backlog.md` #140. ⚠ Not to be confused with the
  redesign that was REFUTED in #318 r2 (hoisting the sweep into `runWorkerLoop` dissolves none of
  the three findings). The obstacle is gone: the comment claiming callers depend on `runOnce`
  sweeping was measured false and corrected.

**STATUS: two open items (`exec_sql` 2026-07-20; an UNIDENTIFIED unit-suite flake 2026-07-30).**
`middleware-2a` red suite FIXED 2026-07-23 · integration-vs-migrations FIXED 2026-08-04 (PR #46) ·
the two 2026-07-19 items are CLOSED.

- [x] **`npm run test:integration` does not apply pending migrations — the gate fails OPEN.** ✅ **FIXED 2026-08-04.**
  `tests/integration/global-setup.ts` runs `supabase migration up` once per suite (jest `globalSetup`, not
  `setupFiles`, which fires per test file). A no-op costs ~4.6 s against a ~160 s suite. If anything WAS
  pending it warns loudly, because that means every earlier run on that machine tested the wrong schema.
  If migrations cannot be applied it **refuses to run** rather than reporting a green suite that proves
  nothing — verified by mutation (0 tests execute). Original entry below for the record.
  **Found 2026-08-03 on `fix/serial-coherence-sync`.** The branch adds `0023`, but the local DB still
  had only the pre-0023 schema, so the whole integration suite had been running against the OLD
  `claim_video_slot` and reporting green. Applying it by hand (`npx supabase migration up`) turned up
  **two real failures immediately** — one test pinning the very phantom-serial bug 0023 fixes, one
  stale key assertion (see A7 in the serial-coherence slice).
  This is the dangerous shape: not a red suite someone learns to ignore, but a **green** one that is
  not testing the code under review. A migration is exactly when the suite matters most, and exactly
  when it silently stops applying.
  **Fix:** run `supabase migration up` (or a `db reset`) in the integration global-setup
  (`tests/integration/setup.ts`), so the schema under test always matches the branch. Cheap; the only
  question is reset-vs-up given suite runtime (~170 s) and the idempotency requirement.
  **Until then:** apply migrations by hand before trusting a green integration run on any branch that
  adds one.

- [ ] ⚠️ **One unit test failed once, then passed 4× in a row — identity UNKNOWN (2026-07-30).**
  Observed while gating the D5–D7 batch: `npm test -- --ci` reported `1 failed, 251 passed / 1 failed,
  2516 passed` on the first run, then **4 consecutive fully-green runs** (252 suites / 2517 tests).
  **The failing test's name was not captured** — the run was piped to `tail`, which discarded the
  failure block, and it has not reproduced since. That is a process error worth naming: *always
  capture the full log when a suite may fail.*
  **Why this is recorded rather than waved off:** `docs/dev-process.md` makes the full-suite step
  satisfiable only while every red suite is **explicitly named**. This one cannot be named, so the
  gate is met on the 4 green runs but the debt is real — an intermittent failure is exactly what
  makes "confirm no regressions" unfalsifiable later.
  **Trigger:** the next time any unit run goes red, capture `> /tmp/run.log 2>&1` in full and grep
  for `✕`/`●` before doing anything else. If it recurs and names itself, promote to a real entry.

- [x] **`middleware-2a.test.ts` — 2 OAuth-callback tests were RED on `master`.** ✅ **FIXED 2026-07-23.**
  Was pre-existing since `1c96e62` (PR #31 OAuth `x-forwarded-host` fix): `publicOrigin` reads
  `request.headers.get('x-forwarded-host')`, but the test's `callbackReq()` mock built a request with
  no `headers` (hidden by an `as never` cast) → `Cannot read properties of undefined (reading 'get')`.
  Test-only (real OAuth was verified live in M1.4). Fix: `callbackReq()` now supplies a real `Headers`
  (with optional entries), **plus** a new regression test covering the behind-a-proxy branch — the exact
  `0.0.0.0:3000` incident PR #31 fixed, which previously had ZERO coverage (mutation-checked: it goes red
  if `publicOrigin` ignores `x-forwarded-host`). Full integration suite now **469 pass / 0 fail**, tsc clean.

- [ ] **`exec_sql(sql text)` is a test-only helper that ships to production.**
  **TRIGGER: before the app is reachable by anyone but the owner (i.e. before M1.4 opens sign-ups).**
  Migration `0004` creates a `security definer` function that executes arbitrary interpolated SQL,
  granted to `service_role` only and correctly denied to anon/authenticated (verified in prod:
  `anon=false authenticated=false service_role=true`). It has **zero production callers** — only 8
  integration test files use it. Residual risk: anyone holding the `service_role` key can run
  arbitrary SQL as the function owner, including statement injection past the wrapper
  (`select 1) t; drop …; --`) — an *escalation* beyond service_role's already-broad access, on a
  money-handling DB. Accepted for now (user, 2026-07-20 — option (c)): no deploy, no users, no data
  yet, and the exposure requires an already-compromised service_role key. **The fix** is a new migration
  (`0022` is now taken by `dig_max_attempts` → use `0023`+)
  that drops `exec_sql`, plus moving its creation into integration-test setup so it never exists in
  prod. Touches 8 test files' setup, so it wants its own PR + review, not a mid-deploy rush.

Filed separately on purpose: these were previously buried in the M2a deferred list, which becomes
historical the moment M2a merges. They are neither M2a findings nor blocked by it.

**Every item carries a TRIGGER — the event that will actually surface it.** A debt list without
triggers is a wish list: nothing in the workflow reads a prose section, so items rot there
indefinitely (the Parking Lot below is the standing evidence). A trigger ties the item to something
that fires anyway, so it resurfaces without anyone remembering it exists.

- [x] **`tests/integration/reservation-release.test.ts` fails on a clean tree.** ✅ **FIXED 2026-07-19**
  (branch `fix/reservation-release-self-poisoning`, commit `c8be696`).
  **The recorded root cause was wrong, and the wrong diagnosis is why it sat unfixed.** This entry
  used to read "local Supabase state pollution — leftover rows from other suites … needs a DB reset
  between runs", which framed it as an *infrastructure* chore nobody owned. In fact the suite
  **poisons itself**: it writes rows it never cleans up, then asserts on them with globally-scoped
  queries. Proven by double-run on a freshly reset DB with no code change between — run 1 32/32
  green, run 2 three failures. That makes it a *test-correctness bug in one file*, which is a small
  permanent fix rather than an ops burden. Two mechanisms, two different fixes:
  - `spend_ledger` / `jobs`: it was the only money-path suite asserting on these global day-keyed
    tables **without** a `beforeEach` wipe (it had only `beforeAll(ensureGuardrailHeadroom)`, a
    config guard that deletes no rows). Added the wipe every other money suite already uses. Also
    fixes behavior 23, which claims by a **fixed literal** `p_video_id` and so received a leftover
    queued job from an earlier run.
  - `ledger_audit`: **cannot be wiped, and must not be.** Migration `0020:22` grants service_role
    only `select, insert` — it is a money-path audit log and Task 1 exists to prove that lockdown.
    A delete there does not error, it silently affects zero rows. *The append-only property under
    test is exactly why the suite cannot clean up after itself.* Both assertions were instead
    **scoped** to a per-run discriminator (a fresh uuid note; the `'fail_job '||job_id` note the RPC
    already stamps), making them indifferent to accumulated rows.
  **Why it survived review:** it passes on every *first* run, including CI on a fresh container.
  Red-only-on-a-second-run looks environmental from inside CI and looks like someone else's mess
  from the developer's chair — neither vantage point sees the accumulation.
  **Verified** (no DB reset between any of these): suite ×3 consecutive on a deliberately polluted
  DB → 32/32 each; **full integration ×2 back-to-back → 65 suites / 468 tests each**; unit 245/2450;
  `tsc` clean. The full integration suite is now **idempotent across runs**, which also confirms this
  was the only self-poisoning file.
- [x] **`scripts/codex-frontier-model.py` can select an unrunnable model.** ✅ **FIXED 2026-07-19**
  — `scripts/codex-review.py`, converged over **5 adversarial rounds** (reviews
  `docs/reviews/codex-dispatch-wrapper-codex{,-v2..v5}.md`; round 5: 0 Blocking/High/Medium).
  The picker is unchanged and unchangeable — re-verified that the cache carries no
  minimum-client-version field across every key of all 7 models — so the fix lives at the point of
  use: the wrapper walks all candidates (`gpt-5.6-sol → -terra → -luna → gpt-5.5` today) and exits
  **non-zero** if none produces a review, so the caller learns the gate did not run.
  **Success is decided solely by whether `codex exec -o/--output-last-message` wrote a substantive
  final-message file** — not the exit code, not stdout.
  Three things worth remembering, each found by a review round rather than by reasoning:
  - **The documented exit-0 claim was wrong.** A direct `codex exec` on a rejected model exits **1**;
    the exit-0 report comes from the plugin's background-task path. `docs/plugins.md` is corrected.
  - **The first design was unwinnable and was abandoned, not patched.** Parsing stdout cannot work:
    `codex exec` multiplexes banner, echoed prompt, tool transcript, and reply onto one stream, so a
    review that *quoted* an error was indistinguishable from a run that *hit* one, and every regex
    fix grew a mirror bug on another channel (one extracted "review" reached 308 KB of transcript).
  - **`ABORT` was deleted rather than fixed.** Rounds 3 and 4 found the same false-abort through two
    different matchers; removing the early-exit branch removed the class, at the cost of a few
    fast-failing attempts. stdout can now influence what the wrapper *says*, never what it *does*.
  Original description of the defect, kept for context:
  **TRIGGER: every adversarial review.** Mitigation is already enforced in `docs/plugins.md` (FAIL
  OPEN — read the output FILE, never the exit code), so the gate cannot silently no-op today. What
  remains is the permanent fix. Note the picker *cannot* be made smarter from the cache alone: it
  already filters `visibility == "list"` and `supported_in_api`, and the cache carries no
  minimum-client-version field. So the fix belongs at the point of use — a dispatch wrapper that
  detects the HTTP 400 / findings-free output and retries with the next candidate by priority,
  exiting non-zero if no candidate produces a real review. It ranks by `priority`
  without filtering on what the pinned Codex CLI supports; on 2026-07-18 it returned `gpt-5.6-sol`
  → HTTP 400 → a review file containing only an error, with **exit code 0**. The adversarial gate
  can therefore silently no-op. Filter by client-version support, and/or fail loudly on an empty
  review. Interim workaround: `codex exec -m gpt-5.5`, and always read the output FILE (see the
  FAIL OPEN note in `docs/plugins.md`).

---

## Serial coherence in cloud-sync — ✅ MERGED (PR #42, `f8703bc`, 2026-08-03)

**Why it exists:** tracing architecture-review finding #2 surfaced a **live data-loss bug**. `base` =
`<serial>_<slug>` addresses every derived blob (`models/<base>.json`,
`dig/<base>/<sectionId>.r<V>.md`) and dig content is **paid Gemini output**. Sync recomputed
`serialNumber` on the receiver while copying the sender's `summaryMd` KEY verbatim, so rows said
`serialNumber: 9` beside a file named `003_alpha.md` and the paid blobs were silently orphaned — no
error, no report, no cleanup. Divergence was routine, not hypothetical: both replicas allocate
`max + 1` in their own ingestion order and no migration constrains uniqueness.

**Status (2026-10-21): SIX ROUNDS RUN, NOT CONVERGED, NOT MERGED, NO PR YET.** r4 reviewed the
implementation that r1–r3's design document never covered (`check-review-recorded.py` exited 1 over
17 files) and found 4 High; r5 found 8 more, **all 8 against r4/r5 fixes**; r6 fired a pre-committed
falsifier and an **architecture review was convened** —
`docs/reviews/architecture-review-2026-10-21-message-soundness.md`. `check-review-decision.py`
returns `ROUND_OWED` (r3's Blocking still `filed`; `fixes_nontrivial: true`). ⛔ **Merging is the
human gate and is OUTSTANDING; it also carries PR #380's 26 commits into master and closes it
implicitly** (verified from git: `origin/baseline-surveys` is an ancestor of HEAD).

- [ ] ⛔ **r6's Claude half** — the only thing `check-review-rounds.py` is red on right now.
- [ ] ⛔ **The merge decision, and the owner's view of a call I made about my own work:** the tool
      armed `ARCHITECTURE_REVIEW` on `sweep-skip` at r5, the r5 coordinator half DECLINED it with a
      written falsifier, and r6 reversed that on evidence. The declining party was the party whose
      fixes armed it (backlog #334).

- [x] **A0** behaviors table (33 rows) + Codex review of the table
- [x] **A4** `copy` at the `BlobStore` seam — ONE shared `copyBlob`, all three adapters delegate.
      Deviation from plan: `copy`, not `rename` — Supabase `move()` is copy+delete and non-atomic,
      and nothing is atomic across N objects, so a destructive rename bakes an unrecoverable
      ordering into the seam.
- [x] **A1** receiver adopts the sender's serial (`claimVideoSlot(p, id, desiredSerial?)`, migration
      0023); a collision **aborts and reports** that video. Fixed two phantom-serial bugs on the way,
      one per adapter — both returned a COMPUTED serial rather than the persisted one.
- [x] **A2** stop overwriting `playlistIndex` with a storage row ordinal
- [x] **A3** `lib/cloud-sync/reconcile-serial.ts` — repair an already-diverged base before
      `transferClassA` writes the winner's key onto the loser. Deviation from plan: reconciles the
      full **base**, not only the serial (the slug diverges on its own), and does NOT reuse
      `serial-migrate.ts`, which solves backfill rather than relocation and never touches digs.
- [x] **A5** regression guard: derive the base from the row after a sync, and the paid dig is there
- [x] **A-review** — **5 rounds done.** Round 5 found (a) a relocation branch with ZERO unit
      coverage, caught by mutation — replacing `describeDivergence`'s no-local-MD fallback with
      "never diverged" left all 2582 unit tests GREEN; 4 tests added, mutant now kills 2; and
      (b) one High, **deferred by explicit decision** to `docs/backlog.md` #17 (fence the worker
      persist). Trail: `docs/reviews/task-A-serial-coherence-branch{,-v2,-v3,-v4,-v5}-*.md`.
      R1: 3 Codex (2H/1M) + 2 coordinator. R2: 1H/1M/1L Codex + 2 coordinator. R3: 1H/1M/1L.
      R4: 1H/2M. Zero Blocking in any round. **Convergence = a full round with no new
      Blocking/High.** Every fix is mutation-checked, and 4 separate mutations found guards that
      no test covered — each became a test.
      Reviews: `docs/reviews/task-A-serial-coherence-branch{,-v2,-v3,-v4}-rereview-codex.md`,
      each with a coordinator adjudication section (2 findings were downgraded on evidence, 1
      suggested fix was replaced with a stricter one, 1 suggestion was declined with reasons).
      **Known gap, named not hidden — sync has no mutual exclusion against the WORKER.** Every sync
      metadata write is unconditional (no compare-and-swap), so a concurrent writer's change can be
      lost or overwritten.
      **The primary trigger is not a second sync.** `runSync` has exactly one caller —
      `scripts/cloud-sync.ts` (`npm run cloud-sync`), a manual CLI with no lock — so two *syncs*
      colliding needs two machines on one cloud account, deliberately, with the overlap landing
      inside one video's copy phase. Thin on its own. The reachable collision is
      **`lib/job-queue/summary-handler.ts:156-157`**, which writes *both* `serialNumber` and
      `summaryMd` when a summary job completes: one sync + an ordinary cloud ingest or re-summarize
      running in the worker, no second device and no deliberate action.
      *(Corrected 2026-08-02 — the original entry named two concurrent syncs as the trigger and
      undersold reachability.)*
      Adjudicated **pre-existing and not A3-specific**: `transferClassA` (`sync-run.ts:427`) and
      `copyAdditiveVideo` (`:281`) carry the identical exposure against the same rows, independently
      verified by Codex in round 4. A3's pre-write freshness re-read covers the common direction
      (worker writes during A3's copy phase ⇒ refuse, delete nothing); the reverse order and the
      lost-update case remain. No path destroys blobs — A3 deletes only after a verified write — but
      a row can end pointing where neither writer intended.
      **Fix must cover the whole sync write path, not A3 alone. Under discussion (2026-08-02):
      queue-based serialization vs conditional writes. Needs a decision before filing.**
      **Round 5 (2026-08-03) sharpened the CONSEQUENCE — same root cause, worse outcome.** Codex
      produced a concrete interleaving, confirmed by reading the code: `summary-handler.ts:95-96`
      pins `baseName` from the serial it reserved, then spends MINUTES in transcription + Gemini
      before persisting at `:156`. `persist_summary` resolves the key as
      `coalesce(p_video->>'summaryMd', v.data->>'summaryMd')` (`0021:135`) — the **payload wins** —
      while `serialNumber` is restored from the existing row by step (2). So a stale worker persist
      landing after A3 leaves `serialNumber 3` beside `summaryMd 007_alpha.md`, with the paid digs
      at `dig/003_alpha/` and `dig/007_alpha/*` already deleted by A3's cleanup: **the dig content
      is orphaned**, not merely mis-pointed. Because A3 *moves and then deletes*, a lost update on
      this path costs paid content rather than a wrong pointer.
      **Codex's proposed fix does not work and was rejected with reasons** (see
      `docs/reviews/task-A-serial-coherence-branch-v5-rereview-review.md`): it suggests widening
      A3's pre-write freshness check to compare `serialNumber`, but the worker has written nothing
      at that moment — the write lands strictly after. Only fencing closes it, which is the decision
      above.
      **DECIDED 2026-08-03 (human): merge the serial-coherence branch now, fence as its own slice.**
      Rationale: the gap predates the branch, and the branch is strictly better than the status quo
      even with it open — it removes the divergence that was being written on *every* sync. Filed as
      `docs/backlog.md` **#17** (needs its own design-spec → plan → SDD; must cover the whole sync
      write path, not A3).
- [x] **A7 — integration suite restored to green against 0023** (2026-08-03). Two failures, both
      real, both invisible until the migration was actually applied to the local DB
      (`npx supabase migration up` — it was NOT applied, so the suite had been passing against the
      pre-0023 schema).
      1. `tests/integration/metadata-store.test.ts` test 10 asserted the **phantom serial as the
         contract**: a re-claim returning `{position: 1, serialNumber: 2}`, values computed from
         `MAX(...)` before the `ON CONFLICT` check and never stored. 0023 fixed that; the test was
         pinning the bug the branch removes. Now guards the fix.
      2. `tests/integration/cloud-sync/e2e.int.test.ts` **M-R2-2** hard-coded the pre-A3 key.
         Proven branch-caused (passes on `master`, fails on the branch, same `-t` filter, same DB)
         and then proven **correct**: on master that fixture ended `serialNumber 1` beside
         `<videoId>.md` — a row whose serial and filename disagree, the exact orphaning condition.
         On the branch both replicas end at `001_<videoId>.md` with `report.errors` empty.
         Re-asserted as an invariant (replicas agree; the key encodes the row's serial).
      **Process gap this exposed:** `npm run test:integration` does not apply pending migrations, so
      a new migration silently leaves the suite testing the old schema — a gate that fails OPEN.
      Recorded under *Dev-infrastructure debt*.
- [ ] **A6 — RE-SCOPED 2026-08-03: `position` is NOT vestigial.** The premise was wrong. The
      *return-value field* of `claimVideoSlot` has zero consumers after A2, but the **column** is
      load-bearing: `supabase-metadata-store.ts:43` orders every `readIndex` by it. Splits into:
      - [x] **A6a DONE** (`93631da`) — `position` dropped from the `claimVideoSlot` return type
        across the interface + both adapters. Payoff is defect-prevention, not tidiness: A2's bug was
        literally `playlistIndex = slot.position + 1`, and removing the field makes that unwriteable.
        Proven by the compiler — the only remaining use failed `TS2339` on removal. No SQL. Test
        assertions were **moved to where the guarantee is observable**, not dropped: the concurrency
        test now reads the `position` COLUMN and asserts `0..N-1`, because position is protected by
        `videos_playlist_position_uniq` while `serialNumber` lives in jsonb with no constraint —
        the row-lock is the only thing preventing a duplicate serial.
      - **A6b** (defer — own slice) drop the column + `videos_playlist_position_uniq` + the dead
        `reorder_videos` (0005, zero production callers). Needs a replacement `ORDER BY`, and the
        obvious candidate is a trap: `serialNumber` lives in the `data` jsonb, so
        `.order('data->>serialNumber')` sorts as TEXT (`"10"` before `"2"`) without a generated
        column. Would also be the **third** `claim_video_slot` signature change (0007 → 0023 → this)
        and would change the shape of 0023's rolling-deploy wrapper. Likely dissolved by ADR-0006.
- [x] **PR + merge** — ✅ **MERGED to master** (PR #42, squash `f8703bc`, 2026-08-03). CI green,
      branch deleted. Merged with backlog #17 knowingly open: the worker-vs-sync gap predates this
      branch, and the branch is strictly better than the status quo — it stops divergence being
      written on every sync.

**Sequenced behind A** (each needs its own spec + merge gate): **B** stable section identity,
**C** authority + divergence detection, **D** cloud rebuild parity. See
`docs/superpowers/plans/2026-07-31-serial-coherence-sync.md` and `~/.claude/plans/`.

## Stable blob addressing / manifest — ⏸ **PARKED 2026-08-11 (user decision)**

> ### ▶ THE PLAN OF RECORD IS NOT THIS SECTION
>
> **[`docs/superpowers/plans/2026-08-22-append-only-generations-roadmap.md`](superpowers/plans/2026-08-22-append-only-generations-roadmap.md)**
> is the milestone spine (M1–M7) for this goal, and **state lives there, not here.** This section is
> the *history and evidence*; that file is *what happens next*. The anchor for the whole feature is
> **ADR-0006** — ✅ **`accepted` 2026-08-24 (M3), with ADR-0007**; ADR-0002 is partly superseded.
> Phase 1 is CLOSED. ⟳ **2026-08-27: the schema HAS run, is MERGED, and is now LIVE IN PRODUCTION.**
> M4 wrote `0027` (1,898 lines, 161 objects); **PR #155 merged as `c517faa`** at 12:53 UTC and
> **M4-β applied it to production at 14:01 UTC**. Prod schema is `0027`; Fly release is still v10 —
> **no redeploy was needed or done, because M4 ships no application caller.** Verified by execution:
> `check-live-schema.py --prod --expect-present` → M4 PRESENT across all 161 objects, and
> `check-anon-exposure.py --prod` → 10 anon-EXECUTable, unchanged from the pre-M4 baseline of 10.
> State stays in the spine — this line exists only because it has said, in turn, "the schema has
> still never run", "PR #155 is open and NOT merged", and "production is still untouched". Each was
> true when written and stopped being true. **Derive prod state from the gates, never from this line.**
>
> ⚠ Added 2026-08-24 after an hour was lost re-deriving a roadmap that already existed, and reaching
> a conclusion that document had already corrected in itself. Two causes, and only one is naming: the
> search was **truncated** (`ls … | head -20` over an 82-file directory, target at position 80), and
> the plan is named for its **mechanism** — *append-only generations* — while the goal is *stable
> blob addressing*. Backlog **#64** carries the resulting anchor-name rule.

**⏸ STATUS — PARKED, not abandoned, and not blocked.** Design is done and merged: **ADR-0006**,
**ADR-0007** (`efee284`) and the coordination implementation (`1a7c076`), behind seventeen adversarial
review rounds. What is *not* done is the migration: **the schema has never run and holds zero rows** —
`video_artifacts`/`video_generations` appear in no migration (**re-measured 2026-08-24: 0 of 26
migrations define them; prod and master both end at `0026`**, not `0025` — slice A added
`0026_record_correction_spend.sql`), and it lives only at
`docs/superpowers/specs/2026-08-03-stable-blob-addressing/schema/`.

*Why park:* everything it currently fixes is a defect **in itself**, not in the running product, and
the roadmap's stated goal is M3 acceptance. The remaining risk sits entirely in first contact with
real data, which deserves a deliberate slice rather than a continuation. Every parked piece carries
its own trigger — task #44 (T5 code preconditions), task #45 (`doc_key` re-key ⟷ `inflight_uq`
coupling), backlog #25 (render addressing), #26 (attempt ceiling), #27 (GC retention).

**⚠ UNPARK TRIGGER:** when backlog #17/#19 (CAS conditional-write on `persist_summary`) becomes the
next slice, or when a real caller is about to reach `record_artifact` for a paid kind — **and that
second half is now a command, not a judgement: `python3 scripts/check-paid-caller-arrival.py`**
(⟳ M4 T10, 2026-08-26). `exit 0` dormant · `exit 1` fired · `exit 2` CANNOT RUN.
**MEASURED at `6f78abe`: 0 production callers, 0 test callers, 2 comment lines in
`tests/lib/blob-addressing-caller-contract.test.ts`.** The script is the record; this count is a
snapshot of it and will age — re-run rather than quote. **Backlog #26
must be closed FIRST** in that case — ADR-0007 deleted the only per-kind attempt bound on the money
path, so shipping without that decision silently promotes a summary from 1 paid attempt to 5.

### Re-measured 2026-08-24 — three facts the milestone spine does not carry

⟳ **Fact 2's gate closed later the same day.** M3 discharged it: ADR-0006 and ADR-0007 are
`accepted`, no round 18 was run, and the ONE live residue — §5.1's now-false *"a crash before
recording leaves nothing"* — is corrected in the design spec. Eight of round 17's nine findings
were already folded into ADR-0007 by `efee284`/`1a7c076`, verified by reading rather than re-applied.

Derived by command in one sitting, not read out of this file. **Everything else about state — what
each milestone kills, what is next — belongs to the spine linked above and is deliberately not
repeated here.**

**1 — The problem is still live, at four derivation sites.** The spine counts *files* (40); these are
the places the address is actually **built** from mutable data:

| Site | What it does |
|---|---|
| `lib/pipeline.ts:245` | `baseName = <padSerial(serialNumber)>_<baseSlug>` — **both halves move** |
| `lib/job-queue/summary-handler.ts:96,172` | rebuilds the same expression, and it becomes the key |
| `lib/dig/cloud/dig-blob-key.ts:22` | `dig/<base>/<sectionId>.r<N>.md` — a rename moves every dig blob |
| `lib/cloud-sync/reconcile-serial.ts` | **exists only to chase the key when it moves** |

**2 — Every open checkbox below is a REVIEW ROUND, and five of the six describe rounds that already
ran.** All six §15 design prerequisites closed 2026-08-05/06. The unticked entries at rounds 7, 8, 13
and 14 are *narrative* left unticked, not work outstanding — which is exactly how they mislead.

⟳ **Correction (2026-08-24, same day).** An earlier draft of this block counted those boxes and
concluded *"seventeen rounds never converged, so more review is futile."* **That was wrong**, and the
document it should have been read against says so: round 17's coordinator asks for **no round 18** —
*"the next genuine test is the migration, not round 18"*
(`docs/reviews/spec-blob-addressing-r17-coordinator.md:3`), with Blockings across rounds running
**4 → 3 → 1 → 1**. Counting stale checkboxes to characterise a review history is the same trap this
section documents about itself, one level up.

**3 — The two red ratchets are about THIS, and only this.** `scripts/check-guard-coverage.py:44` and
`scripts/check-sentinel-meanings.py:43` both read
`docs/superpowers/specs/2026-08-03-stable-blob-addressing/schema/` — the **parked spec DDL**, never
the shipped schema. They can say nothing about the running product. Red since the park; **not** a
`master` regression.

**Why it exists:** every hard defect of the last three weeks reduces to one sentence — *the blob
address is derived from mutable data* (`base = <serial>_<slug>`, and both halves move). Spec:
`docs/superpowers/specs/2026-08-03-stable-blob-addressing-design.md`; decision recorded in
**ADR-0006**, which supersedes ADR-0002's rejection of video-level shared summaries.

**Gate status (§15 of the spec):**

- [x] **Re-verify §3 ground truth against live code** — ✅ 2026-08-05. 16 facts, **13 verbatim, 3
      citations corrected, 0 facts false**. All three were stale *line numbers* pushed down by PRs
      #45 and #38 — so the spec now cites symbols, not lines.
- [x] **Walk each §9 concurrency row** — ✅ 2026-08-05, and it earned its cost: **3 of 4 rows did not
      survive**, each invalidated by a *later section of the same spec*. Row 1 answers a **scalar**
      race with a **blob** fix (this is Q8, concretely), row 3 rests on the sufficiency claim §5.1
      retracted, row 4 sells team concurrency §11.1 disclaims.
- [x] **Q4 — retention + GC trigger** — ✅ 2026-08-05. *Not current ⇒ delete, except paid, retained
      **90 days**.* Scheduled sweep. A duration not a generation count, because a count evicts by
      activity and bursts of activity are when mistakes happen. Explicit delete outranks retention.
      **Surfaced while closing it:** removing `<playlistKey>` from the path breaks `Principal.indexKey`,
      so playlist hard-delete (a prefix sweep) must become manifest-driven enumeration — uncosted work
      on the delete path whose worst failure mode is silent.
- [x] **Q8 — scalar coherence** — ✅ 2026-08-05. **The card joins the generation** (§5.2). Refined the
      same day: the card is *not homogeneous* — document facts (`tldr`, `docVersion`, …) travel with the
      body, video judgments (`ratings`, `overallScore`, `tags`, …) stay on the video and are stable
      across regenerations. Also added §5.2.2: a generation is not publishable until corrections are
      applied — **depends on backlog #23**.
- [x] **Q3 — overlap threshold + section-merge ambiguity** — ✅ 2026-08-05. *When ambiguous, leave
      unattached; never guess.* Attach only when unambiguous in **both** directions (exactly one
      section overlaps the dig, and exactly one dig claims that section); threshold **0.8** of the
      dig's own span, tunable upward only. **Exposed a gap in §6:** the section-**split** case was
      never named and is ambiguous from the dig's side, not the section's.
      **All three prerequisites are now closed.** Remaining §14 questions (Q1 generationId form,
      Q5 offline local generation, Q6 cross-playlist dedup, Q7 seam-bypassing writers) are not
      prerequisites and can be settled during the review.
- [x] **`grill-with-docs` terminology pass** — ✅ 2026-08-06. Nine terms in `CONTEXT.md`. Found four
      collisions with established vocabulary (*slot* = `claim_video_slot`; *rendering* = summary→HTML/PDF,
      **renamed to display name**; *tenant* was already the gloss for **Owner**; *authoritative* vs
      *source-of-truth*), one six-hour-old self-contradiction (§2 `Card` vs §5.2.1), and it renamed the
      path segment **`tenantId` → `workspaceId`** after establishing that a name for *who may access* is
      unfit for an address. §11 rewritten: membership-not-identity, atomic creation, and §11.1's
      teams-are-expensive claim withdrawn as wrong.
- [ ] **Dual adversarial review to convergence** — mandatory (schema + identity + money path).
      **Deliberately sequenced last:** running it while 3 prerequisite forks are open would burn a
      round re-reporting "these are open."
      **Rounds 1–6 done, NOT CONVERGED** (7 → 8 → 10 → 6 → 7 → 8 Blocking). Trail:
      `docs/reviews/spec-blob-addressing-r{1..6}-*.md` — ✅ **MERGED (PR #51)**. Round 6's
      security/mechanical half is applied; four design items are handed off in `…-r6-handoff.md`.

      **Handoff item 1 (`detached` fencing) — ✅ DONE (PR #52).** Sequenced first because it is
      self-contained and its three sub-parts had to be cross-derived as one change. Outcome: of the
      four measured bypasses, **two were fixed, one was closed by a constraint, and one was not a
      defect** — H1's `P9` rested entirely on §6.2's "a detached dig is never deleted", which
      contradicted §8's 90-day retention rule decided the day before. **User retired the §6.2 promise
      2026-08-06**, and the finding dissolved without a code change. Third finding in that section in
      three rounds, so `dev-process.md`'s recurrence trigger applied: the rule was a choice wearing the
      costume of a constraint. New `detached_at` column carries the clock. 48 → 57 assertions,
      **7/7 new guards mutation-checked RED**; the mutation harness is now committed
      (`…/mutate-schema.py`) rather than rebuilt ad-hoc each round.
      **Mutation found two defects in the round's own tests** — a two-guard fixture (round 5 H1's
      masking shape, recurring) and a vacuous clock assertion (`now()` is transaction-stable, so it
      compared `now()` with `now()` and could never fail). Both were invisible to reading and to a
      green suite.
      **Handoff item 2 (corrections representation) — ✅ DONE (PR #53, stacked on #52).** The
      roadmap's "blocked by backlog #23" turned out to be **two claims, only one true**: §5.2.2's
      publishability rule genuinely needs #23 (it is about the *cost* of re-applying corrections),
      but the hash representation does not — provided "no corrections" is a **defined** constant
      rather than one derived from the corrections shape. That distinction unblocked the slice.
      Fixes a measured money-path defect (rung 1 stale for the whole corpus ⇒ `copyToCloud` on every
      sync, forever). `corrections_hash` is now NOT NULL — the nullable column conflated "no
      corrections" with "never computed", which is *why* 2903 wrong rows were invisible — and a
      trigger keeps the denormalized copy from drifting, which is the half B4 did not ask for.
      Reverses round 5's C2. 57 → 63 assertions, **13/13 mutations behaved as expected**.
      **One mutation is documented as expected-GREEN:** rung 1's `=` carries no guard of its own
      while NOT NULL holds, and saying so beats letting a tightened-looking comparison read as a fix.
      Three defects found by running it, none visible to reading — a `distinct` that would violate the
      PK for a video in two playlists, and *twice* an unqualified name that resolved everywhere except
      inside the `security definer set search_path = ''` trigger (`no_corrections_hash`, then
      pgcrypto's `digest`, which Supabase installs in `extensions`).
      **Handoff item 4 (the reservation protocol) — ✅ DONE (PR #54).** The reclaim added in round 5
      was not a protocol: an untyped return that conflated absent with zero, a terminal bound that was
      resettable because reclaim and reserve were two round trips, and no way for a reclaimed writer
      to learn it lost. Replaced by `reserve_artifact_slot` / `renew_artifact_lease` /
      `record_artifact`, modelled on `reserve_serve_model` (0014), already in production doing this.
      **The reviewer's proposed fix was declined on purpose:** H5 wanted a token that VETOES the
      record, but in the measured race both Gemini calls are already paid for by then, so rejecting
      one discards bought content without preventing the charge. **User decision 2026-08-07: the
      reservation guards SPENDING, not recording.** Renewal — token-fenced, ceiling-bounded — fixes
      the actual defect (a lease expiring under a live worker) and tells the loser *while it is still
      working*. 63 → 73 assertions, **22/22 mutations as expected**.
      **`search_path` swept across the whole schema** after the same class of bug appeared four times
      in one day, the last reached from a definer function *through a CHECK constraint*. Every
      function now pins its path except `assert_raises`, labelled as the deliberate exception.
      **Handoff item 3 (the generation-write API) — ✅ DONE (PR #55).** Sequenced last on purpose,
      because it had been specified-before-the-table-changed **twice** (round 2 N-B3, round 5) and the
      table only settled across the three merges above. **Measured, and worse than the handoff
      described:** after items 1/2/4 landed, a cloud summarize could not reserve a summary slot *at
      all* — reserving with no generation row raised `[23503]` on the artifact's FK, and creating that
      row from what is knowable before the paid call raised `[23514] gen_card_complete`. Both doors
      locked, with the Gemini call between them. §10.0 exists to prevent exactly this and predicted a
      failure *after* payment; the real one was *before* it — safer, but a dead feature rather than an
      expensive one, and all 73 assertions missed it because every fixture hand-inserts a **complete**
      generation, the one thing no producer can do.
      **The premise that failed:** *"a generation row is only ever complete"* — restated as **a
      generation must be complete when something RECORDED points at it**. `video_generations` gets
      `state` (`pending|complete`, defaulting to **complete**, which is the fail-*closed* default), the
      four summary CHECKs gate on it, and an artifact-side trigger forbids recording against a pending
      generation — that trigger, not the gate, is what keeps the relaxation from being a bypass.
      `record_artifact` gained `md_hash` / `card` / `doc_version_major` / `produced_at` and completes
      the generation in the same transaction. **73 → 89 assertions, 35/35 mutations as expected.**
      **Task #25 dissolved without a schema change** — `digDeeper` was never bound to one generation;
      the FK is on `(ws, video, generation_id, KIND)`, so it points at a *digDeeper* generation minted
      per rewrite. Third time a finding came from reasoning about a **name** rather than reading the
      constraints (round 2's `kind='summary'`, item 1's `P9`, this).
      **Item 1's deferred `INSERT`-path `detached_at` gap is closed here rather than carried to round
      7**, by bounding the clock to the artifact's real lifetime — and doing so found an illegal value
      inside a *passing* fixture (a dig detached in 2020 from a generation produced in 2026).
      **The mutation harness needed a fourth verdict.** Item 3's guards are triggers, and a trigger's
      `raise exception` matched neither the assertion nor the constraint pattern — so three *working*
      guards were reported `INVALID` ("the mutation broke the SQL"). That is the harness making the
      mistake its own docstring warns about, one layer up; `RED(trigger)` now names it.

- [ ] **Round 14 — the escalation rule fires a SECOND time, and the slice is SPLIT (2026-08-09).**
      **NOT CONVERGED: 4 Blocking, 4 High, 5 Medium, 1 Low.** Reviews:
      `docs/reviews/spec-blob-addressing-r14-{codex,claude,coordinator}.md`. PR #65 (`c16d44a`).
      Aimed at **round 13's own fixes**, and the aim was right: **every Blocking was in a change made
      the day before**, and two of them were round-13 fixes that contradicted each other.
      **B2, the deepest:** round 13 named staged-write ordering as the GC-floor successor *and* carved
      `model` out as the standing exception — but `model-store.ts:51` writes the model with a plain
      `put`, and its docblock says staged→promote *"is NOT used for the model"* **deliberately** (a
      regenerated model must overwrite). So a `model` generation would be collectable while its paid
      Gemini call is in flight — round 9's B1 resurrected. The successor is now stated **per kind**.
      **B3 (MEASURED):** `on delete restrict` on the new provenance table aborts the cascade
      `profiles → workspaces → workspace_videos → video_generations`, so **account deletion broke**.
      Now cascade.
      **B4:** `render_id` reached the column but never the **address**, so renders stayed overwritable
      — N rows on one key, N−1 pointing at bytes that no longer exist. *A render was not ADDRESSED by
      the hash; it was IDENTIFIED by it while remaining ADDRESSED by an unchanged key.*
      **B1 was my own editing error** — two copies of the central table, the second being the refuted
      version, at equal authority. `check-docs.py` now has a **mutation-verified duplicate-heading
      gate**; it had passed the file because it checked links, frontmatter and budgets but never asked
      whether a normative document contradicts itself.
      **The coordinator made the same class of error twice**, in the fixes for the round that named
      it. Round 13's B1 was *"a true lemma about writes read as a conclusion about money"*; round 14
      found (a) a true rule about **spend** read as a conclusion about **availability** (`SUM` on
      `attempt_count` → `attempts_exhausted` → a 503 with no stale fallback; now
      `least(sum, max-1)`), and (b) *"production already does content addressing"* citing a file that
      hashes the renderer's **input** and carries a separate hand-maintained version segment
      *precisely because the hash does not subsume it*. **All three citations RESOLVE. Resolving is
      not supporting.**
      A **57-tag `[VERIFIED:]` audit** found 1 wrong, 1 partial-wrong, 3 off-by-N, 1 claim-vs-code
      mismatch — all corrected.
      **⟳ SCOPE SPLIT (user decision):** render addressing failed design review **twice in two
      rounds**, meeting the escalation criterion in its own right, so it is **not patched a third
      time**. It moves to [`docs/superpowers/specs/2026-08-09-render-addressing-brief.md`](superpowers/specs/2026-08-09-render-addressing-brief.md)
      + backlog #25, awaiting Phase 1 brainstorming — which **neither previous attempt ever had**
      (each was one paragraph written while fixing something else; that is the root cause, not
      difficulty). **ADR-0007 is now scoped to COORDINATION only**, and states honestly that the
      `generation_id IS NULL` conflation it was drafted to dissolve is **still open**.
      **The core decision has now survived TWO design reviews** — neither reviewer could break the
      disjointness claim in either round.

- [ ] **Round 13 — the FIRST DESIGN REVIEW, and the escalation rule's first firing (2026-08-09).**
      **NOT CONVERGED: 2 Blocking, 4 High, 6 Medium, 1 Low.** Reviews:
      `docs/reviews/spec-blob-addressing-r13-{codex,claude,coordinator}.md`. ADR-0007 revised in
      answer; **round 14 mandatory**.
      Triggered by the stop condition armed in PR #64 — two consecutive rounds whose findings were
      caused by the previous round's fixes ⇒ escalate from **fix** to **redesign**, and review the
      redesign's *premises* instead of hunting defects in the mechanism it deletes. It fired correctly
      and paid immediately: **both Blockings are about the ADR's justification, and neither argues for
      restoring the reservation protocol.** The decision to delete it survived review; twelve defect
      hunts could not have reached either finding, because neither is a bug in any line of SQL.
      **B1 — a paid producer with no job.** The magazine `model` is generated by an HTTP GET
      (`lib/html-doc/serve-doc.ts:112`), arbitrated by a *third* coordination vocabulary the ADR never
      named (`serve_model_charge`), whose `doc_key` still carries `playlist_id` while the artifact slot
      does not. One video in N playlists ⇒ N leases on one slot, no lease expiry needed — the spec
      measured this as round-1 H5 and specced the re-key at `:2464`/`:2753`, never implemented.
      **The sharpest sentence of the series:** the load-bearing claim (*writes land on different keys*)
      is **true**, and round 5 measured that its truth is precisely the *mechanism* of the double
      spend. The contended resource was never the key — it was the money. **The ADR proved the wrong
      lemma and read it as the conclusion.**
      **B2 — generation-derived render addresses break GC.** §8 requires the paid/free split to be
      readable *"from the KEY ALONE"*; the discriminator is path segment 4. Uniform addressing erases
      it. MEASURED: both escape routes are closed by constraints the ADR listed as *"Kept, unchanged"*.
      **Decision (user, 2026-08-09): Option A** — re-key `doc_key` to `(workspace_id, video_id)` in the
      same slice as the deletion, and name `serve_model_charge` in the concern table as a **standing
      structural exception**. Routing `model` through `jobs` was evaluated and rejected as a *product*
      change (first-view latency, the read-only share path, six earned serve outcomes incl.
      serve-stale-over-budget, G1's separate fairness cap) — recorded with a trigger for revisiting.
      `attempt_count` merges by **SUM** on migration, per the serve path's own rule *"over-count is
      safe, under-count is the bug"*.
      **Renders switch to `sha256(rendered bytes)`** under the existing `renders/` prefix, with
      provenance in a `video_artifact_sources` join table — settling the "Open design question" the ADR
      had deferred while saying it must not be discovered during implementation. Both reviewers
      recommended it independently; it is already what production PDFs do.
      **The reviewers SPLIT on the reclaim path and the split was adjudicated by reading code:** Codex
      said two producers append two rows, Claude showed the heartbeat-abort prevents the append. Both
      partly right — the rows are prevented, the *charge* is not, and that residual is pre-existing and
      tracked to 1D. Fourth split in this project's history; the standing lesson held.
      **A gate built one day earlier cannot see the collision it was built for.**
      `check-vocabulary-collisions.py` scans only the spec schema dir, so `serve_model_charge` — the
      largest live duplicate of `jobs`' vocabulary — is outside its glob, and it prints
      *"✅ no unjustified duplicate mechanism"*. Same shape as round 12's *"every guard classified"*.
      Widening its glob to `supabase/migrations/` is open follow-up.
      ⚠ **Rounds 9–12 are NOT recorded in this list** — they live in
      `docs/reviews/spec-blob-addressing-r{9,10,12}-*.md` and the 2026-08-09 retrospective. Recorded
      here as a known gap rather than backfilled, so nobody reads the jump from 8 to 13 as rounds that
      never happened.

- [ ] **Round 7 — NOT CONVERGED (2 Blocking, 3 High, 5 Medium), fixes on `fix/blob-addressing-r7-findings` (PR #56).**
      Called for one purpose: the four items had each been reviewed against *itself* and none against
      the others. **Every Blocking and High was an interaction between two of them and a defect in
      none individually** — round 6's cross-derivation verdict, reproduced under the same condition.
      Both reviewers independently **confirmed** the 89/89 and 35/35 claims as true; every finding was
      something neither instrument could see.
      **B1 silently revoked a user decision.** `record_artifact`'s append was blind, so a worker that
      merely *restarted* and forgot its token collided with its own pending row (`[23505]`, no race).
      The 2026-08-07 decision — *the reservation guards spending, not recording* — was restored as a
      rejection by item 3's freeze trigger, written a day later **in a different file**. A rule can be
      overturned by a change that never mentions it.
      **B2:** nothing bounded `produced_at`, a caller-supplied **ranking rung**; a future value made
      §6.2's detach permanently impossible. **H2:** the generation completion was fenced on nothing,
      so a caller could complete another writer's generation and lock the real owner out of its paid
      work forever. **H3:** a denied reservation littered an unreachable `pending` generation.
      **89 → 98 assertions, 35 → 41 mutations, all as expected.**
      Two physical rules learned from the fixes: **a CHECK is evaluated on the proposed tuple before
      conflict resolution** (so `excluded.*` cannot repair itself), and **the span belongs to the slot
      while provenance belongs to the generation**.
      **The Codex gate had been running at half strength.** Two independent sandboxes: disabling
      Claude Code's does nothing to the one `codex exec` applies to itself, so the reviewer could not
      reach Docker and reviewed by *reading* — `0/35 … SQL did not run`. Fixed with
      `-s danger-full-access`; recorded in `docs/plugins.md`. The prior memory note covered the
      **outer** sandbox only, which is shape #10 in the tooling rather than the schema.
- [ ] **Round 8 opening — the GUARD CLASSIFICATION pass (PR #57).** Ran *before* the review round, and
      it found two defects seven adversarial rounds had missed. Every guard on the two tables was
      labelled **SHAPE** (is this row well-formed? a violation is a caller bug → **reject**) or
      **SEQUENCE** (who got here first? a violation is concurrency, and the caller may already have
      spent money → **reconcile**, never a raw rejection).
      **32 guards: 26 SHAPE, 6 SEQUENCE.** Every CHECK and FK is SHAPE and correct. Three of the six
      were already reconcilers — including `video_artifacts_inflight_uq`, the one predicted broken —
      one is a deliberate ownership fence, and **two were rejecters**:
      **(1) The free-render path had no working writer.** `free_uq` promises renders are
      "overwritable"; measured, the first render of a slot worked and every re-render failed with a
      raw `23505`. One INSERT takes one conflict arbiter and `record_artifact`'s was the **paid**
      partial index, which a NULL generation can never match. Same shape as handoff item 3 — a whole
      *kind* of write unreachable — surviving because every fixture writes a free render **once**.
      **(2) §8's retention sweep could never run.** `forbid_collecting_current` raised, so a batch
      collect died on the first current generation and rolled back the rest; retrying could not help
      because a current generation is *permanently* current. A guard that made its own purpose
      unreachable. Fixed by moving the currency test into `video_generations_collectable`, which the
      sweeper selects **through**, with the trigger kept as a backstop — deliberately **not** by
      silently suppressing the update (shape #5, on the one path with no undo).
      **98 → 102 assertions, 41 → 44 mutations.**
      **Why review missed both: each guard is *plainly correct*.** The pass does not ask whether a
      guard is right, it asks what it does when the caller is merely **second** — a question nobody
      asks of a constraint they agree with. Depth and coverage are different axes; seven deep rounds
      lost to one shallow total sweep.
- [ ] **Round 8** — mandatory: a round returning new Blocking/High is proof the loop is still earning
      its cost. Standing agenda: the inert `pending` generation left by a crashed summary worker (§8
      has no sweep for it), `persist_summary`'s merge semantics (backlog #17's residue), and the one
      SEQUENCE item the classification could **not** measure — `reserve_artifact_slot` guards
      `paid_uq` with a check-then-act, so a concurrent recorder between the read and the write yields
      a raw `23505` instead of the typed `already_recorded`. Proving it needs real concurrency, which
      the rollback harness cannot produce.

      **Round 6's headline is a correction to round 5's own report.** `assert_raises` caught
      `when others`, so six negatives were passing on a `[42601]` arity error instead of the
      constraint they named — round 5's Blocking B1 and High H5 shipped **unverified** while the suite
      printed green and exited 0. **The instrument was converting failures into passes**, which no
      amount of further testing could have found. Any "verified" claim from round 5 or earlier
      predates `3fb6970` and is not trustworthy. Two live security holes were also MEASURED, both
      created by round 5's fixes: `anon` deleted another tenant's reservation through a definer
      function with default `PUBLIC EXECUTE`, and `anon` TRUNCATEd the paid manifest — TRUNCATE sees
      neither RLS nor a row trigger. 48 assertions now, each naming the guard that rejected it.

      **The artifact changed medium at round 4→5, and that is the headline.** Roughly half of round
      4's Blocking were *"the SQL in this prose block does not execute"* — compile errors being found
      by human review, the most expensive possible way to find them. The schema moved out of prose
      into **executable, verified DDL** (`…/2026-08-03-stable-blob-addressing/schema/`, run by
      `verify-schema.sh` against the live local Postgres inside a rollback). It paid on the first run
      and has paid every round since. **13 → 37 behavioural assertions, every guard mutation-checked.**

      **Round 5 found three defects that no amount of reading had found in four rounds**, each
      MEASURED: a **cross-tenant leak** (a view runs as its owner, so it bypasses RLS — and the
      *missing* grant is what makes the leak look like a fix), an **empty card winning the ranking**
      (`?&` tests key existence, and the resulting SQL NULLs made a placeholder outrank a real paid
      generation), and a **double charge** (two writers reserving one slot, because round 4's
      append-only fix removed the mutual exclusion round 3's money guard was standing on).

      **Standing count: shape #9 — "a fix that moved or reintroduced a defect" — now at seven**, three
      of them caused by this review's own fixes. That is the argument for the cross-derivation step
      (`docs/dev-process.md`), which found five conflicts *between* round-5 findings before any were
      written, four of them between different reviewers.

**Blocks:** backlog #17 / task #19 (the CAS conditional-write slice is deferred pending this), and
task #18 (A6b `position` drop, likely dissolved by ADR-0006).

**Blocked by:** **backlog #23** — corrections as deterministic `{from, to}` pairs. §5.2.2 requires a
generation to carry the user's corrections; today re-applying them costs a whole-document Gemini round
trip, which is why the code silently does not do it *and stamps a hash claiming it did*. The rule is
correct either way, but sequence #23 first or it ships as a per-generation LLM call on a document whose
headings are an identity anchor.

## Honest-blob-read slice (`BlobRead`) — own spec + merge gate

**Why it exists:** Stage 3 cloud-sync produced 1 Blocking + 3 High that were all one shape — a value
meaning *absent* is also what a *failure* produces. `SupabaseBlobStore.get` is `if (error) return null`
(swallows 404, 5xx, timeout, RLS) while `LocalFsBlobStore.get` nulls only on ENOENT. The branch fixed
its own call sites with the `BlobStore.provesAbsence` flag — a side-channel callers must remember to
consult. The durable fix is to make the type honest so the compiler enforces it at every call site:

```ts
type BlobRead =
  | { ok: true;  bytes: Buffer }
  | { ok: false; reason: 'absent' }
  | { ok: false; reason: 'unreadable'; cause: unknown };
```

**The money-path instance it was named for is now FIXED** (`fix/serve-model-unreadable-no-recharge`,
2026-07-19): `resolveMagazineModel` probes the new `BlobStore.tryGet` before `reserve_serve_model` and
returns `busy` on an unreadable read instead of paying. Confirmed empirically first — 6¢ → 12¢ with a
simulated transient failure — so this is no longer an inference. That closes the **billable** path only;
the rest of the slice below still stands, and `provesAbsence` cannot retire until it lands.

**Scope:** `lib/storage/blob-store.ts` + both impls; then every caller — `serve-doc.ts`,
`serve-summary-core.ts`, `read-model.ts`, `model-store.ts`, `rerender.ts`, `generate.ts`,
`build-doc-html.ts`, `dig-handler.ts`, `load-dig-for-serve.ts`, `app/api/pdf/[id]/route.ts`. Each
caller must state which `reason` it means; `unreadable` must never trigger a spend or a delete. Retire
`provesAbsence` once the type carries the information.

**Second, smaller item in the same slice:** delete the `setPlaylistMeta` footgun — omitting the
optional title writes `playlist_title: meta.playlistTitle ?? null`, i.e. **erases** it (this was H3).
Split into `setPlaylistUrl` + the never-clobber `setPlaylistTitleIfNull`, which *already existed* and
was simply not called — proof that offering a safe alternative is not enough while the unsafe one is
callable.

**Sequencing:** after M2a merges (touches merged serving/sharing/dig read paths, so it must not ride
along on the sync branch). Needs its own spec + review + human merge gate like any other slice.

---

## Parking Lot — post-launch hardening (does NOT block launch)

*Same rule as Dev-infrastructure debt: each item needs a **trigger**, or it rots here. Items without
one are honest wishes, not plans — mark them so rather than pretending they are scheduled.*

- **Cloud dev/staging Supabase project** *(user proposal, 2026-07-24)* — today the only hosted Supabase
  is **prod** (`uykwcybxqgewmbltroxf`); there is **no cloud environment to develop/test against without
  touching prod**. Local Docker Supabase (#2) covers most dev/test, but the *hosted-infra* dimension
  (pooler/TLS/network, real Storage RLS + legacy-key grants, transient failures) can currently only be
  exercised against prod — which is exactly why the M1.4 **B1–B5** checks were framed against prod.
  **Fix:** stand up a **separate staging Supabase project** (or use Supabase branching), apply the same
  migrations `0001–00NN`, and point the B-group + any future hosted-sync testing at *staging*. **TRIGGER:**
  before running any hosted-infra sync/acceptance test (B-group, M2b, M3) — run it against staging, not
  prod. Rule of thumb: **prod is never a development target.**
- **Real-cost settle slice** (spec §10): replace the keep/release *heuristic* with real `actual_cents`
  from `usageMetadata`; closes the §2.4a/b/**4c** residuals + the crash residual (billable-phase marker).
  Natural sequel to the reservation slice. **MEASURED MOTIVATION (2026-07-22):** actual per-video cost
  on flash ≈ **8¢** (summary ~6.5¢ + dig ~1.5¢, from `lib/gemini-cost.ts`), but each job RESERVES 150¢
  — ~37× over. So the daily cap governs reservations, not spend: at $5 it fits ~3 videos though real
  spend allows ~60. Settling to actual is what lets the cap track real money. Do NOT fix this by
  lowering the 150¢ reservation — it is a proven worst-case bound (a 30-min all-retries video ≈ $1.15).
  See the [[cost-per-video-analysis]] memory.
  - **Also revisit `summary_max_attempts` here (found 2026-07-23).** It's pinned at 1 because
    cap-soundness requires `summary_est_cents ≥ ceil(worst) × attempts`, and with worst=115¢ /
    est=150¢ there's only room for 1 attempt — bumping to 2 today would force est→230¢ (a 53% larger
    reservation, ~33→~21 jobs/day at the 5000¢ cap). Once settling recalibrates est to *actual* cost,
    `2 × small` is cheap, so summary gets its transient-failure retry for free. **`dig_max_attempts`
    was already raised 1→2 in migration `0022`** — dig worst=23¢ vs est=150¢ had ample headroom
    (150 ≥ 23×2), so it needed no est change. This entry = do the same for summary after settle.
- **Serve-lease heartbeat / expiry sweep** (spec §10, §2.3/H5): closes the bounded 6¢ serve residual.
- **Migrate off legacy JWT API keys.** Prod was provisioned on Supabase's *legacy* `anon` /
  `service_role` JWT keys, deliberately: every test in this repo ran against that format, and a lot
  of behaviour is pinned to exact role grants (`0007` storage → `service_role`; `0020` grants only
  `select, insert` on `ledger_audit`; `reservation-release.test.ts` asserts `authenticated` gets
  `42501`). Supabase now steers toward publishable/secret keys and both legacy entries in the
  dashboard say "Prefer using … instead", so this is a real migration, just not one to do on the
  first deploy. **TRIGGER:** any Supabase notice about legacy-key removal, or any work touching the
  auth/role layer. Whoever does it must re-run the RLS isolation + money suites against the new key
  format, not assume equivalence.
- **Subscription / billing tier** *(user vision, 2026-07-21)* — the app already ships a free tier
  with limits (`quota_allowance` per anon/authenticated, `guardrail_config` daily cap + max_free_users).
  The missing piece is a **credit-card subscription that lifts those limits** — no billing layer maps
  a paying user to a raised allowance. **TRIGGER:** when free-tier limits become the thing users hit
  and ask to pay past. Design note: this is a raise-the-allowance feature on top of existing
  guardrails, not a new limits system. See the access-tiers memory.
- **Open public signup safely** *(2026-07-21)* — `Allow new users to sign up` should stay OFF after
  the M1.4 smoke test (bootstrapping: sign in once to create the owner account, then lock). Before
  ever opening it publicly, **verify the PROD `guardrail_config` defaults** (`daily_cap_cents`,
  `max_free_users`) — those, not the signup toggle, are what cap a stranger's spend. They came from
  migration defaults and may be generous. **TRIGGER:** any decision to let people other than the
  owner sign in. Pairs with the `exec_sql` debt item under the same "before sign-ups open" trigger.
- **Periodic cost recalibration** *(user proposal, 2026-07-19)* — the cost constants in this repo
  (`summary_est_cents`, `dig_est_cents`, and the per-token reasoning behind the M1.1 gate) are
  snapshots of vendor pricing that changes. Rather than re-deriving exact figures by hand, add a
  job that periodically re-measures actual cost-per-operation from `usageMetadata` and current
  published pricing, and flags drift beyond a threshold. **Trigger:** any future "is this cost
  number still right?" question — including the next live-gate style verification, which should
  read the recalibrated number instead of re-litigating token arithmetic. Rationale: small factors
  should be ignored, not chased; what matters is catching an order-of-magnitude change.
  **First pass done 2026-07-22:** confirmed the 150¢ reservation is ~37× the ~8¢ real flash cost, and
  that dev billing ($15.18 June) is Pro-dominated dev digs prod never makes. Recurring half still open:
  the `PRICE_*_PER_1M_CENTS` constants in `lib/gemini-cost.ts` are dated (gemini-2.5-flash, 2026-07) and
  want periodic refresh against live pricing.
- **Committed integration test** for the cloud dig **serve** path (currently uncovered).
- **Deploy verification** of cloud summary-PDF (needs a live container — folds into 1.4/3.1).

---

## Corrections in the cloud, slice A — backlog #23 — ⏳ IMPLEMENTED, NOT MERGED, NOT DEPLOYED

Added 2026-08-24. Spec + plan merged in **PR #133** (`ae1fa4a`); the implementation is on
`feat/corrections-in-cloud-slice-a`, 12 tasks in 12 commits.

**What it does:** a cloud user edits corrections, presses the button, and gets a corrected summary —
the behaviour local has always had. Two user decisions shape it: **(e)** magazine staleness is
*derived* from the `sourceMdHash` the envelope already carried, so nothing is deleted and the share
path is untouched; **(b′)** spend is recorded behind a per-owner-per-day bound, ceiling 12¢ × N 8 =
96¢ = 19% of the global daily cap, because the two limits multiply.

**The ordering that cost review rounds to find:** `T3 → T10 → T4`. T4 arms a mechanism; T3 and T10
make it safe. Held during implementation and now also held by `blockedBy` edges and by
`scripts/check-plan-task-order.py` (compile-order half only — the chain itself is semantic).

### ✅ All four gates RAN on 2026-08-24 — the migration is executed, not asserted

| Gate | Result |
|---|---|
| `tests/integration/record-correction-spend.int.test.ts` | ✅ **9/9** (the falsifier split into two independent tests — see below) |
| The three T9 mutations | ✅ **3/3 caught** |
| `tests/integration/corrections-cloud.int.test.ts` | ✅ **7/7** |
| `scripts/check-anon-exposure.py --local` | ✅ pass; catalog confirms `anon` EXECUTE = **false** |

`0026` has executed: `correction_spend` exists, the RPC exists, `guardrail_config` reads
`ceiling=12 N=8`. Unit suite 2,808 / 274, `tsc` 0.

**Four defects found, all in the TESTS, none in the production code** — every one an instrument
measuring something other than its subject: `anonSession()` mints an *authenticated* user (so the
`anon` test never touched the role); `cookies()` outside a request scope killed 7/7 before any
assertion; a missing `beforeEach(clearAllMocks)` made `not.toHaveBeenCalled()` count the whole
file's history; and `psql -f /tmp/…` reads the **container's** filesystem, so mutation M1 never
applied while printing `Tests: 8 passed` — indistinguishable from a surviving mutation.

**⚠ And the finding the plan predicted:** under M1 the combined falsifier failed on the *rejection*
assertion, so jest stopped and **the ledger assertion was never evaluated** — the containment claim
that (b′) exists to make was resting on a line no mutation reached. Split into two independent
tests; under M1 both now fail, HALF TWO reading `Expected 96 / Received 108` = (N+1) × ceiling.

**✅ DISCHARGED 2026-08-24.** `0026` applied to prod → anon-exposure re-run against prod (exit 0)
→ deployed as **release v8**. Nothing owed before deploy remains; the release order was followed.

### Owed, and tracked rather than implied

- Three serve-path §7 rows could not be written: the plan named five helpers in
  `serve-doc-materialize.test.ts` and **only two exist** (task #130)
- Panel copy for the structural-validation throw and for abort (task #130)
- `extractQuickView` takes no `signal` and reports no usage, so a correction is **uncancellable for
  ~181 s** in its second phase and **under-reports** by the quick-view cost — backlog **#61**
- Whether a cloud rendered-HTML **blob** cache exists at all (task #130)

---

## Serve-path absence defect — backlog #34 — ✅ RESOLVED 2026-08-11 (PR #78)

> ⚠️ **This section was written when the defect was believed live, and stayed that way after it was
> fixed.** Filed by PR #77, resolved by PR #78 — and this heading still said *"NOT started"* until
> 2026-08-12. `dev-process.md` requires the status to move in the same PR as the work; it was updated
> in `backlog.md` and the M1.4 checklist and missed here. Recorded rather than silently corrected,
> because it is the third instance of this exact shape in one week.

**What gate B3 measured, and what it did not.** `tryGet → absent` is not proof of absence on Supabase:
an RLS-denied read returns a 404 byte-identical to a genuine miss. Driving `resolveMagazineModel`
directly with the owner policy dropped re-reserved and re-generated — **6¢ → 12¢** with a second live
Gemini call. **But that state is not reachable through the application.** The only caller goes through
`loadSummaryForServe`, which reads the summary markdown with the same store and principal and fails
closed at `409 "repair needed"`, so a permissions fault ends the request before any reserve. The B3
harness had read the markdown with `service_role` to isolate the model read, constructing a state the
app cannot enter. **The charge was real; the route to it was not.**

**What was genuinely wrong, and is fixed (PR #78).** The blob store's comment asserted a 404 *"IS
provable absence"* and listed RLS denial as producing something else — both false, and it quoted the
very error string that disproves it. And the protection was **accidental**: no signature, comment or
test carried it, and `mdBody` was optional, so a new caller could reach the charging code having never
done the read. `mdBody` is now required, and
`tests/integration/serve-md-unreadable-no-charge.test.ts` pins the short-circuit — mutation-verified.

**Acceptance did not need hosted infrastructure after all.** Gate B3's money clause tested an
unreachable state, so it is replaced by that test, which runs in CI on every change instead of by hand
against a live project. The staging project `neeufoxdbgbpkjukzzuc` was consequently deleted
2026-08-12; prod was verified untouched and serving afterwards.

---

## The `explain-diff` skill — an EXPERIMENT, not a process change (2026-08-12)

A skill that builds a self-contained HTML explanation of a change, aimed at **behaviour and decisions**
rather than a line-by-line walkthrough. Design note: [`explainer-spec.md`](explainer-spec.md).
Skill: `.agents/skills/explain-diff/`. Output: `~/explainers/` (outside the repo — no `.gitignore`
entry, nothing to commit by accident).

**Nothing is enforced. This is deliberate, and it is what two review rounds bought.** It began as a
mandatory pre-merge gate with a PR-body record, an independently-authored quiz, a CI check and a
renderer. Round 1 returned 26 findings, 5 Blocking — **every Blocking and High landed on the
enforcement layer; the explainer itself drew none.** Round 2 on the stripped-down version returned 20
more, and killed the remaining process machinery: `process-checklists.md` is not `@`-included by
`CLAUDE.md`, and its read-trigger is *"when you are working a gate"*, so a rule routed there for a
thing that is **not** a gate has no activation path. Reviews:
`docs/reviews/understanding-gate-spec-v2-{codex,claude}.md`,
`docs/reviews/explainer-spec-v3-r2-{codex,claude}.md`.

**The founding premise is UNMEASURED** — PR #67 being 39 commits over 7 rounds shows the model was
absent, not that the absence cost anything — so the experiment is the attempt to measure it.

- [x] **Judge explain-diff in the next general skill prune — it does not get its own deadline.**
      ✅ **Judged 2026-11-23 by the owner: dropped** (with brief and explain-findings; explain-topic took over). The skill directory is removed (PR #627); the history below stands as recorded.
      `scripts/skill-usage-audit.py` already sweeps every session transcript to answer *"which skills do
      I actually use, so unused ones can be trimmed"*; that is the mechanism, and one skill does not get
      a second. Keep explain-diff only if an explainer has produced: a boundary nobody had written down,
      a decision that became an ADR, a corrected belief, or a defect the dual review missed. Count them
      with `ls ~/explainers | wc -l`.
      **FAILS IF** the prune keeps it with none of the four having happened.
      *(A dated CI gate for this one skill was built on 2026-08-12 and deleted unmerged — a second
      mechanism for a served concern.)*

**Run 1 (PR #78, `5cbedcf`) produced one: [ADR-0008](adr/0008-serve-money-guard-depends-on-storage-grant-granularity.md)** — the serve
path's money guard depends on migration `0007`'s grant being on the owner path segment, and `0007`
says nothing about it. Narrow that grant and the guard dies silently (6¢ → 12¢, every test green).
Filed as **backlog #35** for the migration-side anchor, which is blocked on one unverified question:
whether editing an already-applied migration is safe here.

- [x] **backlog #35 — ✅ RESOLVED 2026-08-12: the grant is PINNED, not annotated.** Measured against
      prod: `schema_migrations` has no checksum column, but `statements` retains comments — so editing
      `0007` would have been permissible and lossy. The deciding argument was that **a comment does not
      fail**: it leaves with the edit it should have stopped. `scripts/check-storage-grant-pin.py` is in
      CI, fails naming ADR-0008, and has a 6-case `--self-test`.
      **FAILS IF** the `artifacts_owner_rw` statement's normalised digest ≠ the pinned constant.

---

## Project dashboard — anchor `status-visibility` — 🏗 TASKS 1–6 BUILT; THE GATE HAS NOT YET REFUSED ON GITHUB

**Goal (node `status-visibility` of `docs/features.md`):** a person who was away can see the current state, what changed, and
what needs them — without reading the chat transcript.

**This section exists because the slice had none.** The spec and the plan were both merged on
2026-08-28 and the roadmap — the compaction-proof layer — said nothing about either, so a fresh
session reconciling the three layers would not have found the work at all. Same drift as the
corrections slice above.

| Artifact | State |
|---|---|
| `docs/superpowers/specs/2026-08-28-project-dashboard-design.md` | v5, merged `c5fcb07` (3 review rounds, none converged) |
| `docs/superpowers/plans/2026-08-28-project-dashboard-plan.md` | **v8** (`ce0cdf1`) — rounds 5–6 folded in; **NOT CONVERGED**; reviewing closed by DECISION, not convergence |
| `scripts/gen-dashboard.py`, `docs/dashboard-entries.md` | **NEW, committed.** The parser, the collectors, the page, and the append-only store |
| `.agents/skills/dashboard/`, `.claude/hooks/regen-dashboard.sh` | **NEW, committed.** The skill that writes an entry, and the hook that regenerates the page whenever the store is written |
| `scripts/check-plan-code.py` | **`--mutate .` in CI since 2026-08-29** (backlog #70): mutates the DELIVERED scripts from `scripts/mutations/*.json`, over a green control, refusing a shrunk or duplicated manifest. The plan-assembling mode (`--compare`, `--verify-evidence`) still exists but **CI no longer runs it**. For the case count run `--self-test` — do not restate it here; this row has been stale twice |
| `docs/reviews/plan-project-dashboard-r{1,2,3,4}-*.md` | rounds 1–4, **NOT CONVERGED, every half** |

- [ ] **⟳ 2026-11-25 — THE PAGE AND THE PER-PR ENTRY RULE RETIRE (backlog #736; owner 2026-11-24 09:57, selection
      card A).** Spec `docs/superpowers/specs/2026-11-24-dashboard-retire-design.md` (PR #633), plan
      `docs/superpowers/plans/2026-11-24-dashboard-retire.md` (PR #636), three slices. **S1 merged** (PR #638,
      `f9979fa0`): asks move to `docs/asks/`, read by one reader, checked by the PR gate and shown on the goal tree's
      NEEDS YOU. **S2 merged** (PR #640, `e1b13c15`): the gate is `check-ask-store.py`, the per-PR entry rule
      and `NO-ENTRY:` are gone, the goal tree and the compaction snapshot read only `docs/asks/`, the skill is
      `needs-you`, and the old store is frozen to pinned bytes. **S3 built** (branch `dashboard-retire-s3`, draft
      PR #644): `gen-dashboard.py` and its page are deleted, a frozen `docs/explainers/dashboard-archive.html`
      stands in, `check-retired-references.py` refuses a reference to them in every scanned string or line (what it
      does not scan is its docstring's NOT SCANNED section; backlog #740), and the entry grammar and
      the one-shot cutover tooling (the base-blob check, `--list-store-prs` and `--post-cutover`, backlog #730,
      which ran once and answered rc 0) leave `check-ask-store.py`; backlog #739 is closed as moot. The history
      above stands as recorded. **FAILS IF** after S3 a merged PR still needs a dashboard entry.

- [x] **Goal node tree — goals, features and anchors are ONE tree of named nodes (ADR-0016).** Spec
      `docs/superpowers/specs/2026-11-23-goal-node-tree-design.md` (PR #625), plan
      `docs/superpowers/plans/2026-11-24-goal-node-tree.md` (PR #630), five slices. **S1 merged** (PR #631,
      `b02f0a25`): the grammar takes depths 2–6, stateless nodes, `done:`/`was:`/`adrs:`, G6 and G9. **S2 merged**
      (PR #637, `e96c4775`): goals, documents and the goal-status guard read one tree; `docs/anchors.md` deleted.
      **S3 merged** (PR #648, `53d83cb7`): goals become nodes; the goal threads, the goal tree, `session-state.py`
      and `batch-ci.py` read `docs/features.md`. **S4 merged** (PR #659, `2f5cb23a`): one node id `goal-<slug>`, one
      link kind, two-way links. **S5 (vocabulary, plan Task 22, branch `node-tree-s5-vocabulary`):** `CONTEXT.md`
      defines *node* and the `Anchor:` header keyword; the comprehensibility-suite spec's §4 goal-facet registry is
      re-pointed by a dated note; backlog #644 closed and backlog #472 annotated as dissolved; backlog #761 filed for
      spec §6 Q5 (area tags for `token-usage` and `memory-recall`, not built here). **FAILS IF** a document's
      `Anchor:` names no current node (`check-anchors.py`).

- [x] **Plan rounds 1–4 — dual adversarial.** All four folded in (v2→v6). Round 1's halves overlapped
      on only 2 of ~26 findings, which is why **both** always run. Every half executed the plan's
      Python rather than reading it, and found what three prose rounds on the spec had not.
- [x] **Rounds 5 and 6 — SCOPED to `scripts/check-plan-code.py`**, not further readings of the plan.
      Both were right to be scoped: **neither round found anything in the plan's tasks.** Round 5
      found the tool verifying the plan's copy of the code and never opening the files CI ships, plus
      `main()` with zero coverage. Round 6 found round 5's own fixes *correct in verdict, incomplete
      in mechanism* — an escaping file tag reported and then **written anyway** (silently overwriting
      a delivered file), and the `expect` list form carrying 11 named guards with zero coverage.
      Every `expect` in the manifest is an exact case name. (Case count deliberately not
      restated — run `--self-test`; it has gone stale here twice.)
- [x] **REVIEWING STOPPED 2026-08-29 by user decision**, not by convergence — recorded honestly.
      Round 6 returned 2 High (both fixed); no round 7 ran, so *"a full re-review round with no new
      Blocking/High"* was never demonstrated. The case for stopping: the plan itself has been
      finding-free for two rounds, and the tool's remaining findings were all "half a fix" rather
      than new defects. **Phase 6's trigger did fire** (five non-converging rounds) and was **not**
      convened, for the reason `docs/review-method.md` gives — read the trigger off the CAUSE. The
      shape here is the *prose floor*, not thrashing: rounds 1–2 found broken code, 3–4 found stale
      prose about verification, 5–6 found gaps in the reviewing instrument itself. On a document,
      that is the signal to go build.
- [x] **Tasks 1–6 — BUILT.** The gate + entry grammar (T1), the parser and the append-only store
      (T2), `unresolved`/`bucket_days` and the `git`/`gh` collectors (T3), the page and its assembled
      self-test (T4), fold persistence across live reload (T5), and the skill + regen hook + CI
      wiring (T6). Task 4 Step 5a — the one step that turns CI red by construction if skipped — was
      done: the plan's Standing-evidence block is in COMPARED form and every printed command carries
      `--compare .`.
- [ ] **Backlog #69** 🟢 — the external `--self-test` count ratchet. Round 6's only unfixed finding,
      declared in the script's header rather than ticked: a suite cannot observe its own exit code.
- [x] **Whole-branch review — DONE 2026-08-29, mergeable, nothing Critical.** Two Important findings,
      both **measured** and both in `scripts/gen-dashboard.py`, fixed in one wave (plan v9):
      the flag loop assumed every non-`needs-you` flag carried a colon, so extending `FLAG` in the
      file that OWNS the grammar left the gate fully green and crashed **every** render; and `main()`
      had zero coverage, where four one-line mutations survived — two of them the exit-code promise
      the regen hook's error branch depends on.
- [x] **Re-review of the fix wave — one further finding, N1, fixed.** C1's own new case swapped only
      the generator's `FLAG` and not the gate's, which `header_error` reads; the header error then
      overwrote the flag-loop message, so `else: pass` survived and the case's comment claimed it
      exercised the real seam while binding a literal. Fixture now derived from `_GATE.FLAG.pattern`
      with both attributes swapped, and the exact message asserted.
      **Mutations 37 → 43, suite 95 → 103, survivors 0.**
- [ ] **The PR.** Task 6 Step 7 (push + PR) deliberately NOT done by the implementer — the plan
      orders it before the branch review and `docs/dev-process.md` Phase 5 orders it after, and the
      process wins. Merging stays the human gate.
- [ ] **The gate is not proven until it has been seen to REFUSE on GitHub.** Task 1 ships a tested
      script; Task 6 Step 5 is what makes it gate anything, and that wiring **is now in
      `.github/workflows/ci.yml`** — a `pull_request`-triggered step, with `fetch-depth: 0` on the
      checkout because without it the diff has no merge base and the ratchet exits 2 (CANNOT RUN).
      Locally it both passes on this branch and REFUSES against `HEAD~1`. **What is still unobserved
      is the run on GitHub**, which is the only place the `fetch-depth` claim is actually tested.
      **FAILS IF** the PR opens with `check-dashboard-entry.py` absent from a `pull_request`-triggered
      CI job, or if that job reports `CANNOT RUN` / `no merge base`.

✅ **DECIDED 2026-08-28 by the user: keep the gate exactly as specified.** No change to the exempt
list. The scope question is closed; do not re-open it in a review round.

**The cost, measured rather than estimated.** Of the **13** first-parent merges dated 2026-08-28,
the gate as specified refuses **12** — the one pass is `929c74b`, whose only files are review
documents. Re-measured this session by running `verdict()` against each merge's real file list.
(Both review halves independently found 11 of 11 at 18:20; two merges landed after that, which is
why the figure moved. Re-derive it, never quote it:
`git log --first-parent --since=… --until=…`.)

**Narrowing it to code-only was measured and rejected.** Adding `"docs/"` to the exempt list drops
refusals from 12 to **8** — it buys back four entries, and those four are the dashboard spec, the
dashboard plan, plan v2 and a backlog fix: the changes hardest to reconstruct from a diff, and the
ones a *"what changed while I was away"* page most needs. A middle variant (exempt `docs/` except
specs, plans, backlog and roadmap) refuses **12** — identical to doing nothing, because the merges
it exempts are exactly the ones it keeps. Not built.

**Why so few escape:** almost nothing here is a pure documentation change. A rule written down in
this repo usually gets a script enforcing it in the same branch, so the commit is labelled
`docs(...)` and touches `scripts/` anyway.

✅ **The `NO-ENTRY:` display is BUILT** (plan v2, Tasks 2–3) — `no_entry_prs()` in
`scripts/gen-dashboard.py`, reading the gate's own `exemption_reason` so the page cannot disagree
with the gate about what was exempted. It was the thing carrying the risk: it is the gate's only
feedback loop, and without it nothing counts exemptions, nobody sees *"eleven of the last twelve
branches skipped their entry"*, and the page goes on looking healthy while describing less and less.

Verified 2026-08-29, both directions, because `0` is also the correct answer today and the two are
otherwise indistinguishable: against this repo it returns `no-entry: 0 err: None`; fed four synthetic
merged-PR bodies it returns exactly the one real declaration and correctly ignores the fenced and
HTML-commented ones; and with the gate's `exemption_reason` renamed away it returns
`no-entry: None err: could not load the gate's exemption reader: …` rather than a silent `0`.

⚠ **Two bounds, named rather than left to be discovered:** the list is capped at 40 merged PRs, so an
older exemption silently stops being displayed; and it needs `gh` — a failure is announced on the
page as NOT CHECKED, never rendered as a confident zero. Reader-facing explainer of the gate's cost:
`~/explainers/2026-08-28-brief-entry-gate-cost.html`.

---

## Inline renderer seam — backlog #71 — anchor `status-visibility` — ✅ MERGED 2026-08-30 (PR #180)

Phase 6 candidate 1, from `docs/reviews/architecture-review-2026-08-30.md`. Spec:
[`docs/superpowers/specs/2026-08-30-inline-renderer-seam-design.md`](superpowers/specs/2026-08-30-inline-renderer-seam-design.md).

**Order set by the user 2026-08-30: 1 → 3 → 4.** Candidate 4 (flatten the verification stack) is
deliberately deferred until this lands, because moving `_inline_scan` behind a seam changes its
arithmetic — the same cases would then defend four pages instead of one.

⟳ **ALL FOUR CANDIDATES ARE NOW CLOSED (2026-08-30).** 1 → PR #180. 2 → PR #179. 3 (the `HOME`
question) → ✅ **MERGED, PR #181 (`ebec7bc`)**; the trade it was posed on measured zero, and its own
review round found four defects. 4 → ⛔ **CLOSED AS ANSWERED, and its recommendation WITHDRAWN**: the
deferral above was right, and the arithmetic moved so far that flattening became the wrong move —
the same layers defend four pages at unchanged cost, and two of the retirement candidates are
demonstrably live. **Decided with the user: LEVEL the stack, do not flatten it.** The residue is
backlog **#74** — give the mutation runner, the only layer nothing checked back, its own manifest.
Dispositions for all four are recorded in the architecture review itself.

## Runner mutation coverage — backlog #74 — anchor `status-visibility` — ✅ MERGED 2026-08-30 (PR #182)

Candidate 4's residue, not its proposal. `check-plan-code.py` had 158 self-test cases and **zero**
mutations, while the three files it polices had 47, 14 and 12 — and every verdict in the project
passes through it.

- [x] **Manifest + `EXPECTED_MUTATIONS`** — `scripts/mutations/check-plan-code.json`, 21 entries;
      47 + 14 + 12 + 21 = **94**, 0 survivors.
- [x] **The three gaps discovery found** — of 17 candidates, 4 survived at 152/152: two equivalent
      mutants, and three real gaps (the after-sequence control; the duplicate-anchor refusal;
      `check()`'s `.home` mkdir, which was PR #181's own fix shipped with no case). All now cased.
- [x] **Review round 1** — Codex High (two bypasses in the exemption marker; `home_escapes` is now
      tokenised and cannot excuse executable code) and Codex Medium (my "semantically equivalent"
      dismissal of `caught = rc == 1` was wrong — rc 3 would be credited as caught).
- [x] **Merge** — PR #182, squash `a5a012c`.

## Theme token coverage — backlog #79 — anchor `status-visibility` — ✅ CLOSED · #80 ✅ CLOSED too

⟳ **#80 CLOSED 2026-09-01 — the chrome stopped borrowing a surface.** ⛔ **Literal option (b) was
refused by an existing decision, and finding that out was the useful part.** `page_chrome.py`'s
docstring records that it *"reads the page's OWN variables, never its own colours"*, enforced by a
case failing on any hex, which caught a `#777` before it shipped. Naming colours there would have
deleted a tested decision and flattened five deliberately different pages.

- [x] **The defect was narrower than the row said.** Of the five tokens the chrome reads, FOUR are
      foreground or border, falling back to `currentColor`/`inherit` — page-derived and safe, because
      a page picks its ink against its own background. **Only `--card` supplied a second SURFACE**,
      one that ink was never chosen against. That is the whole of #79 in one sentence.
- [x] **`.chrome-btn{background:transparent}`** — refuse to borrow a surface rather than borrow one
      with a nicer fallback. ⚠ `var(--card, transparent)` could never have helped: the shim DEFINES
      `--card`, so the fallback never fires.
- [x] **⚠ IT MOVED THE FLOOR, and measuring first is what caught it.** With no pill the resting label
      sits on `--bg`, where the dashboard's `--ink-soft` #6b7780 was **4.32:1** — under AA, and the
      identical trap its own legend hit (*"the legend sits on --bg, not --panel"*, the same 4.32 in
      that comment). Retuned page-side to `#5c5b67`, the colour already chosen for that surface.
- [x] **VERIFIED IN CHROME, browser reporting dark throughout** — dashboard light **15.46 / 6.28**,
      dashboard dark **14.37 / 5.84**, `/goals` light resting **7.36** with its border intact.
- [x] **CONTROL** — reverting to `var(--card,transparent)` turns all three new cases red (rc=1).
      page_chrome 47 → **50** cases; the rule asserts the PROPERTY (no borrowed surface) and pins the
      four legal tokens by name, so a fifth cannot arrive unexamined.
- [x] **The backlog page's `GROUPS` guard fired twice and was right both times** — once when #68/#79
      closed and #80 was filed, once when #80 closed. It refuses to build until a human describes the
      open set in plain words. Not a red: the mechanism working.
- [ ] **Residue, stated:** the guard's population is still the dashboard alone, and three duplicated
      palettes still exist. This removed the chrome's DEPENDENCE on them, not the duplication.
      Option (a) — widen the guard — stays available and is now cheaper, because the property to
      assert is one contrast pair per page rather than a token set.

Found closing task #201, the manual browser gate on PR #189 — and **not caused by PR #189**
(`git log -S` puts the hover rule in PR #185 and the `--card` token in PR #143). With the OS in dark
mode and the page toggled to **light**, hovering either page-chrome button renders its label at
**1.03 : 1** against WCAG AA's 4.5. Both buttons, so it is the class `.chrome-btn`. Resting state is
9.94 : 1, which is why nobody saw it — a button looks correct until you point at it.

**The cause is a set difference, not a wrong colour.** `brief-compose.py:93-97` supplies 11 tokens on
`html` inside `@media (prefers-color-scheme: dark)` — keyed to the **OS**, so `data-theme` cannot
override it — and says so: the shim *"only supplies what nobody supplied."* `gen-dashboard.py:1120`
`light_vars` declares 17 and omits **8 of the shim's 11**. Confirmed live: all 8 read byte-identical
in both themes while `--ink`/`--bg` flip. Only `--card` is visible; `--good`/`--defect` tint the
sparkline bars and `--structure*` the badges. The resting state is readable **by accident**, because
`--ink-soft` also kept a light value that happens to work on the dark pill.

⚠ **Neither existing contrast guard could see it, and that is structural.** `gen-dashboard.py:1290`
`LINK_SURFACES` omits `--card`; more fundamentally `scheme_palettes()` reads gen-dashboard's **own**
emitted stylesheet, where `--card` is not defined at all. Each contrast guard owns one stylesheet;
the reader opens a page composed from three files. Adding the pair would not have helped — this is
the *instrument* carrying the same coverage gap as the palette.

- [x] **`scripts/check-theme-token-coverage.py`** — measures COVERAGE, not ratio (a ratio needs both
      colours; the whole failure is that one is silently absent). 12 self-test cases, two CI callers,
      discovered by `check-ratchet-contract.py` (25 guards, passes).
- [x] **Ratchet, not a flat assertion** — the 8 are pinned in `KNOWN_GAP`, so it is green today and
      fails three ways: a ninth falls through; a pinned token becomes covered (the list must SHRINK
      as the fix lands); the list names a token the shim dropped. A knowingly-red gate teaches people
      to ignore CI.
- [x] **Mutation coverage in the same commit** — `scripts/mutations/check-theme-token-coverage.json`,
      4 entries; `EXPECTED_MUTATIONS` 127 → **131**, `--mutate .` → 6 files, 131 mutations,
      **0 survivors**. Also verified by hand on a temp copy over a green control: all three
      directions go red via the case they name, and a deleted shim block exits **2 CANNOT RUN**.
- [x] **The `[FAIL]` line is a contract** — the self-test had to abandon a prettier `✗` form.
      `check-plan-code.py` reads red cases from lines starting `[FAIL] `, split on the LAST
      `": got "`; the `✗` form parses as **zero** red cases. Measured once before, over 12 mutations.
- [x] **The falsifier RAN, and refuted its own premise (2026-09-01).** It said the bug needs the OS
      in dark mode. Measured with macOS in **LIGHT** mode — `osascript … dark mode` → `false`,
      `AppleInterfaceStyle` unset — and it **still reproduced at 1.03 : 1**, because Chrome's own
      Appearance setting overrides the OS for web content, so the page saw
      `prefers-color-scheme: dark` regardless. A freshly created tab reported the same, ruling out
      per-tab DevTools emulation. **`prefers-color-scheme` is what the BROWSER says, not the OS**,
      so the trigger is *browser reports dark **and** page toggled light* — **wider** than filed,
      not narrower. ⚠ The row, this section and the guard all stated it wrong; all three corrected.
- [x] **Its prediction held, so the verdict is the SEAM.** Counterfactual driven through the
      browser's own cascade rather than arithmetic: the eight tokens where the shim is the sole
      source were set to `initial` on `html` — exactly the state when the media block does not
      match — with the list taken from the guard's own `shim_tokens()` parser. The pill went
      `rgba(0,0,0,0)` (the `var(--card,transparent)` fallback firing) and hover reached
      **15.46 : 1**. So it is the OS/page **seam**, not "light theme is broken".
- [x] **Fix the palette — all eight, both directions, no invented colours.** `--card`/`--ink-soft`
      are this page's own `--panel`/`--fg3`; the five structural/status values are the **shim's
      own** (light from its UNCONDITIONAL block, dark from its media block, so a purely-light or
      purely-dark render is unchanged); `--ink-faint` takes `gen-goals-page.py`'s. Declared in
      `dark_vars` too — a page that overrides only light still leans on the shim for dark, and that
      asymmetry is what hid the gap. **Six of the eight have no consumer on this page** and are
      declared anyway: the leak is a property of the token SET, so covering only today's consumers
      fixes the instance and leaves the class. `KNOWN_GAP` is now **EMPTY** — from here any
      uncovered shim token fails immediately, with no slack to spend.
- [x] **VERIFIED IN CHROME, BOTH THEMES** — light hover **1.03 → 16.42 : 1** (`--card`
      `#1d1c22` → `#fff`), dark **13.1 : 1** (was 13.62, unchanged within the palette swap), with
      `isHovered: true` on both. Guard now reads *shim declares 11, light palette declares 25,
      0 pinned, 0 unexplained*.
- [x] **The PROPERTY is asserted, not just the mechanism.** Four new cases in
      `gen-dashboard.py --self-test` read the **emitted** stylesheet and require `.chrome-btn`'s
      hover and resting labels to clear AA on their own pill in both themes. The token guard holds
      the cause; a palette could satisfy it and still pick an unreadable pair. **CONTROL:** strip
      the eight light tokens on a temp copy → exactly the two *light* cases go red, `rc=1`;
      restored → `rc=0`. Mutation pinned: gen-dashboard 63 → **64**, `EXPECTED_MUTATIONS` 139 →
      **140**, `--mutate .` → 7 files, 140 mutations, **0 survivors**.
- [x] **Blast radius MEASURED, and it is narrower than feared — by luck, not by mechanism.** Under
      identical conditions `/goals` read `--card: #fffefb` and rendered a light pill: **immune**.
      Counted: `gen-dashboard.py` declared **none** of the eight, `gen-goals-page.py` **7 of 8**,
      `explainer-serve.py` **2 of 8**. ⚠ **That asymmetry is now backlog #80** — `page_chrome.py`
      is *shared* chrome reading tokens no page is obliged to define, and this guard's population
      is the **dashboard alone**, so four of the five pages remain unguarded.

**Task #201 residue, recorded rather than ticked.** `resize_window` reported success twice while
`window.innerWidth` never moved, so "narrowing the window moves the clip" is **NOT RUN** —
substituted by varying container width (painted chars 106/89/80/52/32 while `textContent` held at
201). The extension sends keystrokes to the page, not browser chrome, so literal **Cmd-F is not
drivable**; verified with `window.find()`, which selected the phrase inside a closed card's clipped
title. Falsifier (4), "a single-sentence entry has no triangle", has **no subject** in current data:
all 31 entry cards have bodies, and the one triangle-less `<details>` is the glossary.
## Declared self-test counts — backlog #69 — anchor `status-visibility` — ✅ DONE 2026-09-01

A `--self-test` cannot verify its own declared case count: doing so means observing its own exit
code from inside itself. `check-plan-code.py` ends with `_drift_rc(__doc__, ok, fail)`, and
replacing that line deletes the check invisibly. So the numbers were trusted, and **five of nine
were wrong**.

- [x] **`scripts/check-selftest-counts.py`** — runs each declaring suite as a SUBPROCESS and
      compares printed vs declared. **18** self-test cases (17 at merge; the mutation step below
      added the 18th), two CI callers, discovered by `check-ratchet-contract.py` (25 guards).
- [x] **One convention, not a second one** — reuses `check-plan-code.count_drift` (the declaration
      form and its regex already existed) and `child_env` (six scripts resolve `Path.home()` at
      module level; a new spawner inherits no protection unless it asks).
- [x] **POPULATION pinned, ratchet both ways** — 38 scripts accept `--self-test`, 8 declared, this
      is the 9th. A pinned script that stops declaring fails; a new declaration outside the set
      fails.
- [x] **Five stale declarations corrected** — check-anchors 14→15, check-test-counts 12→27,
      explainer-serve 47→71, gen-goals-page 16→15, page_chrome 35→47.
- [x] **`dev-process.md`'s eight quoted counts verified separately — all accurate**, including the
      two printing no total, whose case lines were counted directly (10 and 11).
- [x] **Two defects found in the work itself** — a first-match parser that read one of its own case
      labels (now last-match, with the two-summary limit pinned by a case), and a borrowed-name
      rename that crashed with rc=1 instead of CANNOT RUN (now asserted at load; the re-run exits 2).
- [x] **Mutation manifest entry** — deferred at merge (`EXPECTED_MUTATIONS` was being edited by the
      open theme-token PR, and basing this branch on that one would make this PR silently carry it).
      **DONE 2026-09-01**, once PR #191 landed: `scripts/mutations/check-selftest-counts.json`,
      **8 entries**, `EXPECTED_MUTATIONS` 131 → 139 over 7 files, **0 survivors**. The hand-run
      three (control green, then rc=1 / rc=1 / rc=2 on a temp copy) are now among them, mutating
      the DELIVERED script.
      ⭐ **And it found two defects in the suite it was measuring — which is the whole argument for
      doing this rather than trusting the hand run.** (1) The case *"a ratio on a line without the
      word is ignored"* was **VACUOUS**: the stray `3/4` sat BEFORE the real summary, so
      last-match-wins discarded it and deleting the `passed` filter still returned 8. Measured, not
      reasoned — the filter was removed in a scratch copy and the case stayed green. The input is
      now ordered so the stray ratio would win. (2) *"every borrowed name is present upstream"*
      re-derived the `hasattr` comprehension instead of calling it, so deleting the real rule in
      `_load_plan_code` left the case green — **a second implementation of one rule, tested against
      itself**. Extracted as `borrow_errors()`; the case and the refusal now share it, and a new
      case covers the refusal's own branch. 17 → 18 cases.
## Codex gate artifact safety — backlog #68 — anchor `status-visibility` — ✅ CLOSED (a)(b)(c)(d)

The adversarial review gate could fail silently AND overwrite a committed review — and did, four
times in one run, with the verdict flipping NO→YES between reads. The wrapper wrote nothing at any
point; every version came from the agents' own writes, which is why "we only write on success" was
never the protection it looked like.

- [x] **(a) A failed gate cannot leave an artifact unnoticed** — refuses with exit **2** before
      contacting any model when `--out` exists (`--allow-overwrite` is the deliberate escape), and
      snapshots the `--out` directory, naming every file the agent created, overwrote or deleted on
      BOTH the success and failure paths.
- [x] **(b) The one input that guarantees failure is warned about** — `prompt_demands_a_file` quotes
      the matched phrase. Kept narrow on purpose: two cases assert a prompt REVIEWING file-writing
      code, and round 2's clean brief, do not trip it.
- [x] **(c) The per-half contract is stated at the dispatch point** — `docs/plugins.md`, four lines;
      story, control, exit codes and (d) in `process-rationale.md`. ⚠ `check-docs.py` refused the
      first draft at 36 lines over budget; plugins.md now sits at exactly 260.
- [x] **⚠ THE FIRST FIX WAS REFUTED BY ITS OWN VERIFICATION RUN.** An end-to-end test with `--out`
      in a temp dir ended with a real Codex review at `docs/reviews/codex-gate-artifact-safety-review.md`
      — a path passed to nothing, inferred from the BRANCH NAME. v1 watched only `--out`'s directory,
      so it watched the temp dir while the write landed in the repo: it protected the UNSAFE call
      shape and missed the safe one. `ARTIFACT_ROOTS` now watches `docs/reviews/` regardless of
      `--out`. Nothing was overwritten; verified by `find -newermt` and `git log` on the path.
- [x] **A failed gate now leaves NOTHING** — agent-CREATED files are quarantined (moved, never
      deleted), not merely reported. Overwrites cannot be restored from a digest, so `git checkout --`
      is named verbatim instead of pretended away.
- [x] **35 self-test cases** (20 new) + end-to-end verification without invoking Codex.
- [x] **(d) DECIDED 2026-09-01 — the wrapper writes its verdict down** (user's call between the two
      shapes). Every run emits `docs/reviews/verdicts/<review-stem>.verdict.json` on the success,
      failure AND refusal paths, through a single `emit()` so a new branch cannot forget one.
      ⚠ **The obvious form of this does not work, and the design turns on that:** "a file the caller
      must read" is not a mechanism while the CALLER is the reader — a file ignored is an exit code
      ignored with extra steps. So the verdict lands INSIDE the repo and
      `scripts/check-review-rounds.py` consumes it **in CI**; the consumer is deliberately not the
      caller. `gate_ran` is **stated, not derived** from `exit_code`, with a case pinning that
      independence. Unwritable verdict → **CANNOT RUN (2)**; malformed verdict on the reading side →
      **CANNOT RUN (2)**, never a silent skip.
- [x] **It fires on the round-3 shape and nothing else — CONTROL RUN.** No verdict → green;
      `gate_ran:false` **with** the artifact filed → RED, naming the review; `gate_ran:false` with
      **nothing** filed → green, because that is the documented Codex-down fallback and punishing it
      would push people back to silence. codex-review 35 → **51** cases, check-review-rounds 14 → **22**.
- [x] **⚠ STATED LIMIT, not papered over** — it reads COMMITTED verdicts, so deleting one before
      committing evades it. Deliberate scope: the failure being fixed was an **accident** (a `$?`
      reading the wrong command), and an accident cannot delete a file. A determined caller still
      defeats this; a distracted one no longer can.
- [x] **It demonstrated itself by accident.** The end-to-end check piped the wrapper into `tail`, so
      the shell reported `rc=0` — the same trap in a new costume — while the verdict on disk read
      `exit_code: 1, gate_ran: false`. The shell lost the answer; the file kept it.

⚠ **`--mutate .` runs 13s → 3m13s.** Real, measured, and not addressed here; the lever if it bites
is parallelising the mutation loop, not dropping coverage.

**The finding is not a tidiness argument; the pages are corrupted today.** Measured on
`~/explainers/backlog-table.html` as it stood on disk (generated 2026-08-29 16:42): **10 crossed tag
spans and 15 cases of markup emitted inside a code span**, because `gen-backlog-page.md` and
`gen-goals-page.inline_md` use stacked `re.sub` passes that are blind to each other's output.
`docs/backlog.md`'s own `select count(*) filter (…)` renders as `select count(<em>) filter …`.
`gen-dashboard._inline_scan` fixed this class in PR #178 with one left-to-right scan, and no
generator can reach that fix.

- [x] **Build `scripts/page_markup.py`** — one escape rule, one left-to-right scan at the union
      feature set, `safe_href`, `orphaned_delimiters`. Own `--self-test` run by a CI step, own
      mutation manifest. ⚠ **Corrected while building it:** it is NOT discovered by
      `check-ratchet-contract.py` and cannot be — the population at `:395` is
      `glob("check-*.py")`, so the docstring rule is never reached for a file named otherwise, and
      the contract still reported 24 with the enrolling word present. A renderer is not a guard, so
      that is right; the sentence claiming a 25th entry was not.
- [x] **Retire the four inline implementations** and delete the generators' inline cases — this is
      the version where the layer count falls rather than rises (decided with the user 2026-08-30).
- [x] **Regenerate and verify**: 0 crossed spans and 0 markup-in-code on the backlog page, against
      10 and 15 today; the goals page renders its 145 emphasis spans and 17 links.
- [x] **`CONTEXT.md`** gains the term — nothing names this module today.

**Measured on the regenerated pages 2026-08-30:** `backlog-table.html`, `goals.html` and
`dashboard.html` all report **0** crossed tag spans, **0** markup inside a code span and **0**
`javascript:` hrefs. The four generators agree on 8/8 probe inputs; before the seam they disagreed on
11 of 13. `--mutate .` — 3 files, **73 mutations, 0 survivors**, split gen-dashboard 47 +
page_markup 14 + check-dashboard-entry 12, the sum deliberately unchanged so a relocation cannot read
as a deletion. ⚠ The goals page gains **nothing visible**: it renders 39 one-line `Goal:` strings
containing no emphasis, links, code spans or bold. An earlier claim of 145 emphasis spans there was
measured over the wrong population and is corrected in the spec.

⚠ **Candidate 3 (`HOME`) runs alongside and is a decision, not engineering.** Measured 2026-08-30:
`check-plan-code.py --mutate .` passes under a redirected `HOME` — 73 mutations, 0 survivors, nothing
written into the fake home — so the structural option costs an env redirect plus a guard. The open
question is that redirecting permanently trades a destruction hazard for output-path fidelity, since
six delivered scripts resolve `Path.home()` at module level.

---

## Guard inventory population — backlog #72/#73 — anchor `status-visibility` — 🏗 SPEC + PLAN ONLY, NOT IMPLEMENTED

⚠ **This section did not exist until 2026-09-03**, thirteen commits into the branch — the same
process drift recorded once before for backlog #23 slice A. A slice with a spec, a plan and fourteen
review documents and no roadmap entry is invisible to the one file that survives compaction.

Branch `fix/guard-inventory-population`, unpushed, no PR. ⟳ **CORRECTED 2026-09-03: this line said
"zero lines of `scripts/` have changed" and that stopped being true the same day.** The branch is
named for THIS slice but the code it ships is the *mutation-drift-report contract* below —
`scripts/check-plan-code.py` and its mutation manifest. The guard-inventory work is still spec + plan
only, and its plan gate is still armed. Two bodies of work, one branch; stated rather than split,
because the plan document executes nothing and rebasing 30 commits buys no safety.

- [x] **Spec v4** — `docs/superpowers/specs/2026-09-02-guard-inventory-population-design.md`, three
      dual rounds, 30 findings. The shape (declare-out) was approved at v1 and never challenged.
      The declaration is an **AST node** — `NOT_A_GUARD = "<reason>"` at module level, placed after
      the `from __future__` import. Two text grammars were tried and both failed. **The count is 28,
      not 29**: `build-m4-schema.py` is OUT by the criterion, which beats the memory heuristic that
      argued it IN.
- [x] **Plan v4** — `docs/superpowers/plans/2026-09-02-guard-inventory-population.md`, 10 tasks,
      four Post-Plan Gate rounds, **all NOT CONVERGED**. Round 4's Claude half applied T1–T9 in a
      temp tree: `guards discovered (28)`, `ratchet contract OK`, `self-test 35/35`,
      **167 mutations / 0 survivors**, `check-docs` clean. **It builds.** Rounds 1–2 said it could
      not run; rounds 3–4 say it runs and is under-covered.
- [ ] **Round 4 findings are NOT folded — there is no v5.** Both halves, all
      inventory-reconciliation. The Blocking: T4 promises a `read_population` mutation that T7 makes
      impossible, because `check-plan-code.py:625-626` returns before the `copytree` at `:630`.
      **Decide the count in ONE place** — six entries, `EXPECTED_MUTATIONS` 6, sum **168**.
- [x] **⟳ PHASE 6 CONVENED AND RUN (2026-09-03)** — `docs/reviews/architecture-review-2026-09-03.md`.
      Chosen by the user over a fifth round, on the cause not the count: **seven consecutive rounds
      whose new defects were inside the previous round's fixes.**
- [x] **DECIDED 2026-09-03 — the user chose candidate 2, and testing its premise REFUTED it.**
      Deriving `EXPECTED_MUTATIONS`' key set would delete the manifest **deletion detector**:
      `:592` is `got = counts.get(target, 0)`, so a vanished manifest is caught only because the
      hand-maintained key still names it. Measured on a temp copy. **Candidate 2 WITHDRAWN.**
- [x] **⟳ BUILT 2026-09-03 — candidate 2′: the harness stops reporting a verdict it did not earn.**
      Spec `docs/superpowers/specs/2026-09-03-mutation-drift-report-contract-design.md` (3 dual
      rounds), code in `4c3d3390` + `7166921f` + `11512f58` + the r3 fold. `trustworthy` defaults
      **False** and is earned through ONE predicate, `verdicts_are_trustworthy`, now holding all
      **three** clauses — controls green, every declared mutation produced a verdict, every entry is
      a real verdict. `not_measured_line` is the single renderer for the refusal sentence, with three
      callers. **177 self-test cases, 32 mutations on this file, EXPECTED_MUTATIONS sum 173.**
      - ⚠ **SIX consecutive rounds found the defect inside the previous round's fix**, and r3 broke
        the streak's *cause*: rounds 1–2 and the three spec versions all keyed on a **position**
        standing in for a semantic property; r3's findings were **scope** failures instead — the
        named instance fixed and the sibling left. r3's own Claude half confirmed the positional
        pattern did not recur and could not be broken.
      - ⚠ **r3's Codex half returned CONVERGED over 2 Blocking + 2 High.** Its checks were each true
        and confirmed only what r2 had *fixed*, never the producer r2 had *changed*. Adjudication is
        written into `docs/reviews/code-mutation-drift-report-contract-r3-codex.md` so the verdict
        cannot later be read as a clearance.
      - **The Blocking that would have shipped:** `check()` asserted `trustworthy: True` over a run
        whose control was RED before any mutation — a mutation editing only a comment was certified
        `caught`. The extracted predicate held one of the contract's two clauses because its
        signature had no access to the control result. **A shared function holding part of a contract
        is worse than two copies, because it looks like the whole rule.**
      - **And the fix had no falsifier.** Four ways to delete or invert r2's new code each left the
        suite at 164/164, and CI runs exactly that suite. Closed by 8 new mutations + 13 new cases.
      - **Two mutations were ORPHANED by this round's own refactor** and the pre-flight refused to
        write the manifest until both were retargeted — anchors bind by TEXT, so improving code
        unhooks the mutation guarding it while the suite stays green. Third occurrence.
- [x] **⟳ ROUND 4 (2026-09-03) — MERGED r3 was NOT the end. 1 Blocking, 1 High, 1 Medium, 1 Low,
      all four reproduced by the coordinator before folding.** Codex returned **CONVERGED for the
      second consecutive round** over live defects.
      - **B1 🔴 — THERE ARE TWO PRINTERS AND r3 COVERED ONE.** r3's own Blocking was *"the fix has
        no falsifier"*; it then built the falsifier for the **plan-mode** printer and left
        `--mutate`'s `if ev["trustworthy"]:` with no mutation and no case. ⚠ **CI runs `--mutate .`
        and never runs plan mode**, so the covered printer is the one CI does not invoke and the
        uncovered one is the one it depends on. Hardcoding that gate open left the suite at
        **177/177**. This is the seventh consecutive round whose defect sits in the previous
        round's fix — and it is the *same sentence* r3's commit message wrote in capitals.
      - **H1 🟠 — the durable artifact was the more permissive of the two producers.** r3 gated
        `evidence()`'s HEADER and left its BODY printing `caught N` plus a `caught <name>` per
        entry **underneath the NOT MEASURED refusal** — `caught` being the exact word the
        after-control report calls an artefact. The console printer emits no tally at all there;
        the block that gets **pasted into a plan and outlives the console** kept one.
      - **M1 🟡 — `controls_green` meant two things**, one round after the predicate was unified to
        stop exactly that: `check()` required rc 0 **and** a printed result, `mutate_delivered`
        required only rc 0. A suite with no entrypoint exits 0 silently and was certified green.
        Now one `control_is_green(rc, out)` with two callers.
      - **L1 🟢 — "three skip sites" is four.** The AST walk finds a fourth (ambiguous anchor)
        sharing a `continue` with the not-found branch. The sentence whose whole job is to bound a
        set had the set's size wrong in four places, three written by the round being reviewed.
      - **FOUR more mutations orphaned by r4's own edits**, caught by the pre-flight before the
        manifest was written. **Fourth occurrence** — this is now a standing property of the repo,
        not an accident.
      - ⚠ **AND THE HARNESS CAUGHT THIS ROUND'S OWN FIX.** H1's reviewer offered *either*
        rendering entries `NOT RUN` *or* dropping the `caught` figure; doing **both** made the
        per-entry `measured` test **unreachable** — it is consulted only when `untrustworthy` is
        False, which means `trustworthy` (every entry measured) or `declared is None` (no entries).
        `--mutate .` went **red with 1 survivor**, naming it. Two mechanisms for one rule, so it was
        collapsed to one and the subsumed mutation RETIRED with its reason, rather than kept as
        unfalsifiable defence-in-depth.
      - Counts: self-test 177 → **183**; this file's mutations 32 → **35** (36 then −1 retired);
        sum 173 → **176**.
- [ ] Findings are **deliberately unfiled** pending user triage, per review #4's precedent. Finding
      **E** is ✅ fixed (`4dc05e89`); **D** (backlog #48's stale stop-hook verdict) is the user's row
      to edit.

**⚠ `.claude/plan-gate-pending` IS ARMED** and has not converged. Clearing it is a deliberate act.

**The measurement, so nobody re-derives it wrongly.** Four inventories answer *"what does this repo
check?"*: 26 guards on disk / 9 self-test pins (6 are guards) / 7 mutation manifests (4 are guards) /
20 scripts named in CI (17 are guards). **18 of 26 guards have neither a self-test pin nor a mutation
manifest.** Read them by importing the owning module — a string-splitting reader returned **`0` for
two of the four**, and a zero is indistinguishable from a broken reader.

---

## Backlog #68 — the Codex review gate can fail silently AND overwrite a filed review — 🟠 HIGH

Filed 2026-08-29 after it happened four times in one run. Three defects in one chain:
the wrapper judges success by the agent's FINAL MESSAGE, so a brief that says *"write a file"*
guarantees rejection; **no output path is ever given to the agent**, so it inferred one from the
prior-round filenames in the brief and wrote over a **committed** review; and the caller masked the
wrapper's exit code behind an `echo`, so `WRAPPER_RC=1` went unread.

- [ ] **`codex-review.py` must not be able to leave an artifact behind a failed gate.** Refuse an
      `--out` inside the repository, or write to a temp path and promote only on success.
      **FAILS IF** a run with a non-zero wrapper exit leaves a file at `--out`.
- [ ] **Warn when the prompt file contains a write-a-file instruction** — the one input that
      guarantees a rejected capture. **FAILS IF** a brief containing it dispatches without warning.
- [ ] **State the per-half output contract in `docs/plugins.md`**, where the dispatch decision is
      made. It documents the wrapper's fail-open modes at length and is silent on this one.
      **FAILS IF** a reader choosing a brief finds no statement that the two halves differ.
- [ ] Decide whether the caller can be stopped from masking the exit code, or whether the wrapper
      writes a verdict file the caller must read.

⚠ **All three are worked around by hand today and none is a mechanism** — the same standing as #67,
which is why they should be done together.

---

## Backlog #67 — concurrent-agent interference — 🟠 HIGH, ⏭ NEXT AFTER THE DASHBOARD

**Unparked 2026-08-28 at the user's request** (parked 2026-08-27: *"don't forget it. I'd like to have
stable dev process"*). Sequenced deliberately: **finish the dashboard slice, then this.**

The hazard is measured twice — two review halves on one shared database produced a **false Blocking**
(23/63 vs 63/63 alone, the same near-identical ratio as the earlier 23/44 vs 44/44), and a peer agent
ran `git stash` in the working tree the coordinator was committing to.

**Most of it is already engineered out**, re-measured 2026-08-28 rather than recalled: every writer
is on a PID-suffixed scratch clone, the clone step is fail-closed with `CANNOT RUN … Treat this as
NOT RUN` (exit 2), and no scratch databases have leaked.

- [ ] **Correct or delete the stale warning.** `scripts/mutate-live-schema-check.sh:25-29` blames
      `mutate-schema.py` (gate 2), and **`scripts/mutate-schema.py` and `scripts/verify-schema.sh` no
      longer exist**. **FAILS IF** the header names a script absent from the tree.
- [ ] **Put the rule where the decision is made.** `docs/plugins.md` — which owns the dual-review
      dispatch — has **zero** matches for serialise/concurrent/parallel. **FAILS IF** a reader
      choosing to dispatch two reviewers finds no constraint at the point of choosing.
- [ ] **Decide whether any of it can be a script** (`dev-process.md`'s own test).
      ⚠ `pg_try_advisory_lock` was **REJECTED by the user** — a writer-only lock does not protect
      readers, and extending it to readers would block `--prod` and scratch reads that cannot be
      corrupted.

**Two residuals stand regardless of cloning:** roles are **cluster-wide**, so a `grant` alters
`has_table_privilege` in every clone at once; and any subagent that can run `git` can move the
coordinator's uncommitted work. Both are hand-discipline today.

---

## Workflow-reading guards — backlog #153 — anchor `review-decides-itself` — ✅ REVIEW DONE 2026-09-21; #154–#158 OPEN

**The Phase 6 review is the deliverable and it is complete.** `docs/reviews/architecture-review-2026-09-21-workflow-readers.md`,
dual-reviewed r1 (2 Blocking, 2 High, 6 Medium, 7 Low — all folded). It fired from a **falsifier the
coordinator pre-committed in code** rather than from a schedule or a round count, which is this
anchor's whole subject: the loop decided its own next step from recorded evidence.

- [x] **#153 — the architecture review itself.** Verdict: extract `_structural()` into a shared
      library. Not *parse* (no third-party dependency exists here, and adding one puts it inside the
      interpreter this guard pins) and not *refuse* (that is #157, worth doing but not instead).
      ⚠ The row's own scope was wrong in both directions — `check-ci-watched.py` is not a member,
      `check-ratchet-contract.py:835` is — which is why the population was swept rather than recalled.
- [x] **backlog #154 — the false green the review FOUND.** ✅ **PR #331** (open, not merged).
      ⭐ Round 1 widened it: the first fix closed ONE of four spellings. An anchor on the value
      (`- run: &x` + an indicator — a shape GitHub Actions added Sept 2025), a quoted key and a
      nested sequence were all still false-green, each confirmed valid YAML by libyaml. Also
      found: the indent invariant had no falsifier — moving the dash out of `group(1)` loses a
      real pin while the suite stays green. ⚠ **First.** A block scalar opened on a `- ` dash
      line is never masked, so a job with no `setup-python` reports `rc 0, "every job pins 3.12"`.
      Latent today; **#155 would promote the reader that carries it into two more guards.**
- [ ] **#155 — the extraction.** `scripts/workflow_structure.py`; R3 wired to it; 12 anchors **and
      their killing cases** transferred; `EXPECTED_MUTATIONS` 39 → 27 + 12 (a transfer, not a fall).
- [ ] **#156 — the residue #155 leaves.** `if: false` is structure, so masking cannot see it; and R3
      reads `ci.yml` alone while both siblings read `*.yml` ∪ `*.yaml`.
- [ ] **backlog #157 — a soundness check for pins and steps.** The mechanism exists in `check-merge-ready.py`. ⭐ Partly answered already: backlog #154 r3–r5 built one for block-scalar
      openers (`unreadable_scalar_openers`), so this row is now about the REST of the guard.
- [ ] **backlog #160 — a multi-line QUOTED scalar is still read as structure.** Filed by #154's
      round 5 with a measured fix deliberately NOT landed: it would be the fourteenth line-local
      rule, and choosing that over parsing is the decision #153 asked to be made once. Blocked on
      #155's parse-or-refuse answer; reopen on its own terms if #155 is deferred.
- [ ] **#158 — the flow-mapping bound.** Read `{k: v}` or refuse on it — a decision, not a regex.
- [ ] **#159 — found by DOING it, during this review's own repair.** `check-docs.py` verifies a
      backlog row's column COUNT, so content in the wrong column passes identically to content in
      the right one — an `Edit` anchored on a string beginning with a cell's CLOSING pipe lands one
      column early. ⚠ Scope stated honestly: Status placement IS guaranteed by count, so no false
      closure is possible and this is not a repeat of #46/#50; zero rows on master are affected and
      nothing consumes the Touches/Size columns. Filed because the failure is indistinguishable
      from success and the one instance was an automated edit. ⚠ A length threshold is REFUTED by
      the corpus (#23's legitimate Touches cell is 554 chars) — the fix is a per-column TYPE.

**What the review changed outside its own document:** two terms into `CONTEXT.md` → Verification
Stack (**structural line**, **soundness check**) — the absence of a shared word is why three guards
built the same primitive without any round being able to say so, which is the same gap that created
that section. A stale count in its preamble was **removed rather than corrected**: it had no owner,
and the file sits inside the corpus it describes.


## Two Stop-guard side jobs — anchor `status-visibility` — 🏗 BOTH IN REVIEW 2026-09-22, NEITHER MERGED

Both are **side jobs** under the rule in [`process-checklists.md`](process-checklists.md) → *A SIDE
JOB gets a name before it gets work*: each has a slug, a branch and a plan sentinel. Recorded here
because a discovery living only in the session task list does not survive `/compact`.

- [x] **A — `banner-blind-spot`** — ✅ **MERGED 2026-09-22, PR #332, squash `e9ace42d`**; branch `banner-work-without-banner`. Adds a THIRD
  warning class to `scripts/check-banner-armed.py`: `unheralded` — *not armed, not paused, ≥25 tool
  calls, no banner*. The two older classes each need something PRESENT (a banner, or an armed plan),
  so a turn with NEITHER was invisible: **100%** of the warn log's 76 entries are `unarmed`, and
  `unbannered` has never fired. ⛔ **No behavioural defect was ever found** — the guard has computed
  correct verdicts since its first commit; all findings across five rounds concern whether its
  falsifiers can FAIL.
- [x] **B — `quiet-stop-observers`** — ✅ **MERGED 2026-09-22, PR #333, squash `7958ba9e`**; branch `quiet-stop-observers-wt` (worktree
  `../yps-quiet-observers`). Two Stop observers reported *"cannot run"* and *"still paused"* on
  **every** stop, so both became noise. Touches `check-ci-watched.py`, `begin-plan.py`,
  `check-plan-progress.py`.
- [x] **An ARCHITECTURE REVIEW is owed on A AND ON B, and it is not optional.** ✅ **RAN 2026-09-22 — `docs/reviews/architecture-review-2026-09-22-observer-family.md` (587 lines), PR #337.** Its verdict is that the two slices are ONE class and a third inherited question is NOT: #165/#166 are *N files independently implement one mechanism*; #164 is a per-member property whose fix belongs INSIDE `check-fixture-variation.py`, not beside it. It filed **#167** (the cross-member instrument — do first), **#168**, **#169**, and appended dated corrections to **#100**, **#164**, **#165**, **#166**. ⛔ Two inherited claims were REFUTED by running the code: #164's worked example would in fact be caught, and #100 was scoped to one FILE when the grammar was already in two at the time of filing. ⟳ 2026-09-22: the condition fired a SECOND time, on B, and both of B's review halves confirmed it independently (round 4 with a parent-commit comparison per finding, round 5 by re-deriving the arming rule from this document's own text). Backlog **#165** carries B's, **#164** carries A's; both inherit a closed question rather than an open one. The pre-committed thrashing condition **FIRED** at
  round 5: rounds 3, 4 and 5 each carry findings caused by the previous round's fix, in one
  component — three consecutive, where [`dev-process.md`](dev-process.md) requires two. The user's
  decision (2026-09-22) is *fold r5, open the PR, convene the architecture review as a follow-up*. **Backlog #164**
  is the concrete question it inherits, with a proposed answer rather than an open one.

- [ ] **Do backlog #167 FIRST — the cross-member instrument over `scripts/`.** The review's own §0 measured why order matters: architecture review #153 NAMED this class on 2026-09-21 and a fourth duplicate shipped on 2026-09-22 anyway, in a docstring that names the problem in capitals. Prose did not hold. #167 is what makes the extractions in #100 and #166 stay extracted; taken after them, nothing stops the fifth copy. ⚠ **#167 does NOT close #165** — a name-keyed check cannot see `check-banner-armed._armed_from_text`, which was renamed.
- [ ] **🟠 #170 rides with that shared owner, and it is WHY the owner is worth building.** The record grammar has already inverted two columns once, between generations of the same file, and nothing could have caught it — the family has four writers and ZERO readers, so a grammar with no consumer has no falsifier. Promoted out of #166 to its own row 2026-09-23 by user decision. The shared owner must emit a **version marker**; none of the four producers has one.
- [ ] **Then #100 and #166 as ONE decision, not two.** Taken separately the observer family gets a shared *sentinel* module and a shared *log* module by two independent choices, which is how a third arrives. #100's population is the GRAMMAR (two sentinel files), not one file.

⚠ **Two facts this slice measured that outlive it.** (1) `.claude/hooks/block-idle-stop.sh` derives
`REPO_ROOT` from its own path, so **work in a worktree runs with premature-stop protection OFF** —
not a defect (the guard predates worktree use), but a real gap and nothing else covers it. (2) The
r5 partial fold committed a **RED `check-fixture-variation.py`**: it ran the guard's own suite and
the 912-mutation sweep, and never ran the *other* guard over the file it had just changed. That is
this project's recorded *a check result is not the claim*, inside a commit whose whole subject was a
measurement that had chosen its own corpus.

## Review-verdict path — backlog #176 — anchor `review-decides-itself` — ✅ REVIEW DONE 2026-09-23; ✅ #176 MERGED 2026-09-24

**The Phase 6 review is the deliverable and it is complete.**
`docs/reviews/architecture-review-2026-09-23-review-verdict-path.md`. ⭐ It fired from **THRASHING**
— a defect inside the component's own fix **three times running** — not from a round count, and the
arming argument is a causal chain, not a total. ⟳ **Corrected 2026-09-24 from "twice":** `c3ad7727`
presented itself as the allocator fix and so read as the baseline rather than as a fix that already
contained the next defect. ⚠ At decision time the review argued the LITERAL trigger (*two consecutive
ROUNDS*) had not fired and that the spirit had; the user convened it on that. The corrected chain
satisfies the literal wording too — so the decision stands on stronger evidence than the one it was
taken on, and the weaker original argument is kept on the record rather than rewritten.

- [x] **The architecture review itself.** Verdict: the **review identity** is assigned AFTER
      dispatch by a promotion step **no code implements**, so no derivation from `--out` — which is
      deliberately SCRATCH, because `quarantine` needs it to be — can ever be correct. Four
      successive fixes were each locally correct and none could terminate: the signature of a wrong
      seam rather than a wrong line. Same shape `coverage_verdict.py` already recorded after seven
      rounds one module over.
- [x] **backlog #176 — give the testimony a real identity.** ✅ **MERGED 2026-09-24 as `45b65cb7` (PR #343)** — three rounds, both halves each, r3 Codex CONVERGED.
      `--review-id` REQUIRED, basename-derivation DELETED, and the wrapper OWNS the promotion so one
      module writes both artifacts of a run. Deletes `run_token`, `verdict_collision`,
      `path_is_tracked`, `refusal_verdict_path` and **12 of 28** mutation entries (13 counting
      `build_probe_repo`, whose only consumer is `path_is_tracked`'s test world).
      ⟳ **Corrected from "9"** — that was the count PR #342 ADDED, not the count this removes.
      ✅ **Its gate is satisfied: PR #342 MERGED 2026-09-24 as `b2e10e39`** — five review rounds,
      both halves each, final tree 994/994 mutations killed with 0 survivors.
- [x] **`CONTEXT.md` gained the two missing words** — **Testimony** and **Review identity**. The
      component had been argued for four rounds in vocabulary the glossary did not contain, which is
      the same failure Architecture Review #7 recorded; "verdict" was silently naming two concepts.
- [ ] **ADR candidate — ⟳ NOW DUE, the condition fired: #176 landed 2026-09-24.** Decision ⑵
      changes who writes committed review files. Recorded so a future architecture review does not
      re-open it from scratch; it is the only part of #176 still outstanding.

⚠ **Evidence bound, stated rather than implied:** the `Explore` agent dispatched for this review did
not return within the session — **treat it as NOT RUN**. Every claim in the document was verified by
hand with command and output recorded, so nothing rests on agent output.

## Development velocity — backlog #177 — anchor `review-decides-itself` — 🟠 §6+§7 ADOPTED 2026-09-24; Q0 entry half ADOPTED 2026-11-03 (PR #483); escalation half NOT BUILT

**The analysis is complete; it is now three documents.** Design and decisions: [the spec](superpowers/specs/2026-09-25-development-velocity-RECONSTRUCTED-design.md). Forward work: [the plan](superpowers/plans/2026-09-25-development-velocity-RECONSTRUCTED-plan.md). Measurements: [`docs/velocity-evidence-2026-09-24.md`](velocity-evidence-2026-09-24.md). ⟳ *`development-velocity.md` is a tombstone that routes each old §N (migrated 2026-09-26).*
Written 2026-09-24 at the user's request, out of the session that merged PR #342 (five adversarial
rounds), held the Phase 6 verdict-path review and implemented #176. ⟳ **2026-09-24: §6 and §7 NOW
GOVERN**, from `docs/process-checklists.md`; the rest of the document is still proposal, and its
own banner carries the section-by-section status. ⛔ **Cite an adopted rule from the checklists
doc, never from here** — citing a rule from its rationale is how two copies start. (Both halves of
r1 caught this sentence still saying *nothing* governs, four lines above a heading this same change
had updated to say otherwise.)

- [x] **The analysis.** Central finding: `review-method.md` §0 asks HOW MUCH adversarial review to
      run and never asks WHETHER adversarial review is the right instrument. Proposed as a new Q0.
- [x] **The controlled experiment that supports it**, one branch and one variable: the observer-log
      work had an upfront architecture review and CONVERGED by round 3; the verdict-path work
      entered as an un-designed side job and thrashed three more rounds. ⚠ An upfront review would
      NOT have caught the second — it was out of scope. The gap is work entering AFTER a review.
- [x] **The injection rules (§6) and the side-job rule (§7) — ADOPTED, PR #345.** They govern from
      `docs/process-checklists.md`. ⚠ Rule 3 landed as a CROSS-REFERENCE to `review-method.md` §0 Q2
      step 5, not a restatement: that step binds the reviewer, and the gap was that nothing bound
      the author. ⛔ The literal *"side job re-asks Q0"* wording was NOT adopted — Q0 does not exist,
      and a rule pointing at nothing cannot run; the attachment point is marked instead.
- [x] **The draft-PR pattern — adopted as PRACTICE, deliberately not automated.** The case for it is
      a SPEED measurement, not a caught defect: `cancel-in-progress` makes repeated pushes cost ONE
      run, and `verify` is ~2× faster than the local sweep. ⟳ **r1 High:** an earlier version said it
      *"caught #176 r2's Blocking on its first use"* — **false**, and that Blocking's own review doc
      says so (`review-identity-176-r2-claude.md:156-158`: the sweep was `pending`, and the finding
      *"rests on the anchor measurement above, not on a CI verdict"*).
- [x] **All five §9 questions ANSWERED** in the doc, with their evidence, so none is re-opened from
      scratch. Two were the user's decisions; three were settled from measurement.
- [x] **Q0 — entry half, in `review-method.md` §0 (PR #483).** The owner walked the draft 2026-11-03 and approved
      it with *seam* narrowed to an EXISTING boundary, an approved spec counting as the seam's design review, and
      the review recommended and recorded rather than enforced. It declares itself the exception to §0's *keyed on
      paths, not judgement*, as required.
- [ ] **Q0b — escalation half, NOT BUILT.** 🟠 HYBRID: mechanical escalation over the spec §2 four signals, which
      must be calibrated against a corpus of past rounds (spec §3) before it ships. Until then the four signals are
      read by hand at each round and Q5 remains the trigger.
- [ ] **Side-job hook (§9 Q5)** — ⏸ blocked on Q0b (the escalation half). A hook now could only nag, and
      `unheralded` already occupies that moment.

- [x] **⭐ Phase 6 architecture review — `number-populations`, 2026-09-24.**
      `docs/reviews/architecture-review-2026-09-24-number-populations.md`. Convened **mechanically**:
      `check-review-decision.py` returned `ARCHITECTURE_REVIEW` from the coordinator round headers,
      not from anyone's judgement, and the user chose to convene despite the redesign being applied.
      ⭐ **Root cause, and it INVERTS Phase 6's standing question.** *"What did we decide this
      milestone that isn't written down?"* — it **was** written down, on 2026-09-21 in `5ffe6017`
      (backlog #153): *a figure in a document inside the corpus it describes is stale at the commit
      that writes it — remove it, point at the live producer.* Three days later three consecutive
      rounds re-derived it one instance at a time. **The gap is between RECORDED and FINDABLE.**
      ⚠ r4 (High) refuted the review's own first wording — the decision has **two** homes, not one;
      corrected in place. The claim that survives is that neither home is a document an author
      writing a number would open, and no process doc points at either.
- [ ] **backlog #179 — an ADR for the principle.** ⭐ The one that would have prevented the episode:
      Phase 6's gate obliges a reviewer to read `docs/adr/`, so an ADR is read by exactly the process
      that re-derived the decision. ⛔ **Not a guard** — the syntactic hunt is refuted at three
      scopes and was reproduced once more on this section.
- [ ] **backlog #180 — a pointer from *Qualify every number in prose*.** The only one of the three
      that reaches the moment the figure is typed. ⚠ Its own weakness stated: a pointer is easy to
      stop reading.
- [ ] **backlog #181 — a named term in `CONTEXT.md` → Verification Stack.** That section exists
      because seven rounds were once argued in words the file did not contain, and it has now
      answered three thrashing reviews. ⚠ The most speculative of the three: a term with no rule
      behind it is vocabulary.
- [ ] **🔴 backlog #182 — two grammars for one review-gap concern.** Following
      `docs/round-header-template.md` puts a branch in violation of a REQUIRED CI gate. Measured on
      this branch: red `verify` for FOUR rounds, unnoticed because the gate's rc=0 from r1 was
      carried forward. ⛔ One grammar wins and the loser is **deleted, not deprecated**.
- [ ] **backlog #183 — `dev-process.md` says thirteen schema gates in one row and fifteen in
      another.** Pre-existing on master. ⭐ A live instance of #179's principle in the spine itself,
      and the evidence that separates the three candidates: **#180's pointer would not reach it.**
      ⛔ Remove the count, do not correct it.
- [ ] **backlog #184 — `check-review-decision.py` has no caller and nothing brings it to the moment.**
      Sibling of #134, filed 2026-09-25 from the `decision-card-soundness` r1 Claude half. ⛔ Measured:
      the entire discovery mechanism is **one sentence at `review-method.md:20`**, and **zero** of
      `velocity-doc-consistency`'s four round documents mention the card against 2 and 4 in the
      contrast subjects. ⚠ **Consider Q6 recording FIRST** — it closes the *ran vs never-ran*
      ambiguity without any caller. ⛔ Inherit #134's lesson: **do not build the caller in the same
      breath as changing the script it calls.**

### ⛔ `decision-card-soundness` is PARKED BEHIND #117 — architecture review, 2026-09-25

**Anchor `review-decides-itself`.** The spec ran two rounds, both halves each time, and produced
**2 Blocking, 7 High, 5 Medium, 2 Low** without converging. An architecture review was convened by
the branch's own pre-committed falsifier and returned: **narrow and re-order, do not replace.**
Evidence in `docs/reviews/architecture-review-2026-09-25-decision-family.md`.

⭐ **THE FINDING THAT REORDERS EVERYTHING — AND THE REASON IT WAS MISSED IS ON THIS PAGE.**
`scripts/check-review-decision.py` has carried its **own** armed `ARCHITECTURE_REVIEW — REDESIGN`
verdict on `parse_header` since **2026-09-15** (backlog **#117**). It is still `pending`, and running
the card today still prints `thrashing: 'parse-header' carried fix-induced findings in r6 and r7`.
**This spec proposes a new hand-rolled reader on exactly that component**, and #117 does not leave
the question open: *"the decision is which authoring cost to pay, **not whether the parser is
wrong**."* ⛔ **Nobody decided to proceed over #117 — it was never asked**, and the measured cause is
that **all five backlog rows on this file (#117, #118, #119, #134, #136) were absent from this
roadmap** while #167 and #184 were on it. That is what this section exists to stop repeating.

- [ ] ⭐ **backlog #117 — redesign `parse_header`'s substrate. DO THIS FIRST; everything below waits
      on it.** Three reshapings are already enumerated in the row; the cheapest is a fenced `json`
      block parsed by `json.loads`, which makes eight of the nine silently-parsing escape shapes
      **inexpressible** with no new reader at all. ⚠ It parses a **safety record**, so a misparse
      yields a confident wrong *decision*, not a loud failure.
- [ ] **backlog #186 — `fix_induced` is defined twice and the readings disagree at round 1.**
      Measured: 6 of 8 round-1 documents set it; flipping this branch's single r1 label turns
      `ARCHITECTURE_REVIEW` into `ROUND_OWED`. Small, and independent of #117.
- [ ] **backlog #187 — `disposition` admits three values; the live record contains four others**
      (`retreat`, `refuted`, `redesigned`, `moot`), so four real round documents are unreadable and
      read as *absent*. Small, and independent of #117.
- [ ] **backlog #185 — split the pure rules from the hand-rolled reader.** ⛔ **BLOCKED ON #117** —
      extracting a seam around a parser about to be replaced is work done twice.
- [ ] **backlog #188 — coordinator relabelling decides mechanical verdicts and is governed by
      nothing.** ⛔ **BLOCKED ON #117 and #186.**
- [ ] **THEN resume `decision-card-soundness`.** What survived two rounds intact: the two-clause
      condition, the withdrawal of r1's third clause, and the `covers:` binding. After #117 the spec
      is small — `components_distinct` becomes a typed key. **r3 is owed, and §2 must be re-argued
      against whatever substrate #117 chooses.**
- [ ] **backlog #184 stays filed and unclaimed** — the user's 2026-09-25 ordering decision, taken
      before the architecture review and unchanged by it.

⚠ **Measured, so the priority is not guessed:** 7 sweeps ≈ 100 min but ~0 tokens; 3 of 5 review
rounds were rework; GitHub runs the sweep ~2× faster than this machine (8m08s for the whole `verify`
job vs ~14 min for the local sweep alone). **The sweep is the most VISIBLE cost and not the largest.**

## LLM recall matcher — backlog #191 — anchor `review-decides-itself` — ✅ **MERGED 2026-10-02 (PR #360, squash `5128b99b`)**, REVIEWED NINE TIMES, **merged NOT CONVERGED and deliberately so**; TWO Phase 6 reviews (2026-09-30, 2026-10-01)

> ### ⟳ 2026-10-01 — NINE ROUNDS, AND THE REVIEW LOOP WAS STOPPED BY A SECOND Phase 6
>
> **Round 9 (Codex half filed; Claude half redirected — see the `REVIEW GAP:` in
> `docs/reviews/coordinator/recall-llm-r9-coordinator.md`) returned 1 Blocking + 3 High, all ONE
> class, and the coordinator reproduced all four by hand** with green before- and after-controls.
> One of them is round 8's H4 verbatim — **recorded in the handoff as addressed, and it was not.**
>
> **The THRASHING arming condition fired** (round 8's Blocking in a file round 7's fold created;
> round 9's in the call site round 8's fix created, while every other part of the fold converged).
> Put to the human as a selection card; they chose a scoped architecture review over folding
> per-instance. Verdict: `docs/reviews/architecture-review-2026-10-01.md`.
>
> ⛔ **The four r9 findings are NOT folded, deliberately** — they are the review's evidence, and
> the review's own prediction is that folding them per-instance yields a twelfth instance within
> two rounds.

- [x] **D1 on `check-ratchet-contract.py` — DONE, shipped in #360.** `main(argv, root=ROOT)`;
      5 edits + 3 cases. ⭐ **Round 9's Blocking is CLOSED structurally:** the sever that left
      `52/52` green now gives `54/56` with two NAMED `[FAIL]`s, and the same case also catches
      `if len(other_v) > BASELINE:` — not a call at all, so the rejected per-call-site detector
      would never have demanded an entry for it. ⚠ `check-fixture-variation` REFUSED the first
      version of those cases (one call site = no case can tell `root` from a constant); the honest
      repair added a clean-tree polarity and an `argv` dispatch case, both better tests than the
      versions that would merely have satisfied the counter.
- [ ] **The other two guards still need it — its own slice.** ⭐ NOT a new
      design: `scripts/check-ci-watched.py:860` already does it, for this exact reason, with the
      mechanism in its docstring written BEFORE round 1 of this fold — and it is the only one of
      36 `main`s the class has never touched. Measured for `check-ratchet-contract.py`: 4 edits +
      2 cases; it catches round 9's Blocking (52/54) AND a `BASELINE` severance that #213's guard
      demands no entry for. `check-surface-recall.py` is the expensive one — three defaulted rule
      parameters must come out first.
- [x] **D2 — one bit per guard — BUILT 2026-10-02 as `scripts/check-main-drivable.py`** (438 cases,
      183 mutations, two CI steps). It admits **three** routes — a world parameter, an `argv` that
      names a computed path, and a global substitution that is still LIVE at the call — so the
      drafted false positive never shipped: `check-fixture-variation.py` passes on `argv+rebind`.
      ⭐ **Measured exposure 27 of 37, pinned by name in `MAIN_DEBT`** and reconciled in both
      directions; the set came from the tool's own run, not from a list written beside it, and the
      hand-written list it replaced was wrong about two files. ⛔ **Three defects the first live run
      found in the rule itself**, each now a named regression case: an order-dependent single-route
      verdict (the ADR's exemplar reported `rebind`, not the `argv` it is cited for); unwalked tuple
      assignment targets (false NEGATIVE on `check-plan-file-tags.py`, and `check-rc-contract.py`
      credited from the wrong call site — right answer, wrong reason); and substitution-without-
      restore (false CREDIT on `check-dashboard-entry.py`, whose `FLAG` swap is restored 1,160 lines
      before its `main` call). ⚠ Plus one performance defect worth the row: the rule was accidentally
      cubic (1.99s on one file, 29s of CPU under a single mutation, sweep unfinishable) — now 0.076s,
      with the cache pinned by a call-counting case rather than a stopwatch.
      ⤳ **#222 filed, NOT folded:** D2 asks about `main()`, and the same wiring class turned up four
      times the same afternoon in `explainer-serve.py`'s `do_GET` and `_send`. Widening the subject
      to *the shipped entry point* is a decision about an accepted ADR, not an implementation detail.
- [x] **THREE adversarial rounds, then a SCOPED ARCHITECTURE REVIEW — armed by thrashing, chosen by
      the human over a fourth fold (2026-10-03).** Rounds 1–3 produced **19 findings**, and each
      round found the previous round's fix had been aimed at the SPELLING a reviewer wrote rather
      than at the property: `root=ROOT` → `cwd=ROOT` → `str(ROOT)`; four binding forms → five more;
      eleven wrappers → seventeen. ⭐ **What the review measured, and it is the number that decides
      everything: of the 21 element-level credits on disk, 21 exited through an un-recursed
      `return True` that examined nothing — ZERO came from a rule that examined the expression** —
      while the rules that did examine produced only refusals, including of **ADR-0014's own
      Decision block**, live on `check-ratchet-contract.py`, the one guard D1 was applied to in
      #360. The verdict was a function of the expression's TOP NODE: **15 of 15 wrapper rows gave
      the same answer for all six worlds.** ⛔ And the two defects were MASKING each other — fixing
      the import conflation alone takes false refusals to 0 and pushes false credits UP.
      ⤳ **Rewritten as three leaf classes recursing over the grammar:** 90-cell matrix **45 wrong →
      0**, world-blind rows **15/15 → 0/15**, canonical ADR repairs **0 of 5 → 5 of 5**, compliance
      set IDENTICAL, 191 lines → 166, and `check-ratchet-contract.py` regains the `param` credit D1
      earned it. 198 cases, 71 mutations. ⭐ Its pre-committed falsifier is *a future round adding a
      node kind to a list inside it*; all three defects found while building it went the other way —
      one added a grammar category, two DELETED a clause.
      Review: [`docs/reviews/architecture-review-2026-10-03.md`](reviews/architecture-review-2026-10-03.md).
      ⤳ **#224 filed, NOT resolved:** ADR-0014 asks D2 about a RUN and the implementation answers
      about SOURCE TEXT — a fork written down nowhere, which three rounds argued the consequences
      of. The dynamic reading was costed (87s over 44 guards, 7 compliant) and is blind to 3 of the
      10 current credits, so the honest proposal is a dynamic half BESIDE the static rule.
- [x] **#213's `ast` guard SUPERSEDED as the remedy (done in #360)** — implemented and run; its reach shrinks
      at exactly the rate the repair proceeds. Row amended with the measurements.
- [x] **#216 filed (in #360)** — a comment asserting a defence the code does not implement
      (`check-surface-recall.py:686`, `_saved_m` assigned and never read). Verified by hand.
- [x] **ADR-0014 WRITTEN (in #360)** — `docs/adr/0014-a-guards-main-is-drivable.md`, the FIRST
      ADR in this repo governing the verification stack rather than the product. That absence
      was the review's sharpest finding: with no venue, *"a guard's `main` must be drivable"*
      could be discovered but never **decided**, which is why `check-ci-watched.py` solved it
      alone and told nobody.
- [x] **#217 — the sweep's subprocess cost.** `verify` was CANCELLED at 15m15s on #360 and the
      budget went 15 → 30 with the measurement at the line (two subprocess-heavy guards add
      ~13 min). ⛔ The trigger for splitting the sweep into its own job is a SECOND raise.
- [ ] **The rest of the propagation half, which is the harder one.** Three structural lessons, three files, no
      file has all three; and no ADR governs the verification stack at all, so there is no venue
      where a decision about it can be made or protected. The review ranks a CONTEXT.md glossary
      entry for *wiring* and an ADR for the verification stack **alongside** the code change.


**Branch `semantic-recall-replication`, off `master` at `446025ab`. Pushed, no PR — deliberately, a
PR asserts readiness for the human gate and this is not converged.** ⛔ Do not trust any commit
count written here: run `git log --oneline master..HEAD`. This row exists because there was none —
the work shipped a 2204-line script and a registered `PostToolUse` hook with the backlog row as its
only home, and `dev-process.md` requires the roadmap layer too.

- [x] **The matcher is built and live.** ONE model call per PLAN at arm time, cached; `--fire` is a
      cache lookup. Caller is `PostToolUse(Bash, begin-plan.py)`, delivery via
      `hookSpecificOutput.additionalContext`, confirmed by running it.
- [x] **Two review rounds, both halves each, filed under `docs/reviews/{claude,codex}/`** with
      testimony verdicts; `check-review-rounds.py` reports 0 silent gaps.
- [x] **Phase 6 architecture review — `docs/reviews/architecture-review-2026-09-30-recall-matcher.md`.**
      ⛔ It did **NOT** arm: `dev-process.md:108` needs two consecutive fix-caused rounds in ONE
      component and round 2 was one such round across five. **It ran on the user's direction**
      (2026-09-30, *"next session will start architecture review"*), and that is recorded rather
      than dressed up as a trigger.
      ⭐ **Verdict: the framing question was aimed at a fix already in place.** The rc contract has
      one boundary (`Refusal` subclasses carry their own rc; `main` returns `exc.rc`). What has no
      owner is CONSULTATION — and the mechanism is that `check-ratchet-contract.py`'s
      `GUARD_PATH_RE` is `scripts/check-*.py`, so every mechanical protection stops at that
      filename convention and the seams are where no gate has jurisdiction. The file itself
      designates that region *"plumbing"* and covered it with a dated manual run.
- [ ] **NOT CONVERGED — round 3 is owed.** Round 2 found 1 Blocking + 5 High and its fixes are
      unreviewed. The Phase 6 review is a DESIGN gate and does not substitute for a defect round.
- [ ] **`CONTEXT.md` has no vocabulary for this subsystem** — `recall`, `arm`, `fire`,
      `plan verdict`, `rubric`, `situation` all absent. ⭐ **THIS IS THE THIRD INSTANCE OF ONE
      REPAIR:** Architecture Review #7 (2026-09-03) added *Verification Stack* for exactly this
      symptom, the review-verdict path (2026-09-23) added *Testimony* and *Review identity* for it
      again, and both recorded the same cause — a component argued for N rounds in words the
      glossary did not contain, so each round could only name the instance in front of it.
- [ ] **No falsifier at the call site.** rc separates *cannot-run* from *nothing-fires*, but nothing
      separates *correctly nothing* from *should have fired and did not*. The shipped rubric makes
      all-NONE a CORRECT answer when the author already embodies the lesson, so a live all-NONE run
      and a broken matcher are the same observation.
- [x] **The code/hook seam had all its coverage on one side — `scripts/check-rc-contract.py` now
      reads BOTH.** It refuses a code the matcher defines that no `case` arm names (#202's shape), a
      dead arm, and an arm promising a `Detail:` it might not have (#201's shape); escapes are
      written reasons, not flags. 22 cases, 5 mutations, a CI caller, a pinned declared count and a
      pinned parameter-key set — four separate guards refused the file until each was satisfied.
      ⚠ It does NOT give the hook a self-test or mutation entries of its own; what it gives is a
      gate whose subject is the AGREEMENT, which is where both live defects were.
- [ ] **An unowned number, asserted at four sites.** *"87 committed plans"* appears three times in
      `recall-llm.py` and once in the hook; measured today it is 93 loose-unreadable of 96 tracked.
      `CONTEXT.md`'s precedent is to REMOVE such a figure, not correct it — correcting it re-creates
      the defect at the next commit.
- [ ] **The seam measurement needs provenance.** *"15 of 19 at a seam (78%)"* does not reproduce —
      the filed halves carry 16 Blocking+High. ⛔ The arithmetic is the lesser half: the split came
      from a SINGLE classifier and was then quoted as a measurement. A second classifier is what it
      needs, not a corrected denominator. ⚠ The conclusion is unaffected — the seam concentration is
      overwhelming either way.

### One canonical source per mechanism — ARMED BY THRASHING, redesign LANDED 2026-10-14

Phase 6 review: `docs/reviews/architecture-review-2026-10-14-canonical-source.md`. The
`plugins-handoff-citations` branch produced a drifted copy in five consecutive rounds, each caused
by the previous round's own fix; the decisive instance was a round-5 correction that reached the
skill and not the hook, so the hook's refusal printed a claim and its withdrawal together.

- [x] **Two mechanisms collapsed to one file each**, with every live site citing rather than
      restating — `.agents/skills/shared/handoff-path.md` and `.../corpus-search.md`.
- [x] **`scripts/check-canonical-source.py`**, wired into `ci.yml`, refusing a missing canon, a
      duplicated marker, a missing citation and a restatement — each failure mode proved detected,
      and falsified on a copy over a green control.
- [x] **Mutation coverage added** rather than debt declared: the inverted-restatement entry kills
      through the case it names.
- [ ] **The exempt surfaces are still uncompared** — `docs/dashboard-entries.md` and
      `docs/reviews/**`; and a mechanism missing from `CANONS` is unprotected. Backlog #282.
- [ ] **The exempt-surface half of #282 is the BOUND; its other half was an open defect** — ⟳ r6
      CLAUDE H3: #282's FAILS IF as filed was already true at HEAD, so it reported a defect as a
      bound. Narrowed, and the handoff-delivery mechanism it was blind to is now two `CANONS`
      tokens with a case and a mutation each. The missing-entry half is split to **#288**.
- [ ] **Round 7 IS owed — and ⟳ r6 CLAUDE L8 corrected WHY this line says so.** When it was
      written the stated debt was round 6's CLAUDE half, which has since landed (`e0a98ecd`), so
      the tracked copy carried a reason that had expired. The CURRENT reason is mechanical and
      measured: `check-review-recorded.py` reports *"6 round(s) ran and guarded code was
      committed after every one of them"*, naming this branch's own post-round-6 folds, and
      `check-review-decision.py` reports `ROUND_OWED`. Still NOT CONVERGED; no PR by design.
- [ ] **⚠ A HUMAN DECISION IS WAITING, and the guard says so rather than me** — ⟳ r6 CLAUDE L6:
      `docs/plugins.md` is **259/260** and `docs/dev-process.md` **219/220**, both `TIGHT` with
      ONE line of runway, and `check-docs.py` warns that the next rule added to either is
      BLOCKED. Its two remedies — raise the budget in a reviewable PR diff, or prioritise and
      retire with the reason recorded in `process-rationale.md` — are explicitly flagged as the
      human's call, so neither is taken here.

### Marketplace inventory — anchor `harness-ships-elsewhere` — 🟡 CANDIDATE 1 CHOSEN AND IMPLEMENTED 2026-10-17 (ADR-0015); NOT CONVERGED, ONE REVIEW ROUND DEFERRED BY THE OWNER

Phase 6 review: `docs/reviews/architecture-review-2026-10-16-claim-propagation.md`. Four adversarial
rounds on PR #376; round 4 had **8 of 9 findings introduced by round 3's own fix** with Blocking flat
at 2 → 2, which is `review-method.md`'s definition of thrashing.

⛔ **The coordinator first answered the mandatory question WRONGLY and the Claude half caught it** —
an invented definition (*oscillation*), the anti-escape-hatch clause applied backwards, and a
pre-committed retreat whose antecedent the same document cancelled. Retracted in place; the
retraction is kept beside the reasoning it replaces.

- [x] **Rounds 1–4, both halves each**, filed under `docs/reviews/{codex,claude,coordinator}/`;
      `check-review-rounds.py` reports 0 silent gaps.
- [x] **All of rounds 1–3 folded, and round 4's three Blockings and three Highs.**
- [x] **Two owner decisions taken live through the walkthrough page** — D8 (a correction lands with
      the work that found it) and D9 (support bar: best-effort, versioned).
- [x] ⭐ **THE REVIEW'S DECIDING FINDING, NOW ACTED ON: this exact review ran two days earlier under
      the same trigger, and its redesign had landed.** *One canonical source per mechanism*
      (2026-10-14) collapsed two mechanisms to one file each **with every live site citing rather
      than restating**, and left *"a mechanism missing from `CANONS` is unprotected"* as backlog #282 / backlog #288.
      This document pair was that instance, and `check-claim-propagation.py` implemented the
      **opposite** remedy. **ADR-0015 reverses that**: the spec is now a registered canon, the
      walkthrough a declared citing site, and the guard's copy-policing half is deleted. Backlog #298 closed.
- [x] **The owner chose candidate 1 by selection card (2026-10-17)**, answering the fork candidates
      1 and 3 opened about how much a reader-facing page may restate. ⭐ **The answer drawn, and it is
      narrower than the question:** the line is by **decision SYMBOL**, not by semantic category — a
      page paraphrases without limit and cites the symbols it would otherwise reprint. So *is the
      walkthrough a record or a rule?* never had to be answered; it became a **citing site**, the
      category `docs/process-rationale.md` already occupies. Candidate 2 rode along.
- [x] **Backlog #297's three drifted claims are FIXED — but my FIRST closure of them was false,
      and round 5's Codex half refuted it the same day.** Two of the three were still live in both
      pages. ⛔ The mechanism is worth more than the fix: I verified with a regex whose `[^<>]`
      class cannot cross a tag boundary, so `graded against <strong>D9</strong>` truncated before
      the `D9` and read as an unrelated passage — **the exact defect class the prose matcher I had
      just deleted existed to catch, reproduced by hand.** Verification now strips tags first. The
      second fix had also landed on the wrong passage and cited §4c (D6) where D5's rule is §4b.
      The reason they had survived at all is the
      finding worth keeping: **the deleted `LIVE` registry made the correct fix illegal.**
      `d5-ship-plus-argued` and `d8-corrections-land-here` were registered at `[SPEC, PAGE]`, so the
      gate REQUIRED each token at both sites — deleting a drifted recital from the page would have
      turned it RED. The guard was enforcing the duplication that was drifting. ⚠ One of the three
      was partly misreported as filed: ① was spec-INTERNAL only; the page already carried the
      corrected *D9 does not grade C4*. ③ was worse than filed — the page said *Both* and *either*
      over a list of three.
- [x] **`scripts/check-canonical-source.py` widened to `*.html`** (part of backlog #282). Measured before:
      1,937 files in the population, **0** HTML, so the canon's own citing sites were invisible to
      it. Now carries a case, a CONTROL and a mutation that redden when `SEARCHED` is reverted.
- [x] **`scripts/check-claim-propagation.py` reduced to its derived-figures half** — 1,459 → 880
      lines, **58** self-test cases (was 96), **18** mutations for this file and **8** for
      `check-canonical-source`, **26 killed and attributed over green controls with 0
      survivors**, reproduced independently by round 5's Claude half. Declared sum 1488 → **1477**:
      a ratchet **FALL**, permitted because **17** entries are **retired with their subject**
      (32 before, 15 after, 32 − 17 = 15, derived by diffing the manifest — ⟳ r5 CODEX Low: this
      said 19, the intermediate count before two were restored as retargets).
      ⟳⟳ **r5 CLAUDE M2: the fold corrected the 19 in this sentence and left FOUR superseded
      numbers beside it** — 41, 15, 15 and 1472 — which is *a fix inside a heredoc is not a class
      fix* applied to a sentence. ⚠ **Nothing mechanical owns these:** `check-selftest-counts.py`
      verifies each script's OWN docstring and is green, so a roadmap figure has no producer. They
      are derived here by reading the files rather than retyped, and that is the only protection
      this bullet has; ⚠ **4 were RETARGETED rather than retired**, because their anchors broke while the
      rules they measure survived, and retiring those would have dropped live coverage silently.
- [x] **The D1 checkpoint (marketplace plan Task 21, human step H4) is ANSWERED — owner 2026-11-23 21:31.** The bar is "my next project", except that a component within 1 h of its public bar pays the public bar; the seven-wave queue is the phase-1 order (waves 1–4 first, 13.25 h argued, re-priced after waves 1–2); soft-edge cuts A–D are wave-1 work before anything is published; the goal tree ships as-is with its conventions documented. Recorded in the plan's H4 row. **Next:** explain-plugin wave 1, after node-tree S5 (owner 11-28). Nothing is published (H6 stays human).
- [x] **Explain-plugin wave 1** (DONE when S7 merges: S1–S6 merged, S7 is this box's own pull request; acceptance rc 0 recorded in `docs/marketplace/wave-1-acceptance.md`) (spec `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`, plan
      `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md`). Each target is a named case of
      `scripts/check-explain-waves.py --wave 1` (one instrument for every wave since wave-2 plan Task 5); a slice is done when its targets join CI's `--require`. One box per slice:
  - [x] **S1** `explain-w1-s1-instruments` (Task 1) — the `explain-wave-1` subset, `--component-closure`, and the
        15 targets as cases (2 required; backlog #762 closed). Ticked in the slice's own pull request.
  - [x] **S2** `explain-w1-s2-serve-copy` (Task 2) — the serve copy's code lives in the server. PR #666, `a9e772ee`.
  - [x] **S3** `explain-w1-s3-registration` (Tasks 3, 4) — registration and the three Refresh states (cut A). PR #668
        `fec86e6f` (Task 3), PR #670 `4d2f76f8` (Task 4).
  - [x] **S4** `explain-w1-s4-hook-cases` (Task 5) — the hook's cases ship with the hook (cut D). PR #671, `4f787f39`.
  - [x] **S5** `explain-w1-s5-gate` (Tasks 6, 7) — the `--closure` subset gate in CI; the cuts' spend-log row. PR #673
        `e64790d5` (Task 6); Task 7's row was written in S7's pull request (the brief moved it there).
  - [x] **S6** `explain-w1-s6-fresh-repo` (Tasks 8, 9, 10) — rc 4, self-built fixtures, a per-project page root. PR #674,
        `6f393434`.
  - [x] **S7** `explain-w1-s7-acceptance` (Tasks 7, 11, 12) — the acceptance record
        (`docs/marketplace/wave-1-acceptance.md`), the component row (14.52 h over 37 runs, RECONSTRUCTED from
        run transcripts, not timed live, against the argued 4.75 h and 8.75 h; `docs/marketplace/spend-log.md`), the ticks.
        ⚠ Task 7's FAILS IF clause "a clock time taken from `date`" and Task 12's "graded `measured`" are **NOT MET** for wave 1 (the page grades it `reconstructed`); backlog #788 times wave 2 live. PR #676, ticked in its own pull request.
        Human step W1-H2 decided: no tier-A re-run on the stranger account (the plan runs none).
  - [x] **Wave 2, the backlog page** (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, Tasks 1–16) —
        done items 1–7 MET by `check-explain-waves.py --wave 2 --acceptance` (`docs/marketplace/wave-2-acceptance.md`,
        which names what items 8 and 9 rest on). Last build pull requests: PR #793 (Task 14), PR #795 (Task 15); the
        record and this tick are in Task 16's own pull request. Measured 2.11 times its plan price, pooled with wave 1
        (`docs/marketplace/spend-log.md`).
  - [x] **Wave 3, the features page** (plan `docs/superpowers/plans/2026-12-25-explain-plugin-wave-3-page.md`, Tasks 1–6,
        one pull request each) — accepted by `check-explain-waves.py --wave 3 --acceptance`
        (`docs/marketplace/wave-3-acceptance.md`; a person's reading of the page's own words is asked for and not yet
        given). Build pull requests: PR #805 to PR #809; the record and this tick are in Task 6's own pull request.
        Agent minutes were 0.81 (cuts) and 0.68 (component work) of the price, a lower bound
        (`docs/marketplace/spend-log.md`).
  - [x] **Wave 3, the feature-tree checkers** (plan
        `docs/superpowers/plans/2026-12-26-explain-plugin-wave-3-checkers.md`, Tasks 1–7) — accepted by a second run of
        `check-explain-waves.py --wave 3 --acceptance` at `979b6418f` (`docs/marketplace/wave-3-acceptance.md`, read by an
        agent and not by the owner). Build pull requests: PR #814 (Task 1), PR #816 (Tasks 2 and 3), PR #817 (Tasks 4 to
        6); the record and this tick are in PR #819. Agent minutes were 1.29 (cuts) and 2.37 (component
        work) of the price, a lower bound (`docs/marketplace/spend-log.md`).
  - [x] **Wave 4, the goal tree** (plan `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md`, Tasks 1 to 14):
        accepted by CI's step W4-2 on PR #834, all 37 targets MET (`docs/marketplace/wave-4-acceptance.md`, read by an
        agent and not by the owner). Build pull requests: PR #828 (Task 1), PR #830 (Task 2), PR #832 (Tasks 3 to 12),
        PR #834 (Task 13); the record and this tick are in Task 14's own pull request. Agent minutes were 1.69 of the
        plan's argued hours, by recorded run times that leave
        some work out and count about 255 minutes of sleep of the Mac (`docs/marketplace/spend-log.md`).
- [ ] **The owner's own item, unchanged:** the C5 content review of effort (1)'s 157 memory files,
      now **deliverable 11**; until it lands the corpus cannot be graded `SHIP`.
- [ ] **NOT CONVERGED. One review round is DEFERRED, by the owner's decision of 2026-10-17** —
      `check-review-recorded` is the only failing step and it is right. ⛔ **THE ESCAPE HATCH IS
      STILL DELIBERATELY NOT USED:** `NO-REVIEW:` would read as *cleared to merge*. The owner chose
      to **wait and review the settled tree once**, rather than pay for a round over code candidate 1
      was about to delete — which it did: the copy-policing half the unreviewed commits changed is
      now gone. **WORK:** one round, both halves, over the tree as it now stands.
- [ ] **Merging is the human gate.** Backlog #298 is closed, so the earlier reason not to merge is spent;
      the remaining reasons are the deferred review round above and the owner's C5 item.
- [ ] **Residue that candidate 1 could not dissolve, and the split is a fact about it** (backlog #296): M5
      dissolved with the deleted matcher, M4 partly; **M1, M6, M7 are defects in the SPEC'S CONTENT**
      and M3 is candidate 4's territory. Candidate 1 was a mechanism fix; content is row #295's pass.
## Redesign-or-accretion mechanism — backlog #320–326 — anchor `review-decides-itself` — 🔴 **NOT CONVERGED after THREE rounds; Phase 6 review done 2026-10-20; NOTHING MERGED**

Branch `decision-route-escalation`, stacked on `baseline-surveys` (PR #380, unmerged). Built at the
owner's instruction — *"try a most promising scheme and check outcomes, then re-evaluate the
mechanism; create a re-evaluation promise"* — after their three steers replaced a deterministic goal
with **a bet that corrects itself**: ACCRETE → REDESIGN → SPLIT → DEFER, no route retried, figure of
merit **rounds-to-termination** rather than accuracy.

| round | findings | what was wrong |
|---|---|---|
| r1 (both halves) | 3 B · 9 H · 10 M · 7 L | the design's **claims** — the 97% headline gained **zero** subjects |
| r2 (Codex alone) | 0 B · 2 H · 4 M · 2 L | the **fixes** for r1 |
| r3 (Claude alone) | 1 B · 7 H · 6 M · 6 L | the **fixes** for r2 — counts went UP |

⛔ **THRASHING ARMED MECHANICALLY** (`ARCHITECTURE_REVIEW — 'corpus-cannot-run' carried fix-induced
findings in r2 and r3`). Review: `docs/reviews/architecture-review-2026-10-20-decision-route-escalation.md`.
**Its verdict: the pure core is sound and converged; the world-reading boundary is not, and the
reason is structural** — 64% of the fix-round findings are in components that read the world.

- [x] **backlog #322 ✅ FIXED 2026-10-20, same day** — `tree_at` takes a defaulted `repo`; the cases now
      BUILD a git repository instead of asserting against this one. **Falsifier run:
      `control_is_green=True` in a staged tree with no `.git`**, where it was False. It also removed
      a case that could not fail and made two mutations reachable for the first time.
      ⚠ The coverage figures in the three earlier commit messages are still only as good as the
      sweep that now runs — re-stated, not retro-corrected.
- [ ] **backlog #323** the ranker's statistic **saturates at the round count** — four components tied at 3,
      and I reported the forced silence as humility in two review documents
- [ ] **backlog #324** `t1_not_fed` reads SUBJECT granularity while the mechanism reasons in UNITS: 7 units
      decided, 2 logged — the predecessor's blind spot one level down
- [ ] **backlog #325** an abstention is **inexpressible as data**, so trigger 5 has no reachable falsifier
- [x] **backlog #326 ✅ CLOSED BY backlog #322**, exactly as the review predicted — `probe7.py` stages a copy and
      mutates there, and matches the harness contract (`expect` EQUALS one red case) which the old
      probe did not
- [x] **backlog #321 ✅ CLOSED 2026-10-21 — it is a CHOICE, and the choice is option (b):** a skip is
      recordable with a REQUIRED non-empty `why_skipped`, refused when absent or whitespace. The ladder
      is unchanged and no jump route was added — forcing ACCRETE first is what produces the label
      *accrete was tried on this shape and failed*, so deviations are RECORDED, not legalised.
      Measured: guard `rc=1` (starved) → `rc=0` with the real history written; 140 → 162 cases,
      42 → 55 mutations, 55/55 killed and 55/55 ATTRIBUTED, 0 survivors
- [ ] **backlog #320** which round-header fields can a reviewer's own half know (the withdrawn relocation)

### The escalated DESIGN review (what Phase 6 actually owed) — r1 done, NOT CONVERGED

`review-method.md:178` says the escalated round is a **design review, not a defect hunt**. It ran
2026-10-20 on `docs/superpowers/plans/2026-10-20-decision-log-model-redesign.md`; record:
[`decision-log-model-redesign-r1-coordinator.md`](reviews/coordinator/decision-log-model-redesign-r1-coordinator.md).

| half | findings | |
|---|---|---|
| Codex (`gpt-6.1-sol`) | 1 B · 4 H · 3 M | NOT CONVERGED |
| Claude (independent) | 3 B · 6 H · 7 M · 1 L | NOT CONVERGED |

⭐ **The halves agreed on four defects independently**, two of which refuted the document's own
claims: that a ranker miss is inexpressible today (it is **not** — `rc=1, FAIL trigger 5`, verified
by hand), and the `10 of 57 = 18%` readability figure (the population is `baseline.json`'s
`corpus_ORIGINAL_WRONG`; really **11 of 82 = 13.4%**, or **46 of 395 = 11.6%** over the rule's own
`(subject, round)` domain).

- [x] **r1 folded** — the document is rewritten, not patched: backlog #323 **split out of the unification**
      (it ranks round documents and never touches the log, which is how its answer escaped the
      constraint and collected two Blockings); attempt/observation row kinds and a `schema >= 2`
      epoch, so the four live rows stay valid instead of returning `rc=2` for ever; the skip's lever
      on `t4` — the figure of merit — neutralised; `units_decided` dropped for the fix backlog #324 actually
      filed. All 25 findings mapped in the document's §8 fold table.
- [x] **r2 ran — Codex alone, as rounds 2+ ALTERNATE** (a concurrent pair never reviews the fixes).
      **6 High / 3 Medium, NOT CONVERGED.** Three claims re-derived by construction before acceptance,
      all three confirmed — including two errors of mine: the row-kind split **breaks `t3`** (a measured
      false FAIL, `"all 5 scored rows took route None"` over four distinct routes) and T7 named the
      **wrong module** as `component_rounds`' owner while closing the finding about naming the owner.
      Record: [`…-r2-coordinator.md`](reviews/coordinator/decision-log-model-redesign-r2-coordinator.md).
- [x] ⛔⛔ **THRASHING WATCH — IT FIRED.** `thrashing_component` returns **`'log-schema'`**, computed by
      the tool rather than read by me: two consecutive rounds of fix-induced findings there, **12 of
      r1's 19** then **4 of r2's 8**. ⟳ The r1 figure was **19**, not the 18 three artifacts of mine
      claimed — I counted prose in a slice whose subject is a machine built to stop that. r2's reviewer
      applied the design's own §5 condition unprompted and reached the same place.
- [x] ⏸️ **DECIDED 2026-10-20 — DEFER** (backlog **#327**). ⟳ **REOPENED 2026-10-25 by the owner** as *keep, simplify or retire the scheme*, after trigger 4's first verdict (no improvement: median 4 vs 4); trigger 4 is suspended to a WARN until it rules. The owner ruled *defer it, fix the signals first*.
      The ladder says **SPLIT**: `log-schema` took REDESIGN at r1, its failure observation is satisfied,
      and DEFER is the rung *after* SPLIT — §5 forbids only a third **REDESIGN**, which SPLIT is not.
      SPLIT is also the only route in this slice with positive evidence (`relocation` 5 → 0 → 0, n=1).
      ⚠ **But the argument for DEFER is not thrashing — it is return:** five review rounds plus an
      architecture review, **zero measured benefit**, and the figure of merit (rounds-to-termination)
      uncomputable because no unit has terminated. That moves the goal, so it is not mine.
      ⛔ **No third redesign is being written: r2's nine findings are FILED, not fixed.**

⛔ **AND THE REASON IS NOT THE THRASHING CONDITION — both signals this slice leaned on are BASE RATES.**
Measured 2026-10-20 over the readable corpus: `thrashing_component` arms on **8 of 12** subjects (67%),
and `converged()` is false for **12 of 12** because the corpus holds **1 clean round in 48** against a
predicate needing two consecutive (backlog #329). ⭐ **The mechanism CONSUMES those signals**, so a decision
layer over non-discriminating inputs cannot work however well it is built. The measurement layer is
the work now:

- [ ] **backlog #328** — one `corpus()` owner every reader imports, plus a guard refusing a denominator that
      does not match it. Replaces **five** live derivation sites with different filters.
- [ ] **backlog #329** — make `converged()` satisfiable: decide whether a no-findings round must be RECORDED,
      and whether `aim` needs a third value for a subject whose deliverable IS an instrument (measured:
      the two decision subjects carry the corpus's lowest instrument share, **4%** and **12%**, against
      a mean of 32%).

⤳ **DISCOVERED 2026-10-21 across r4–r6 and the architecture review — filed in the same turn, per
`dev-process.md`'s rule that a discovery living only in chat is lost at `/compact`:**

- [x] **backlog #335** — the convergence diagnostic's guarantee NARROWED to change detection after
      four designs each tried to assert what an English sentence means and each was defeated by the
      next round. Renderings pinned by independent identity cases; r6's exact attack now reddens.
- [ ] ⭐ **backlog #336** — the CLASS behind it: nothing interrogates a guard's own property claim at
      design time. `check-gate-falsifiability.py` exists for exactly this shape but its population
      is gate checklist items, not guard docstrings. Cost measured: 4 designs, 3 rounds, ~12 cases.
- [ ] **backlog #330** — diff-scoped per-manifest mutation selection (the owner's idea). Bounded by
      backlog #109: only a FULL sweep sees an orphaned anchor, so it is a fast path WITH a full
      sweep behind it, never a replacement.
- [ ] **backlog #331** — the transcript guard's remainder: a corrupt transcript still passes quiet, a
      duplicated reference predicate that already disagrees, an incomplete surface list, and a FALSE
      NEGATIVE on `AskUserQuestion` inputs — the surface the owner most reads.
- [ ] **backlog #332** — an armed `ARCHITECTURE_REVIEW` is disarmed by the next round, and nothing
      checks that anyone answered it. Measured by moving one review file in and out.
- [ ] **backlog #333** — the sweep's shards are imbalanced ~2x in wall-clock against a predicted
      1.15x, and the sweep IS the critical path: verify→`mutation-sweep-complete` is **19–23 min**
      and that context is a REQUIRED check. Balance is worth ~10 min; a larger N is not.
- [ ] **backlog #356** — TS gate weakenings still READY: npm call site (`package.json` never gets hunks),
  `process .exit`, and Node comments. Split off backlog #354 at r2; fix through a real-git world case.
- [x] **backlog #354** — `check-merge-ready` misses TypeScript gates (`process.exit(1)` -> `0` in
  `check-service-confinement.ts` prints READY). XS fix: `.ts/.js` in `GATE_CODE`, `process.exit`/`throw` in `FAIL_PATH`.
- [ ] **backlog #355** — `check-merge-ready` HOLDs a line that only GAINED arguments near a failure path (PR #400's
  `shard=shard)`). A false hold, fails closed; fix only if the replay shows it recurs.
- [x] **backlog #353** — `check-merge-ready` reads paths from git's machine format (`--name-status -z -M`), not
  patch headers — fixed on PR #399 before merge, at the owner's call. Real-git self-test covers every shape found.
- [ ] **backlog #334** — a declined escalation must pre-commit the observation that would reverse it.

⟳ **backlog #321's FOURTH occurrence — the decision that ends the slice — IS NOW RECORDED (2026-10-21).**
The deferral is written as the two rows the evidence supports: `redesign` (skipping `accrete`, which
`review-method.md:178` had closed BY RULE — so that label is explicitly NOT evidence of accrete's
futility) then `defer` (skipping `split`, because the measured cause is one level down in backlog #328 and backlog #329).
- [x] ⭐ **backlog #321 blocked the escalation decision itself — THIRD independent occurrence — CLOSED.**
      `["redesign"]` is a ladder prefix again once the skipped rung is named, so the mechanism can now
      record the route the mechanism prescribes for it. ⛔ Trigger 1 was fed with the TRUTH, not with a
      fabricated `accrete` and not with `continue-on-error` — both were explicitly refused.
- [ ] 🟠 **backlog #337 — found by writing that row, within the half hour; INSTANCE FIXED at r7, CLASS
      STILL OPEN:** `outcome: "stopped"` cannot distinguish a stream that stopped because the defect was
      REPAIRED from one that stopped because the work was DEFERRED. ⟳ r7 Codex measured the symptom as
      worse than filed — it does not merely flatter, it **turns a FIRING trigger QUIET by displacing a
      subject out of t4's last-five window** (`[4,4,4,1,1]` median 4 → `[4,4,1,1,2]` median 2). Fixed
      for the retroactive case: provenance is a FIELD now and t3/t4/t7 read `prospective()` only. ⛔ Still
      open for a FUTURE PROSPECTIVE defer row, which the reviewer named explicitly — that is a real bet
      whose termination is still indistinguishable from a repair.
- [x] ⭐⭐ **r7 BOTH HALVES FOLDED. The CLAUDE half found 13 (2 Blocking, 3 High, 5 Medium, 3 Low)
      and ZERO overlapped with Codex's four — the non-redundancy this project measured in 2026-09-13
      is holding at 17 findings and 0 overlap across one round.** ⛔ **B1 corrected the branch's own
      headline.** `1c5376e2` said *"trigger 1 goes green by being FED, not patched"*; measured, t1 is
      silent over all 6 rows and FIRES over the 4 prospective ones — so after the fold the claim read
      *fed with rows that are not bets*. My written defence ("coverage, not timely use, a different
      complaint") was only sound if some trigger owned timely use, and the reviewer enumerated all
      seven and none did: the only detector of non-use was satisfiable by backfill. `t8_hindsight_only`
      now WARNS by name (WARN, not FAIL — a prospective row for finished work is unsatisfiable, and a
      gate red from birth gets switched off, backlog #56). ⛔ **B2: two mutations survived 179/179
      against the fold's own t7 message**, one restoring Codex M2 verbatim (`13 ranker predictions`
      over 10), because every t7 fixture had `len(rows) == len(sample)` at the message site — the
      "passes at ANY N" defect the fold itself had just named, recurring in its replacement. Also
      fixed: hindsight after a real bet CLOSED a unit's ladder irreversibly (H3 door c, which my
      caveat had not named), t5/t7 shipped TWO eligibility rules under a "one rule, one place" claim
      (M6, now one `is_prediction`), the summary line a human reads was un-split (M7), the 74% bound
      was quoted at floors it is false for (M8), and the docstring asserted hindsight labels *cannot*
      be scored while the schema now accepts them (M9). 179 → 201 cases, 64 → 80 mutations,
      **80/80 killed and 80/80 ATTRIBUTED**, 0 survivors. ⟳ (r8 Claude M2: an earlier correction of
      a stale count was applied to THIS bullet, which describes r7 — making a different number wrong.
      r8's own figures are in its bullet above.)
- [x] ⭐ **r8 (Codex) — 3 Medium, 1 Low, NO Blocking and NO High: the first round that did not find
      a Blocking since r3, which is what convergence looks like rather than being asserted.** All four
      folded, and two were about my own discipline rather than the code's difficulty. **M1: both new
      WARNs could be disconnected while 201/201 stayed GREEN** — I added two triggers and wire-tested
      neither, in a file that carries the comment *"THE CASE THAT WOULD HAVE CAUGHT THE INERT WIRING,
      AND DID NOT EXIST"*. Now two `main()`-driven cases assert each verdict REACHES the CLI, and both
      call-site severs are killed by name. **M2: t9 duplicated t4's window, and deleting t9's recency
      rule left BOTH triggers silent on a deferral-composed window with the suite green** — the
      two-guard silence hazard r7 had warned about. Fixed STRUCTURALLY, not with another guard: one
      `termination_window` producer with two readers, so severing the single recency rule moves t4 and
      t9 TOGETHER and no window exists where both are quiet. **M3: one of my seven r7 re-points
      measured a DIFFERENT decision than its name claims** — `[-5:]`→`[:5]` is first-five-vs-last-five,
      not first-insertion-vs-latest-occurrence — which is exactly the failure I had asked the reviewer
      to look for in my own work. Re-pointed to the pop rule; the `[:5]` off-by-end kept as its own
      entry. **L4: the published records said 200 cases where the suite said 201** (the commit message
      was right); corrected to the final 203. One entry was RETIRED WITH ITS SUBJECT — t9's duplicate
      retroactive filter, removed by M2's fix rather than orphaned. 201 → 203 cases, 80 → 82 mutations,
      **82/82 killed and 82/82 ATTRIBUTED**, 0 survivors. ⭐ **REAL CI IS GREEN on `e72ccc2b`** —
      `schema-gates: pass`, `verify: pass`; the earlier schema-gates red was a transient registry
      `Data limit exceeded` (CANNOT RUN, rc=2), cleared by one re-run, and it had broken at `ea005a3e`
      — one commit BEFORE this work, which the inherited handoff had read as a pass.
- [x] ⭐ **r7 Codex half folded — one cause, three doors, and a prose disclaimer was none of them.** The two
      retroactive rows entered the population of every trigger that treats a SCORED row as a bet placed
      in advance: t3 fired → quiet, t4 fired → quiet, t7 quoted an accuracy bound over a sample of 10
      when 8 predictions existed. Fix: `retroactive` is a type-checked field, `prospective()` owns the
      filter, and t7's population became ranker PREDICTIONS — `t5`'s own rule, which it had failed to
      borrow. Also fixed: a malformed `routes_tried` crashed the validator instead of being named, and
      `"!!!"` / a zero-width space passed as a reason (`strip()` does not remove U+200B). 162 → 179
      cases, 55 → 64 mutations, **64/64 killed and 64/64 ATTRIBUTED**, 0 survivors.
- [ ] 🔴 **backlog #341 — a SQUASH MERGE re-dates every file it carries, so `check-decision-scheme`'s
      starvation trigger armed retroactively on `memory-index-budget`, whose three rounds predate the
      mechanism.** Measured both sides: that review doc reads 2026-10-19 on the branch and 2026-10-21
      on master. ⛔ `check-decision-scheme` is rc=1 on unmodified `origin/master` (clean worktree), so
      `verify` is red for every PR cut from it. ⛔ Do NOT feed the trigger to clear it.
- [ ] 🟠 **backlog #340 — a REQUIRED check is gated on an anonymous public-registry pull with a data
      cap, hit 3× in 90 minutes** (`ea005a3e`, `afe3b7cd`, `70e4ead3`): `start-schema-db.sh` exits
      2 = CANNOT RUN on *"error from registry: Data limit exceeded"*. The script's refusal to fail
      open is CORRECT; the dependency is the fragility. ⟳ I first called it transient and declined to
      file it after one re-run cleared it — the third occurrence refuted that within the hour.
- [ ] 🟠 **backlog #339 — three rules make every alternating round structurally red**, and the only
      escape the gate offers is one `plugins.md` forbids. I hit it, put a required check red, and
      renumbered around it; nothing writes the resolution down.
- [ ] 🟡 **backlog #338 — a declared skip does not record WHY the rung was unavailable**, so the
      rule-imposed skip (`review-method.md:178` closed `accrete`) and a judgement-imposed one are the
      same datum — while the stated purpose of recording skips is to be training data. Deliberately NOT
      built yet: r7 found no training consumer, so a field for it would be speculative.

⚠ **Mutation coverage of the two subjects backlog #322 unblocked: 62/62 killed, 62 attributed, 0 survivors**
(`43`+`19`, matching `EXPECTED_MUTATIONS` in both directions), measured by the harness over a pruned
`HARNESS_TREE` copy in 57s. ⛔ The full 1,625 sweep is **CI's, at the PR** — a local full run was
started and abandoned at 413/1,625, re-opening a question the prior session had already closed by
delegation.

⭐ **THE ONE POSITIVE DATUM, and it is the mechanism's own:** `relocation` went **5 → 0 → 0** after
the ladder emitted SPLIT. It is the only component to go quiet, and the only one whose route the
ladder chose rather than a patch. ⚠ n = 1, and "quiet because removed" is weaker than "quiet because
right".

⚠ **Measured benefit remains ZERO.** Four log rows, two scored, no outcome observed for any unit.
Everything claimed is about construction. ⛔ **Merging is the owner's gate and nothing here is
merge-ready**: r1/r2/r3 all NOT CONVERGED and backlog #322 must land before any coverage claim is evidence.

## CI capacity gate — backlog #811 — anchor `dev-speed` — 🟢 S1 and S1b DONE

Plan `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md`.

- [x] **S1 — the capacity gate** (Tasks 1–9): `scripts/ci-capacity.py` + `.claude/hooks/ci-capacity.sh` refuse a heavy CI run past the limit; `check-stalled-work.py` reports OVER-CAPACITY; backlog #811's interim FRONT-PR rule replaced. Live check (Task 9 Step 7) is recorded in the S1 PR's merge note.
- [x] **S1b — GitHub's concurrency group behind the gate** (Tasks 10–13).
  - S1b-2 (Task 12) merged 2026-12-08 in PR #723: the shared `ci-heavy` group in `ci.yml` (`cancel-in-progress: false`) and the cancelled-run OVER-CAPACITY line. Task 13's checks on GitHub are recorded in the plan; one of them, a `batch/` push beside a pull request's run, has NOT been observed.

## Comprehensibility suite — backlog #384 — anchor `comprehensibility-suite` — 🟡 THE PLAN'S FOUR SLICES BUILT 2026-12-10; backlog #384 stays open

Plan `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md`, spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`. What is left is listed in backlog #384's Status.

- [x] **S1 — names and notes** (Tasks 1–3) and **S2 — NEEDS YOU in two groups** (Tasks 4–6, backlog #473): PR #729, `cb37d4c7`.
- [x] **S3 — page types** (Tasks 7–10): the registry, the composer's type and default name, a walkthrough's approval state. PR #731.
- [x] **S4 — the page-type gate** (Tasks 11–13, backlog #479): `scripts/check-page-types.py`, its CI steps, and the architecture review's *read the pages* items. Branch `comp-suite-s4-gate`, ticked in the slice's own pull request.
- [x] **Backlog #475 — an explainer declares its subject, and its home page links back** (plan `docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md`): S1 PR #745, S2 PR #748, S3 PR #749 (the gate in `scripts/check-page-types.py`).

## Sequence & status
**M1 → M2 → M3**, Parking Lot after. Within M1: 1.2 + 1.3 can proceed in parallel with 1.1; 1.4 needs all
three. **M2 Sync is COMPLETE (PR #23 + #24, 2026-07-19).** **M1.1 is now DONE (2026-07-19).**
Current: **M1 IS COMPLETE — the app is LIVE and every first-class path has been exercised against
real infra.** 1.1 ✅ 1.2 ✅ 1.3 ✅ (2026-07-21), 1.4 core ✅ (2026-07-22, PR #32), **1.4 finish-up ✅
(2026-08-11)** — all of A1–A3 and B1–B5 closed; see
[`docs/m1.4-finishup-checklist.md`](m1.4-finishup-checklist.md) for the evidence and the release each
item was verified against.

**Next: M3 Acceptance** (browser-level Playwright e2e against the deployed URL). M2 Sync completed
2026-07-19.

### ▶ NEXT ACTIONS (**refreshed 2026-08-13** — read this first on a fresh session)

**Reconcile this block against `git log` AND against live infrastructure every time.** The
2026-07-30 version of it was stale within days, and the entries below it still are — treat the
numbered engineering list as a *candidate pool*, not a current plan, and check each against
`git log` before picking one up. **Also read the running system**, not just the repo: on 2026-08-11
this file claimed prod was at migration `0021` when it was at `0022`, which is how `0023` came to sit
unapplied for eight days while every document read "merged, done".

> ### ⭐⭐ CURRENT GOAL — named by the owner 2026-10-14, mapping confirmed 2026-10-15. THREE PROGRAMMES.
>
> ⛔ **This supersedes the 2026-09-06 block below, which is KEPT and relabelled rather than deleted.**
> The two are not rival answers to one question — they are at **different altitudes**. The September
> block named three `docs/backlog.md` ROWS; these are three PROGRAMMES, each covering several
> anchors. The September rows remain legitimate work; they are no longer the answer to *"what is the
> current goal?"*. ⚠ **Measured 2026-10-15: that block had stood as "CURRENT" for five weeks while
> naming work nobody was doing** — which is the exact staleness the paragraph above this one warns
> about, reproduced by this file about itself.
>
> | # | the owner's name | anchors | deliverable | state, measured 2026-10-15 |
> |---|---|---|---|---|
> | **1** | overall comprehensibility suite | `status-visibility`, `explanation-on-demand`, `feature-map` | **D2** | pages built and generating. ⚠ The suite is **not yet registered** as a deliverable — see below |
> | **2** | development speed enhancement | `review-decides-itself` (ADR-0014) | **D2** | §6+§7 ADOPTED 2026-09-24; **Q0 DESIGNED IN FORM, NOT BUILT** — one of the three items `check-roadmap-consistency` still reports open (A6, D2, Q0) |
> | **3** | youtube-playlist-summaries-cloud | `cloud-publishing`, `cloud-sync`, `share-and-download`, `serve-money-guard`, `serve-path-bounding`, `stable-blob-addressing` (⏸ parked), `cloud-blob-key-encoding`, `corrections-in-cloud`, `prod-smoke` | **D1** | M1+M2+M3 closed. Live: **Fly v11, deployed 2026-10-15**; prod schema **`0027`**. ⟳ **This cell said `v10, 2026-08-24` and was contradicted by this file's own release log within four hours of being written** — see the v11 record below. The deploy it describes is what fixed the condition it reported: 0 of 213 commits in the preceding 52 days had touched product code alone, and v11 shipped the three worker/lease commits that had been merged and unreleased since 2026-09-18 |
>
> **All registered anchors are accounted for by these three, with none left over** (13 when this was written; **14** after `harness-ships-elsewhere` was allocated 2026-10-15 — it belongs to goals 1 and 2, both D2) —
> so there is no fourth goal hiding, and nothing in the anchor registry (now the nodes of `docs/features.md`, ADR-0016) was unclaimed by a programme.
>
> ⭐ **D1 and D2 are the project's two DELIVERABLES, stated by the owner 2026-08-11 and not derivable
> from this file or the code** — D1 the product, D2 a battle-tested harness and reproducible
> framework for new projects, indexed by [`portable-practices.md`](portable-practices.md). Every D2
> entry must pass two filters: **measured**, and **project-independent**. Most of this project's best
> lessons fail the second, and that is the correct outcome — do not dilute that file to make this
> table look tidier. Memory: `project-has-two-deliverables.md`.
>
> **Why goal 1 is D2 and not D1**, since it is the only one that was genuinely open: the suite makes
> *this* project legible, which reads like product overhead — but D2's own rule is *what travels is
> the QUESTION a tool asks, never the tool*, and the question *"how does someone returning see state
> without reading a transcript?"* holds with no Supabase, no Gemini and no Fly. The tools mostly fail
> the project-independence filter; the questions do not.
>
> ⛔ **THE GOAL CHANGE AT THE BOTTOM OF THIS BLOCK'S PREDECESSOR IS NOW SPENT, AND ITS REGISTRATION
> IS OWED.** The 2026-09-06 block closes by putting *"declaring the comprehensibility suite a project
> deliverable"* deliberately out of scope, as *"a goal change, whose home is"* the anchor registry (⟳ 2026-11-24: now a node of `docs/features.md`, ADR-0016). The
> owner has now made that change. ⚠ **It is NOT discharged by this table**: the registry held
> names that had each to be claimed by a document (`check-anchors` R4 — *"claimed by no document — use
> it or remove it"*), so the registration needs a claiming document and cannot be a one-line edit.
> Tracked as **`docs/backlog.md` row 290**.

> ### ⟳ 2026-10-19 — PROGRAMME 2 (`review-decides-itself`): the Phase 6 review on PR #378 ran, and its sharpest finding is about this programme rather than about the chrome
>
> **Convened** on `chrome-bar-reachable` at `271818c9`; written up in
> `docs/reviews/architecture-review-2026-10-19-chrome-reachability-instrument.md`. Verdict: **route
> (b) SPLIT** per `docs/backlog.md` row 136's taxonomy — the delivered feature ships, the instrument
> becomes its own designed slice (**new row 304**, with **row 305** as the cheap partial remedy).
>
> ⛔ **WHY IT LANDS ON THIS PROGRAMME.** ADR-0014's goal is *"a review loop decides its own next step
> — run, stop, or escalate — from recorded evidence rather than recall, and reaches the human only
> for decisions that are genuinely theirs."* **Both halves of that were violated on one branch.** The
> thrashing stop condition was declared met at **round 3** (10-18 15:50); rounds 4-8 were folded
> anyway, to a tip dated 10-19 12:03 — **five rounds, 20 hours** — because two coordinator notes
> blocked convening on *"`dev-process.md` makes it the owner's call"*. Measured: `grep -ci "owner's
> call"` is **0** across all five process documents, and the phases table marks its human gates where
> it has them (Phase 1 *user approval*, Phase 5 *Merging is a human gate*) while **Phase 6's gate
> cell marks none**.
>
> ⛔⟳ **I FIRST RECORDED THIS AS `docs/backlog.md` ROW 184's FALSIFIER FIRING. THE REVIEW'S CLAUDE
> HALF REFUTED THAT (H5) AND IS RIGHT; IT IS NOW ROW 306.** The card could not have answered at all:
> **0 of 15** of the branch's round documents carry the header `docs/round-header-template.md:3`
> calls mandatory (against **77** compliant elsewhere), so `check-review-decision.py` exits
> **rc=2, CANNOT RUN** with its own suite at 61/61. A cannot-run is a third outcome, and the two
> defects have **opposite remedies** — row 184's work item is *build a caller*, and a caller here
> returns rc=2.
>
> ⭐ **So the causal chain is longer than "it deferred to an authority that does not exist":** the
> counters the decision procedure needs were never recorded → the only instrument that reads them
> cannot run → the arming call had to be made from recall → it was, five times, and was then
> attributed to a gate no document contains. The repo had already bought this lesson —
> `round-header-template.md:5-8`, *"On PR #302 nobody kept either, which is why four rounds ran
> where two were owed."* Skipping the header in all 15 documents reproduced it as five rounds where
> **zero** were owed. The backfill is minutes and is row 306's whole content.
>
> ⚠ **AND A NOTE AGAINST READING COUNTS**, which this programme keeps relearning: the branch's
> fix-created-round tally was published as **eight**, corrected to **seven** (`c293e31b`), and is
> actually **six** — while the arming condition (*two consecutive, one component*) was unambiguous
> from round 3 onward. `docs/dev-process.md:118` already says *"a count was the wrong repair for
> it"*; the remedy is to stop publishing the count, not to correct it a third time.

> ### ⛔ SUPERSEDED 2026-10-15 by the block above — CURRENT GOAL as set by the user 2026-09-06. Three items, no ordering between them.
>
> **Everything else in this block remains a candidate pool. These three are the plan.** They are
> also tracked in the session task list as `GOAL 1/3`–`GOAL 3/3` — *that is Claude Code's own
> in-session to-do list, not GitHub issues and not `docs/backlog.md` rows*. The task entries carry
> the measurements; this block carries the shape, because the task list does not survive `/compact`
> and this file does.
>
> ⚠ **THERE IS ALSO A HARNESS-LEVEL `/goal`, AND THIS FILE — NOT IT — IS THE RECORD.** Claude Code
> ships a built-in `/goal` slash command (**verified 2026-09-06: `claude --version` → 2.1.221**; it
> is compiled into the CLI, so it appears in neither `.claude/commands/` nor the plugin skill list,
> and an assistant that searches only those two will wrongly report it absent — that mistake was made
> here first). **Its state is session-scoped and leaves no trace in the repo** — nothing under
> `~/.claude/` or `.claude/` exposes an active goal, checked the same day. So it cannot answer
> *"what is the current goal"* for anyone who was not in that session, which is exactly the question
> this block exists to answer. **If a harness goal is set, it restates this block; it never competes
> with it.** Recorded because the paragraph above rejects a second answer to *what's next* — and
> would have shipped silently omitting a third.
>
> **1 — `docs/backlog.md` row 78, half (2): decide CLOSE vs fix.** Half (1) shipped in PR #201.
> Half (2) is *"the entry gate runs only on `pull_request`"*, and the row's own 2026-09-06 re-read
> already demoted it to a CI-timing preference. **Measured 2026-09-06:** `.github/workflows/ci.yml`
> triggers on **both** `pull_request` and `push: branches:[master]`, and **exactly one** step in the
> workflow is `pull_request`-gated — the dashboard entry ratchet — because that step feeds the script
> `--base "origin/$GITHUB_BASE_REF"` and a `--pr-body-file` built from `github.event.pull_request.body`,
> neither of which exists on a push. ⚠ **Do not upgrade that into "the gate cannot run on push":**
> `check-dashboard-entry.py` defaults `--base` to `origin/master` and `--pr-body-file` to `None`, so
> on a push to master it *would* execute — against an empty diff, and return the exempt
> short-circuit. **Vacuous, not impossible.** The deliverable is a verdict with evidence, and
> **closing the row is the user's step.**
>
> **2 — Pay down the 21 unpaid mutation manifests (the R4 debt).** **Measured 2026-09-06:**
> `scripts/check-ratchet-contract.py` reports *21 violation(s) … of which 21 are R4 manifest debt,
> baseline 21 — at baseline, not growing*; 10 manifests exist in `scripts/mutations/`. ⛔ The gate is
> an **exact match, not a ceiling** (`MANIFEST_BASELINE`, compared with `!=`), so paying one down
> **fails CI until the constant drops in the same commit** — deliberately, because that is what stops
> paid-down debt being silently re-accrued. One guard per PR. A written `NO-MUTATIONS: <why>` is a
> legitimate alternative to a manifest, so **not all 21 are necessarily owed code** — decide per guard.
>
> **3 — `docs/backlog.md` row 89: should observability pages be BUILT outside the main context?**
> **Now unblocked** — the row's stated dependency was backlog row 88, which merged as PR #224
> (squash `65cd509e`, verified 2026-09-06). Two things make it startable only now: that merge, and
> the Agent tool being available again — **every open question in the row is about forking agents**,
> so a spec written without it would rest on argument rather than measurement. ⚠ **The thesis holds
> for the four agent-authored pages only.** The four hook-regenerated ones already cost zero context;
> proposing to fork them is a category error. ⚠ **Two items in that row are the user's call and are
> deliberately NOT part of this goal:** declaring the comprehensibility suite a project deliverable
> (a goal change, whose home is a node of `docs/features.md`), and marketplace publication (outward-facing and
> irreversible).
>
> ✅ **DONE 2026-09-08 — all five tasks run; results in the spec's §8.** T0 discharged (first
> Group-A fragment ever written). T3 shipped the fork/parent split once and it **caught a defect the
> fork could not see** — light-theme body contrast at **1.03:1**, fixed and re-measured at **8.69:1**
> worst case. T4 needed **two attempts**: the first was **vacuous** (the page write missed the review
> window by 87 seconds) and is recorded as such rather than as a pass. The second arranged the overlap
> and confirmed §5 — ⚠ **for one mechanism only.** The falsifier *cannot fire*: the detector's
> watched set is `dirname(--out)` plus `docs/reviews` and its snapshot is non-recursive, so a writer
> confined to `~/explainers/` never appears there. CPU and a shared Postgres remain unmeasured.
> **Four findings filed as backlog #102–#105**; a fifth (recompose is not idempotent) is awaiting a
> file/don't-file verdict.

**⭐ 2026-08-13 — M3.1-A LANDED, and M3 now waits on a decision rather than on work.**
- **PR #98 merged (`8ba3183`): the browser-level cloud e2e runs unattended against a LOCAL stack,
  7 rungs, and MEASURES that it spent nothing** rather than asserting it. Five dual review rounds.
  Two Blockings: the money guard could not see a setup-project failure (a project whose dependency
  fails is never scheduled, so its `afterAll` never exists), and the pre-seeded magazine envelope
  could never be accepted as fresh — `sourceSections: ['2. Encoder']` against the parser's
  `['Encoder']` — so **the suite had been paying Gemini on every render while three comments said it
  did not**. A third defect, found by neither reviewer: `readLedger` ignored its query `error`, so an
  unreadable ledger compared 0 == 0 and the guard reported success having read nothing.
- **Backlog #43 closed** (rung 4 un-skipped, renders free). **#44 filed** (the main pane is never
  mounted by any rung). **#45 filed** (round-5 residue — PR #99).
- ⭐ **M3 IS CLOSED (user decision, 2026-08-13): it closes on A.** 3.1 is ticked and the
  "M3 done =" sentence is **amended, not quietly satisfied** — it used to require 3.1 and 3.2 against
  *the same deployed release*, and they are not: 3.2 is manual against v6, 3.1 is automated against a
  local stack. The gap that leaves — **no automated journey runs against production** — is named in
  both places and carried by backlog **#41** as a follow-on, not a gate. The alternative was leaving
  M3 open forever on a requirement nothing could satisfy: `/dev-login` is 404 in prod by design and
  OAuth cannot be driven by Playwright.
- **`check-gate-falsifiability.py` baseline is now 0**, lowered because 3.1 completed — not because
  anyone wrote a clause. Any new unfalsifiable gate now fails immediately, with no slack.

**Current state (2026-08-12, still accurate except where the block above supersedes it):**
- **`master` is clean** — tsc clean, **2937 unit / 280 suites** green, plus **522 integration**
  (519 passed + 3 skipped, measured 2026-08-17 against a live local stack; integration does not run
  in CI and is therefore NOT verified by the check below — treat it as a dated note, not a live
  number). **The unit counts above are verified on every CI run** by `scripts/check-test-counts.py`,
  which compares them against jest's own `--json` output and fails when they drift. They are stated
  at all so a fresh session knows the size of the safety net; before the check existed this line
  said 2690 while the suite ran 2703, and nothing noticed.
  > ⚠ **The check is fail-closed on an ABSENT results file, but has no FRESHNESS bound — measured
  > 2026-08-17.** Locally it exited **0** on this very drift, because a `jest-results.json` left at
  > the repo root from **2026-08-13** reported the same 2,703/267 the roadmap claimed. A stale
  > snapshot and a stale document agreed, and the gate read them as consistent. CI caught it only
  > because CI has no leftover file and regenerates one every run. **Run it as CI does —
  > `npm test -- --ci --json --outputFile=jest-results.json` first — or you are checking a memory.**
  *For "what is `master` right now?" run `git log -1`.* ⚠ **This block used to answer that itself,
  with a `master = the merge of PR #N` field. It is DELETED (2026-08-12) rather than enforced, and
  the reason is worth keeping.** It was wrong four distinct ways in a short life: it held a raw SHA
  (false the moment it was written); PR #81 replaced the SHA with a number and wrote **#80**, the
  previous one; PR #91 did not touch it at all, so `master` CI went red on merge; and PR #93 repeated
  that omission **within the hour, in the PR that added the warning against it.** Three of the four
  were omissions or copy-forwards — the failure mode prose cannot defend, because a paragraph cannot
  refuse to be skipped the way a required parameter can. The field was also *derived*: `git log`
  always knew the answer. Deleting a hand-maintained cache of a computable value beat building a
  second mechanism to police it, which is the same reasoning that already retired this field's
  sibling, the PR range.
- **Deployed: release v8, 2026-08-24 21:18Z** (`fly status`: web `28654674b19d78` and worker `7811d65df64328` BOTH on version 8, both started; `GET /` → 307, the expected auth redirect). Shipped backlog **#23 slice A — corrections in the cloud** (PRs #134 + #135) from master `a4f906a`. Migration **`0026` applied to prod first**, then `check-anon-exposure.py` re-run against prod (exit 0, `subject: PRODUCTION`), and the prod catalog read directly: `record_correction_spend` exists, `anon` EXECUTE **false**, `authenticated` **true**, `correction_spend` present, `ceiling=12 N=8`. That order is load-bearing — a prod anon check *before* the migration reads a catalog without the function in it and passes about nothing. **Step 3b ran and is GREEN — `npm run test:e2e:prod`, 6/6, VERIFIED AGAINST: release v8** (`session=live`, anchor `wr4nCMUy1dk` in "Business", ledger `audit 2, 2298¢` identical at both ends, so the run spent nothing). ⚠ **The gate was owed for ~40 minutes after the deploy** — the deploy step reported `exit 0` and the release was recorded here on `fly status` + `GET / → 307` alone, which is exactly the "deployment wrong while the code is right" hole Step 3b exists to cover. ⚠ **What 6/6 does NOT cover: the thing v8 shipped.** The smoke is read-only by construction (check 6 fails the run if the ledger moves), and a correction is a paid write — so *no* automated check has exercised the correction path against production. That is a live-verification gap on slice A, not a passed test.
- ⭐ **Deployed: release v9, 2026-08-24 22:48Z — and slice A is now VERIFIED LIVE, which is how both of its defects were found.** `fly status`: web `28654674b19d78` and worker `7811d65df64328` both on version 9, both started. Step 3b **6/6 green, VERIFIED AGAINST: release v9** (anchor `E3U-AquW5hs`, ledger `audit 2, 2298¢` at both ends). Ships PR #138 from master `bf1ce76`. No migration — prod stays at `0026`.
  - **v8 shipped a feature that failed about three times in four and charged for every attempt.** Gemini wraps the returned document in a code fence (5 of 8 sampled rolls plain ```` ``` ````, 1 ```` ```markdown ````, 2 bare), so `assertStructurePreserved` rejected it on `missing-frontmatter` and discarded the paid correction — **HTTP 500 on the first real press.** The correction itself was right in **8 rolls of 8**; only the packaging was wrong. Fixed by unwrapping a whole-response fence at the transport seam. Re-measured with the fix: **0 of 6 rejected**.
  - **The live press then SUCCEEDED and is measured, not asserted:** `Codeex` → `Codex` in the served document, `correction_spend` = 1 row (`calls=1, cents=1`, inside `ceiling=12 N=8`), `mdCorrectionsHash` stamped, `mdGeneratedAt` moved, spend ledger `2298¢ → 2299¢`. The UI closed the panel — the *applied* branch of the §6 outcome discriminator.
  - ⚠ **AND the same press corrupted a `▶` URL — `www.youtube.com/watch` → `www.youtube.com=watch` — which the validator ACCEPTED.** It compared `startSec`/`endSec`, both parsed *out of* the line and both unchanged, while the href beside them changed. Backlog #23 specifies these tuples as **byte-identical**, so the guard was weaker than its own spec. Fix in **PR #139** (not yet merged). ⚠ **One production document carries that broken link and the correction path cannot repair it** — the tightened guard is symmetric and refuses `▶` changes in both directions.
  - **Neither defect was reachable by the test suite**, and that is the durable lesson: every test mocks `lib/gemini.ts`, and a fixture writer writes the bare, uncorrupted document. 2,808 green tests, five spec rounds and 25/25 mutations asserted the contract we *imagined*. **A mocked external boundary is an assumption, not a test of it.** ⟳ **The three residual findings are triaged and filed (2026-08-24):** **#62** 🟠 and **#63** 🟡; a third was **WITHDRAWN** on re-reading — the ordering it flagged is fail-safe, because `mdCorrectionsHash` (not `corrections`) carries the claim and its one consumer, `reconcile-class-a.ts:8`, reads a failed press as corrections-stale. Verdict page: `~/explainers/2026-08-24-findings-slice-a-file-or-not.html`.
- ⭐ **Deployed: release v10, 2026-08-24 23:01Z. Step 3b 6/6, VERIFIED AGAINST: release v10.** Ships PR #139 (the `▶` byte comparison) from master `43e9fb6`. No migration; prod stays at `0026`. Web `28654674b19d78` and worker `7811d65df64328` both on version 10.
- ⭐⭐ **Deployed: release v11, 2026-10-15 18:39Z — the first product deploy in 52 days. Step 3b 6/6, VERIFIED AGAINST: release v11.** Ships from master `fa202473`. `fly status`: web `28654674b19d78` and worker `8654504a454428` **both on version 11**. No migration; prod stays at `0027`. Ledger read `audit 2, 2299¢` at both ends of the smoke, so the run spent nothing.
  **What it ships, and what it deliberately does not.** Three product commits that had been merged and unreleased since 2026-09-18/19: `35cf44c6` (the lease sweep ran at the claim-poll rate and bought nothing for it), `a37a14c1` (the sweep rule collapsed from four copies to one) and `e693f36a` (wake-on-visit). ⛔ **`e693f36a` ships INERT** — waking requires the six commands in [`deploy.md`](deploy.md) § Step 5, which create the separate `yps-worker` app, and **`yps-worker` does not exist**. Deploying it did not start that migration and must not be read as having done so.
  ⚠ **A CONTROL RAN FIRST, and that is why a red afterwards would have meant something.** Step 3b was run against **v10 before the deploy** — 6/6, `session=live` — so a failure after the deploy could not be confused with an expired Google session, which is recoverable only by a human signing in by hand (`npm run prod:session` does not work; `deploy.md` § Step 3b records why).
  ⛔ **Step 3's `fly scale count web=1 worker=1` was deliberately NOT run.** That line predates the cost work and pins an always-on worker, which would revert the saving this release exists to deliver.
  ✅ **Backlog #141's falsifier RAN, and passed, at the only moment it is answerable.** Its stated form: *"`fly.toml` says 0 AND the live config still reports 0 after the next deploy."* Measured immediately after: `fly.toml` `min_machines_running = 0`, and `fly config show` reports `min_machines_running = 0`, `auto_stop_machines = suspend`. The silent revert did not happen — because the fix was already on master, not because the trap was absent.
  ⚠ **One behaviour change arrived with the ordinary deploy, as `e693f36a` predicted:** the `kill_signal`/`kill_timeout` relocation. Previously those keys parsed into `[http_service]` and were never app settings; the live config now reports **`kill_signal = SIGTERM`, `kill_timeout = 2m0s`**, where Fly's defaults are `SIGINT`/5s. Both process groups moved. Recorded as checked-benign in both consumers at merge time; it is now **live and verified**, and it is the kind of change that only shows itself under a restart mid-job.
  - **The corrupted document is REPAIRED, and the repair is verified through the app, not at the storage layer.** Served markdown now holds `www.youtube.com/watch`, zero `youtube.com=` occurrences, the `Codex` correction intact, and its `##` + `▶` lines **byte-identical to the pre-correction original** — the whole-document diff against that original is now exactly the correction plus the regenerated quick-view callout, which is what a correction is supposed to be.
  - **HOW, and why not the obvious way.** The correction path cannot repair a `▶` line (PR #139's guard is symmetric), and a re-summarize costs ~115¢ and would drop the correction (defect (a) — the worker is `#60`). So: a narrow single-substring storage write, run **inside the Fly machine over `flyctl ssh`**, because that is where `SUPABASE_SERVICE_ROLE_KEY` already lives — the prod write credential was never copied to a developer machine. Dry-run first; refused unless the corruption appeared exactly once AND the pre-write bytes hashed to the `sha256` measured through the app AND the repair was a pure substitution of equal length.
  - ⚠ **TWO NEAR-MISSES WORTH MORE THAN THE FIX.** *(1)* The first attempt ran against `.env.local`, whose `NEXT_PUBLIC_SUPABASE_URL` is `http://127.0.0.1:54321` — **the LOCAL stack, not prod.** It wrote nothing, because the script *discovers* the object by listing and refuses on "found 0"; a version that rebuilt `owner/playlist_key/file` from knowledge would have written into the wrong project and reported success. ADR-0009's "the seam owns the mapping" paid for itself outside the code it was written for. *(2)* The write's own read-back **failed** and the script refused — but the write had in fact succeeded; the immediate re-read hit a stale CDN copy (`cf-cache-status: HIT`). A cache-busted re-read proved the object held the repaired `sha256`. **A read-back that can be answered by a cache is not a read-back**; the refusal was still the right behaviour, because it left the state ambiguous rather than claiming success.
  *(Previous: v8, 2026-08-24 21:18Z — see the entry above.)*
  encoder and everything else on `master` at `324ec77`. Prod schema was checked against
  `supabase/migrations/*.sql` first — 25 migrations, identical, and this change needed none.
  **Verified live, not merely released:** the original failing Korean-titled video re-ingests,
  serves, and its physical key now carries the encoder's `=h` marker. See the #36 block below.
  *(Previous: v6, 2026-08-11 15:47Z. The historical "VERIFIED AGAINST: release v6" ticks elsewhere in
  this file are about v6 and stay that way — a tick records what it was verified against.)*
  ⚠ **Re-check this line whenever `master` moves.** No PR range is listed here on purpose: it needs re-editing on
  every merge, which is the same defect as the SHA. Read `git log` and `fly status`, not this line.
- **Prod schema == master, verified by enumeration 2026-08-12: 25 applied, `0001` … `0025`, and the
  set diffed against `supabase/migrations/*.sql` is IDENTICAL** — no missing migration, no extra.
  Latest three: `0025 settle_is_observable`, `0024 lease_covers_serve`,
  `0023 claim_video_slot_desired_serial`. `guardrail_config.daily_cap_cents = 5000` (gate A3).

  **Re-run it with no login and no token:**
  ```
  psql "$CLAUDE_RO_DATABASE_URL" -At \
    -c "select version from supabase_migrations.schema_migrations order by version;"
  ```
  Diff that against `ls supabase/migrations/*.sql`. **Count and max are not enough** — they agree
  while a middle migration is missing; diff the sets.

  *This became possible on 2026-08-12.* `supabase migration list --linked` needs a platform login,
  and `claude_ro` was denied on the `supabase_migrations` schema — so the one question that once went
  eight days unanswered here ("is prod on the schema we think?") was unanswerable by the very role
  built to answer it. Two grants fixed it permanently:
  `grant usage on schema supabase_migrations to claude_ro;` and
  `grant select on supabase_migrations.schema_migrations to claude_ro;`

  ⚠ **What this reads is the migration LEDGER, not the schema.** It answers "does prod think it ran
  `0025`?" A partial or hand-edited migration can leave the ledger saying yes. The stronger evidence
  is still to probe for an object the migration creates — e.g. `ledger_audit_kind_note_idx` from
  `0025`, which is present. The cheap check does not retire the real one.
- **The blob-addressing schema is ⏸ PARKED by user decision** — see that section for the unpark
  trigger. Do not resume it by momentum.

**⭐⭐ 2026-08-17 — DECIDED BY THE USER: SHIP THE ENCODER ALONE. The plan is SPLIT.**

**PR 1 = T1, T2, T14, T15 — four of sixteen tasks.** The other twelve come off the launch path and
are re-filed on their own merits. Do NOT run plan review round 6.

**Why, in one line each — all three verified, not taken on report:**
- The **encoder alone fixes #36**. The shipped serve guard `assert-cloud-summary-md-key.ts:14`
  ALREADY ACCEPTS the failing key `003_돈-…-다이제스트.md` (38 code points, measured). The failure is
  the Storage upload in `supabase-blob-store.ts:15-18`, which throws before `persistSummary`.
- **The approved spec says so itself**, §3.4 (line 558), written 2026-08-14 — three days before
  anyone acted on it: *"Korean already passes the current allowlist… The Korean case is fixed by the
  encoder; the guard fixes a different, adjacent set."*
- **The other twelve fix a class filed as a bug NOWHERE.** `docs/backlog.md` has no entry for it and
  no incident is recorded. Its only entry point is `recoverOrphanedVideos` (`lib/pipeline.ts:129`),
  which `readdirSync`es the vault and adopts filenames verbatim — so it needs a human to place or
  rename a file by hand. That route is open on `master` today and the encoder neither opens nor
  widens it.

**Why the plan stopped being iterated (Phase 6, 2026-08-17).** Five rounds, none converged, 103
findings: **exactly ONE was about design** and 45 were transcription — identifiers and counts that
did not survive being hand-copied into markdown. 23% of all findings, and **60% of round 5's**, were
defects introduced by the previous round's own fixes. The plan is a 3,905-line document, 57% inside
code fences, holding 1,581 lines of TypeScript no compiler ever sees. Round 5's Blocking was a
`TS2420` — a defect the plan itself assigns to `tsc`. `review-method.md` escalates FIX→REDESIGN at
two consecutive fix-induced rounds; that threshold was crossed at round 2.

**Two things to fold in regardless — see NEXT ACTIONS.** ✅ **BOTH DONE 2026-08-17.** The
EXECUTED-or-QUOTED rule was rescued into `docs/portable-practices.md` §13 (`8051120`) before the plan
was shelved, and the §4 prod gate was re-run as a merge step (below).

---

**✅ 2026-08-17 — PR 1 IS BUILT. Four tasks, all four green, awaiting the human merge gate.**

| | |
|---|---|
| T1 | `lib/storage/supabase/encode-segment.ts` — the segment encoder, 10 unit tests |
| T2 | wired into `objectKey`, `deletePrefix`, `list` — 6 unit + 4 live-stack integration tests |
| T14 | end-to-end: a title in any language ingests and serves — 6 tests |
| T15 | ADR-0009, this tick, backlog #36, and the §4 prod gate re-run |

**Gates, by exit code.** `tsc --noEmit` clean · unit **2808 passed / 274 suites** · integration
**519 passed, 3 skipped, 0 failed** · all four ratchets exit 0.

**The §4 no-migration gate was RE-RUN, not inherited.** 2026-08-17, prod, read-only as `claude_ro`,
SQL in a file, `ON_ERROR_STOP=1`, exit 0. Reachability asserted first: **19 objects** (non-zero, so
the run means something) → **0** segments outside `SAFE`, and 0 for each of the five characters
Storage accepts but `SAFE` excludes (space `(` `)` `+` `=`). Still 19, same as 2026-08-14 — nothing
has been ingested since. **No migration is needed.**

**Four defects were found by RUNNING the plan rather than reading it** — all in T14, whose helper had
never been executed:

1. **The predicted failure was wrong.** The plan asserted a `409` from the serve guard. Measured: the
   ingest THROWS at `putStaged` with `Invalid key`, `persist_summary` never runs, and serve is never
   reached — the end state is a **404** at `serve-summary-core.ts:51`. The guard never fires. That is
   the scope finding, confirmed from the other direction.
2. **`STORAGE_BACKEND` was never set**, so the serve seam built the LOCAL bundle and read the cloud
   playlist key as a filesystem path. The save/set/restore idiom already existed in two sibling suites.
3. **The vault case asserted a fix that is not in this PR** — `slugify`'s astral-surrogate slice (T3,
   deferred). Split out and asserted as STILL BROKEN rather than deleted.
4. **Two of the four e2e behaviors do not discriminate.** 15 and 16 pass with *or* without the
   encoder, because `slugify` strips the emoji, the space and NFD's combining acute before Storage
   ever sees them. Kept as regression guards, documented as not evidence.

**One pre-existing flake, proven not ours.** `tests/lib/storage/claim-video-slot-desired-serial.test.ts`
reproduces at ~1 in 5 on a **clean, stashed tree**: `local-metadata-store.test.ts:13` sweeps every
`$HOME` entry starting with `lms-`, which includes the other suite's `lms-serial-` dirs, and jest runs
them in parallel workers. Also `tests/integration/pdf-put-atomicity.test.ts` is the one integration
file doing N rounds of concurrent live-Storage I/O on Jest's **default 5 s** timeout; it timed out once
under full-suite load and passed on re-run. Neither is filed yet — the user decides what gets filed.

**The Post-Plan Gate sentinel was CLEARED AS SUPERSEDED, not as satisfied** — `.claude/plan-gate-pending`
(gitignored, local) said *"clears when the dual adversarial review of this plan converges"*. It never
converged and now never will: the user's decision retires the plan from the launch path, so the gate's
subject no longer exists. Recorded the way M3's closure was (`6aefeaa`) — amend the requirement, do
not tick it. **What replaced it as the quality gate for this PR:** the code is real, `tsc` reads it,
the suites run it, and every behavioral claim here was mutation-checked by reverting the seam. That is
strictly more than a sixth review round of prose would have produced — round 5's own Blocking was a
`TS2420` the compiler finds in under a second.

---

**⭐⭐ 2026-08-17 — MERGED, DEPLOYED, AND VERIFIED AGAINST PRODUCTION. #36 is closed for real.**

| Step | Evidence |
|---|---|
| Merged | PR **#104**, squash **`324ec77`**, master CI green, branch deleted |
| Deployed | Fly release **v7** (up from v6, 11 Aug) — web + worker both on 7, `started` |
| Prod schema | 25 migrations, **identical** to master; this change needed none |
| Post-deploy security | `/dev-login` → **404** in prod, as it must be (#13) |
| Verified | the **original failing video**, re-run on v7 |

**The verification re-ran the ORIGINAL failure rather than a stand-in**, which is the only reason it
means anything. Video `wr4nCMUy1dk` — `돈 버는 방식은 정해져 있다, 수익 모델 15종 다이제스트` — had
died in production **twice** with `Invalid key`, both jobs carrying `ever_metered = t`: the money had
already moved. Its English-titled sibling in the same playlist, ingested in the same minute,
`completed`. The variable was isolated for us by the bug itself.

On v7 that same video **`completed`**, appears in the library tagged **KO**, and its summary
**serves**. The decisive observable is not "a summary appeared" — it is the physical key now sitting
in the bucket:

```
5a1df936-…-57f81f1b2333/PLXX3HKP5ZNN0XbVDK0IkjESRuJFcJRxYR/003_=hc00SCQvLFMd1mWqZ8dodvO.md
└──── owner, NOT encoded ────┘└──── playlist key, NOT encoded ────┘└─── filename, ENCODED ───┘
```

That is the encoder's own signature: `003_` head preserved, `=h` marker, 22 base64url digest
characters, `.md` intact. **And the owner prefix is untouched** — the asymmetry ADR-0009 specifies,
which is precisely what keeps ADR-0008's serve-path money guard alive. Encode the prefix and the
storage grant splits, the guard silently dies, and you get a 6¢→12¢ double charge with every test
still green. **Until this run that was a claim in a document; it is now a fact in the bucket.**
Objects carrying the marker went **0 → 1**.

**Money, read before and after as `claude_ro`:** `spend_ledger` **2,142 → 2,292 = +150¢ reserved**,
one new row. `actual_cents` remains 0 — the known-deferred settle slice, not a miscount. The ~8¢ real
Flash cost is this project's *earlier* measurement and was **not** re-measured here; do not cite this
run as its source.

> **Why this step existed at all.** "Merged" is not "working", and this project has already paid for
> that conflation — prod ran eight days behind on a migration while everything on disk looked
> correct. The end-to-end test proves the *code*; it runs against a local stack. Only production
> proves production. See `docs/portable-practices.md` §13 for the companion rule this slice bought.

**⭐ 2026-08-14 — backlog #36 IS IN PROGRESS. Read this before picking anything up.**
Branch `fix/cloud-blob-key-encoding`, spec **v21 — ✅ APPROVED 2026-08-15, PHASE 1 CLOSED**. Still **zero implementation code**: Phase 2 (the plan) is under its own dual adversarial review.
Fourteen dual review rounds, a Phase 6 architecture review, a round-10 DESIGN review and a scoped
credential design pass; all on disk at
`docs/reviews/spec-blob-key-encoding-r{1..9,11..15}-{codex,claude}.md`,
`docs/reviews/spec-blob-key-encoding-credential-design-pass.md`,
`docs/reviews/spec-blob-key-encoding-r10-codex-design.md`,
`docs/reviews/spec-blob-key-encoding-s36-design-claude.md` and
`docs/reviews/architecture-review-2026-08-14.md`.

- **The design collapsed at v8**, and the trigger was a user question — *"why does the cloud need
  ASCII-servable?"* It does not. **Storable** (real, external, and solved completely by encoding at
  the storage seam) had been welded to **single path component** (ours, a denylist concern). v5–v7
  built a servability refusal, a `videoId` repair, a branded `CloudSummaryKey` and a manufactured
  divergence to serve a constraint that was not real. All deleted.
- **Round 8 is the first CONVERGED verdict** (Codex; the Claude half held on one inverted regex, now
  fixed in v9). Both halves independently went looking for the consumer that would justify the old
  allowlist and **found none**.
- **Round 9 split the same way, in the same direction** — Codex CONVERGED (0B/0H/1M/1L), Claude NOT
  CONVERGED on three Highs. Sided with the finding-reviewer; **v10 is committed**.
- ⛔ **§3.6 IS ESCALATED FROM FIX TO REDESIGN (round-9 M5)** and this is the load-bearing outcome.
  `review-method.md` escalates a component after **two** consecutive rounds of fix-induced findings.
  §3.6 is on its **fourth** — rounds 6, 7, 8 and 9 each found a defect introduced by the previous
  round's fix to §3.6 — while §3.1–§3.5 converged and stayed converged. **The condition fired at round
  8 and nothing acted on it.** The next §3.6 pass is a **design review of the vault write protocol**,
  not another defect hunt. This is the second time this repo has collected the evidence for its own
  stop condition and not acted on it; the first bought the Phase-6-at-four-rounds trigger.
- **Round 10 ran as a DESIGN review and paid for itself immediately** — it measured that v10's own
  §3.6 fix (a `readdir` byte-comparison) would have refused a video's *own* file after any Class-A
  transfer, because APFS preserves the stored name when you overwrite through an alias. §3.6 was
  rewritten as **namespace ownership**, not patched.
- **Round 11 — both halves NOT CONVERGED, on different Blockings, and they contradicted each other.**
  Adjudicated by measurement. Two results worth surviving compaction:
  - **§3.4/§3.5 had never been adversarially reviewed.** v11's header claimed *"converged and stayed
    converged"*; that claim was about **v9**, and everything folded in after round 9 was uninspected.
    Their first pass returned a Blocking — 21 codepoints survive `slugify` and NFKC-fold to a trailing
    `.`, so `003_lesson-⒈.md` became `003_lesson-1..md` and the guard refused a key it accepts today.
  - **A reviewer was right about the remedy and wrong about the failure.** `promote` is now left alone
    and a separate `promoteIfAbsent` added — not because R1 broke a caller (it did not; verified), but
    because declaring *"create-if-absent everywhere"* would turn **backlog #22** from a tracked bug
    into a documented invariant.
- **Rounds 12–18 ran; the spec closed at v21.** Reviews on disk at
  `docs/reviews/spec-blob-key-encoding-r{12..18}-{codex,claude}.md`.
- **The escalation rule fired, was overridden with a falsifier, the falsifier FIRED, and the debt was
  PAID.** Round 13's H1 found the `sourceMd` ownership credential **stale by construction** —
  `reconcileCloudBase` byte-copies the model envelope and never rewrites it, while the local migration
  does. The owed design pass ran (`…-credential-design-pass.md`) and found the real defect: **the
  summary carries `video_id`, the model envelope carries a NAME.** The credential is now `videoId`.
- **Round 14 returned a Blocking**: `reconcileCloudBase` was a **third** route to the same durable
  state and **deletes the servable copy on the way**. v17's answer was structural — **guard at the
  metadata seam**, not at the entrances.
- **Round 15 confirms the seam holds** (verified: no fourth path bypasses `MetadataStore`) **and finds
  the other two "derivations" were still counts.** `writeModelEnvelope` is one of *two* writer
  functions and the serve path is contractually barred from using it; the bidi class is a hand-typed
  range with a comment claiming it is the Unicode property.
- **v18 SHIPPED (`c9910f8`) and it made the SAME move twice** — both remaining "derivations" now
  attach to a **private function with no caller outside its module**, so the rule is satisfied by
  *construction* rather than by remembering:
  - `serialize()` (`lib/html-doc/model-store.ts:34`) — the only path from an envelope to bytes, so it
    covers `writeModelEnvelopeWithin` (the **cloud serve path**, the writer v17 missed and the one that
    spends money). A write-time schema requires `videoId`; the **read** schema keeps it optional so the
    7 legacy prod envelopes still parse without a migration.
  - `videoDataPayload()` (`supabase-metadata-store.ts:19`, renamed from `stripComputed`) — the only
    constructor of what lands in `videos.data`, so it covers `bulkUpdateVideoFields`. **The rename is
    load-bearing**, not cosmetic: `stripComputed` reads as optional hygiene, so a future writer skipping
    it looks harmless.
  - Plus: **three** placements outside the seam (v17 said two while four other places described a third),
    a new §3.5.2 stating what a refusal LEAVES BEHIND per caller (asked at round 13, asked again at
    round 15, unfixed twice), the `'unservable-base'` result variant, `/\p{Bidi_Control}/u` so the
    sentence claiming a property derivation becomes true, and the 3 stale cross-references.
  - Behaviors **+7**, mutations **+6** — two of which reproduce v17's own defects. One row is marked
    **UNMUTATABLE on purpose**: the mutation the bidi *claim* needs is a Unicode release, which no suite
    can run, so it is recorded as a stated limit rather than a row that passes.
- **⛔ ROUND 16 CARRIES AN ARMED FALSIFIER.** Round 15's Claude half overrode the FIX→REDESIGN
  escalation **narrowly**, on this condition: it fires to REDESIGN if round 16 produces a **third**
  finding of the form *"the derivation does not reach writer/method/caller N"*. Round 15 already had
  **two** instances in one round. If it fires, the diagnosis is that this document keeps choosing
  enforcement points by **name** instead of by **dominance**, and a wider redesign is owed rather than a
  fourth repair.
- **✅ ROUND 16 RAN. THE FALSIFIER DID NOT FIRE — and the two halves SPLIT on that question, which is
  the whole reason this project runs two.** `mechanism` findings: **zero**. Both dominating points were
  attacked head-on by independent enumeration and **held**.
  - Both halves found `serialize` bypassed by `reconcileCloudBase`'s **byte-copy**. **Codex graded it
    Blocking and declared the falsifier fired. Claude found the same bypass PLUS a second one Codex
    missed** (`serial-migrate-exec.ts:141`) **and graded both Low.**
  - **Adjudicated for Low by reading the code, not by counting verdicts** — and reached independently
    before either half reported. Both are *transforms of an already-conforming envelope* that preserve
    unknown fields, so neither can produce an envelope lacking `videoId` that did not already lack one:
    a relocated legacy envelope **propagates** a legacy state rather than **introducing** one. **A copy
    has no author to demand `videoId` from.** What survives is the *sentence* — this document's
    **fourth** falsified universal — and a real mutation gap, now behavior **18j7**.
  - **The one Blocking is the OPPOSITE shape: over-reach.** `copyAdditiveVideo` runs in **both**
    directions and the adopt guard fired on both. On **cloud→local hydration** it would refuse to write
    an already-unservable name **into the vault**, closing the last route to a paid artifact whose other
    routes are 409 today or closed by this same version — and contradicting user decision ① *"the vault
    wins"*. **v19 scopes the guard to the CLOUD receiver** and adds behavior **26e**, without which the
    regression is invisible because behavior 26 passes whichever direction it is written against.
  - Uncomfortable and recorded: v18 asked that direction question for `transferClassA` (**26c3**) and
    **not** for `copyAdditiveVideo` one row above **in the same table**.
- **⛔ ROUND 17 RAN. THE FALSIFIER FIRED — and the REDESIGN was of the INSTRUMENT, not the design.**
  Armed on *"a placement is stated for one branch/direction of the path it sits on"*; **26c3** was the
  first instance, round-16 **B1** the second.
  - **The halves split again, opposite to round 16.** Codex **CONVERGED** (1 Low) and verified §3.5.1b
    row by row. Claude returned **NOT CONVERGED** with a **Blocking**, and was right — confirmed at
    `reconcile-serial.ts:150-155` **before** the finding was read.
  - **The third instance landed in a row the table called "One branch"** and that Codex independently
    verified as one branch. **Both were correct about the DIRECTION** (`cloud: cloudSide` is hard-wired);
    the *value* `newBase` has **two producers**, one ternary apart, and the design was written for one.
    On the other arm the refusal protects nothing and permanently blocks the paid summary's last route.
  - **§3.5.1b is REBUILT against the guarded VALUE**, not the receiver: every row now names the value
    and every producer of it, classified **BLIND** (all producers refused identically) or **DEPENDENT**
    (justification/message/correctness differ per arm). Row 3's defect was being dependent while
    recorded as blind.
  - **The design is NOT redesigned**, and the reasoning is in the spec: zero `mechanism` findings for
    the second round running, and the credential, the seam and both dominating points held for the
    third consecutive round. **This is the SECOND escalation narrowed rather than honoured literally —
    recorded explicitly, because a rule overridden twice without comment is retired in practice. The
    user was notified and can reverse it.**
  - Also folded: M1 (behavior 26f could not discriminate — the mutant produced the same observation),
    M2 (the adopt location was restated in **four** places, three stale; stated once now), and four
    Lows including the `ModelEnvelopeWriteSchema` rollout cost — **41 call sites, ~20 literals**.
  - **Carried forward as the round's most useful artifact:** rounds 14 and 16 **both** quoted the full
    three-line ternary and both glossed it as *"the vault filename"*. **Pasting is not reading**, and a
    ternary is the cheapest place for a second branch to hide.
- **⛔ ROUND 18's FALSIFIER targets the REBUILT INSTRUMENT:** fires to REDESIGN if it finds a **fourth**
  instance under the *operand* question — a guarded value with a producer §3.5.1b's rewritten table does
  not name. If the re-asked question holds, **#36 exits Phase 1**.
- **The durable lesson, now in `review-method.md` and `portable-practices.md`:** *a derivation you have
  to be right about is still a count.* Ask whether the rule can become wrong because someone adds a new
  X without touching this code.
- **✅ ROUND 18 RAN, THE FALSIFIER FIRED A SECOND TIME, AND IT BOUGHT A SCRIPT.** Both halves found
  `mdKey`'s `??` (§3.5.1b row 6); the Claude half additionally found a **Blocking** the Codex half
  missed — v20's own B1 fix left the round-17 Blocking open *through the seam*, and copied every paid
  blob on the way. Four hand-built producer tables, four missed producers, the fourth one row from a
  defect the brief had just warned about. **`scripts/check-producer-enumeration.py` now checks the
  table** — it refuses an alias citation, a citation that names no definition, and any row claiming ONE
  whose defining expression holds `?:`/`??`/`||`/`catch`/`switch`. `--self-test`: 11 cases.
- **PHASE 1 CLOSED 2026-08-15.** The stopping argument, measured rather than felt: the spec grew
  **1356 → 2025 lines across rounds 15–18** while findings shifted almost entirely to its own
  bookkeeping — fix-induced findings went **2 → 3 → 4 → 5**, and by round 18 exactly **one** finding
  predated that round's own repairs. Written up as `portable-practices.md` **§12**.
  ⚠ **One claim I made to the user was wrong and is corrected here:** I said rounds 15–18 found *zero*
  design defects. Round 18's B1 was classified **`mechanism`**. It was a mechanism defect in a *fix*
  rather than in the original design — a real distinction, but not the one I stated.
- **PHASE 2 IN PROGRESS — the plan is at v3, three gate rounds run.**
  `docs/superpowers/plans/2026-08-15-cloud-blob-key-encoding.md` — **16 tasks, 87 steps**. Reviews:
  `docs/reviews/plan-cloud-blob-key-encoding-r{1,2,3}-{codex,claude}.md`. **No implementation subagent
  may be dispatched until the gate clears** (tasks #105–#109; `.claude/plan-gate-pending` blocks it).
  - **r1 — 25 findings (8 Blocking).** Root cause, singular: v1 was written from the spec and **not one
    code snippet was checked against the code it would live in.** It named **Vitest** where the repo
    runs **Jest 30**, dropped `p.id` (the OWNER prefix — a tenancy break) from `objectKey`, called an
    invented `rawList`, and used **7 helpers nobody had written**. Its self-review had checked the plan
    against *itself* and passed.
  - **r2 — 30 findings.** v2 fixed those and introduced its own: it invented `decision.receiverEnvelope`
    *inside the fix for r1's invented-identifier finding*. The round's key sentence: **"a DEFERRED row
    in v2 was more reliable than a FIXED one"** — two rows marked FIXED were fixed only in a comment
    sitting above code that still did the opposite.
  - **r3 — the method changed, and it worked.** v3's rule: *every snippet is either EXECUTED AND
    VERIFIED or replaced by quoted current code plus a precise statement of the change.* **Both halves
    RE-RAN the executable claims and both held** — Claude re-ran seven, three reproducing the plan's
    figures to the digit, two against the repo's REAL adapters (12/12, 8/8); Codex re-ran four more.
    **Zero findings of the "does not exist / does not compile" class**, after 55 across r1+r2.
  - **⚖ r3 SPLIT THE HALVES ON THE VERDICT ITSELF** — Codex NOT CONVERGED (3 Blocking), Claude
    CONVERGED (0 Blocking). **Adjudicated: both right, neither implies another round.** Codex is right
    on severity — a `/* … */` fixture on the paid-artifact path forces an engineer to invent a test
    unaided in the one place a *wrong* test is invisible, and this project has measured that failure
    twice. Claude is right that it is a **writing** problem, not a reviewing one: it fails at `tsc`,
    loudly, and cannot reach production.
  - **⏳ IN FLIGHT: v4** — four fixture blocks (T8, T10, T12, T13) written against the real helpers and
    **executed as written**. **T10 needs a decision, not a patch**: its guard is a backstop no
    `slugify` output can reach (behavior 27 proves it), so the plan currently holds *both* a fake test
    and a prose escape hatch. One or the other, not both.
  - **The instrument split this produced, and it is the reusable part:** T0–T7 fail LOUD (a test goes
    red) → **execute them**; T8/T10/T12/T13 fail SILENT (tests stay green while a paid artifact is
    orphaned) → **keep reviewing those**. Match the instrument to how the defect announces itself.
  - ⚠ **Numbers corrected this round, both mine:** the codepoint sweep is **4,448,256 total loop
    iterations / 3,479,131 NON-EMPTY SLUG ASSERTIONS** — the plan *and §3.2 of the spec* call the
    second figure "iterations"; and the plan has **87** steps, not 88.
  ⚠ **The gate's "machine-enforceable backstop" did not exist** — `process-checklists.md:28` described
  a `PreToolUse`-on-`Agent` hook that was never built, watching a sentinel nothing ever wrote. The plan
  reached *"want me to start Task 1?"* unreviewed and **a human caught it, not the machine**. Repaired
  in `7f26074`, 8 test cases including negative controls.
- **Then:** implementation → the ADR recording the seam decision (task #91 — **not yet written, so
  deliberately not numbered here**; `check-docs.py` fails on a reference to an ADR that does not
  exist, and caught exactly that when this line first said otherwise) → PR. **Merging stays a
  human gate.**
- **The only tracked ROADMAP step still open is `A6`, and it stays PARKED** by the user decision of
  2026-08-11 (blob-addressing schema). Nothing in #36 unparks it — v17 explicitly records that the
  model is still *addressed* by a mutable base, and that only
  `videos/<videoId>/<generationId>/model.json` (the parked 2026-08-03 spec) removes that. **`A6` is
  outstanding, not next.**
- **Tooling added 2026-08-15:** `scripts/prior-art.py` (+ a required `## Prior art` spec section) after
  #36 spent 13 rounds rediscovering a decision that was on disk in three places. Backlog **#47** files
  the knowledge-graph version.
- ✅ **The deploy blocker is GONE.** The user applied the two `claude_ro` storage grants on
  2026-08-14, and the §4 no-migration gate **ran the same day and passed** — read-only, exit 0,
  reachability asserted first: 19 objects, **0 rows** outside the encoder's `SAFE` class. **#36 needs
  no migration.** The same query answered backlog #46's open question: **0** existing names would
  change under NFKC.
- Phase 6 returned **eight findings**, deliberately unfiled pending user triage — see that review.

**Blocked on the human: NOTHING.** ⭐ **Updated 2026-08-17 — backlog #36 is CLOSED**: merged
(PR #104), deployed (v7), and verified against production with the original failing video. It was
the last launch-blocking defect, and there is no successor. Phase 6's eight findings remain unfiled
pending triage, but they are **follow-ups, not blockers**.

*(Superseded, kept so the trail reads honestly: this block previously said "Blocked on the human:
Phase 6 triage… Merging is not pending — #36 is Phase 1, no code, no PR." True when written; the
code, the PR, the merge, the deploy and the prod verification all landed on 2026-08-17.)*

**What is still open on THIS file, as opposed to in the backlog:** exactly one tracked item, **A6**,
and it is **PARKED by user decision** (2026-08-11) along with the rest of the blob-addressing schema
— it is *outstanding*, not *next*. Every milestone step M1–M3 is ticked. **The next work is not a
roadmap item at all**; it is `docs/backlog.md` **#44** and **#45**, plus the two undecided items
below — none of which gates a launch.

**Two decisions parked for the user, neither blocking (2026-08-17):**
- **Should `scripts/check-test-counts.py` enforce FRESHNESS on its results file?** It is fail-closed
  on an *absent* `jest-results.json` but not a *stale* one. Measured: a four-day-old file reported
  exactly the counts the roadmap claimed, so a stale snapshot and a stale document agreed and the
  gate exited 0. CI caught it only because CI regenerates the file every run.
- **Do the two pre-existing test flakes get filed?** `claim-video-slot-desired-serial` reproduces at
  ~1 in 5 on a clean tree (`local-metadata-store.test.ts:13` sweeps every `$HOME` entry starting
  `lms-`, which swallows the other suite's `lms-serial-` dirs across parallel jest workers); and
  `pdf-put-atomicity` runs N rounds of concurrent live-Storage I/O on Jest's **default 5 s** timeout.

⚠ **That sentence is load-bearing for CI, and it is worth knowing why.**
`check-roadmap-consistency.py` cross-references this block against the checkboxes it summarises, so a
block naming no identifier verifies nothing and fails. When M3 closed, that fired on a roadmap whose
only fault was being **finished** — the next work having moved to a namespace the script does not
model. The script now separates the two cases (finished → pass, stated; work remains but unnamed →
fail, and it names what remains). **A6 appears above because it genuinely remains**, not to satisfy
the check; naming a parked item as "next" would have been the dishonest way to go green, and it was
the first thing available. See backlog **#39** — this is a second instance of its argument that the
vocabulary is missing a word.

**⭐ M1 IS COMPLETE (2026-08-11).** M1.4 closed with all of A1–A3 and B1–B5 ticked — see
[`docs/m1.4-finishup-checklist.md`](m1.4-finishup-checklist.md) for the evidence and the release each
item was verified against. M2 Sync completed 2026-07-19.

**⭐ M3 IS ALSO COMPLETE — CLOSED 2026-08-13.** This paragraph read *"The actual next step: M3
Acceptance — browser-level Playwright e2e against the deployed URL"* and stayed that way in the first
draft of the closing PR, while the checkbox above it went `[x]`. **`check-roadmap-consistency.py`
caught it in CI**, which is the third time this block has drifted (2026-07-30, 2026-08-11, and here)
and the first time a script rather than a person noticed. **The next step is now backlog #36** — a
non-ASCII title destroys a paid summary — which is the last launch blocker.

⚠ **Historical note, kept because the reasoning outlived the item.** Asked whether all
three needed falsifiers, the answer was no. **A third, ceremonial sign-off item was deleted** — no
subject, no observation, nothing that could be true or false. The manual production check earned a
falsifier, **was run the same day against v6, and PASSED — while finding two real defects**
(backlog #36 and #37; **#37 root-caused and fixed the same day in PR #91** — its severity held, but its
description of the damage and its guessed mechanisms did not, which is recorded with the acceptance
evidence above because *"filed from the symptom"* is a repeatable failure, not a one-off). **3.1 is a TASK, not a gate** — the test becomes the claim once written, so its
journey is enumerated in the test rather than in a clause.
The ratchet flagged 3.1 for as long as it was open, and **its baseline is now 0 because the item was
COMPLETED, not because anyone wrote a clause** — the distinction the instruction *"do not silence it"*
existed to protect, and it was never violated. Writing prose to lower a ratchet's number remains the
failure the ratchet exists to catch.
*(The deleted item is described rather than numbered here on purpose: `check-roadmap-consistency.py`
reads a bare identifier in this block as a claim that the work is pending, and flagged the first draft
of this very sentence for naming an item whose checkbox no longer exists.)*

> **Convention for this block:** name only work that is still open. Past items belong in the sections
> below, because `scripts/check-roadmap-consistency.py` reads an identifier inside a forward-looking
> sentence as a claim that it is pending — and that strictness is the point.

**Two things from closing M1.4 that change how to run M3:**
1. **Ask what caller reaches the state you are testing.** Gate B3 "failed" against a situation the
   application cannot enter — the harness had used `service_role` to bypass the app's own
   short-circuit. The mechanism was real; the scenario was manufactured.
2. **For "logged out", fetch with no cookie jar** (`curl`), not an incognito window. Stronger
   guarantee, and it avoids the trap that made the 2026-07-22 A2 attempt inconclusive.

*(The throwaway staging project has been deleted — see the serve-path absence section.)*

**Older candidate pool below — VERIFY BEFORE STARTING. Several of these predate three merged
slices.**

**Unblocked — engineering, in recommended order:**
0. **Finding #2 — CONFIRMED DEFECT (2026-07-30).** A re-dug section silently keeps its OLD body
   on the cloud path: `writeDigSectionBlob` calls `promote()`, which is create-if-absent on
   Supabase, so the regenerated content is discarded — and that writer stamps no metadata, so
   nothing records it. Proven by `tests/lib/dig/write-dig-section-blob-promote.test.ts`
   (currently RED **on purpose** — it is the bug report; branch `test/promote-divergence-finding-2`,
   not merged). **Reachability not yet traced:** does the dig path allow re-digging an already-dug
   section at the same `DIG_GENERATOR_VERSION`? Answer that first — it sets severity vs D2.
1. **D2 — no reaper for `serve_model_charge`** (money path, fails silently). Nothing cron-shaped
   exists in the migrations and `sweep_expired_leases` never touches `reserved_cents`, so a process
   death between reserve and settle appears to strand the reservation permanently.
   See `docs/reviews/architecture-review-2026-07-30.md` → *Defects*.
2. **Architecture-review findings #1, #2, #4–#7** — same document. #2 (route the five artifact
   writers through `writeArtifact`) is the natural next one; the new `InMemoryBlobStore` makes it
   testable.
   - **Acceptance criteria are defined and measurable:**
     [`docs/reviews/architecture-findings-acceptance.md`](reviews/architecture-findings-acceptance.md).
     Current state any time via `python3 scripts/check-arch-findings.py` (**2/18 criteria met** as
     of 2026-07-30 — the 2 are finding #3). It runs in CI as a **ratchet**: it fails the build if
     any metric gets *worse* than its 2026-07-30 baseline, which is the only thing that would
     notice a 13th route file copy-pasting the `STORAGE_BACKEND` fork.
   - **SCOPE CORRECTION 2026-07-30.** Finding #2 covers FIVE writers. The trace below graded only
     **W2 (the dig writer)** and an earlier revision of this line wrongly labelled the whole finding
     LOW on that one sample. Live `promote()` callers still assuming uniformity:
     `summary-handler.ts:178` (W1), `write-dig-section-blob.ts:50` (W2, traced),
     `sync-run.ts:210` (W3). W1 and W3 are **untraced**.
   - ⚠️ **W1 (summary) CONFIRMED DEFECT 2026-07-30 → finding #2 is a BUG FIX, not a refactor.**
     Proven by `tests/lib/job-queue/summary-handler-promote-divergence.test.ts` (drives the REAL
     `makeSummaryHandler`; RED **on purpose**, branch `test/promote-divergence-finding-2`):
     local `overwrite` → REGENERATED body ✅, Supabase `create-if-absent` → **ORIGINAL body** ❌.
     The dig key embeds `.r{V}` so a bump can't collide; the summary key has no version at all
     (`baseName = padSerial(serial) + slugify(title)`, and `reserve_video_slot` returns the
     **existing** serial for a known video — `0009…sql:88`), so it is stable for the life of the
     video. Path, all designed behaviour: `CURRENT_DOC_VERSION` bump + deploy → **a user
     re-submits the same playlist URL** to `POST /api/jobs` (the ONLY cloud summary-job trigger;
     `videos/[id]/regenerate` is local-only and enqueues nothing) → new `jobs_idem_active` slot
     → jobs for **every** video in that playlist → the skip at `summary-handler.ts:85-91`
     doesn't fire on a version mismatch → full charged summarize → `promote()` onto the occupied
     key → Supabase **skips** → old body survives while `persistSummary(..., 'promoted')` stamps
     the NEW docVersion. **Unlike the dig case the two bodies are SUPPOSED to differ.** Local
     unaffected. **Not automatic on deploy** — it needs the re-submit (corrected 2026-07-30).
     **Viewing a stale doc is NOT a trigger:** a bump makes the *rendered HTML* stale
     (`eligibility.ts:12`) and that re-renders from the existing markdown without running the
     handler. ⚠️ **But if lazy per-video regeneration-on-view is ever built, this defect starts
     firing on view** — fix #2 before building it. **W3 (`sync-run.ts:210`) still untraced.**
   - **W2 (dig) reachability TRACED 2026-07-30 → severity LOW.** The writer-level
     divergence is proven (`tests/lib/dig/write-dig-section-blob-promote.test.ts`, RED **on purpose**
     — it is the bug report; branch `test/promote-divergence-finding-2`, unmerged). But the
     user-initiated re-dig is blocked by the trigger's blob dedupe (`enqueue-dig-core.ts:39`),
     concurrent triggers by `jobs_idem_active`, and a version bump can't collide at all because
     `.r{V}` is *in* the key. The only open route is same-job re-execution after `complete()` fails
     (`worker-runner.ts:59` → `sweep`, `0008_jobs_queue.sql:173`), where **both bodies are valid
     digs** — the user sees the first generation, not wrong content. Keep the fix (divergence +
     silent discard are real), but it is not urgent. Full trace + the one bad conjunction
     (terminally-`failed` job outside the idem index + an `exists()` false-negative → paid,
     discarded, untraced) in `docs/reviews/architecture-review-2026-07-30.md`.
3. **D1, D3, D4** — cloud dug-section ordering, the YAML newline that silently drops a paid dig
   section, and the write-only dig generator meta.
4. **D5, D6, D7 — filed 2026-07-30**, all found while tracing #2. See
   `docs/reviews/architecture-review-2026-07-30.md` → *Defects*.
   - **D5** — a **style-only (MINOR) doc-version bump re-summarizes the whole playlist on
     cloud**. `needsResummarize()` encodes the documented MAJOR/MINOR rule and has exactly one
     caller (the local path); the cloud skip compares the flattened `"major.minor"` string. Local
     and cloud-serve cost **0** Gemini calls for the same bump; cloud ingest pays in full, and
     W1 then discards the result. Fix: cloud calls `needsResummarize`; stop flattening the job
     version.
   - **D6** — the **magazine model's drift guard is a title proxy**. `isFresh()` checks titles +
     `GENERATOR_VERSION` and never `sourceMdHash`, which *is* written into every envelope. A
     prose-only MD change with stable titles is served as fresh forever — and `fixSummary` pins
     headings **on purpose**, so that is the designed shape of a corrections regenerate, not a
     coincidence. Already documented in the wrong module (`companion.ts:43-45`). Fix: read
     `sourceMdHash` in `isFresh`.
   - **D7** — **section identity is answered three ways, two of them the title string.** Model ↔
     section is positional+title; dig ↔ section is `startSec` with a title fallback. `startSec` is
     minted inside `generateSummary` and lives only in the MD's `▶` line, so it is unique within a
     generation but **not stable across** one. A re-summarize always breaks the numeric match, and
     if it also rewords a heading, **paid dug content orphans**. One retitled heading also nulls
     every section's gist. Fix direction: a **stable, persisted `sectionId`** minted once and
     carried through regenerations — the concept the codebase keeps approximating.
   - Proof for D6/D7: `tests/lib/html-doc/section-identity-after-resummarize.test.ts` (5 passing
     characterization tests — they encode current behaviour, so they are a regression baseline for
     any stable-sectionId work).
4. **Backlog #18(b)** — give `grill-with-docs` a trigger. It is the documentation-integrity skill
   (ships `ADR-FORMAT.md` + `CONTEXT-FORMAT.md`, captures decisions *as they crystallise*) and has
   been dormant since 2026-07-12. Its dormancy is why ADR-0005 sat unpromoted for four weeks.
5. **`PreCompact`/`SessionEnd` snapshot** of mechanical session state (branch, unpushed commits,
   dirty files, open tasks). Designed 2026-07-30, **not built**. Honest limit: a `PreCompact`
   *command* hook cannot read the conversation (`prompt`/`agent` hook types are tool-events only),
   so it captures mechanical state — **not decisions**, and is no substitute for (4).
   *(The push guard from this pair IS built — PR #39, `.claude/hooks/block-default-branch-push.sh`.)*
6. **Two unbuilt checks** for `scripts/check-docs.py` — README coverage, and roadmap
   internal-consistency. Both recorded under *Process & documentation integrity* above.

**Unblocked — can be picked up now, in recommended order:**
1. ~~Fix the red `reservation-release` suite~~ ✅ **MERGED to master 2026-07-19** (PR #25, merge commit `bbc82c9`).
   Root cause was a self-poisoning suite, not the "state pollution from other suites" this
   roadmap previously recorded — see *Dev-infrastructure debt*. "Full suite green" is a
   falsifiable gate again and the known-red list is empty.
2. ~~Shrink the deploy image~~ ✅ **MERGED 2026-07-19 (PR #26).** The multi-stage Dockerfile is on
   `master` (`FROM node:22-bookworm-slim AS builder`) and the app has since deployed and served
   traffic, so `fly deploy` supplied the confirmation the local `docker build` could not.
   *(This entry read "CODE DONE, SIZE UNMEASURED, branch unmerged" for 11 days after that branch
   was merged and deleted.)*
3. ~~Codex dispatch wrapper~~ ✅ **DONE 2026-07-19** — `scripts/codex-review.py`, converged over 5
   adversarial rounds. Use it for every Codex review: `python3 scripts/codex-review.py --out
   docs/reviews/<name>-codex.md "<prompt>"`. Exit 1 means the gate did not run → fall back to Claude.
   *(This line claimed the dev-infrastructure debt list was EMPTY. It is not — see that
   section: `exec_sql` is open, added 2026-07-20, one day after this line was written.)*
4. **Full honest-blob-read slice** — the remaining ~10 `blob.get` callers, retiring `provesAbsence`.
   Own spec + review + merge gate. The billable path is already closed (PR #24), so this is no longer
   urgent. *(Note: the `ledger_audit` wipe that silently affected zero rows during the fix above is
   the same swallow-the-error shape this slice exists to fix — it is not confined to `BlobStore`.)*
5. **Locally-fixable M2a deferred findings** — most notably Claude-R3-M1 (`build-doc-html` derives
   `base` from `digDeeperMd`, so a diverged replica key makes the dig view serve the pre-sync summary).

**Loose end:** ~~uncommitted local modifications to `docs/local-validation-findings.md` and
`supabase/config.toml`~~ — **stale, verified 2026-07-30:** `git status` reports no modifications
to either file.
