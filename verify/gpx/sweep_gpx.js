// Rain Root — full 12-level autoplay sweep, GamePix build with Playwright.
// Usage: node sweep_levels.js <game-url>  (file:// .../dist/html5/Rain Root/index.html)
// Records per level: score, time, missionok, stars, won/lost, and
// compares score against the star thresholds and mission targets in
// main/levels.lua (STARS table). Writes verify/gpx/sweep_results.json.
const { chromium } = require('/home/hatch/workspace/tools/pw-shot/node_modules/playwright-core');
const fs = require('fs');
const path = require('path');

const OUT = __dirname;
const url = process.argv[2];
if (!url) { console.error('usage: node sweep_levels.js <game-url>'); process.exit(2); }

const W = 1136, H = 640;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function heldClick(page, x, y, holdMs) {
  await page.mouse.move(x, y);
  await page.mouse.down();
  await sleep(holdMs || 3000);
  await page.mouse.up();
  await sleep(400);
}
async function guiClick(page, x, y, holdMs) {
  await heldClick(page, x, H - y, holdMs);
}
async function state(page) {
  const title = await page.title();
  const m = {};
  title.split('|').forEach((part) => {
    const kv = part.split('=');
    if (kv.length === 2) m[kv[0]] = kv[1];
  });
  return m;
}
async function waitState(page, pred, timeoutMs, label, quiet) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    const s = await state(page);
    if (pred(s)) return s;
    await sleep(100);
  }
  const s = await state(page);
  if (!quiet) console.log('TIMEOUT: ' + label + ' last state: ' + JSON.stringify(s));
  return s;
}
async function clickExpect(page, x, y, pred, timeoutMs, label) {
  for (let attempt = 0; attempt < 3; attempt++) {
    await guiClick(page, x, y);
    const s = await waitState(page, pred, timeoutMs, label, true);
    if (pred(s)) return s;
  }
  return await state(page);
}
async function tapKeyExpect(page, key, pred, timeoutMs, label, quiet) {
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
    s = await waitState(page, pred, timeoutMs, label, true);
    if (pred(s)) return s;
  }
  return await state(page);
}
async function ensureBotOff(page) {
  const cur = await state(page);
  if (cur.auto === '0') return cur;
  return await tapKeyExpect(page, 'a', (x) => x.auto === '0', 30000, 'autoplay off', true);
}
// Level-select grid: 4 cols x 3 rows, centres x 218+col*240, y 460-row*150.
function levelXY(n) {
  const col = (n - 1) % 4, row = Math.floor((n - 1) / 4);
  return [218 + col * 240, 460 - row * 150];
}
async function winToLevels(page) {
  const cur = await state(page);
  const y = parseInt(cur.level || '0') >= 12 ? 115 : 30;
  return await clickExpect(page, 568, y, (x) => x.screen === 'levels', 15000, 'win -> levels');
}
async function backToTitle(page) {
  let s = await state(page);
  for (let i = 0; i < 4 && s.screen !== 'title'; i++) {
    if (s.screen === 'win') {
      s = await winToLevels(page);
      if (s.screen === 'levels') {
        s = await clickExpect(page, 568, 70, (x) => x.screen === 'title', 15000, 'levels -> title');
      }
    } else if (s.screen === 'lose') {
      s = await clickExpect(page, 568, 160,
        (x) => x.screen === 'levels' || x.screen === 'title', 15000, 'lose -> levels/title');
      if (s.screen === 'levels') {
        s = await clickExpect(page, 568, 70, (x) => x.screen === 'title', 15000, 'levels -> title');
      }
    } else if (s.screen === 'play') {
      s = await clickExpect(page, 990, 622, (x) => x.screen === 'title', 15000, 'play -> title');
    } else if (s.screen === 'levels') {
      s = await clickExpect(page, 568, 70, (x) => x.screen === 'title', 15000, 'levels -> title');
    } else break;
    s = await state(page);
  }
  return s;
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
    if (e.message.includes('browsingTopics')) return;
    console.log('PAGEERROR: ' + e.message.slice(0, 300));
  });
  page.on('console', (m) => {
    const t = m.text();
    if (m.type() === 'error' && !/gamedistribution|GD_|gdsdk|pubmatic|headerlift|googleads|doubleclick/i.test(t)) {
      console.log('CONSOLE ERROR: ' + t.slice(0, 300));
    }
  });

  await page.goto(url, { waitUntil: 'load', timeout: 180000 });
  if (url.startsWith('file://')) {
    await sleep(2000);
    await page.evaluate(() => {
      if (location.protocol !== 'file:') return;
      const w = document.getElementById('running-from-file-warning');
      if (w) w.style.display = 'none';
      EngineLoader.load('canvas', 'RainRoot');
    });
  }
  await sleep(9000);
  let s = await waitState(page, (x) => x.screen === 'title', 30000, 'title state');
  console.log('title: ' + JSON.stringify(s));
  s = await tapKeyExpect(page, 'u', (x) => parseInt(x.unlocked || '0') === 12, 30000, 'U unlock all', true);
  console.log('unlocked all: ' + s.unlocked);

  // Star thresholds and mission targets from main/levels.lua
  // (M.STARS[level] = {1-star, 2-star, 3-star}; M.MISSIONS rotates
  // score / lose-none / clean-digs).
  const STARS = {
    1: [550, 750, 880], 2: [600, 800, 950], 3: [650, 850, 1000],
    4: [700, 900, 1050], 5: [750, 950, 1100], 6: [800, 1000, 1150],
    7: [850, 1050, 1200], 8: [900, 1100, 1250], 9: [950, 1150, 1300],
    10: [1000, 1200, 1350], 11: [1050, 1250, 1400], 12: [1100, 1300, 1450],
  };
  // Score missions (levels 1, 4, 7, 10); the rest are lose-none or
  // clean-digs, judged by the game's own missionok flag.
  const SCORE_MISSION = { 1: 700, 4: 800, 7: 900, 10: 950 };

  const results = [];
  for (let level = 1; level <= 12; level++) {
    s = await state(page);
    if (s.screen !== 'title') s = await backToTitle(page);
    if (s.auto !== '0') s = await ensureBotOff(page);
    if (s.hold !== '0') s = await tapKeyExpect(page, 'x', (x) => x.hold === '0', 30000, 'X released', true);
    await guiClick(page, 400, 95); // LEVELS
    s = await waitState(page, (x) => x.screen === 'levels', 15000, 'levels screen opens for L' + level, true);
    if (s.screen !== 'levels') {
      results.push({ level, won: false, error: 'levels screen did not open' });
      console.log('LEVEL ' + level + ': FAIL — levels screen did not open ' + JSON.stringify(s));
      continue;
    }
    const xy = levelXY(level);
    s = await clickExpect(page, xy[0], xy[1],
      (x) => x.screen === 'play' && parseInt(x.level || '0') === level,
      20000, 'level ' + level + ' tile');
    s = await waitState(page, (x) => x.screen === 'play' && parseInt(x.level || '0') === level,
      15000, 'level ' + level + ' starts', true);
    if (s.screen !== 'play') {
      results.push({ level, won: false, error: 'level did not start' });
      console.log('LEVEL ' + level + ': FAIL — did not start ' + JSON.stringify(s));
      continue;
    }
    s = await tapKeyExpect(page, 'a', (x) => x.auto === '1', 30000, 'autoplay on L' + level, true);
    s = await waitState(page, (x) => x.screen === 'win' || x.screen === 'lose',
      900000, 'level ' + level + ' ends', true);
    const won = s.screen === 'win';
    const score = parseInt(s.score || '0');
    const stars = parseInt(s.stars || '0');
    const missionok = s.missionok === '1';
    const clean = parseInt(s.clean || '0');
    const time = s.time;
    const missionTarget = SCORE_MISSION[level];
    const star1 = STARS[level][0], star2 = STARS[level][1], star3 = STARS[level][2];
    const missionPass = missionTarget ? score >= missionTarget : missionok;
    const starsPass = stars >= 2;
    console.log('LEVEL ' + level + ': ' + (won ? 'WON' : 'LOST') +
      ' score=' + score + ' time=' + time + ' mission=' + s.mission +
      ' missionok=' + missionok + ' clean=' + clean + ' stars=' + stars +
      ' | mission target ' + (missionTarget || 'lose-none/cleandig') + ' -> ' +
      (missionPass ? 'PASS' : 'MISS') +
      ' | 1-star ' + star1 + ' / 2-star ' + star2 + ' / 3-star ' + star3 + ' -> ' +
      (starsPass ? 'PASS' : 'MISS'));
    results.push({ level, won, score, time, mission: s.mission,
      missionok, clean, stars, missionPass, starsPass,
      served: s.served, lost: s.lost, dur: s.dur });
    s = await ensureBotOff(page);
    s = await backToTitle(page);
  }
  fs.writeFileSync(path.join(OUT, 'sweep_results.json'),
    JSON.stringify(results, null, 2));
  const wins = results.filter((r) => r.won).length;
  const missionPasses = results.filter((r) => r.missionPass).length;
  const starPasses = results.filter((r) => r.starsPass).length;
  console.log(`\nSWEEP: ${wins}/12 won, ${missionPasses}/12 missions, ${starPasses}/12 at 2+ stars`);
  await browser.close();
  process.exit((wins === 12 && missionPasses === 12 && starPasses === 12) ? 0 : 1);
})().catch((e) => { console.error('SWEEP CRASH:', e); process.exit(2); });
