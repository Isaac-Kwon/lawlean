import "./styles/tokens.css";
import "./styles/ui.css";
import "./styles/console.css";
import { mount } from "svelte";
import App from "./App.svelte";
import { i18n } from "./lib/i18n.svelte";
import { applyTheme, savedTheme } from "./lib/theme";

document.documentElement.lang = i18n.lang;
// The desktop window gets its own workbench (src/gui); the web viewer keeps the page below. `__NO_WASM__` is true only
// in the desktop build, so the web bundle does not contain the workbench.
if (__NO_WASM__) {
  const [{ default: GuiApp }, { createSource }] = await Promise.all([import("./gui/GuiApp.svelte"), import("./data/source")]);
  const source = createSource();
  if (source.canRun) mount(GuiApp, { target: document.getElementById("app")!, props: { source } });
  else mount(App, { target: document.getElementById("app")! });
} else {
  applyTheme(savedTheme());
  mount(App, { target: document.getElementById("app")! });
}
