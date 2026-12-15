import { spawn } from 'node:child_process';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';

const server = spawn('python', ['-m', 'http.server', '8765', '--bind', '127.0.0.1'], {
  cwd: process.cwd(), stdio: 'ignore'
});
let browser;
try {
  let ready = false;
  for (let i = 0; i < 50; i++) {
    try { const r = await fetch('http://127.0.0.1:8765/'); if (r.ok) { ready = true; break; } } catch {}
    await delay(200);
  }
  if (!ready) throw new Error('local HTTP server did not become ready');

  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
  const response = await page.goto('http://127.0.0.1:8765/web/browser_runtime_smoke.html', { waitUntil: 'load' });
  if (!response?.ok()) throw new Error('browser smoke page did not load');
  await page.waitForFunction(() => document.querySelector('#result')?.dataset.status === 'ready', { timeout: 10000 });
  const result = JSON.parse(await page.locator('#result').textContent());
  if (result.floor_id !== '00' || result.hp !== 1000 || result.attack !== 10 || result.defense !== 10)
    throw new Error('GameRuntime reset state mismatch: ' + JSON.stringify(result));
  if (result.monster_count !== 33) throw new Error('browser did not load all 33 original monster records');
  if (result.swf_sha256 !== '04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9')
    throw new Error('browser combat resource SWF pin mismatch');
  const expectedMoney = [300, 600, 900, 1200];
  const expectedArrows = [3, 1, 2, 4];
  const expectedCells = [[4, 5], [5, 4], [5, 6], [6, 5]];
  if (!Array.isArray(result.floor22_trace) || result.floor22_trace.length !== 4)
    throw new Error('browser did not execute the four-step original Floor 22 trace');
  result.floor22_trace.forEach((step, index) => {
    if (step.arrow !== expectedArrows[index] || step.event !== 'pickup_money_300' ||
        step.money !== expectedMoney[index] || step.row !== 5 || step.col !== 5 ||
        !Array.isArray(step.changed_cells) || step.changed_cells.length !== 1 ||
        step.changed_cells[0].row !== expectedCells[index][0] ||
        step.changed_cells[0].col !== expectedCells[index][1] ||
        step.changed_cells[0].before !== 39 || step.changed_cells[0].after !== 0)
      throw new Error('Floor 22 browser step mismatch at index ' + index + ': ' + JSON.stringify(step));
  });
  if (errors.length) throw new Error('browser console/page errors: ' + errors.join(' | '));
  console.log('CHROMIUM_BROWSER_RUNTIME_FLOOR22_STEP_TRACE_OK');
  console.log(JSON.stringify(result));
} finally {
  if (browser) await browser.close();
  server.kill('SIGTERM');
}
