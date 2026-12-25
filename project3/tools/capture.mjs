/**
 * Screenshot driver for the blog, using the Chrome DevTools Protocol.
 * Talks to a system Edge instance launched with --remote-debugging-port.
 *
 * Usage: node tools/capture.mjs
 */
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT = join(HERE, '..', 'docs', 'blog-evidence');
const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const BASE = 'http://127.0.0.1:8000';
const PORT = 9333;
const PROFILE = join(process.env.TEMP || '.', 'edge-cdp-profile');

mkdirSync(OUT, { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// --- launch Edge ---------------------------------------------------------
try { rmSync(PROFILE, { recursive: true, force: true }); } catch {}

const edge = spawn(EDGE, [
  '--headless=new',
  `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${PROFILE}`,
  '--no-first-run',
  '--no-default-browser-check',
  '--disable-gpu',
  '--hide-scrollbars',
  '--window-size=1280,900',
  'about:blank',
], { stdio: 'ignore' });

process.on('exit', () => { try { edge.kill(); } catch {} });

// wait for the debugging endpoint
let version = null;
for (let i = 0; i < 60; i++) {
  try {
    const r = await fetch(`http://127.0.0.1:${PORT}/json/version`);
    if (r.ok) { version = await r.json(); break; }
  } catch {}
  await sleep(500);
}
if (!version) { console.error('Edge did not expose the debugging port.'); process.exit(1); }

// --- minimal CDP client --------------------------------------------------
class CDP {
  constructor(ws) {
    this.ws = ws;
    this.id = 0;
    this.pending = new Map();
    this.listeners = [];
    ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
      } else if (msg.method) {
        for (const fn of this.listeners) fn(msg);
      }
    });
  }
  send(method, params = {}, sessionId) {
    const id = ++this.id;
    const payload = { id, method, params };
    if (sessionId) payload.sessionId = sessionId;
    this.ws.send(JSON.stringify(payload));
    return new Promise((resolve, reject) => this.pending.set(id, { resolve, reject }));
  }
  on(fn) { this.listeners.push(fn); }
}

const ws = new WebSocket(version.webSocketDebuggerUrl);
await new Promise((res, rej) => {
  ws.addEventListener('open', res, { once: true });
  ws.addEventListener('error', rej, { once: true });
});
const cdp = new CDP(ws);

const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });

await cdp.send('Page.enable', {}, sessionId);
await cdp.send('Runtime.enable', {}, sessionId);
await cdp.send('Network.enable', {}, sessionId);
await cdp.send('Emulation.setDeviceMetricsOverride',
  { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false }, sessionId);

// --- helpers -------------------------------------------------------------
async function goto(url) {
  const done = new Promise((resolve) => {
    const fn = (msg) => {
      if (msg.method === 'Page.loadEventFired' && msg.sessionId === sessionId) {
        cdp.listeners = cdp.listeners.filter((x) => x !== fn);
        resolve();
      }
    };
    cdp.on(fn);
  });
  await cdp.send('Page.navigate', { url }, sessionId);
  await Promise.race([done, sleep(12000)]);
  await sleep(500);
}

async function evaluate(expression) {
  const r = await cdp.send('Runtime.evaluate', {
    expression, returnByValue: true, awaitPromise: true,
  }, sessionId);
  if (r.exceptionDetails) {
    throw new Error('JS error: ' + JSON.stringify(r.exceptionDetails.exception?.description || r.exceptionDetails));
  }
  return r.result?.value;
}

async function shot(name, { fullPage = true } = {}) {
  const params = { format: 'png' };
  if (fullPage) {
    const metrics = await cdp.send('Page.getLayoutMetrics', {}, sessionId);
    const size = metrics.cssContentSize || metrics.contentSize;
    params.captureBeyondViewport = true;
    params.clip = { x: 0, y: 0, width: Math.ceil(size.width), height: Math.ceil(size.height), scale: 1 };
  }
  const { data } = await cdp.send('Page.captureScreenshot', params, sessionId);
  const file = join(OUT, `${name}.png`);
  writeFileSync(file, Buffer.from(data, 'base64'));
  console.log('saved', file);
}

const text = () => evaluate('document.body.innerText');
const url = () => evaluate('location.href');

async function fill(selector, value) {
  const ok = await evaluate(`(() => {
    const el = document.querySelector(${JSON.stringify(selector)});
    if (!el) return false;
    el.focus();
    el.value = ${JSON.stringify(value)};
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    return true;
  })()`);
  if (!ok) throw new Error(`field not found: ${selector}`);
}

async function submit(selector) {
  // Scope to the main content area: the page header also contains a
  // logout form, and a bare querySelector('form') would pick that one.
  const ok = await evaluate(`(() => {
    const el = document.querySelector('main ' + ${JSON.stringify(selector)});
    if (!el) return false;
    el.requestSubmit ? el.requestSubmit() : el.submit();
    return true;
  })()`);
  if (!ok) throw new Error(`form not found in main: ${selector}`);
}

async function login(user, pass) {
  await goto(`${BASE}/login/`);
  await fill('#id_username', user);
  await fill('#id_password', pass);
  await submit('form');
  await sleep(1600);
  const who = await evaluate(
    'document.querySelector(".site-nav .who") ? document.querySelector(".site-nav .who").innerText : "(not signed in)"'
  );
  if (!who.includes(user)) throw new Error(`login failed for ${user}: header says "${who}"`);
  console.log('  signed in as', user);
}

async function logout() {
  await evaluate(`(() => {
    const f = document.querySelector('header form.inline-form button');
    if (f) { f.click(); return true; }
    return false;
  })()`);
  await sleep(1500);
}

const log = [];
async function record(name, note, expect) {
  const body = await text();
  const currentUrl = await url();
  if (expect && !expect.test(body)) {
    throw new Error(`[${name}] expectation failed: ${expect}\n--- got ---\n${body.slice(0, 700)}`);
  }
  log.push({ name, note, url: currentUrl, body: body.slice(0, 1500) });
  await shot(name);
  console.log(`  ok ${name}`);
}

// --- capture -------------------------------------------------------------
console.log('capturing...');

// 1. Guest homepage: author introduction with identity details + project list
await goto(`${BASE}/`);
await record('01-homepage-guest',
  'Guest sees the public homepage: author introduction, identity details and the project list',
  /Ziyue Zhan[\s\S]*2025681022[\s\S]*Shenzhen University[\s\S]*Project 2[\s\S]*Project 1/);

// 2. Guest opens the first project post
await goto(`${BASE}/post/5/`);
await record('02-post-detail-guest',
  'Guest reads the full text of a project write-up without signing in',
  /OpenCLIP ViT-B\/32[\s\S]*Patch embedding[\s\S]*Results/);

// 3. Guest tries to add a post -> sign-in required
await goto(`${BASE}/post/new/`);
await record('03-guest-add-post-redirect',
  'Guest tries to add a post and is sent to the sign-in page',
  /You need to log in to publish or edit posts/);
if (!(await url()).includes('/login/')) throw new Error('guest was not redirected to login');

// 4. Guest tries to edit -> sign-in required
await goto(`${BASE}/post/5/edit/`);
await record('04-guest-edit-post-redirect',
  'Guest tries to edit a post and is sent to the sign-in page',
  /You need to log in to publish or edit posts/);
if (!(await url()).includes('/login/')) throw new Error('guest was not redirected to login');

// 5. Login page itself
await goto(`${BASE}/login/`);
await record('05-login-page', 'The sign-in page a guest is redirected to', /Username[\s\S]*Password/);

// 6. Ziyue signs in and sees the homepage
await login('ziyue', 'ziyue-pass-123');
await goto(`${BASE}/`);
await record('06-homepage-signed-in',
  'Homepage with Ziyue Zhan signed in', /Signed in as[\s\S]*ziyue/);

// 7. New post form
await goto(`${BASE}/post/new/`);
await record('07-new-post-form',
  'New post form: a title field and a text field, nothing else',
  /Title[\s\S]*Text[\s\S]*Publish post/);

const NEW_TITLE = 'Notes on writing a numerical-computing project report';
await fill('#id_title', NEW_TITLE);
await fill('#id_text',
  'A project report is not a transcript of what you did. It is an argument about what you did.\n\n' +
  'The structure that worked for me was: state the goal in one sentence, show the pipeline so the reader knows the shape of the work, then give the numbers and explain what they mean. The last part is the one that matters — a table of errors only tells the reader that something passed. It takes a paragraph to say why the residual is where it is.');
await submit('form');
await sleep(1800);
await record('08-ziyue-new-post-saved',
  'Ziyue publishes a new post - it shows her name as owner',
  new RegExp(NEW_TITLE + '[\\s\\S]*ziyue'));

// 9. Ziyue edits the title of her own project post
const projectPostId = 5;
await goto(`${BASE}/post/${projectPostId}/`);
await record('09-post-before-edit',
  'The project post before the edit', /Re-implementing OpenCLIP ViT-B\/32/);

await goto(`${BASE}/post/${projectPostId}/edit/`);
await record('10-edit-form-owner',
  'Edit form loaded with the existing title and text',
  /Edit post[\s\S]*Re-implementing OpenCLIP/);

const EDITED_TITLE = 'Project 1 · Re-implementing OpenCLIP ViT-B/32 in pure NumPy (edited)';
await fill('#id_title', EDITED_TITLE);
await submit('form');
await sleep(1800);
await record('11-ziyue-edit-saved',
  'Ziyue saves the edit; the same post now shows its new title',
  new RegExp(EDITED_TITLE.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
if (!(await url()).includes(`/post/${projectPostId}/`)) {
  throw new Error('edit did not land on the same post');
}

// 12. Kai signs in and tries to edit Ziyue's post
await logout();
await login('kai', 'kai-pass-123');
await goto(`${BASE}/post/${projectPostId}/edit/`);
await record('12-kai-edit-refused',
  'Kai tries to edit Ziyue\u2019s post; the change is refused',
  /Access denied|not allowed/i);
if (!(await url()).includes(`/post/${projectPostId}/edit/`)) {
  throw new Error('Kai was not blocked on the edit view');
}

// 13. Kai can still read it
await goto(`${BASE}/post/${projectPostId}/`);
await record('13-kai-view-ziyue-post',
  'Kai can still read the post, and is told it is not his to edit',
  new RegExp(EDITED_TITLE.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '[\\s\\S]*belongs to ziyue'));

// 14. Kai publishes his own post
await goto(`${BASE}/post/new/`);
await fill('#id_title', 'A note on reading someone else\u2019s code');
await fill('#id_text',
  'The single most useful thing I learned this term was to read code that was not written for me.\n\n' +
  'Not the documentation, not the tutorial - the actual implementation. When a function does something I do not understand, I read it until I do, and then I write down what it was that confused me.\n\n' +
  'That habit turns out to be worth more than any single framework I have learned.');
await submit('form');
await sleep(1800);
await record('14-kai-own-post',
  'Kai publishes his own post successfully',
  /A note on reading someone else[\s\S]*kai/);

// 15. Homepage with everything
await goto(`${BASE}/`);
await record('15-homepage-all-posts',
  'Homepage lists every post by date, newest first',
  /A note on reading someone else[\s\S]*Project 2[\s\S]*Project 1/);

// 16. Admin site
await logout();
await login('ziyue', 'ziyue-pass-123');
await goto(`${BASE}/admin/`);
await record('16-admin-blogpost-list',
  'Admin site: BlogPost is registered and the superuser is signed in',
  /Blog posts/);

await goto(`${BASE}/admin/blogs/blogpost/`);
await record('17-admin-blogpost-rows',
  'Admin site: BlogPost rows with title, owner and date added',
  /TITLE[\s\S]*OWNER[\s\S]*DATE ADDED[\s\S]*ziyue/);

writeFileSync(join(OUT, 'capture-log.json'), JSON.stringify(log, null, 2));
console.log('done');

edge.kill();
process.exit(0);
