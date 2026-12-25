// Preferences. Kept on the server; theme and color are mirrored here so the first paint is right.
import { api } from "./api";
import { on } from "./events.svelte";
export type Prefs = {
  theme: "dark" | "light" | "system";
  fontSize: number;
  readSize: number;
  vim: boolean;
  minimap: boolean;
  wrap: boolean;
  inlay: boolean;
  tabSize: number;
  ligatures: boolean;
  formatOnSave: boolean;
  /** Line numbers counted from the cursor; the headings of long functions kept in view; spaces at line ends removed on saving. */
  relative: boolean;
  sticky: boolean;
  tidy: boolean;
  lang: string;
  panelSide: "bottom" | "right";
  drawerSide: "bottom" | "right";
  pauseVideo: boolean;
  darkPages: boolean;
  keys: Record<string, string>;
  [module: string]: any;
};
export const prefs = $state<Prefs>({
  theme: "dark",
  fontSize: 13.5,
  readSize: 15.5,
  vim: false,
  minimap: false,
  wrap: false,
  inlay: true,
  tabSize: 4,
  ligatures: false,
  formatOnSave: false,
  relative: false,
  sticky: true,
  tidy: true,
  lang: "c",
  panelSide: "bottom",
  drawerSide: "bottom",
  pauseVideo: true,
  darkPages: true,
  keys: {},
});
const light = matchMedia("(prefers-color-scheme: light)");
export const look = $state({ dark: true });
export function paint() {
  const t = prefs.theme === "system" ? (light.matches ? "light" : "dark") : prefs.theme;
  document.documentElement.dataset.theme = t;
  look.dark = t === "dark";
  // The bar of a window that the browser has made of the desk.
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", look.dark ? "#09090b" : "#fafafa");
  try {
    localStorage.setItem(
      "ocsr:look",
      JSON.stringify({ theme: prefs.theme, path: document.documentElement.dataset.path }),
    );
  } catch {}
}
light.addEventListener("change", paint);
export async function loadPrefs() {
  Object.assign(prefs, await api.get("/prefs"));
  paint();
  on("prefs", (e) => {
    Object.assign(prefs, e.prefs);
    paint();
  });
}
let queued: Record<string, any> = {};
let timer = 0;
export function setPref<K extends keyof Prefs>(key: K, value: Prefs[K]) {
  prefs[key] = value;
  queued[key as string] = $state.snapshot(value);
  if (key === "theme") paint();
  clearTimeout(timer);
  timer = window.setTimeout(() => {
    const q = queued;
    queued = {};
    api.patch("/prefs", q).catch(() => {});
  }, 250);
}
