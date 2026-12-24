// The icon of each kind of source, the same one its tab has, as text for places Svelte does not draw.
import { mount, unmount, type Component } from "svelte";
import {
  BookOpen,
  FileCode,
  FileText,
  Globe,
  Hammer,
  Layers,
  MapPin,
  NotebookPen,
  Puzzle,
  SquarePlay,
} from "@lucide/svelte";
import { sourceViews } from "../../core/registry";

const own: Record<string, Component<any>> = {
  lesson: BookOpen,
  video: SquarePlay,
  site: Globe,
  pdf: FileText,
  exercise: Hammer,
  problem: Puzzle,
  topic: MapPin,
  code: FileCode,
  notes: NotebookPen,
  workspace: Layers,
};
export const iconOf = (kind: string) => sourceViews.get(kind)?.icon || own[kind] || Globe;
export const esc = (s: string) =>
  s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);

const drawn = new Map<string, string>();
export function draw(icon: Component<any>, size = 14) {
  const el = document.createElement("i");
  const c = mount(icon, { target: el, props: { size, strokeWidth: 1.75, "aria-hidden": "true" } });
  const out = el.innerHTML.replace(/<!--.*?-->/g, "");
  void unmount(c);
  return out;
}
export function svg(kind: string) {
  if (!drawn.has(kind)) drawn.set(kind, draw(iconOf(kind)));
  return drawn.get(kind)!;
}
