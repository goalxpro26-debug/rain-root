// Rain Root — focused save/load probe.
// Loads the game over file://, wins L1 via the bot, waits for the
// IDBFS sync, dumps the page's storage state, reloads, and reports
// whether the unlock survived. Also reports window.gdsdk.
const { chromium } = require('/home/hatch/workspace/tools/pw-shot/node_modules/playwright-core');
const path = require('path');

const OUT = __dirname;
const url = process.argv[2];
if (!url) { console.error('usage: node probe_save.js <game-url>'); process.exit(2); }
const W = 1136, H = 640;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function state(page) {
  const title = await page.title();
  const m = {};
  title.split('|').forEach((part) => {
    const kv = part.split('=');
    if (kv.length === 2) m[kv[0]] = kv[1];
  });
  return m;
}
async function waitState(page, pred, timeoutMs) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    const s = await state(page);
    if (pred(s)) return s;
    await sleep(100);
  }
  return await state(page);
}
async function heldClick(page, x, y, holdMs) {
  await page.mouse.move(x, y);
  await page.mouse.down();
  await sleep(holdMs || 3000);
  await page.mouse.up();
  await sleep(400);
}
async function guiClick(page, x, y) { await heldClick(page, x, H - y); }
async function tapKeyExpect(page, key, pred, timeoutMs) {
  for (let attempt = 0; attempt < 4; attempt++) {
    const t0 = Date.now();
    const wasTrue = pred(await state(page));
    await page.keyboard.down(key);
    let s = await state(page);
    while (Date.now() - t0 < 2500) {
      if (!wasTrue && pred(s) && Date.now() - t0 >= 1200) break;
      await sleep(100);
      s = await state(page);
    }
    await page.keyboard.up(key);
    await sleep(300);
    s = await waitState(page, pred, timeoutMs);
    if (pred(s)) return s;
  }
  return await state(page);
}

(async () => {
  const browser = await chromium.launch({
    executablePath: '/opt/meta-chromium/chrome',
    args: ['--no-sandbox', '--disable-dev-shm-usage',
      '--allow-file-access-from-files',
      '--use-gl=angle', '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
      '--hatch-webgl-allowed-domains-file=' + path.join(OUT, 'webgl-policy-all.txt'),
      '--hatch-webgl-allowed-domains-sha256=8097045f0459c96c4cdc76e3a1af4e0f43f640b4b59c43d6db35e3641c0264c6',
      '--autoplay-policy=no-user-gesture-required',
      '--disable-features=LocalNetworkAccessChecks,BlockInsecurePrivateNetworkRequests,local-network-access-check',
      '--proxy-server=http://127.0.0.1:3129',
      '--proxy-bypass-list=localhost,127.0.0.1',
      '--js-flags=--max-old-space-size=1024',
      '--single-process',
      '--ignore-certificate-errors'],
  });
  const page = await browser.newPage({
    viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  page.on('pageerror', (e) => {
    if (!e.message.includes('browsingTopics')) console.log('PAGEERROR: ' + e.message.slice(0, 200));
  });

  await page.goto(url, { waitUntil: 'load', timeout: 180000 });
  await sleep(2000);
  await page.evaluate(() => {
    const w = document.getElementById('running-from-file-warning');
    if (w) w.style.display = 'none';
    EngineLoader.load('canvas', 'RainRoot');
  });
  await sleep(9000);
  let s = await waitState(page, (x) => x.screen === 'title', 30000);
  console.log('boot title, unlocked=' + s.unlocked + ' gdsdk=' +
    await page.evaluate(() => typeof window.gdsdk));
  // Win L1 via the bot.
  await guiClick(page, 568, 185);
  s = await waitState(page, (x) => x.screen === 'play', 15000);
  s = await tapKeyExpect(page, 'a', (x) => x.auto === '1', 30000);
  s = await waitState(page, (x) => x.screen === 'win', 600000);
  console.log('L1 win: score=' + s.score + ' stars=' + s.stars + ' screen=' + s.screen);
  // Let the win panel appear, then NEXT LEVEL and assert L2.
  await sleep(1500);
  await guiClick(page, 568, 200); // NEXT LEVEL -> L2
  s = await waitState(page, (x) => x.screen === 'play' && parseInt(x.level || '0') === 2, 15000);
  console.log('after NEXT LEVEL: screen=' + s.screen + ' level=' + s.level);
  await guiClick(page, 990, 622); // MENU -> title
  s = await waitState(page, (x) => x.screen === 'title', 15000);
  console.log('before reload: screen=' + s.screen + ' unlocked=' + s.unlocked);
  // Wait for the IDBFS sync, then dump the IndexedDB contents.
  await sleep(15000);
  const storage = await page.evaluate(async () => {
    const dbs = await indexedDB.databases().catch(() => []);
    const lsKeys = [];
    try { for (let i = 0; i < localStorage.length; i++) lsKeys.push(localStorage.key(i)); } catch (e) {}
    let fileKeys = [];
    try {
      const db = await new Promise((res, rej) => {
        const r = indexedDB.open('/data');
        r.onsuccess = () => res(r.result);
        r.onerror = () => rej(r.error);
      });
      const stores = Array.from(db.objectStoreNames);
      for (const store of stores) {
        const keys = await new Promise((res) => {
          const tx = db.transaction(store, 'readonly');
          const req = tx.objectStore(store).getAllKeys();
          req.onsuccess = () => res(req.result.map(String));
          req.onerror = () => res([]);
        });
        fileKeys.push(store + ': ' + keys.join(', '));
      }
      db.close();
    } catch (e) { fileKeys.push('idb read error: ' + e.message); }
    return { dbs: dbs.map((d) => d.name), lsKeys, fileKeys };
  });
  console.log('storage before reload: ' + JSON.stringify(storage));
  // Reload in the same browser context.
  await page.goto(url, { waitUntil: 'load', timeout: 180000 });
  await sleep(2000);
  await page.evaluate(() => {
    const w = document.getElementById('running-from-file-warning');
    if (w) w.style.display = 'none';
    EngineLoader.load('canvas', 'RainRoot');
  });
  await sleep(9000);
  s = await waitState(page, (x) => x.screen === 'title', 30000);
  console.log('after reload: unlocked=' + s.unlocked +
    ' (expect 2 if the save persisted)');
  console.log(s.unlocked >= '2' ? 'SAVE/LOAD: PASS' : 'SAVE/LOAD: FAIL');
  await browser.close();
})().catch((e) => { console.error('PROBE CRASH:', e); process.exit(2); });
