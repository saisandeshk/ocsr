// How an author wants a control to look: ipywidgets' Layout and Style, as far as they are taste and not harm.
import { partOf, type Control } from "../../../../../shared/cells";
import type { Host } from "../results";

/** The part of a control that stands under this name: its layout, its style. */
export const part = (host: Host, c: Control, name: string): Control => host.controls!.get(partOf(c[name]) ?? "") ?? {};
export const text = (v: unknown) => (typeof v === "string" ? v : "");
export const list = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);
/** What a control is called: its description, or its kind. A Checkbox and a Button say it themselves. */
export const named = (c: Control, kind: string) =>
  text(c.description).replace(/\$/g, "").trim() || text(c.tooltip) || kind;

// Nothing that would take it out of its place, and nothing that fetches.
const LAYOUT = [
  ...["width", "height", "min_width", "max_width", "min_height", "max_height", "margin", "padding", "display"],
  ...["flex", "flex_flow", "order", "align_content", "align_items", "align_self", "justify_content", "justify_items"],
  ...["border", "border_top", "border_right", "border_bottom", "border_left", "overflow", "visibility"],
  ...["object_fit", "object_position", "grid_gap", "grid_area", "grid_row", "grid_column"],
  ...["grid_auto_columns", "grid_auto_rows", "grid_auto_flow"],
  ...["grid_template_columns", "grid_template_rows", "grid_template_areas"],
];
const STYLE = [
  "font_family",
  "font_size",
  "font_style",
  "font_variant",
  "font_weight",
  "text_decoration",
  "background",
];
const safe = (v: unknown): v is string => typeof v === "string" && !!v && !/[;{}<>\\]|url\s*\(|expression/i.test(v);
const css = (c: Control, names: string[]) =>
  names.flatMap((k) => (safe(c[k]) ? [`${k.replace("grid_gap", "gap").replaceAll("_", "-")}:${c[k]}`] : [])).join(";");
export const layoutOf = (host: Host, c: Control) => css(part(host, c, "layout"), LAYOUT);
export const sized = (host: Host, c: Control) => safe(part(host, c, "layout").width);
export const styleOf = (host: Host, c: Control) => {
  const s = part(host, c, "style");
  return [css(s, STYLE), safe(s.text_color) ? `color:${s.text_color}` : ""].filter(Boolean).join(";");
};
export const color = (v: unknown) => (safe(v) && CSS.supports("color", v) ? v : undefined);

/** What ipywidgets calls "success" and "danger", in the colors that mean this here. */
export const tone = (v: unknown) =>
  ({ success: "var(--ok)", info: "var(--info)", warning: "var(--warn)", danger: "var(--bad)" })[text(v)];

let pen: CanvasRenderingContext2D | null = null;
/** "tomato" → "#ff6347". */
export function hex(v: unknown): string {
  pen ??= document.createElement("canvas").getContext("2d");
  pen!.fillStyle = "#000000";
  pen!.fillStyle = text(v);
  const c = String(pen!.fillStyle);
  if (c[0] === "#") return c;
  const m = /(\d+), (\d+), (\d+)/.exec(c) ?? ["", "0", "0", "0"];
  return "#" + m.slice(1, 4).map((x) => (+x).toString(16).padStart(2, "0")).join(""); // prettier-ignore
}
/** Black or white, whichever can be read on this. */
export function onto(v: string) {
  const n = parseInt(hex(v).slice(1), 16);
  return 0.3 * (n >> 16) + 0.59 * ((n >> 8) & 255) + 0.11 * (n & 255) > 140 ? "#18181b" : "#fafafa";
}
