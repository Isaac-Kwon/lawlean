# Desktop app (`gui/`)

An Electron shell around the web viewer. It attaches to the workspace's [daemon](daemon.md), or starts one, and shows data and jobs. Closing the window never stops a job.

There are no installers yet: run it from the checkout. The `lawlean-gui` command installed by pip is a placeholder that only prints a message.

## Run

Needs Node.js, the Python install of [quickstart](getting-started.md), and the lawlean-viewer repository.

```bash
git clone https://github.com/Isaac-Kwon/lawlean-viewer   # next to lawlean/, in the workspace
cd lawlean-viewer && npm ci && cd ../lawlean/gui
npm ci
npm run build:ui
npm start
```

| Variable | Meaning |
|---|---|
| `LAWLEAN_VIEWER` | path of the lawlean-viewer checkout (default: found upwards from `gui/`) |
| `LAWLEAN_WORKSPACE` | workspace (default: the saved choice, else the first folder upwards with `lawlean.toml` or `data/legalize-kr`) |
| `LAWLEAN_DAEMON_CMD` | daemon command as a JSON array (default: `lawleand` of the workspace's virtual environment, else on `PATH`) |

Tests: `npm test` (routing and daemon attach), `npm run smoke` (the shell against the viewer's mock daemon).
