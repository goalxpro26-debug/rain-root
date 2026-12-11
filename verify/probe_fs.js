// Rain Root — where does sys.save actually write?
// Boots the game, wins L1 via the bot, then inspects the Emscripten
// virtual FS (Module.FS) and the IndexedDB FILE_DATA store to find
// the rain_root save file (or prove it is absent).
const { chromium } = require('/home/hatch/workspace/tools/pw-shot/node_modules/playwright-core');
const path = require('path');

const OUT = __dirname;
const url = process.argv[2];
if (!url) { console.error('usage: node probe_fs.js <game-url>'); process.exit(2); }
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

async function fsDump(page) {
  return await page.evaluate(() => {
    const out = { module: typeof window.Module, fs: false, root: null, data: null, save: null };
    const M = window.Module;
    if (!M || !M.FS) return out;
    out.fs = true;
    const tryDir = (p) => {
      try { return M.FS.readdir(p); } catch (e) { return 'ERR ' + e.message; }
    };
    out.root = tryDir('/');
    out.data = tryDir('/data');
    // Find the save file by walking likely paths.
    const candidates = ['/data/rain_root', '/data/save/rain_root',
      '/save/rain_root', '/rain_root', '/data/.Defold/rain_root'];
    for (const c of candidates) {
      try {
        const stat = M.FS.stat(c);
        out.save = c + ' size=' + stat.size;
        break;
      } catch (e) { /* not there */ }
    }
    return out;
  });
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
  const consoleLines = [];
  page.on('console', (m) => { consoleLines.push(m.type() + ': ' + m.text().slice(0, 200)); });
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
  console.log('boot: ' + JSON.stringify(await fsDump(page)));
  await guiClick(page, 568, 185);
  s = await waitState(page, (x) => x.screen === 'play', 15000);
  s = await tapKeyExpect(page, 'a', (x) => x.auto === '1', 30000);
  s = await waitState(page, (x) => x.screen === 'win', 600000);
  console.log('L1 win: score=' + s.score);
  await sleep(5000);
  console.log('after win: ' + JSON.stringify(await fsDump(page)));
  const idb = await page.evaluate(async () => {
    try {
      const db = await new Promise((res, rej) => {
        const r = indexedDB.open('/data');
        r.onsuccess = () => res(r.result);
        r.onerror = () => rej(r.error);
      });
      const keys = await new Promise((res) => {
        const tx = db.transaction('FILE_DATA', 'readonly');
        const req = tx.objectStore('FILE_DATA').getAllKeys();
        req.onsuccess = () => res(req.result.map(String));
        req.onerror = () => res([]);
      });
      db.close();
      return keys;
    } catch (e) { return ['ERR ' + e.message]; }
  });
  console.log('IDB FILE_DATA keys: ' + JSON.stringify(idb));
  const saveLogs = consoleLines.filter((l) => /save|rain_root|IDB|syncfs/i.test(l));
  console.log('save-related console lines: ' + JSON.stringify(saveLogs.slice(0, 10)));
  await browser.close();
})().catch((e) => { console.error('PROBE CRASH:', e); process.exit(2); });
