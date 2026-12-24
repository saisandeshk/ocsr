// What this window knows about the desk behind it, and an update on its way.
import type { System, Update, UpdateEnd } from "../../../../shared/system";
import { api } from "../../core/api";
import { run } from "../../core/commands.svelte";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";
import { toast } from "../../core/toast.svelte";

const mark = "ocsr.updating"; // this window asked for the update, so it may reload itself
/** What is being done, by the last step that ended. */
const after: Record<string, string> = {
  Fetch: "Building it beside this one",
  Packages: "Building it beside this one",
  App: "Trying it on an empty desk",
  Try: "Switching over. The desk is away for a moment",
  Desk: "Switching over. The desk is away for a moment",
};

class Here {
  about = $state.raw<System | null>(null);
  update = $state.raw<Update | null>(null);
  looking = $state(false);
  doing = $state("");
  failed = $state("");
  /** The lines for another laptop are unfolded. */
  adding = $state(false);
  private began = 0;

  async load() {
    this.about = await api.get<System>("/system");
    return this.about;
  }
  async look(again = false) {
    if (this.looking) return;
    this.looking = true;
    if (again) this.failed = "";
    try {
      this.update = await api.get<Update>("/system/update" + (again ? "?again=1" : ""));
    } catch (e: any) {
      this.failed = e.message;
    } finally {
      this.looking = false;
    }
  }
  async start() {
    if (this.doing) return;
    this.failed = "";
    this.doing = "Fetching it";
    this.began = Date.now();
    try {
      await desk.flush();
      await api.post("/system/update");
      sessionStorage.setItem(mark, "1");
    } catch (e: any) {
      this.doing = "";
      this.failed = e.message;
    }
  }
  private end(e: UpdateEnd) {
    this.doing = "";
    sessionStorage.removeItem(mark);
    if (e.state === "failed") this.failed = e.text;
    else void this.look(true);
  }
  backup() {
    Object.assign(document.createElement("a"), { href: "/api/system/backup", download: "" }).click();
  }

  listen() {
    on("update", (m: { steps?: { name: string }[]; end?: UpdateEnd }) => {
      if (m.steps) this.doing = after[m.steps.at(-1)?.name || ""] || "Fetching it";
      if (m.end) this.end(m.end);
    });
    // The desk came back. Is it still the one this window was made for?
    on("reconnected", async () => {
      const was = this.about?.commit;
      const now = await this.load().catch(() => null);
      if (!now || !was) return;
      if (now.commit !== was) {
        if (sessionStorage.getItem(mark)) location.reload();
        else
          toast("This desk has a new version", {
            ms: 60_000,
            action: { label: "Reload", run: () => location.reload() },
          });
      } else if (this.doing && now.updated?.state === "failed" && now.updated.at > this.began) this.end(now.updated);
    });
    const mine = sessionStorage.getItem(mark);
    sessionStorage.removeItem(mark);
    setTimeout(
      () =>
        void this.load().then(
          (s) => {
            if (mine && s.updated?.state === "updated")
              toast("Updated", {
                kind: "ok",
                ms: 8000,
                action: { label: "What is new", run: () => run("settings.open", "system") },
              });
          },
          () => {},
        ),
      mine ? 0 : 3000,
    );
    // Seldom enough to go unnoticed, often enough that nobody has to remember.
    setTimeout(() => void this.look(), 60_000);
    setInterval(() => void this.look(), 6 * 3_600_000);
  }
}
export const here = new Here();
