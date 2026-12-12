# lawlean-gui

Desktop shell (Electron, Windows and macOS) around the lawlean-viewer build. It attaches to
the workspace's `lawleand` daemon, or starts one detached, and serves the UI from `app://lawlean`. Closing the
window never stops a job.

```
npm install
npm run build:ui     # needs a lawlean-viewer checkout with its dependencies installed (LAWLEAN_VIEWER)
npm start
npm test             # routing and daemon attach
npm run smoke        # real shell against the viewer's mock daemon
```

- The daemon must allow the origin `app://lawlean`.
- Workspace: `LAWLEAN_WORKSPACE`, else the saved choice, else the first folder upwards with `lawlean.toml` or
  `data/legalize-kr`.
- Daemon command: `LAWLEAN_DAEMON_CMD` (JSON array), else `lawleand` of the workspace venv, else on `PATH`.
- Installers are not built yet; `electron-builder.yml` holds the configuration.
