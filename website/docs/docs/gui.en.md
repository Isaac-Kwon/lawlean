# Desktop app (`lawlean-desktop`)

An Electron app with its own workbench UI. It attaches to the workspace's [daemon](daemon.md), or starts one, and shows data and jobs. Closing the window never stops a job. The same daemon also has a terminal client, the [terminal UI](tui.md) (`lawlean`), for use over SSH or without a desktop.

The code lives in the separate repository lawlean-desktop. It takes the data layer and shared views from `app/` of the lawlean checkout by relative path. The release page of lawlean carries unsigned installers (Windows, macOS). `lawlean-gui` opens the app: it finds the daemon (starts it if needed), then the installed app or the checkout's build.

## Run from a checkout

Needs Node.js, the Python install of [quickstart](getting-started.md), and the lawlean-desktop repository next to `lawlean/`.

```bash
git clone https://github.com/Isaac-Kwon/lawlean-desktop   # next to lawlean/, in the workspace
(cd lawlean/app && npm ci)
cd lawlean-desktop && npm ci
npm run build:ui
lawlean-gui          # or: npm start
```

`lawlean-gui --check` prints the daemon and the app it would use. `--desktop <checkout>` or `--shell <executable>` choose the app by hand.

| Variable | Meaning |
|---|---|
| `LAWLEAN_DESKTOP` | path of the lawlean-desktop checkout (default: `<workspace>/lawlean-desktop`, then beside the lawlean checkout) |
| `LAWLEAN_GUI_BIN` | executable of a packaged build |
| `LAWLEAN_REPO` | lawlean checkout the UI build imports from (default: `../lawlean`) |
| `LAWLEAN_WORKSPACE` | workspace (default: the saved choice, else the first folder upwards with `lawlean.toml` or `data/legalize-kr`) |
| `LAWLEAN_DAEMON_CMD` | daemon command as a JSON array (default: `lawleand` of the workspace's virtual environment, else on `PATH`) |

Tests in lawlean-desktop: `npm test` (shell and workbench), `npm run e2e`, `npm run smoke` (the shell against the mock daemon of `app/data`).
