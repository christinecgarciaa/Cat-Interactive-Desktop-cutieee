'use strict';
// The only bridge between pages and the main process. No Node or raw ipcRenderer is exposed.
const { contextBridge, ipcRenderer } = require('electron');

const EVENTS = new Set(['cursor', 'command', 'settings', 'visibility', 'personality', 'snapshot']);

contextBridge.exposeInMainWorld('buddyBridge', {
  init: () => ipcRenderer.invoke('pet:init'),
  move: (dx, dy, following) => ipcRenderer.invoke('pet:move', dx, dy, following),
  setClickThrough: (through) => ipcRenderer.send('pet:click-through', through),
  dragStart: (dx, dy) => ipcRenderer.send('pet:drag-start', dx, dy),
  dragEnd: () => ipcRenderer.send('pet:drag-end'),
  openMenu: () => ipcRenderer.send('pet:menu'),
  savePersonality: (values) => ipcRenderer.send('pet:save-personality', values),
  getSettings: () => ipcRenderer.invoke('settings:get'),
  setSetting: (key, value) => ipcRenderer.invoke('settings:set', key, value),
  resetPersonality: () => ipcRenderer.invoke('settings:reset-personality'),
  hide: () => ipcRenderer.send('app:hide'),
  exit: () => ipcRenderer.send('app:exit'),
  /** Subscribe to one of a fixed set of events; returns an unsubscribe function. */
  on: (name, callback) => {
    if (!EVENTS.has(name)) throw new Error(`Unknown event: ${name}`);
    const listener = (_event, payload) => callback(payload);
    ipcRenderer.on(name, listener);
    return () => ipcRenderer.removeListener(name, listener);
  },
});
