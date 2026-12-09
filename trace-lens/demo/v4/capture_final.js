// Correct narrative capture of the REAL product UI from the LOCAL English
// build (file://). Main tabs are selected by data-i (language-independent),
// THEN the Q6/Q9 highlight modes. Produces live-*.png at 2x DPR.
const { chromium } = require('playwright-core');
const { pathToFileURL } = require('url');
const path = require('path');
const fs = require('fs');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const LOCAL = 'D:\\桌面\\Relate by Neo4j Hackathon\\trace-lens\\docs\\graph-explorer.html';
const OUT = 'C:\\Users\\Admin\\AppData\\Local\\Temp\\tracelens-v6\\ui';
fs.mkdirSync(OUT, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch({
    executablePath: CHROME, headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--force-color-profile=srgb', '--hide-scrollbars']
  });
  const ctx = await browser.newContext({
    viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2, locale: 'en-US'
  });
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push('PAGEERROR ' + e.message.slice(0, 160)));
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text().slice(0, 160)); });

  const used = pathToFileURL(LOCAL).href;
  console.log('goto local', used);
  await page.goto(used, { waitUntil: 'load', timeout: 60000 });
  await page.waitForSelector('button.mode[data-mode]', { timeout: 30000 });
  await page.waitForFunction(() =>
    [...document.querySelectorAll('svg')].some(s => s.querySelectorAll('circle,path,line,rect,g').length > 30),
    { timeout: 30000 }).catch(() => console.log('WARN primitives wait'));
  await sleep(11000);

  const btns = await page.$$eval('button', bs =>
    bs.map(b => ({ t: (b.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 46), c: b.className, d: JSON.stringify(b.dataset) })));
  console.log('ALL BUTTONS:', JSON.stringify(btns));

  async function titles(tag) {
    const t = await page.evaluate(() => {
      const out = [];
      for (const e of document.querySelectorAll('h1,h2,h3,.title,[class*=title],[class*=heading]')) {
        const tx = (e.innerText || '').trim().replace(/\s+/g, ' ');
        if (/nodes\s*[\d,]+\s*·\s*relationships/.test(tx)) out.push(tx.slice(0, 90));
      }
      return [...new Set(out)].slice(0, 5);
    });
    console.log(`[${tag}]`, JSON.stringify(t));
  }
  async function scrollGraph() {
    await page.evaluate(() => {
      const svgs = [...document.querySelectorAll('svg')].filter(s => {
        const b = s.getBoundingClientRect(); return b.width > 500 && b.height > 250;
      });
      svgs.sort((a, b) => b.getBoundingClientRect().width * b.getBoundingClientRect().height -
                         a.getBoundingClientRect().width * a.getBoundingClientRect().height);
      if (svgs[0]) svgs[0].scrollIntoView({ block: 'center' });
    });
    await sleep(1300);
  }
  async function clickTab(i) {
    const loc = page.locator(`button.tab[data-i="${i}"]`).first();
    await loc.waitFor({ timeout: 8000 });
    await loc.click();
    await sleep(5500);
  }
  async function clickMode(m) {
    await page.locator(`button.mode[data-mode="${m}"]`).first().click();
    await sleep(4800);
  }
  async function shot(name) {
    await scrollGraph();
    await page.screenshot({ path: path.join(OUT, name + '.png') });
    console.log('saved', name);
  }

  // 1) single-scene provenance tab -> Q6 path (the key shot)
  try {
    await clickTab('1'); await titles('prov-tab');
    await clickMode('Q6'); await titles('prov-q6');
    await shot('live-prov-q6');
  } catch (e) { console.log('prov-q6 FAIL', e.message.slice(0, 180)); }

  // 2) single-scene ALL (full 19-node provenance graph)
  try {
    await clickMode('ALL'); await sleep(1800);
    await shot('live-prov-all');
  } catch (e) { console.log('prov-all FAIL', e.message.slice(0, 180)); }

  // 3) batch 8-package scan tab -> self-check panel (used for s6)
  try {
    await clickTab('2'); await titles('scan-tab');
    await shot('live-scan-all');
  } catch (e) { console.log('scan FAIL', e.message.slice(0, 180)); }

  // 4) convergence tab -> Q9 cross-model
  try {
    await clickTab('0'); await titles('conv-tab');
    await clickMode('Q9'); await titles('conv-q9');
    await shot('live-conv-q9');
  } catch (e) { console.log('conv-q9 FAIL', e.message.slice(0, 180)); }

  console.log('ERRS', JSON.stringify(errs.slice(0, 5)));
  await browser.close();
  console.log('DONE');
})().catch(e => { console.error('FATAL', e); process.exit(1); });
