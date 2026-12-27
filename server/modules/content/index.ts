// The library over HTTP, and for the other modules through app.use("content").
import { createHash } from "node:crypto";
import { cpSync, existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { Worker } from "node:worker_threads";
import { isWeb } from "../../../shared/notebooks.ts";
import type { App } from "../../app.ts";
import { cache } from "../../config.ts";
import { Fail, inside, sendFile } from "../../http.ts";
import type { CellFiles } from "./cells.ts";
import { Library } from "./library.ts";
import { fetchSource, refreshSource, why } from "./sources.ts";
import type { Workspaces } from "../workspaces.ts";
import type { Books } from "../cells/index.ts";

export type Content = Library & {
  prepare(
    workspace: string,
    folder: string,
    ref: string,
    cell: string,
    fresh?: boolean,
  ): Promise<CellFiles & { folder: string }>;
  refresh(): Promise<boolean>;
};

export default function (app: App) {
  const lib = new Library(cache, app.config.sources);
  const dir = join(cache, "content");
  const busy = new Map<string, number>();
  const stop = new AbortController();
  let worker: Worker | undefined;
  let next = 1;
  const waiting = new Map<number, { done: () => void; fail: (e: Error) => void }>();
  lib.planner = async (course) => {
    if (existsSync(join(dir, `plans-${course}-${lib.stamp}.json`))) return lib.plan(course);
    if (!worker) {
      worker = new Worker(new URL("./planner.ts", import.meta.url), {
        workerData: { cache, sources: app.config.sources },
      });
      worker.unref();
      worker.on("message", ({ id, error }) => {
        const w = waiting.get(id);
        waiting.delete(id);
        if (error) w?.fail(new Error(error));
        else w?.done();
      });
      worker.on("error", (e) => {
        for (const w of waiting.values()) w.fail(e as Error);
        waiting.clear();
        worker = undefined;
      });
    }
    const id = next++;
    await new Promise<void>((done, fail) => {
      waiting.set(id, { done, fail });
      worker!.postMessage({ id, course });
    });
    return lib.plan(course);
  };
  // Plans for every course, one after another, while nobody is waiting. The first lesson someone opens goes first.
  const warm = async () => {
    for (const c of lib.index.courses)
      if (!c.hidden && !stop.signal.aborted)
        await lib.coursePlans(c.id).catch((e) => app.log(`Could not plan ${c.id}:`, e.message));
    void worker?.terminate();
    worker = undefined;
  };
  setTimeout(() => void warm(), 1500).unref();
  app.onClose(() => {
    stop.abort();
    return worker?.terminate();
  });

  const state = () => ({
    sources: lib.specs.map((s) => ({
      id: s.id,
      title: s.title,
      gives: s.gives,
      repo: s.repo,
      here: !!lib.trees[s.id],
      own: lib.trees[s.id]?.where.startsWith(dir) ?? false,
      progress: busy.get(s.id),
      credit: s.credit,
      home: s.home,
    })),
    missing: lib.index.missing,
    hurt: lib.hurt,
  });
  const reload = () => {
    const changed = lib.load();
    if (changed) {
      app.emit("content");
      void warm();
    }
    return changed;
  };
  /** Fetches what is not on this machine, and brings our own copies up to date. */
  async function bring(refresh: boolean) {
    for (const s of lib.specs) {
      if (stop.signal.aborted) return false;
      if (busy.has(s.id)) continue;
      const have = lib.trees[s.id];
      const mine = have?.where.startsWith(dir);
      if (have && !(refresh && mine)) continue;
      const tell = (x: number) => {
        busy.set(s.id, x);
        app.emit("content", { source: s.id, progress: x });
      };
      try {
        tell(0);
        await (have ? refreshSource : fetchSource)(s, dir, stop.signal, tell);
      } catch (e: any) {
        if (stop.signal.aborted) return false;
        app.emit("content", { source: s.id, error: `${s.title} could not be fetched. ${why(s, e.message)}` });
        app.log(s.id, e.message);
      } finally {
        busy.delete(s.id);
      }
      reload();
    }
    return true;
  }
  if (app.config.fetch !== "later" && process.env.OCSR_FETCH !== "later" && lib.specs.some((s) => !lib.trees[s.id]))
    setTimeout(() => void bring(false), 500).unref();
  // Something could not be read, perhaps because it was being written: by an editor, or by git.
  let again = 0;
  const retry = () => {
    if (!lib.hurt.length || again > 2) return;
    setTimeout(
      () => {
        reload();
        retry();
      },
      3000 * 10 ** again++,
    ).unref();
  };
  retry();

  const send = async (ref: string) => {
    if (isWeb(ref)) return app.use<Books>("cells").web.doc(ref);
    const { faults: _, ...doc } = await lib.doc(ref);
    return doc;
  };
  // It is large and seldom changes. Who knows which one is the newest has it already, most of the time.
  let named = { atlas: lib.atlas, v: "" };
  const version = () => {
    if (named.atlas !== lib.atlas || !named.v)
      named = {
        atlas: lib.atlas,
        v: createHash("sha1")
          .update(JSON.stringify({ ...lib.atlas, built: 0 }))
          .digest("base64url"),
      };
    return named.v;
  };
  app.route("GET", "/api/atlas/version", () => ({ v: version() }));
  app.route("GET", "/api/atlas", (c) => {
    if (c.query("v") === version()) c.forGood();
    return lib.atlas;
  });
  app.route("GET", "/api/course/:id", (c) => {
    if (c.query("v") === version()) c.forGood();
    return { lines: lib.linesOf(c.params.id) };
  });
  app.route("GET", "/api/content", state);
  app.route("POST", "/api/content/refresh", async () => {
    await bring(true);
    return { changed: reload(), ...state() };
  });
  app.route("GET", "/api/doc/*ref", (c) =>
    c.params.ref.endsWith("/solution") ? lib.solution(c.params.ref.slice(0, -9)) : send(c.params.ref),
  );
  app.route("GET", "/api/cell/*ref", (c) => lib.cell(c.params.ref, c.query("cell")));
  app.route("GET", "/api/question/*id", (c) => lib.question(c.params.id + (c.query("at") ? "#" + c.query("at") : "")));
  app.route("GET", "/api/topic/:id/units", (c) => lib.units(c.params.id));
  app.route("GET", "/api/figure/*path", (c) => {
    const svg = lib.drawing(c.params.path, c.query("theme") === "dark");
    c.res
      .writeHead(200, {
        "Content-Type": "image/svg+xml",
        "Cache-Control": "private, max-age=86400",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; font-src data:",
      })
      .end(svg);
  });
  app.route("GET", "/api/course-file/*path", (c) => {
    const f = lib.courseFile(c.params.path);
    if (f.dir)
      return {
        files: readdirSync(f.full, { withFileTypes: true })
          .filter((e) => !e.name.startsWith("."))
          .map((e) => ({ name: e.name, dir: e.isDirectory() })),
      };
    sendFile(c, f.full, { "Content-Type": "text/plain; charset=utf-8" });
  });

  /** Writes a block's folder into a workspace. What the reader already has there is kept, unless `fresh`. */
  const prepare: Content["prepare"] = async (workspace, folder, ref, cell, fresh = false) => {
    const all = app.use<Workspaces>("workspaces");
    const to = inside(all.dir(workspace), folder);
    const files = await lib.cell(ref, cell);
    // The first time, the lesson's files go over what was copied: a stage of the course's library, with this lesson's part of it on top.
    if (!existsSync(inside(to, files.main))) fresh = true;
    for (const x of files.copy) {
      const f = lib.courseFile(x.from);
      const at = inside(to, x.to);
      if (fresh || !existsSync(at))
        cpSync(f.full, at, { recursive: true, filter: (p) => !/\/(__pycache__|\.git)(\/|$)|\.(o|a|so|pyc)$/.test(p) });
    }
    const { mkdirSync, writeFileSync } = await import("node:fs");
    const { dirname } = await import("node:path");
    for (const f of files.files) {
      const at = inside(to, f.path);
      if (!fresh && existsSync(at)) continue;
      mkdirSync(dirname(at), { recursive: true });
      writeFileSync(at, f.text);
    }
    return { ...files, folder };
  };
  app.route("POST", "/api/cell/*ref", async (c) => {
    const { workspace, folder, cell, fresh } = await c.json();
    if (!workspace || !folder || !cell) throw new Fail(400, "Say which block, and where to put it.");
    return prepare(workspace, folder, c.params.ref, cell, fresh);
  });
  app.offer("content", Object.assign(lib, { prepare, refresh: async () => reload() }) satisfies Content);
}
