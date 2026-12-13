// SPDX-License-Identifier: Apache-2.0
// The only thing the page gets from the shell: the port of the daemon it was started against.
const { contextBridge } = require("electron");

const arg = process.argv.find((a) => a.startsWith("--lawlean-daemon-port="));
const port = Number(arg?.split("=")[1]);
if (Number.isInteger(port) && port > 0) contextBridge.exposeInMainWorld("lawleanDaemon", Object.freeze({ port }));
