'use strict';
// Pure screen maths, kept out of main.js so it can be unit-tested.

/** Nearest display to a point; 0 distance when the point is inside it. */
function displayAt(displays, x, y) {
  let best = displays[0];
  let bestDistance = Infinity;
  for (const display of displays) {
    const b = display.bounds;
    const dx = Math.max(b.x - x, 0, x - (b.x + b.width - 1));
    const dy = Math.max(b.y - y, 0, y - (b.y + b.height - 1));
    const distance = dx * dx + dy * dy;
    if (distance < bestDistance) { best = display; bestDistance = distance; }
  }
  return best;
}

/** Keep a size x size window fully inside an area (the display minus its taskbar). */
function clampToArea(x, y, size, area) {
  const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), Math.max(lo, hi));
  return {
    x: Math.round(clamp(x, area.x, area.x + area.width - size)),
    y: Math.round(clamp(y, area.y, area.y + area.height - size)),
  };
}

/** Restore a saved position, pulling it back on screen if monitors have changed. */
function restorePosition(saved, displays, primary, size) {
  if (saved && Number.isFinite(saved.x) && Number.isFinite(saved.y)) {
    const display = displayAt(displays, saved.x + size / 2, saved.y + size / 2);
    return clampToArea(saved.x, saved.y, size, display.workArea);
  }
  const a = primary.workArea;
  return clampToArea(a.x + a.width - size - 48, a.y + a.height - size, size, a);
}

module.exports = { displayAt, clampToArea, restorePosition };
