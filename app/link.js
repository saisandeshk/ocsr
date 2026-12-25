// The way to the machine. For now only where it is known to be: the tunnel is somebody else's.
import { EventEmitter } from "node:events";
import { join } from "node:path";
import { get } from "./folder.js";

/** @typedef {{ kind: "password" | "code" | "host" | "phrase", title: string, text?: string, fields: { label: string, secret: boolean }[] }} Ask */
/** none: no machine is known yet. asking: a person has to answer. down: `text` says why, and it tries again by itself.
 * @typedef {{ state: "none" | "asking" | "connecting" | "up" | "down" | "off", text?: string, name?: string, ask?: Ask }} Status */

export class Link extends EventEmitter {
  /** @type {Status} */
  status = { state: "none" };
  /** @type {{ origin: string, key: string } | null} */
  config = null;
  constructor(/** @type {string} */ dir) {
    super();
    this.dir = dir;
  }
  start() {
    const name = get(join(this.dir, "settings"), "use"),
      file = join(this.dir, "machines", name || "-"),
      [local, key] = [get(file, "local"), get(file, "key")];
    if (!local || !key) return;
    this.config = { origin: `http://127.0.0.1:${local}`, key };
    this.status = { state: "up", name };
    this.emit("config", this.config);
    this.emit("status", this.status);
  }
  add(/** @type {string} */ _address) {}
  answer(/** @type {string[] | null} */ _words) {}
  retry() {}
  /** @returns {{ name: string, to: string, used: boolean }[]} */
  machines() {
    return [];
  }
  use(/** @type {string} */ _name) {}
  forget(/** @type {string} */ _name) {}
  async stop() {}
}
