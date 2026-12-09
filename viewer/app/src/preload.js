'use strict';
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('lawlean', { call: (name, args) => ipcRenderer.invoke('api', name, args) });
