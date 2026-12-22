/* Records the demo on the live site with on-screen captions; writes raw\*.webm and timeline.json (scene start times).
   Usage: node record.js [base url] */
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { chromium } = require('C:/Azure-Devops/Automation_Testing/IncomeCalculator-Automation-Testing/node_modules/playwright');

const BASE = process.argv[2] || 'https://evensteven-five.vercel.app';
const scenes = JSON.parse(fs.readFileSync(path.join(__dirname, 'scenes.json'), 'utf8'));
const duration = (id) => parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
  path.join(__dirname, 'audio', `${id}.wav`)]).toString()) * 1000;

const CAPTION_SCRIPT = `
  window.__cap = (text) => {
    let box = document.getElementById('__cap');
    if (!box) {
      box = document.createElement('div'); box.id = '__cap';
      box.style.cssText = 'position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;max-width:86%;' +
        'background:rgba(17,24,39,.88);color:#fff;font:600 22px/1.35 system-ui,Segoe UI,sans-serif;padding:12px 22px;' +
        'border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.25);text-align:center;transition:opacity .3s';
      document.body.appendChild(box);
    }
    box.textContent = text;
  };`;

(async () => {
  fs.rmSync(path.join(__dirname, 'raw'), { recursive: true, force: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 720 }, recordVideo: { dir: path.join(__dirname, 'raw'), size: { width: 1280, height: 720 } } });
  await context.addInitScript(CAPTION_SCRIPT);
  const page = await context.newPage();
  const t0 = Date.now();
  const timeline = [];
  const caption = async (text) => page.evaluate((t) => window.__cap && window.__cap(t), text).catch(() => {});

  async function scene(id, action) {
    const info = scenes.find((s) => s.id === id);
    const start = Date.now();
    timeline.push({ id, at: (start - t0) / 1000 });
    await caption(info.caption);
    if (action) await action();
    await caption(info.caption);
    const remaining = duration(id) + 700 - (Date.now() - start);
    if (remaining > 0) await page.waitForTimeout(remaining);
    console.log(id, ((Date.now() - start) / 1000).toFixed(1) + 's');
  }

  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  await scene('intro');
  await scene('read', async () => {
    await page.getByText('Try a sample one').click();
    await page.waitForURL(/\/bill\//, { timeout: 90000 });
    await page.waitForSelector('text=Who was there?', { timeout: 30000 });
    await page.waitForTimeout(1200);
  });
  await scene('people', async () => {
    const nameBox = page.getByPlaceholder('Add a name + Enter');
    for (const person of ['Alex', 'Sam', 'Priya']) { await nameBox.type(person, { delay: 70 }); await nameBox.press('Enter'); }
    await page.locator('select').selectOption('Alex');
    await page.getByPlaceholder('optional').type('alex@example.com', { delay: 35 });
  });
  await scene('story', async () => {
    await page.locator('textarea').scrollIntoViewIfNeeded();
    await page.locator('textarea').type('I had the pasta, Sam got the steak, Priya had the salad. Priya and I split the tiramisu, everyone shared the wine, bread and water.', { delay: 22 });
    await page.getByRole('button', { name: /Split it/ }).click();
  });
  await scene('result', async () => {
    await page.waitForSelector('text=Something not right?', { timeout: 90000 });
    await page.waitForTimeout(800);
    for (let i = 0; i < 6; i++) { await page.mouse.wheel(0, 260); await page.waitForTimeout(900); }
  });
  await scene('fix', async () => {
    await page.locator('textarea').scrollIntoViewIfNeeded();
    await page.locator('textarea').type("Actually Sam didn't have any wine", { delay: 30 });
    await page.getByRole('button', { name: /Update the split/ }).click();
    await page.waitForFunction(() => !document.body.innerText.includes('Working out who owes what'), null, { timeout: 90000 });
    await page.waitForTimeout(500);
    for (let i = 0; i < 4; i++) { await page.mouse.wheel(0, 300); await page.waitForTimeout(500); }
  });
  const billId = page.url().split('/bill/')[1];
  const bill = await (await page.request.get(`${BASE}/api/bills/${billId}`)).json();
  const sam = bill.shares.find((share) => share.person === 'Sam');
  await scene('pay', async () => {
    await page.goto(`${BASE}/pay/${sam.id}`, { waitUntil: 'networkidle' });
    await caption(scenes.find((s) => s.id === 'pay').caption);
    await page.waitForTimeout(1500);
  });
  await scene('outro', async () => {
    await page.goto(`${BASE}/`, { waitUntil: 'networkidle' });
  });
  await page.waitForTimeout(800);
  const total = (Date.now() - t0) / 1000;
  await context.close();
  await browser.close();
  fs.writeFileSync(path.join(__dirname, 'timeline.json'), JSON.stringify({ total, scenes: timeline }, null, 1));
  console.log('total', total.toFixed(1) + 's', '| shares:', bill.shares.map((s) => `${s.person} ${s.amount}`).join(', '));
})();
