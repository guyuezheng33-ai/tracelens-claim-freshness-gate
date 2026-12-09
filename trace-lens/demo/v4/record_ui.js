// Record a REAL interactive walkthrough of the LOCAL English product UI
// (headless system Chrome driving docs/graph-explorer.html via file://).
// Produces build/ui/record-ui.webm. Every step is a real click; timestamps
// are logged (the [x.xs] lines) for aligning the v6 cut.
const { chromium } = require('playwright-core');
const { pathToFileURL } = require('url');
const path = require('path');
const fs = require('fs');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const LOCAL_HTML = 'D:\\桌面\\Relate by Neo4j Hackathon\\trace-lens\\docs\\graph-explorer.html';
const URL = pathToFileURL(LOCAL_HTML).href;
const OUT = 'C:\\Users\\Admin\\AppData\\Local\\Temp\\tracelens-v6\\build\\ui';
fs.mkdirSync(OUT, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const t0 = Date.now();
const log = m => console.log(`[${((Date.now() - t0) / 1000).toFixed(1)}s] ${m}`);

(async () => {
  const browser = await chromium.launch({
    executablePath: CHROME, headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--force-color-profile=srgb', '--hide-scrollbars']
  });
  const ctx = await browser.newContext({
    viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1, locale: 'en-US',
    recordVideo: { dir: OUT, size: { width: 1600, height: 900 } }
  });
  const page = await ctx.newPage();
  page.on('pageerror', e => log('PAGEERROR ' + e.message.slice(0, 120)));

  log('goto ' + URL);
  await page.goto(URL, { waitUntil: 'load', timeout: 90000 });
  await page.waitForSelector('button.mode[data-mode]', { timeout: 30000 });
  await page.waitForFunction(() =>
    [...document.querySelectorAll('svg')].some(s => s.querySelectorAll('circle,path,line,rect,g').length > 30),
    { timeout: 30000 }).catch(() => log('WARN primitives wait'));
  await sleep(11000);
  log('loaded; start flow');

  async function scrollGraph() {
    await page.evaluate(() => {
      const svgs = [...document.querySelectorAll('svg')].filter(s => {
        const b = s.getBoundingClientRect(); return b.width > 500 && b.height > 250;
      });
      svgs.sort((a, b) => b.getBoundingClientRect().width * b.getBoundingClientRect().height -
                         a.getBoundingClientRect().width * a.getBoundingClientRect().height);
      const s = svgs[0];
      if (s) { const r = s.getBoundingClientRect(); window.scrollTo({ top: window.scrollY + r.top - 110, behavior: 'smooth' }); }
    });
    await sleep(1700);
  }
  async function tab(i) { await page.locator(`button.tab[data-i="${i}"]`).first().click(); log('tab->' + i); await sleep(5600); }
  async function mode(m) { await page.locator(`button.mode[data-mode="${m}"]`).first().click(); log('mode->' + m); await sleep(4900); }

  // 1) home: convergence ALL, then scroll to graph
  await sleep(3500); log('hold home metrics');
  await scrollGraph(); await sleep(3200); log('convergence graph');

  // 2) single-scene provenance -> Q6 multi-hop path (core)
  await tab('1'); await scrollGraph(); await sleep(1400);
  await mode('Q6'); await sleep(2600);
  try {
    const g = page.locator('svg g').filter({ hasText: 'pv:requests:2.2.0' }).first();
    await g.click({ force: true, timeout: 4000 });
    log('clicked node pv:requests:2.2.0');
    await sleep(3200);
  } catch (e) { log('node click skipped: ' + e.message.slice(0, 90)); }

  // 3) batch 8-package scan -> self-check panel
  await tab('2'); await scrollGraph(); await sleep(3800); log('scan tab held');

  // 4) back to convergence -> Q9 cross-model convergence (second highlight)
  await tab('0'); await scrollGraph(); await sleep(1400);
  await mode('Q9'); await sleep(6800); log('Q9 held');
  await sleep(2200);

  const vp = page.video() ? await page.video().path() : null;
  log('closing; raw video=' + vp);
  await ctx.close();
  await browser.close();
  if (vp && fs.existsSync(vp)) {
    const dest = path.join(OUT, 'record-ui.webm');
    fs.copyFileSync(vp, dest);
    log('COPIED ' + dest + ' ' + Math.round(fs.statSync(dest).size / 1024) + 'KB');
  } else {
    log('NO VIDEO FILE');
  }
  log('DONE');
})().catch(e => { console.error('FATAL', e); process.exit(1); });
