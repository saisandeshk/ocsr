// The figures a Python program shows. ocsr_plots.py writes them into a folder of the run; the window draws them beside the code.
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, watch } from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, join } from "node:path";
import type { Plot } from "../../../shared/types.ts";
import type { App } from "../../app.ts";
import { root } from "../../config.ts";
import { Fail } from "../../http.ts";

export class Plots {
  /** The folder of each workspace's last run. */
  private dirs = new Map<string, string>();
  constructor(app: App) {
    app.route("GET", "/api/run/:workspace/plots/:name", (c) => {
      const dir = this.dirs.get(c.params.workspace);
      if (!dir || !/^\d+\.png$/.test(c.params.name)) throw new Fail(404, "There is no such plot.");
      try {
        const png = readFileSync(join(dir, c.params.name));
        c.res.writeHead(200, { "Content-Type": "image/png", "Cache-Control": "no-store" }).end(png);
      } catch {
        throw new Fail(404, "This plot is gone. Run the program again.");
      }
    });
    app.onClose(() => this.dirs.forEach((dir) => rmSync(dir, { recursive: true, force: true })));
  }
  /** Before a run: what to put into its surroundings. `tell` hears of every figure that is new or drawn again, until `end`. */
  begin(workspace: string, env: Record<string, string>, tell: (list: Plot[]) => void) {
    this.clear(workspace);
    const dir = mkdtempSync(join(tmpdir(), "ocsr-plots-"));
    this.dirs.set(workspace, dir);
    let told = "";
    const look = () => {
      // The next run may have taken the folder away already.
      const list = (existsSync(dir) ? readdirSync(dir) : [])
        .filter((f) => f.endsWith(".png"))
        .map((name) => ({ name, at: Math.round(statSync(join(dir, name), { throwIfNoEntry: false })?.mtimeMs ?? 0) }))
        .filter((f) => f.at)
        .sort((a, b) => parseInt(a.name) - parseInt(b.name));
      if (list.length && told !== (told = JSON.stringify(list))) tell(list);
    };
    const w = watch(dir, (_, f) => f?.endsWith(".png") && look());
    w.on("error", () => {});
    const own = env.PYTHONPATH ?? process.env.PYTHONPATH;
    return {
      /** A folder of this run alone. */ dir,
      env: {
        ...(process.env.MPLBACKEND ? {} : { MPLBACKEND: "module://ocsr_plots" }),
        OCSR_PLOTS: dir,
        PYTHONPATH: [join(root, "native/along"), ...(own ? [own] : [])].join(delimiter),
      },
      look,
      end() {
        w.close();
        look();
      },
    };
  }
  clear(workspace: string) {
    const dir = this.dirs.get(workspace);
    if (dir) rmSync(dir, { recursive: true, force: true });
    this.dirs.delete(workspace);
  }
}
