import "@fontsource-variable/inter/opsz.css";
import "@fontsource-variable/jetbrains-mono";
import "./styles/tokens.css";
import "./styles/base.css";
import { mount } from "svelte";
import App from "./App.svelte";
import { listen } from "./core/atlas.svelte";
import { connect } from "./core/events.svelte";
import { loadPrefs } from "./core/prefs.svelte";
import { registerScreen } from "./core/registry";
import { ide } from "./ide/ide.svelte";
import "./features";

registerScreen({ view: "home", title: () => "Desk", load: () => import("./shell/Home.svelte") });
connect(); ide.listen(); listen(); await loadPrefs().catch(() => {});
mount(App, { target: document.getElementById("app")! });
