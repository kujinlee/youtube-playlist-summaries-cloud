#!/usr/bin/env node
// The tray probe driver (explain plugin wave 2, Task 15 step 1; spec §2 item 3, §6).
//
//   node scripts/explain-tray-drive.mjs <page URL> <marker>
//
// Loads the page at its http:// URL into jsdom with its scripts running, binds the window's `fetch` to Node's with
// the page URL as the base, types <marker> into #qbox, clicks #sendbtn, waits (bounded) for #sentnote to settle, and
// prints ONE JSON object:
//
//   {"qbox": bool, "posts": [{"url", "method", "body"}], "sentnote": str|null, "error": str|null}
//
// `posts` is EVERY request the PAGE made through its fetch, pollers included, from the moment its scripts ran — the
// name is the plan's; the judge (`check-explain-waves.py` → `tray_rule`) picks the POST to /questions out of it.
// This script composes NO request of its own beyond the one GET that loads the page: the URL, method and body
// recorded are the page's handler's.
//
// Exit 0 when it could drive the page (whatever it observed — the judging is not done here); 2 when it could not
// start: bad arguments, jsdom does not load, or the page was not fetched (a network error or a non-2xx status).
// rc 2 is CANNOT RUN — treat it as NOT RUN, never as a pass.
//
// jsdom is reached TRANSITIVELY: package.json declares `jest-environment-jsdom`, and `import("jsdom")` resolves to
// the copy hoisted to node_modules/jsdom (pinned by the lock file). A dependency change that stops hoisting it makes
// this script exit 2 (jsdom does not load) — loud, never a pass.

const WAIT_MS = 15000;   // the bound on waiting for #sentnote after the click
const TICK_MS = 25;

const out = { qbox: false, posts: [], sentnote: null, error: null };

function finish(rc, error) {
  if (error) out.error = error;
  process.stdout.write(JSON.stringify(out) + "\n");
  process.exit(rc);
}

const [pageUrl, marker] = process.argv.slice(2);
if (!pageUrl || marker === undefined || process.argv.length !== 4) {
  finish(2, "usage: node scripts/explain-tray-drive.mjs <page URL> <marker>");
}
if (!/^https?:\/\//.test(pageUrl)) finish(2, `not an http(s) URL: ${pageUrl}`);

let JSDOM, VirtualConsole;
try {
  const mod = await import("jsdom");
  JSDOM = mod.JSDOM ?? mod.default?.JSDOM;
  VirtualConsole = mod.VirtualConsole ?? mod.default?.VirtualConsole;
  if (typeof JSDOM !== "function" || typeof VirtualConsole !== "function") {
    throw new Error("the jsdom module has no JSDOM or VirtualConsole export");
  }
} catch (e) {
  finish(2, `jsdom does not load: ${e && e.message}`);
}

let html;
try {
  const r = await fetch(pageUrl, { cache: "no-store" });
  if (!r.ok) finish(2, `page not fetched: HTTP ${r.status} from ${pageUrl}`);
  html = await r.text();
} catch (e) {
  finish(2, `page not fetched: ${e && (e.cause?.code || e.message)} (${pageUrl})`);
}

// Requests the page made that have not settled; the wait below lets them land before reading #sentnote.
let inflight = 0;
const bodyText = (b) => (b === undefined || b === null ? null : typeof b === "string" ? b : String(b));

// The page's console and jsdom's own script errors go to stderr: stdout carries the ONE JSON object and nothing else.
const virtualConsole = new VirtualConsole();
for (const level of ["log", "info", "warn", "error", "debug"]) {
  virtualConsole.on(level, (...a) => process.stderr.write(`[page ${level}] ${a.join(" ")}\n`));
}
virtualConsole.on("jsdomError", (e) => process.stderr.write(`[jsdom] ${e && e.message}\n`));

const dom = new JSDOM(html, {
  url: pageUrl,
  runScripts: "dangerously",
  virtualConsole,
  pretendToBeVisual: true,
  beforeParse(window) {
    // jsdom has no fetch of its own. Bind the window's to Node's, resolving the page's relative URL against the
    // page's own, and record what the page asked for. Nothing here builds a request: url, method and body are the
    // caller's.
    window.fetch = (input, init = {}) => {
      const raw = typeof input === "string" ? input : (input && input.url) || String(input);
      const url = new URL(raw, pageUrl).href;
      const method = String(init.method || (input && input.method) || "GET").toUpperCase();
      out.posts.push({ url, method, body: bodyText(init.body) });
      inflight += 1;
      const { signal, window: _w, ...rest } = init;   // a jsdom AbortSignal is not Node's; not forwarded
      return fetch(url, rest).finally(() => { inflight -= 1; });
    };
  },
});
const { window } = dom;
const doc = window.document;
const sleep = (ms) => new Promise((res) => setTimeout(res, ms));

try {
  const qbox = doc.getElementById("qbox");
  const sendbtn = doc.getElementById("sendbtn");
  const note = doc.getElementById("sentnote");
  out.qbox = qbox !== null;
  if (!qbox) { window.close(); finish(0, 'the page has no id="qbox"'); }
  if (!sendbtn) { window.close(); finish(0, 'the page has no id="sendbtn"'); }

  qbox.focus();
  qbox.value = marker;
  qbox.dispatchEvent(new window.Event("input", { bubbles: true }));
  const before = out.posts.length;
  sendbtn.click();

  // Settled: #sentnote holds text, no request the page started since the click is still in flight, and one more
  // turn has passed so the page's .then handlers have run.
  const deadline = Date.now() + WAIT_MS;
  let settled = false;
  while (Date.now() < deadline) {
    await sleep(TICK_MS);
    const text = note ? note.textContent : "";
    const startedSinceClick = out.posts.length > before;
    if (text && (inflight === 0 || !startedSinceClick)) {
      await sleep(TICK_MS);
      if (inflight === 0 || !startedSinceClick) { settled = true; break; }
    }
  }
  out.sentnote = note ? note.textContent : null;
  window.close();
  if (!note) finish(0, 'the page has no id="sentnote"');
  if (!settled) finish(0, `#sentnote did not settle within ${WAIT_MS} ms of the click`);
  finish(0, null);
} catch (e) {
  try { window.close(); } catch { /* already closed */ }
  finish(0, `driving the page raised: ${e && e.stack ? e.stack.split("\n")[0] : e}`);
}
