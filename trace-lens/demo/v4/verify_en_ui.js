// Quick render check of the LOCAL English graph-explorer.html.
// Captures page/console errors and 4 key states for visual verification.
const { chromium } = require('playwright-core');
const { pathToFileURL } = require('url');
const fs = require('fs');

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const LOCAL = 'D:\\桌面\\Relate by Neo4j Hackathon\\trace-lens\\docs\\graph-explorer.html';
const OUT = 'C:\\Users\\Admin\\AppData\\Local\\Temp\\tracelens-v6\\ui-check';
fs.mkdirSync(OUT, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch({
    executablePath: CHROME, headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--force-color-profile=srgb', '--hide-scrollbars']
  });
  const ctx = await browser.newContext({
    viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1, locale: 'en-US'
  });
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push('PAGEERROR ' + e.message.slice(0, 220)));
  page.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text().slice(0, 220)); });

  const url = pathToFileURL(LOCAL).href;
  console.log('goto', url);
  await page.goto(url, { waitUntil: 'load', timeout: 90000 });
  await page.waitForSelector('button.mode[data-mode]', { timeout: 30000 });
  await page.waitForFunction(() =>
    [...document.querySelectorAll('svg')].some(s => s.querySelectorAll('circle,path,line,rect,g').length > 30),
    { timeout: 30000 }).catch(() => console.log('WARN primitives'));
  await sleep(9000);

  async function scrollGraph() {
    await page.evaluate(() => {
      const svgs = [...document.querySelectorAll('svg')].filter(s => {
        const b = s.getBoundingClientRect(); return b.width > 500 && b.height > 250;
      });
      svgs.sort((a, b) => b.getBoundingClientRect().width * b.getBoundingClientRect().height -
                         a.getBoundingClientRect().width * a.getBoundingClientRect().height);
      if (svgs[0]) svgs[0].scrollIntoView({ block: 'center' });
    });
    await sleep(1400);
  }
  async function tab(i) { await page.locator(`button.tab[data-i="${i}"]`).first().click(); await sleep(5200); }
  async function mode(m) { await page.locator(`button.mode[data-mode="${m}"]`).first().click(); await sleep(4200); }
  async function shot(n) { await scrollGraph(); await page.screenshot({ path: `${OUT}\\${n}.png` }); console.log('shot', n); }

  await shot('01-home-conv');
  await tab('1'); await mode('Q6'); await sleep(1500);
  try {
    await page.locator('svg g').filter({ hasText: 'pv:requests:2.2.0' }).first().click({ force: true, timeout: 4000 });
    await sleep(2500);
  } catch (e) { console.log('node click skip', e.message.slice(0, 90)); }
  await shot('02-q6');
  await tab('2'); await sleep(1500); await shot('03-scan-selfcheck');
  await tab('0'); await mode('Q9'); await sleep(1500); await shot('04-q9');

  console.log('ERRORS:', JSON.stringify(errs, null, 1));
  await browser.close();
  console.log('DONE');
})().catch(e => { console.error('FATAL', e); process.exit(1); });
