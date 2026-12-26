// What will be needed most likely (server/page.ts knows the files) is fetched while nobody waits for anything: one file after another,
// and none while something is asked for. So the first workspace opens as fast as the tenth, and nothing is slower for it.
import { asking } from "./api";

const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));
export async function fetchLater() {
  const files: string[] = JSON.parse(document.querySelector("#later")?.textContent || "[]");
  await pause(2000);
  for (const f of files) {
    do await pause(250);
    while (asking() || document.hidden);
    await new Promise((done) => {
      const link = document.createElement("link");
      Object.assign(link, { rel: "prefetch", href: "/" + f, crossOrigin: "", onload: done, onerror: done });
      document.head.append(link);
    });
  }
}
