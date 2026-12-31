'use strict';
const fs = require('node:fs');
const path = require('node:path');

const DEFAULT_SETTINGS = Object.freeze({
  sound: true,
  alwaysOnTop: true,
  startWithWindows: false,
  autonomousMovement: true,
  cursorInteraction: true,
  animationSpeed: 1,
});
const DEFAULT_PERSONALITY = Object.freeze({ happiness: 70, energy: 80, affection: 60, hunger: 20 });

/** Returns a cleaned value, or undefined when the key or value is not acceptable. */
function cleanSetting(key, value) {
  if (!Object.hasOwn(DEFAULT_SETTINGS, key)) return undefined;
  if (key === 'animationSpeed') {
    return Number.isFinite(value) ? Math.min(1.5, Math.max(0.5, value)) : undefined;
  }
  return typeof value === 'boolean' ? value : undefined;
}

function cleanPersonality(raw) {
  const out = {};
  for (const [key, fallback] of Object.entries(DEFAULT_PERSONALITY)) {
    const v = raw?.[key];
    out[key] = Number.isFinite(v) ? Math.min(100, Math.max(0, v)) : fallback;
  }
  return out;
}

/** One small JSON file, written atomically; a damaged file is set aside and defaults are used. */
class Store {
  constructor(file) {
    this.file = file;
    this.timer = null;
    let raw = {};
    try {
      raw = JSON.parse(fs.readFileSync(file, 'utf8')) ?? {};
    } catch (error) {
      if (error.code !== 'ENOENT') {
        console.warn('Saved data was unreadable, starting fresh:', error.message);
        try { fs.renameSync(file, `${file}.damaged`); } catch { /* nothing to keep */ }
      }
    }
    this.data = {
      settings: { ...DEFAULT_SETTINGS },
      personality: cleanPersonality(raw.personality),
      personalitySavedAt: Number.isFinite(raw.personalitySavedAt) ? raw.personalitySavedAt : null,
      position: raw.position ?? null,
      trayHintShown: raw.trayHintShown === true,
    };
    for (const [key, value] of Object.entries(raw.settings ?? {})) this.setSetting(key, value, false);
  }

  get(key) { return this.data[key]; }

  set(key, value) { this.data[key] = value; this.saveSoon(); }

  setSetting(key, value, save = true) {
    const clean = cleanSetting(key, value);
    if (clean === undefined) return false;
    this.data.settings[key] = clean;
    if (save) this.saveSoon();
    return true;
  }

  setPersonality(raw) {
    this.data.personality = cleanPersonality(raw);
    this.data.personalitySavedAt = Date.now();
    this.saveSoon();
  }

  saveSoon() {
    if (!this.timer) this.timer = setTimeout(() => this.flush(), 1000);
  }

  flush() {
    clearTimeout(this.timer);
    this.timer = null;
    try {
      fs.mkdirSync(path.dirname(this.file), { recursive: true });
      const temp = `${this.file}.tmp`;
      fs.writeFileSync(temp, JSON.stringify(this.data, null, 2));
      fs.renameSync(temp, this.file);
    } catch (error) {
      console.error('Could not save:', error.message);
    }
  }
}

module.exports = { Store, DEFAULT_SETTINGS, DEFAULT_PERSONALITY, cleanSetting, cleanPersonality };
