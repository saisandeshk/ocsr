// A thread that works out the plans of a course, so that reading four million words never holds up a keystroke.
import { parentPort, workerData } from "node:worker_threads";
import { Library } from "./library.ts";
let lib: Library | undefined;
parentPort!.on("message", async ({ id, course }: { id: number; course: string }) => {
  try {
    lib ??= new Library(workerData.cache, workerData.sources);
    lib.load();
    await lib.plan(course);
    parentPort!.postMessage({ id });
  } catch (e: any) {
    parentPort!.postMessage({ id, error: e?.message || String(e) });
  }
});
