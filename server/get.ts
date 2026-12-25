// `ocsr get valgrind readline/readline.h`: programs and libraries for this account alone, asked for in a terminal (libs.ts).
// `ocsr get --env` prints what a shell outside the desk needs to know to find them.
import { Libs } from "./libs.ts";

const args = process.argv.slice(2);
const live = process.stderr.isTTY;
const before = { ...process.env };
const mb = (n: number) => (n / 1e6).toFixed(n < 1e7 ? 1 : 0);
const line = (text: string) => live && process.stderr.write(`\r\x1b[K  ${text}`);
const libs = new Libs({
  emit(_: string, e: any = {}) {
    if (e.phase === "looking") line("Looking for it");
    else if (e.phase === "fetching") line(`${mb(e.got)} of ${mb(e.total)} MB`);
    else if (e.phase === "unpacking") line("Unpacking");
  },
});
if (args[0] === "--env") {
  for (const [k, v] of Object.entries(process.env))
    if (before[k] !== v) console.log(`export ${k}='${v!.replaceAll("'", "'\\''")}'`);
  process.exit(0);
}
/** What one may mean by it, the likeliest first. */
const guesses = (t: string) =>
  /^[-:=]/.test(t)
    ? [t]
    : /\/|\.(h|hpp|hh)$/.test(t)
      ? [t.replace(/^[<"]|[>"]$/g, "")]
      : [":" + t, "=" + t, "-l" + t.replace(/^lib/, "")];
let bad = false;
for (const a of args) {
  let why = "";
  let got: string | undefined;
  for (const what of guesses(a))
    try {
      got = (await libs.add(what)).package ?? "here already";
      break;
    } catch (e: any) {
      why ||= e.message;
    }
  line("");
  if (live) process.stderr.write("\r");
  if (got) console.log(`  ${a.padEnd(24)} ${got}`);
  else console.log(`  ${a.padEnd(24)} ${why}`);
  bad ||= !got;
}
process.exit(bad ? 1 : 0);
