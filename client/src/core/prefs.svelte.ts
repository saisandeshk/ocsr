// Preferences. Kept on the server; theme and color are mirrored here so the first paint is right.
import { api } from "./api";
import { on } from "./events.svelte";
import { fail } from "./toast.svelte";
export type Prefs = {
  theme: "dark" | "light" | "system";
  fontSize: number;
  /** The letters of a page: "sans" or "serif". And more room between lines, letters and words. */
  letters: "sans" | "serif";
  airy: boolean;
  /** Text and lines that stand out more, and nothing that moves; else as the laptop is set. */
  contrast: boolean;
  calm: boolean;
  readSize: number;
  vim: boolean;
  minimap: boolean;
  /** A long line goes on below itself, and nothing runs out of the window. */ wrap: boolean;
  /** Types and names of parameters in the code, always. Else they are there while Ctrl and Alt are held. */
  inlay: boolean;
  /** After a run: what each line made, and the numbers it printed as curves. */
  shapes: boolean;
  curves: boolean;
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
  letters: "sans",
  airy: false,
  contrast: false,
  calm: false,
  readSize: 15.5,
  vim: false,
  minimap: false,
  wrap: true,
  inlay: false,
  shapes: true,
  curves: true,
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
const sharp = matchMedia("(prefers-contrast: more)");
export const look = $state({ dark: true, sharp: false });
export function paint() {
  const t = prefs.theme === "system" ? (light.matches ? "light" : "dark") : prefs.theme;
  document.documentElement.dataset.theme = t;
  look.dark = t === "dark";
  look.sharp = prefs.contrast || sharp.matches;
  const root = document.documentElement;
  root.toggleAttribute("data-sharp", look.sharp);
  root.toggleAttribute("data-calm", !!prefs.calm);
  root.toggleAttribute("data-airy", !!prefs.airy);
  root.dataset.letters = prefs.letters;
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
sharp.addEventListener("change", paint);
export async function loadPrefs() {
  Object.assign(prefs, await api.get("/prefs"));
  paint();
  on("prefs", (e) => {
    Object.assign(prefs, e.prefs, queued);
    paint();
  });
}
/** What was chosen and is not with the server yet. It goes out a moment later, with the page if that goes first; and again until it arrives. */
let queued: Record<string, any> = {};
let timer = 0;
async function send() {
  clearTimeout(timer);
  const q = queued;
  if (!Object.keys(q).length) return;
  queued = {};
  try {
    await api.patch("/prefs", q, { keepalive: true });
  } catch (e: any) {
    if (e.status) return fail(e);
    queued = { ...q, ...queued };
    timer = window.setTimeout(send, 3000);
  }
}
// Before the next page is asked for, since that brings the preferences along; and where nothing says that this one goes, when it is gone.
for (const gone of ["beforeunload", "pagehide"]) addEventListener(gone, () => void send());
/** For whoever needs the server to know it before they go on. */
export const settled = () => send();
export function setPref<K extends keyof Prefs>(key: K, value: Prefs[K]) {
  prefs[key] = value;
  queued[key as string] = $state.snapshot(value);
  if (/^(theme|letters|airy|contrast|calm)$/.test(key as string)) paint();
  clearTimeout(timer);
  timer = window.setTimeout(send, 250);
}
