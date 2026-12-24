import { Globe } from "@lucide/svelte";
import { registerSource } from "../../core/registry";
registerSource({ kind: "site", label: "Website", icon: Globe, load: () => import("./Site.svelte") });
