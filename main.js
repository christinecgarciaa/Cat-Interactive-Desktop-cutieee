'use strict';
// Main process: owns the windows, tray, menu, saved data and everything that touches the OS.
const { app, BrowserWindow, Menu, Tray, ipcMain, nativeImage, net, protocol, screen, session } = require('electron');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { Store, DEFAULT_PERSONALITY } = require('./lib/store');
const { displayAt, clampToArea, restorePosition } = require('./lib/geometry');

const SIZE = 128;                 // window size in DIPs; never changes
const SRC = path.join(__dirname, 'src');
const ORIGIN = 'app://buddy';
const WINDOWS = process.platform === 'win32';
const POLL_FAR = 200, POLL_NEAR = 60, POLL_DRAG = 16;   // ms between cursor reads

let store, pet, settingsWindow, tray;
let menuItems = [];
let quitting = false;
let pollTimer = null;
let drag = null;                  // { dx, dy }: where in the window the cursor holds the cat, while it is being moved
let lastCursor = '';

protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true } }]);
app.setAppUserModelId('com.pixelbuddy.desktop');
if (!app.requestSingleInstanceLock()) app.quit();
else start();

function start() {
  app.on('second-instance', showPet);
  app.on('before-quit', () => { quitting = true; });
  app.on('will-quit', () => { clearTimeout(pollTimer); store?.flush(); });
  app.on('window-all-closed', () => { /* the tray keeps the app alive; only Exit quits */ });
  app.on('web-contents-created', (_event, contents) => {
    contents.setWindowOpenHandler(() => ({ action: 'deny' }));
    contents.on('will-navigate', (event) => event.preventDefault());
  });
  app.whenReady().then(async () => {
    store = new Store(path.join(app.getPath('userData'), 'buddy.json'));
    protocol.handle('app', serve);
    session.defaultSession.setSpellCheckerEnabled(false);   // would download dictionaries; the app is fully offline
    ({ MENU_ITEMS: menuItems } = await import('./src/ui/menu.js'));
    registerIpc();
    createPet();
    createTray();
    applyLoginItem();
    for (const event of ['display-added', 'display-removed', 'display-metrics-changed']) {
      screen.on(event, keepOnScreen);
    }
  });
}

/** Serves files from src/ only. */
function serve(request) {
  const url = new URL(request.url);
  const file = path.normalize(path.join(SRC, decodeURIComponent(url.pathname)));
  if (url.host !== 'buddy' || !file.startsWith(SRC + path.sep)) return new Response('Not found', { status: 404 });
  return net.fetch(pathToFileURL(file).toString()).catch(() => new Response('Not found', { status: 404 }));
}

const webPreferences = {
  preload: path.join(__dirname, 'preload.js'),
  contextIsolation: true,
  sandbox: true,
  nodeIntegration: false,
  webSecurity: true,
  spellcheck: false,
};

// ------------------------------------------------------------------ pet window
function createPet() {
  const displays = screen.getAllDisplays();
  const at = restorePosition(store.get('position'), displays, screen.getPrimaryDisplay(), SIZE);
  pet = new BrowserWindow({
    ...at, width: SIZE, height: SIZE,
    title: 'Pixel Buddy',
    icon: path.join(__dirname, 'build', 'icon.ico'),
    show: false, frame: false, transparent: true, backgroundColor: '#00000000',
    resizable: false, maximizable: false, minimizable: false, fullscreenable: false,
    thickFrame: false, roundedCorners: false, hasShadow: false, skipTaskbar: true,
    webPreferences: { ...webPreferences, backgroundThrottling: false, autoplayPolicy: 'no-user-gesture-required' },
  });
  applyAlwaysOnTop();
  // Alt+F4 or a stray close hides the cat instead of ending the app.
  pet.on('close', (event) => { if (!quitting) { event.preventDefault(); hidePet(); } });
  pet.on('always-on-top-changed', (_event, onTop) => {
    if (!onTop && store.get('settings').alwaysOnTop) applyAlwaysOnTop();
  });
  pet.webContents.on('render-process-gone', (_event, details) => {
    if (!quitting && details.reason !== 'clean-exit') { drag = null; pet.reload(); }
  });
  pet.once('ready-to-show', showPet);
  pet.loadURL(`${ORIGIN}/index.html`);
}

function applyAlwaysOnTop() {
  pet.setAlwaysOnTop(store.get('settings').alwaysOnTop, 'screen-saver');
}

function showPet() {
  if (!pet) return;
  keepOnScreen();
  pet.showInactive();               // never steal focus from what the user is doing
  send('visibility', true);
  schedulePoll(0);
}

function hidePet() {
  endDrag();
  pet.hide();
  clearTimeout(pollTimer);
  send('visibility', false);
  if (WINDOWS && tray && !store.get('trayHintShown')) {
    tray.displayBalloon({ title: 'Pixel Buddy is hiding', content: 'Click the cat icon in the tray to bring your buddy back.' });
    store.set('trayHintShown', true);
  }
}

function send(channel, payload) {
  if (pet && !pet.isDestroyed()) pet.webContents.send(channel, payload);
}

/** Always pass the size too: position-only moves can grow the window at 125%/150% scaling. */
function moveTo(x, y, display) {
  const [ox, oy] = pet.getPosition();
  const area = (display ?? displayAt(screen.getAllDisplays(), ox + SIZE / 2, oy + SIZE / 2)).workArea;
  const next = clampToArea(x, y, SIZE, area);
  if (next.x !== ox || next.y !== oy) {
    pet.setBounds({ ...next, width: SIZE, height: SIZE });
    store.set('position', next);
  }
  return { dx: next.x - ox, dy: next.y - oy };
}

function keepOnScreen() {
  if (!pet) return;
  const [x, y] = pet.getPosition();
  moveTo(x, y);
}

// ------------------------------------------------------------------ cursor + dragging
function schedulePoll(delay) {
  clearTimeout(pollTimer);
  pollTimer = setTimeout(poll, delay);
}

function poll() {
  if (!pet?.isVisible()) return;
  const cursor = screen.getCursorScreenPoint();
  if (drag) moveTo(cursor.x - drag.dx, cursor.y - drag.dy, displayAt(screen.getAllDisplays(), cursor.x, cursor.y));
  const [px, py] = pet.getPosition();
  const x = cursor.x - px, y = cursor.y - py;
  const key = `${x},${y}`;
  if (key !== lastCursor) { lastCursor = key; send('cursor', { x, y }); }
  const near = x > -160 && y > -160 && x < SIZE + 160 && y < SIZE + 160;
  schedulePoll(drag ? POLL_DRAG : near ? POLL_NEAR : POLL_FAR);
}

function startDrag(grab) {
  drag = grab;
  pet.setIgnoreMouseEvents(false);
  schedulePoll(0);
}

function endDrag() {
  if (!drag) return;
  drag = null;
  keepOnScreen();
}

// ------------------------------------------------------------------ menu + tray
function menuTemplate(items = menuItems) {
  return items.map((item) => (item.type === 'separator' ? item : item.submenu ? { label: item.label, submenu: menuTemplate(item.submenu) } : {
    label: item.label,
    ...(item.id === 'toggle-sound' ? { type: 'checkbox', checked: store.get('settings').sound } : {}),
    click: () => runCommand(item.id),
  }));
}

function runCommand(id) {
  switch (id) {
    case 'toggle-sound': return changeSetting('sound', !store.get('settings').sound);
    case 'settings': return openSettings();
    case 'hide': return hidePet();
    case 'exit': return app.quit();
    default:
      if (!pet.isVisible()) showPet();
      send('command', id);
      if (id === 'move') setTimeout(() => startDrag({ dx: SIZE / 2, dy: SIZE * 0.6 }), 50);   // after the page has let go of any earlier grab
      return undefined;
  }
}

function createTray() {
  tray = new Tray(nativeImage.createFromPath(path.join(SRC, 'assets', 'tray.png')).resize({ width: 16, height: 16 }));
  tray.setToolTip('Pixel Buddy');
  const refresh = () => tray.setContextMenu(Menu.buildFromTemplate([{ label: 'Show Buddy', click: showPet }, { type: 'separator' }, ...menuTemplate()]));
  tray.refresh = refresh;
  refresh();
  tray.on('click', () => (pet.isVisible() ? pet.moveTop() : showPet()));
}

// ------------------------------------------------------------------ settings
function openSettings() {
  if (settingsWindow) return settingsWindow.focus();
  settingsWindow = new BrowserWindow({
    width: 380, height: 540, useContentSize: true, title: 'Pixel Buddy Settings', icon: path.join(__dirname, 'build', 'icon.ico'),
    resizable: false, maximizable: false, fullscreenable: false, show: false, autoHideMenuBar: true, webPreferences,
  });
  settingsWindow.removeMenu();
  settingsWindow.once('ready-to-show', () => settingsWindow.show());
  settingsWindow.on('closed', () => { settingsWindow = null; });
  settingsWindow.loadURL(`${ORIGIN}/ui/settings.html`);
}

function settingsSnapshot() {
  return {
    settings: store.get('settings'),
    personality: store.get('personality'),
    canStartWithWindows: WINDOWS && app.isPackaged,
    version: app.getVersion(),
  };
}

function changeSetting(key, value) {
  if (!store.setSetting(key, value)) return;
  if (key === 'alwaysOnTop') applyAlwaysOnTop();
  if (key === 'startWithWindows') applyLoginItem();
  if (key === 'sound') tray?.refresh();
  broadcast();
}

function broadcast() {
  const snapshot = settingsSnapshot();
  send('settings', snapshot.settings);
  settingsWindow?.webContents.send('snapshot', snapshot);
}

function applyLoginItem() {
  if (WINDOWS && app.isPackaged) app.setLoginItemSettings({ openAtLogin: store.get('settings').startWithWindows });
}

// ------------------------------------------------------------------ IPC: a fixed list, from our own pages only
function registerIpc() {
  const trusted = (event) => event.senderFrame?.url.startsWith(`${ORIGIN}/`);
  const on = (channel, fn) => ipcMain.on(channel, (event, ...args) => { if (trusted(event)) fn(...args); });
  const handle = (channel, fn) => ipcMain.handle(channel, (event, ...args) => {
    if (!trusted(event)) throw new Error('Blocked');
    return fn(...args);
  });
  const number = (v, limit) => (Number.isFinite(v) ? Math.max(-limit, Math.min(limit, v)) : 0);

  handle('pet:init', () => ({
    settings: store.get('settings'), personality: store.get('personality'), personalitySavedAt: store.get('personalitySavedAt'),
  }));
  handle('pet:move', (dx, dy, following) => {
    if (drag || !pet.isVisible()) return { dx: 0, dy: 0 };
    const [x, y] = pet.getPosition();
    const nx = x + Math.round(number(dx, 64)), ny = y + Math.round(number(dy, 64));
    if (following === true) {                         // hop to the next monitor when the cursor is over there
      const displays = screen.getAllDisplays();
      const cursor = screen.getCursorScreenPoint();
      const here = displayAt(displays, x + SIZE / 2, y + SIZE / 2);
      const there = displayAt(displays, cursor.x, cursor.y);
      const free = clampToArea(nx, ny, SIZE, here.workArea);
      if (there.id !== here.id && (free.x !== nx || free.y !== ny)) return moveTo(nx, ny, there);
    }
    return moveTo(nx, ny);
  });
  // Clicks fall through to the desktop wherever the cat is transparent.
  on('pet:click-through', (through) => { if (!drag) pet.setIgnoreMouseEvents(through === true, { forward: true }); });
  on('pet:drag-start', (dx, dy) => startDrag({ dx: number(dx, SIZE), dy: number(dy, SIZE) }));
  on('pet:drag-end', endDrag);
  on('pet:menu', () => {
    endDrag();
    Menu.buildFromTemplate(menuTemplate()).popup({ window: pet });
  });
  on('pet:save-personality', (values) => {
    store.setPersonality(values);
    settingsWindow?.webContents.send('snapshot', settingsSnapshot());
  });
  handle('settings:get', settingsSnapshot);
  handle('settings:set', (key, value) => { changeSetting(key, value); return settingsSnapshot(); });
  handle('settings:reset-personality', () => {
    store.setPersonality(DEFAULT_PERSONALITY);
    send('personality', store.get('personality'));
    return settingsSnapshot();
  });
  on('app:hide', hidePet);
  on('app:exit', () => app.quit());
}
