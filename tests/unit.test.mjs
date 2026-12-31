import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { AnimationController } from '../src/engine/animation.js';
import { StateMachine } from '../src/engine/state-machine.js';
import { Personality } from '../src/engine/personality.js';
import { Mover } from '../src/engine/movement.js';
import { Autonomous, BEHAVIOURS } from '../src/engine/autonomous.js';
import { MENU_ITEMS, createCommands } from '../src/ui/menu.js';
import { Buddy } from '../src/buddy.js';

const require = createRequire(import.meta.url);
const { clampToArea, displayAt, restorePosition } = require('../lib/geometry');
const { Store, DEFAULT_SETTINGS } = require('../lib/store');
const assets = new URL('../src/assets/', import.meta.url);
const config = JSON.parse(fs.readFileSync(new URL('animations.json', assets)));

function seeded(seed = 1) { return () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; }
const fakeSprite = async () => ({ image: {}, mask: new Uint8Array(4096).fill(1) });
async function makeBuddy({ seed = 1, needs = {}, settings = {}, move = async (dx, dy) => ({ dx, dy }) } = {}) {
  const random = seeded(seed);
  const anim = new AnimationController(config, { random });
  await anim.load(fakeSprite);
  const sound = { played: [], play(n) { this.played.push(n); }, startLoop(n) { this.played.push(n); }, stopLoop() {}, setEnabled() {} };
  const buddy = new Buddy({ anim, sound, move, random, personality: new Personality({ happiness: 70, energy: 80, affection: 60, hunger: 20, ...needs }), settings: { ...DEFAULT_SETTINGS, ...settings } });
  const run = async (ms, each) => { for (let t = 0; t < ms; t += 50) { buddy.update(50); await Promise.resolve(); await Promise.resolve(); each?.(t); } };
  return { buddy, anim, sound, run };
}

// ------------------------------------------------------------------ assets
const REQUIRED = `sit breathe blink look_left look_right look_up look_down head_tilt ear_twitch tail_flick
 walk_left walk_right run_left run_right jump fall land turn_around
 happy content curious excited sleepy sad angry surprised confused bored affectionate playful scared grumpy
 sleeping snoring stretching yawning rolling_over relaxed waking_up
 paw_wave play_cursor chase_cursor play_yarn pounce groom clean_face scratch petted ask_food receive_treat`.split(/\s+/);

test('every requested animation exists as real, distinct 64x64 frames', () => {
  for (const name of REQUIRED) {
    const def = config.animations[name];
    assert.equal(def?.status, 'ready', name);
    assert.ok(def.fps >= 6 && def.fps <= 12, `${name} fps`);
    const frames = def.frames.map((f) => fs.readFileSync(new URL(f, assets)));
    for (const f of frames) { assert.equal(f.readUInt32BE(16), 64); assert.equal(f.readUInt32BE(20), 64); }
    assert.ok(new Set(frames.map((f) => f.toString('base64'))).size >= 4, `${name} has too few distinct frames`);
  }
  for (const name of ['hearts', 'zzz', 'sparkles', 'question', 'sweat', 'angry_mark', 'tears', 'surprise']) assert.ok(config.effects[name].frames.length >= 4, name);
});

test('no animation borrows another one\'s frames', () => {
  const owner = new Map();
  for (const [name, def] of Object.entries(config.animations)) for (const f of def.frames) { assert.ok(!owner.has(f)); assert.ok(f.includes(`/${name}/`)); owner.set(f, name); }
});

// ------------------------------------------------------------------ animation controller
test('animations play in order, then return to idle', async () => {
  const anim = new AnimationController(config); await anim.load(fakeSprite);
  let ended = 0; const seen = [];
  anim.play('blink', { onEnd: (ok) => { ended += ok; } });
  for (let i = 0; i < 100 && !ended; i++) { if (seen.at(-1) !== anim.current.index) seen.push(anim.current.index); anim.update(10); }
  assert.deepEqual(seen, [0, 1, 2, 3, 4, 5]);
  assert.equal(ended, 1); assert.ok(anim.current.isIdle);
});

test('priority, interruption, bridges and missing sprites', async () => {
  const anim = new AnimationController(config);
  await anim.load(async (p) => { if (p.includes('scratch_02')) throw new Error('gone'); return fakeSprite(); });
  assert.equal(anim.play('scratch'), false, 'pending animation is refused');
  assert.ok(anim.play('petted'));
  assert.equal(anim.play('blink'), false, 'lower priority cannot interrupt');
  assert.ok(anim.play('sleeping', { force: true }));
  anim.play('happy', { force: true });
  assert.equal(anim.name, 'waking_up');
  for (let i = 0; i < 60 && anim.name === 'waking_up'; i++) anim.update(100);
  assert.equal(anim.name, 'happy');
});

test('walking uses the sprite for its direction; others mirror', async () => {
  const anim = new AnimationController(config); await anim.load(fakeSprite);
  anim.play('walk'); assert.equal(anim.name, 'walk_right');
  anim.face('left'); assert.equal(anim.name, 'walk_left'); assert.equal(anim.mirrored, false);
  anim.play('sit', { force: true }); assert.equal(anim.mirrored, true);
});

test('state machine: held beats everything, stale tokens do nothing', () => {
  const m = new StateMachine();
  const walk = m.enter('moving'); const held = m.enter('held');
  assert.equal(m.enter('reacting'), 0);
  assert.equal(m.release(walk), false); assert.equal(m.state, 'held');
  assert.equal(m.release(held), true); assert.equal(m.state, 'idle');
});

// ------------------------------------------------------------------ needs
test('needs drift, respond to care and stay within 0..100', () => {
  const p = new Personality({ happiness: 50, energy: 50, affection: 50, hunger: 50 });
  p.event('pet'); assert.ok(p.affection > 50 && p.happiness > 50);
  p.event('feed'); assert.ok(p.hunger < 50);
  const happy = p.happiness; p.event('play'); assert.ok(p.energy < 50 && p.happiness > happy);
  p.tick(60 * 60000); assert.ok(p.hunger > 15 && p.energy < 42);
  for (let i = 0; i < 200; i++) { p.event('feed'); p.event('love'); }
  p.away(1e12);
  for (const v of Object.values(p.values())) assert.ok(v >= 0 && v <= 100);
});

test('needs steer behaviour', () => {
  const weight = (id, p) => BEHAVIOURS.find((b) => b.id === id).weight(new Personality({ happiness: 50, energy: 50, affection: 50, hunger: 50, ...p }));
  assert.ok(weight('nap', { energy: 10 }) > weight('nap', { energy: 90 }) * 10);
  assert.ok(weight('play_alone', { happiness: 95 }) > weight('play_alone', { happiness: 55 }));
  assert.ok(weight('purr', { affection: 90 }) > weight('purr', { affection: 50 }));
  assert.ok(weight('seek_attention', { affection: 10 }) > weight('seek_attention', { affection: 60 }));
  assert.ok(weight('ask_food', { hunger: 90 }) > weight('ask_food', { hunger: 30 }));
});

// ------------------------------------------------------------------ movement and geometry
test('mover arrives exactly and reports edges', async () => {
  let x = 0; let result;
  const mover = new Mover(async (dx, dy) => { x += dx; return { dx, dy }; });
  mover.start(-90, 0, 100, (r) => { result = r; });
  for (let i = 0; i < 200 && !result; i++) await mover.update(16);
  assert.equal(result, 'arrived'); assert.ok(Math.abs(x + 90) <= 2);
  const wall = new Mover(async () => ({ dx: 0, dy: 0 })); wall.start(50, 0, 100, (r) => { result = r; });
  for (let i = 0; i < 20; i++) await wall.update(16);
  assert.equal(result, 'edge');
});

test('window stays inside the right monitor, including negative coordinates and unplugged screens', () => {
  const main = { bounds: { x: 0, y: 0, width: 1920, height: 1080 }, workArea: { x: 0, y: 0, width: 1920, height: 1040 } };
  const side = { bounds: { x: -1280, y: 0, width: 1280, height: 720 }, workArea: { x: -1280, y: 0, width: 1280, height: 680 } };
  assert.equal(displayAt([main, side], -5, 100), side);
  assert.deepEqual(clampToArea(-2000, 9999, 128, side.workArea), { x: -1280, y: 552 });
  assert.deepEqual(restorePosition({ x: -600, y: 300 }, [main, side], main, 128), { x: -600, y: 300 });
  assert.deepEqual(restorePosition({ x: -600, y: 300 }, [main], main, 128), { x: 0, y: 300 });
  const fresh = restorePosition(null, [main], main, 128); assert.equal(fresh.y, 1040 - 128);
});

test('store survives restarts and damaged files, and rejects junk', () => {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'buddy-')), 'buddy.json');
  let s = new Store(file);
  assert.equal(s.setSetting('sound', false), true);
  assert.equal(s.setSetting('sound', 'yes'), false); assert.equal(s.setSetting('__proto__', true), false);
  s.setSetting('animationSpeed', 99); s.setPersonality({ hunger: 500 }); s.set('position', { x: 5, y: 6 }); s.flush();
  s = new Store(file);
  assert.deepEqual([s.get('settings').sound, s.get('settings').animationSpeed, s.get('personality').hunger, s.get('position')], [false, 1.5, 100, { x: 5, y: 6 }]);
  fs.writeFileSync(file, '{oops'); s = new Store(file);
  assert.deepEqual(s.get('settings'), { ...DEFAULT_SETTINGS });
});

// ------------------------------------------------------------------ the whole cat, simulated
test('every menu entry has a handler', async () => {
  const { buddy } = await makeBuddy();
  const handled = [...Object.keys(createCommands(buddy)), 'toggle-sound', 'settings', 'hide', 'exit'];
  assert.deepEqual(MENU_ITEMS.flatMap((i) => i.submenu ?? i).filter((i) => i.id).map((i) => i.id).sort(), handled.sort());
});

test('every autonomous behaviour names real animations', async () => {
  for (const b of BEHAVIOURS) {
    const { buddy } = await makeBuddy(); buddy.cursorOffset = () => ({ dx: 400, dy: 0 });
    assert.ok(buddy.perform(b.id), b.id);
  }
});

test('three simulated hours alone: varied, calm, and never stuck', async () => {
  let moved = 0;
  const { buddy, anim, run } = await makeBuddy({ seed: 42, move: async (dx, dy) => { moved += Math.abs(dx); return { dx, dy }; } });
  const counts = {}; let last; let travelling = 0; let steps = 0; let sameFor = 0; let worst = 0;
  await run(3 * 3600e3, () => {
    steps++; travelling += buddy.mover.active;
    if (anim.name !== last) { counts[anim.name] = (counts[anim.name] ?? 0) + 1; last = anim.name; sameFor = 0; } else worst = Math.max(worst, sameFor += 50);
  });
  assert.ok(Object.keys(counts).length >= 25, `only saw ${Object.keys(counts)}`);
  assert.ok(counts.sleeping >= 1); assert.ok(moved > 500);
  assert.ok(travelling / steps < 0.12, `moving ${(100 * travelling / steps).toFixed(1)}% of the time`);
  assert.ok(worst < 120e3, `stuck on one animation for ${worst} ms`);
});

test('movement and sleep commands', async () => {
  const still = await makeBuddy({ seed: 3, settings: { autonomousMovement: false }, move: async () => assert.fail('moved while disabled') });
  await still.run(30 * 60e3);
  const { buddy, anim, run } = await makeBuddy();
  buddy.sleep({ asked: true }); await run(4000); assert.equal(anim.name, 'sleeping');
  await run(60e3); assert.ok(buddy.asleep);
  buddy.pet(); assert.equal(anim.name, 'waking_up'); await run(8000); assert.ok(!buddy.asleep);
  buddy.sleep({ asked: true }); await run(4000); buddy.wake(); await run(12000); assert.ok(!buddy.asleep);
  buddy.pickUp(); await run(10000); assert.equal(anim.name, 'held');
  assert.equal(buddy.perform('blink'), false, 'nothing interrupts being held');
  buddy.drop({}); assert.equal(anim.name, 'land'); await run(12000); assert.notEqual(buddy.states.state, 'held');
});

test('chasing the cursor ends in a pounce', async () => {
  const { buddy, anim, run } = await makeBuddy();
  assert.ok(buddy.chase(-300, 0)); assert.equal(anim.facing, 'left');
  const seen = new Set(); await run(6000, () => seen.add(anim.name));
  assert.ok(seen.has('chase_cursor') && seen.has('pounce')); assert.equal(buddy.chasing, null);
});

test('click to follow, click again to stay', async () => {
  let cursor = { x: 900, y: 300 }; const at = { x: 0, y: 0 };
  const { buddy, anim, run } = await makeBuddy({ settings: { autonomousMovement: false }, move: async (dx, dy) => { at.x += dx; at.y += dy; return { dx, dy }; } });
  buddy.cursorOffset = () => ({ dx: cursor.x - at.x, dy: cursor.y - at.y });
  const gap = () => Math.hypot(cursor.x - at.x, cursor.y - at.y);
  const track = () => { const o = buddy.cursorOffset(); if (buddy.following) buddy.followTowards(o.dx, o.dy); };
  buddy.toggleFollow(); await run(9000, track);
  assert.ok(gap() < 115, `gap ${gap()}`); assert.ok(buddy.idle, 'sits beside the cursor');
  cursor = { x: 100, y: 300 }; await run(9000, track); assert.ok(gap() < 115); assert.equal(anim.facing, 'left');
  buddy.toggleFollow(); const stay = { ...at }; cursor = { x: 900, y: 900 }; await run(9000, track);
  assert.deepEqual(at, stay);
});

test('following does not jitter against a screen edge', async () => {
  const { buddy, anim, run } = await makeBuddy({ move: async () => ({ dx: 0, dy: 0 }) });
  buddy.cursorOffset = () => ({ dx: 0, dy: 200 }); buddy.toggleFollow(); await run(3000);
  let legs = 0; let last; await run(5000, () => { if (anim.name !== last && /walk|run/.test(anim.name)) legs++; last = anim.name; });
  assert.equal(legs, 0);
});

test('every interaction in the menu plays its own animation, even when tired or asleep', async () => {
  for (const { id } of MENU_ITEMS.find((i) => i.submenu).submenu) {
    const { buddy, anim, run } = await makeBuddy({ needs: { energy: 5 }, settings: { autonomousMovement: false } });
    buddy.cursorOffset = () => ({ dx: 300, dy: 0 });
    buddy.sleep({ asked: true }); await run(4000);
    const seen = new Set(); createCommands(buddy)[id](); await run(7000, () => seen.add(anim.name));
    assert.ok(seen.has(id), `${id}: saw ${[...seen]}`);
  }
});
