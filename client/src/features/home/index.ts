import { registerScreen } from "../../core/registry";
registerScreen({ view: "home", title: () => "Desk", load: () => import("./Home.svelte") });
