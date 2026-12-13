// SPDX-License-Identifier: Apache-2.0
import "./styles/tokens.css";
import "./styles/ui.css";
import "./styles/console.css";
import { mount } from "svelte";
import App from "./App.svelte";
import { i18n } from "./lib/i18n.svelte";
import { applyTheme, savedTheme } from "./lib/theme";

// The web viewer only. The desktop workbench is its own app (lawlean-desktop) and mounts these modules itself.
document.documentElement.lang = i18n.lang;
applyTheme(savedTheme());
mount(App, { target: document.getElementById("app")! });
