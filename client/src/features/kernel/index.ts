// What a program asks of the kernel while it runs: every call with its line, in words, and how the processes play together.
import { Waypoints } from "@lucide/svelte";
import { command } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { registerPanel } from "../../core/registry";
import { ide } from "../../ide/ide.svelte";
import { runner } from "../run/run.svelte";
import { watcher } from "./kernel.svelte";
import "./kernel.css";

registerPanel({
  id: "kernel",
  title: "Kernel",
  icon: Waypoints,
  order: 57,
  load: () => import("./Kernel.svelte"),
  when: () => !!watcher.run || !!runner.state?.kernel || ide.panel === "kernel",
});
command({
  id: "kernel.watch",
  title: "Watch what it asks of the kernel",
  also: "strace system calls syscalls processes fork exec pipe files descriptors sockets signals trace",
  group: "Run",
  keys: "Alt+Shift+Enter",
  icon: Waypoints,
  when: () => !!desk.ws && (watcher.can(runner.path) || !!watcher.run),
  run: () => watcher.watch(),
});
watcher.listen();
