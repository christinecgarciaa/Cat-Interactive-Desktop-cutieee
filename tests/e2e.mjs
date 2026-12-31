// Drives the real Electron app with real OS-level mouse input (xdotool), on Linux/Xvfb:
//   xvfb-run -a -s "-screen 0 1280x800x24" node tests/e2e.mjs
import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { _electron } = require('playwright');
const root = path.resolve(import.meta.dirname, '..');
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'buddy-e2e-'));
const shots = process.env.SHOTS;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const x = (...args) => execFileSync('xdotool', args.map(String)).toString().trim();
const errors = [];

async function launch() {
  const app = await _electron.launch({ cwd: root, executablePath: require(path.join(root, 'node_modules/electron')), args: ['--no-sandbox', `--user-data-dir=${profile}`, '.'] });
  const page = await app.firstWindow();
  page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(e.message));
  await page.waitForFunction(() => window.buddy);
  const main = (fn, arg) => app.evaluate(fn, arg);
  return {
    app, page, main,
    bounds: () => main(({ BrowserWindow }) => BrowserWindow.getAllWindows().find((w) => w.getTitle() === 'Pixel Buddy').getBounds()),
    anim: () => page.evaluate(() => window.buddy.anim.name),
    needs: () => page.evaluate(() => window.buddy.personality.values()),
    calm: () => page.evaluate(() => { const b = window.buddy; b.following = false; b.states.enter('idle', { force: true }); b.anim.playIdle(); b.autonomous.wait = 1e9; b.pokes = []; }),
  };
}
async function until(what, fn, ms = 8000) {
  for (const end = Date.now() + ms; Date.now() < end; await sleep(50)) if (await fn()) return;
  assert.fail(`timed out: ${what}`);
}
let n = 0;
const ok = (label) => console.log(`ok ${++n} - ${label}`);
const shot = (name) => { if (shots) execFileSync('import', ['-window', 'root', path.join(shots, `${name}.png`)]); };

x('mousemove', 5, 5);
let t = await launch();
await t.calm();
const w = await t.main(({ BrowserWindow }) => { const p = BrowserWindow.getAllWindows()[0]; return { b: p.getBounds(), top: p.isAlwaysOnTop(), resizable: p.isResizable(), visible: p.isVisible() }; });
assert.deepEqual([w.b.width, w.b.height, w.top, w.resizable, w.visible], [128, 128, true, false, true]);
ok('128x128, always on top, not resizable, visible');

assert.deepEqual(await t.page.evaluate(() => [typeof require, typeof process, Object.keys(window.buddyBridge).length]), ['undefined', 'undefined', 13]);
assert.equal(await t.page.evaluate(() => fetch('app://buddy/..%2fmain.js').then((r) => r.status)), 404);
errors.length = 0;   // the 404 above was on purpose
ok('page has no Node access and cannot read outside src/');

const drawn = await t.page.evaluate(() => { const c = document.querySelector('canvas'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let on = 0, soft = 0; for (let i = 3; i < d.length; i += 4) { on += d[i] === 255; soft += d[i] > 0 && d[i] < 255; } return { on, soft, corner: d[3], missing: window.buddy.anim.missing.size }; });
assert.ok(drawn.on > 3000 && drawn.soft === 0 && drawn.corner === 0 && drawn.missing === 0);
ok('cat is drawn with hard pixel edges on a transparent background; no sprites missing');
await sleep(200); shot('idle');

let b = await t.bounds(); let c = [b.x + 74, b.y + 90];
const before = await t.needs();
x('mousemove', ...c); await sleep(400); x('click', 1);
await until('petted', async () => (await t.anim()) === 'petted');
assert.ok((await t.needs()).affection > before.affection); await sleep(300); shot('petted');
ok('click pets the cat and raises affection');

await sleep(600); x('click', '--repeat', 2, '--delay', 90, 1);
await until('love', async () => (await t.anim()) === 'affectionate'); ok('double-click: affectionate');

await t.calm(); x('mousedown', 1); await sleep(700); assert.equal(await t.anim(), 'petted');
x('mouseup', 1); await until('after rub', async () => ['content', 'purr'].includes(await t.anim())); ok('click and hold rubs, release settles');

await t.calm(); x('mousedown', 1); for (let i = 1; i <= 10; i++) { x('mousemove', c[0] - i * 30, c[1] - i * 20); await sleep(25); }
await until('held', async () => (await t.anim()) === 'held'); shot('held'); await sleep(100);
x('mouseup', 1); await until('land', async () => (await t.anim()) === 'land');
let d = await t.bounds(); assert.ok(Math.abs(d.x - (b.x - 300)) <= 2 && Math.abs(d.y - (b.y - 200)) <= 2, JSON.stringify([b, d])); assert.deepEqual([d.width, d.height], [128, 128]);
ok('drag moves the window with the cursor, release lands');

await t.calm(); x('mousemove', d.x + 74, d.y + 90); await sleep(300); x('mousedown', 1); x('mousemove', d.x, d.y); await sleep(60); x('mousemove', 2, 2); await sleep(150); x('mouseup', 1); await sleep(100);
d = await t.bounds(); assert.ok(d.x >= 0 && d.y >= 0); ok('cannot be dragged off screen');

await t.calm();
const through = await t.page.evaluate(() => { const i = window.buddy.interactions; i.updateHit(2, 2); const a = i.through; i.updateHit(74, 90); return [a, i.through]; });
assert.deepEqual(through, [true, false]); ok('empty pixels let clicks through, the cat does not');

for (const [id, name] of [['pet', 'petted'], ['treat', 'receive_treat'], ['play', 'playful'], ['sleep', 'yawning'], ['wake', 'waking_up']]) {
  if (id !== 'wake') await t.calm(); else await until('asleep', async () => (await t.anim()) === 'sleeping');
  await t.main(({ BrowserWindow }, id) => BrowserWindow.getAllWindows()[0].webContents.send('command', id), id);
  await until(id, async () => (await t.anim()) === name, 3000);
  if (id === 'sleep') { await until('sleeping', async () => (await t.anim()) === 'sleeping'); await sleep(1500); shot('sleeping'); }
}
ok('menu commands: pet, treat, play, sleep, wake');

// the real native menu, by right-click and keyboard
await t.calm(); d = await t.bounds(); x('mousemove', d.x + 74, d.y + 90); await sleep(400); x('click', 3); await sleep(500); shot('menu');
x('key', 'Down', 'Down', 'Return'); await until('treat from menu', async () => (await t.anim()) === 'receive_treat', 4000);
ok('right-click opens the native menu and its entries work');

await t.calm(); d = await t.bounds(); x('mousemove', d.x + 74, d.y + 90); await sleep(300); x('click', 3); await sleep(400);
x('key', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Right'); await sleep(400); shot('interactions'); x('key', 'Down', 'Down', 'Down', 'Return');
await until('yarn from submenu', async () => (await t.anim()) === 'play_yarn', 3000); ok('Interactions submenu works');

await t.calm(); d = await t.bounds(); x('mousemove', d.x + 74, d.y + 90); await sleep(300); x('click', 3); await sleep(400);
x('key', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Return'); await sleep(300); x('mousemove', 700, 400); await sleep(300);
assert.equal(await t.anim(), 'held'); x('click', 1); await until('put down', async () => (await t.anim()) !== 'held'); const put = await t.bounds();
x('mousemove', 300, 300); await sleep(300); assert.deepEqual(await t.bounds(), put); assert.ok(Math.abs(put.x + 64 - 700) < 5);
ok('Move Buddy carries the cat until the next click');

await t.calm(); d = await t.bounds(); x('mousemove', d.x + 74, d.y + 90); await sleep(400); x('click', 1); await sleep(400); x('mousemove', 250, 250);
const gap = (p, cx, cy) => Math.hypot(p.x + 64 - cx, p.y + 64 - cy);
await until('followed', async () => gap(await t.bounds(), 250, 250) < 115 && await t.page.evaluate(() => window.buddy.idle));
d = await t.bounds(); x('mousemove', d.x + 64, d.y + 100); await sleep(400); x('click', 1); await sleep(200); x('mousemove', 900, 600); await sleep(1200);
assert.deepEqual(await t.bounds(), d); ok('click: follows the cursor; click again: stays put');

await t.calm(); await sleep(200); b = await t.bounds(); x('mousemove', 5, 795);
assert.ok(await t.page.evaluate(() => window.buddy.travel(120, 0))); await until('walk', async () => /^walk_/.test(await t.anim()), 3000); shot('walk');
await until('arrive', async () => !/^walk_/.test(await t.anim()), 9000); const after = await t.bounds(); assert.ok(Math.abs(after.x - b.x - 120) <= 2, `${after.x - b.x}`);
ok('walks the distance it was asked to');

await t.page.evaluate(() => window.buddy.sleep({ asked: true }));
const settingsShown = t.app.waitForEvent('window');
await t.main(({ BrowserWindow }) => { const p = BrowserWindow.getAllWindows()[0]; p.webContents.emit('noop'); });
d = await t.bounds(); x('mousemove', d.x + 74, d.y + 100); await sleep(400); x('click', 3); await sleep(400);
x('key', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Down', 'Return');
const s = await settingsShown; await s.waitForFunction(() => document.getElementById('version').textContent);
if (shots) await s.screenshot({ path: path.join(shots, 'settings.png') });
await s.uncheck('[name=sound]'); await s.uncheck('[name=alwaysOnTop]'); await s.uncheck('[name=autonomousMovement]');
await s.fill('[name=animationSpeed]', '1.3');
await until('settings applied', () => t.page.evaluate(() => { const b = window.buddy; return !b.sound.enabled && b.anim.speed === 1.3 && !b.settings.autonomousMovement; }));
assert.equal(await t.main(({ BrowserWindow }) => BrowserWindow.getAllWindows().find((w) => w.getTitle() === 'Pixel Buddy').isAlwaysOnTop()), false);
assert.equal(await t.page.evaluate(() => window.buddy.travel(50, 0)), false);
await s.click('#reset'); await until('reset', async () => Math.round((await t.needs()).hunger) === 20);
ok('settings window: toggles, speed and reset take effect');

await s.click('#hide'); await until('hidden', () => t.main(({ BrowserWindow }) => !BrowserWindow.getAllWindows().find((w) => w.getTitle() === 'Pixel Buddy').isVisible()));
await t.main(({ app }) => app.emit('second-instance')); await until('shown', () => t.main(({ BrowserWindow }) => BrowserWindow.getAllWindows().find((w) => w.getTitle() === 'Pixel Buddy').isVisible()));
await t.main(({ BrowserWindow }) => BrowserWindow.getAllWindows().find((w) => w.getTitle() === 'Pixel Buddy').close()); await sleep(200);
assert.equal(await t.main(({ BrowserWindow }) => BrowserWindow.getAllWindows().find((w) => w.getTitle() === 'Pixel Buddy').isVisible()), false);
ok('hide and show again; closing the window hides instead of quitting');

const place = await t.bounds(); const closed = t.app.waitForEvent('close'); s.click('#exit').catch(() => {}); await closed; ok('Exit quits the app');
t = await launch(); assert.deepEqual(await t.bounds(), place);
assert.deepEqual(await t.page.evaluate(() => [window.buddy.settings.sound, window.buddy.anim.speed]), [false, 1.3]); ok('position and settings survive a restart');

await t.calm(); await t.page.evaluate(() => { window.buddy.autonomous.wait = 3000; }); await sleep(1000);
await t.main(({ app }) => app.getAppMetrics()); await sleep(8000);
const cpu = await t.main(({ app }) => app.getAppMetrics().reduce((sum, m) => sum + m.cpu.percentCPUUsage, 0));
console.log(`   cpu while idling: ${cpu.toFixed(1)}% of one core (software rendering)`);
await t.app.evaluate(({ app }) => { setTimeout(() => app.quit(), 50); }); await sleep(500);
assert.deepEqual(errors, []); ok('no console errors');
