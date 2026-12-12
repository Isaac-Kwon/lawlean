import "./styles/tokens.css";
import "./styles/ui.css";
import "./styles/console.css";
import { mount } from "svelte";
import App from "./App.svelte";
import { i18n } from "./lib/i18n.svelte";
import { applyTheme, savedTheme } from "./lib/theme";

applyTheme(savedTheme());
document.documentElement.lang = i18n.lang;
mount(App, { target: document.getElementById("app")! });
