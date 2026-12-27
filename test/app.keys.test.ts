// The app under real hands: keys and clicks come from the X server, as from a keyboard, and nothing is attached to the window that
// could move its focus. A site is another process than the desk, and between the two a key is easily lost.
import assert from "node:assert/strict";
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { createServer, type Server } from "node:http";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";
import { after, before, describe, test } from "node:test";
import { noApp, startApp } from "./lib/app.ts";
import { type Desk, patience, startDesk } from "./lib/desk.ts";

const libs = join(process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache"), "tools/libs/usr");
const tool = (name: string) =>
  [...(process.env.PATH ?? "").split(delimiter), join(libs, "bin")]
    .map((p) => join(p, name))
    .find((p) => existsSync(p));
const [xdotool, openbox] = ["xdotool", "openbox"].map(tool);
const env = {
  ...process.env,
  // Fetched by ocsr, they have their files elsewhere than they think.
  ...(xdotool?.startsWith(libs)
    ? {
        LD_LIBRARY_PATH: join(libs, "lib/x86_64-linux-gnu"),
        XDG_DATA_DIRS: `${join(libs, "share")}:/usr/share`,
        XDG_CONFIG_DIRS: join(libs, "../etc/xdg"),
      }
    : {}),
};
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms * patience));

describe(
  "the app under real hands",
  {
    skip:
      noApp ||
      ((!xdotool || !openbox) && "xdotool and openbox are not here") ||
      (process.platform !== "linux" && "for X"),
    timeout: 120_000 * patience,
  },
  () => {
    let d: Desk;
    let s: Server;
    let windows: ChildProcess;
    let a: Awaited<ReturnType<typeof startApp>>;
    let ws = "";
    /** Every page that was asked for. */
    const asked: string[] = [];
    const x = (...words: string[]) =>
      execFileSync(xdotool!, words, { env: { ...env, DISPLAY: a.display }, encoding: "utf8" }).trim();
    const type = (text: string) => x("type", "--delay", "25", text);
    const click = (at: [number, number]) => x("mousemove", String(at[0]), String(at[1]), "click", "1");
    const [search, code, page, field]: [number, number][] = [
      [640, 20],
      [1100, 300],
      [300, 500],
      [100, 205],
    ];
    const now = () => readFileSync(join(d.home, "workspaces", ws, "a.txt"), "utf8");
    const text = async (want: string) => {
      for (let n = 0; n < 40 && now() !== want; n++) await wait(100);
      return now();
    };
    /** As a link from another program does it: beside the code, in front. */
    const open = async (path: string, port = (s.address() as any).port) => {
      const url = `http://town.test:${port}${path}`;
      const own = port === (s.address() as any).port;
      const before = asked.length;
      await a.again(`ocsr://open?url=${encodeURIComponent(url)}`);
      const there = async () => (await d.api("GET", "/workspaces/" + ws)).data.sources.some((x: any) => x.url === url);
      for (let n = 0; n < 100 && !(await there()); n++) await wait(100);
      // A key that is pressed while one tab takes the place of another belongs to nobody. The new one is there when it asks for its page.
      for (let n = 0; own && n < 100 && !asked.slice(before).includes(path); n++) await wait(100);
      await wait(800);
    };
    before(async () => {
      s = createServer((q, r) => {
        asked.push(q.url!);
        if (q.url === "/silent") return;
        r.setHeader("content-type", "text/html");
        // It wants the keyboard: when it opens, and all the time when it is asked for so.
        r.end(
          `<!doctype html><title>Page</title><h1>Page</h1><input id="i" autofocus>` +
            (q.url === "/greedy"
              ? `<meta http-equiv="refresh" content="1"><script>setInterval(()=>{i.focus();window.focus()},40)</script>`
              : q.url === "/loop"
                ? `<script>if (!sessionStorage.x) { sessionStorage.x = 1; setTimeout(() => { for (;;); }, 300) }</script>`
                : ""),
        );
      }).listen(0, "127.0.0.1");
      await new Promise((r) => s.once("listening", r));
      d = await startDesk();
      ws = (await d.api("POST", "/workspaces", { name: "Hands" })).data.id;
      writeFileSync(join(d.home, "workspaces", ws, "a.txt"), "");
      await d.api("PATCH", "/workspaces/" + ws, {
        ide: { tabs: ["a.txt"], active: "a.txt" },
        sources: [{ id: "p", kind: "site", title: "Page", url: `http://town.test:${(s.address() as any).port}/` }],
        active: "p",
      });
      a = await startApp(d, {
        place: "#/w/" + ws,
        // It has to be there before the window is, which it makes as large as the screen: the clicks below count on that.
        before: async (display) => {
          windows = spawn(openbox!, {
            env: { ...env, DISPLAY: display },
            stdio: "ignore",
          });
          await wait(800);
        },
      });
      await wait(3500);
    });
    after(async () => {
      await a?.close();
      windows?.kill();
      s?.close();
      await d?.stop();
    });

    // Before anything else: the app has begun with a page in front, and the page has the keyboard.
    test("the first click after the start leads to the search, and what is typed is written there", async () => {
      const url = `http://town.test:${(s.address() as any).port}/two`;
      click(search);
      await wait(400);
      type(url);
      await wait(300);
      x("key", "Return");
      const there = async () => (await d.api("GET", "/workspaces/" + ws)).data.sources.some((x: any) => x.url === url);
      for (let n = 0; n < 50 && !(await there()); n++) await wait(100);
      assert.ok(await there());
      // The page that has just opened wants the keyboard as well.
      await wait(800);
      click(code);
      await wait(200);
      type("zero ");
      assert.equal(await text("zero "), "zero ");
      x("key", "ctrl+a", "Delete");
      assert.equal(await text(""), "");
    });
    test("what is typed lands where the last click or key went", async () => {
      let want = "";
      const write = async (word: string, how: string) => {
        type(word + " ");
        want += word + " ";
        assert.equal(await text(want), want, how);
      };
      click(code);
      await wait(200);
      await write("one", "a click into the code");
      click(page);
      await wait(200);
      type("abc");
      click(code);
      await wait(120);
      await write("two", "from the page back into the code");
      click(page);
      await wait(200);
      x("key", "Escape");
      await wait(250);
      await write("three", "Esc in the page");
      click(field);
      await wait(200);
      type("in a field");
      click(code);
      await wait(120);
      await write("four", "from a field of the page");
      click(page);
      await wait(200);
      x("key", "ctrl+k");
      await wait(500);
      x("key", "Escape");
      await wait(250);
      type("the page's again");
      click(code);
      await wait(120);
      await write("five", "after the palette, opened in the page");
    });

    test("the right button: copy in the page, paste in its field, and a word that goes to the notes", async () => {
      const heading: [number, number] = [40, 153];
      const press = (at: [number, number]) => x("mousemove", String(at[0]), String(at[1]), "click", "3");
      const choose = async (...letters: string[]) => {
        await wait(450);
        x("key", ...letters, "Return");
        await wait(450);
      };
      x("mousemove", ...heading.map(String), "click", "--repeat", "2", "1");
      await wait(200);
      press(heading);
      await choose("c"); // Copy
      click(page); // and the small button beside the selection is gone
      await wait(200);
      press(field);
      await choose("p"); // Paste
      click(code);
      await wait(150);
      x("key", "ctrl+a");
      press(code);
      await choose("p", "p"); // Print something here is the first with a p, Paste the second
      assert.equal(await text("Page"), "Page", "what was copied in the page is in the code");
      x("mousemove", ...heading.map(String), "click", "--repeat", "2", "1");
      await wait(200);
      press(heading);
      await choose("t"); // To the notes
      const notes = async () => (await d.api("GET", `/workspaces/${ws}/file/notes.md?new=1`)).data.text ?? "";
      for (let n = 0; n < 30 && !/Page/.test(await notes()); n++) await wait(100);
      assert.match(await notes(), /Page/);
    });

    test("a page that wants the keyboard all the time does not get it", async () => {
      await open("/greedy");
      const had = now();
      click(code);
      await wait(200);
      x("key", "ctrl+End");
      let want = had;
      for (let i = 0; i < 40; i++) {
        const w = String.fromCharCode(97 + (i % 26)) + " ";
        x("type", "--delay", "8", w);
        want += w;
        await wait(60);
      }
      assert.equal(await text(want), want);
    });

    test("the desk hears its keys also where no page can: one that is silent, one that hangs, one that did not come", async () => {
      const view = async () => (await d.api("GET", "/workspaces/" + ws)).data.view;
      const shows = async (want: string, how: string) => {
        for (let n = 0; n < 40 && (await view()) !== want; n++) await wait(100);
        assert.equal(await view(), want, how);
      };
      for (const [how, path, port] of [
        ["silent", "/silent"],
        ["hangs", "/loop"],
        ["did not come", "/", 9],
      ] as [string, string, number?][]) {
        await open(path, port);
        // First of all: after twelve seconds the desk says by itself that a page does not come, and has the keys anyway.
        if (!port) {
          click(page);
          await wait(200);
          x("key", "Escape");
          await wait(600);
          const had = now();
          type("k");
          assert.equal((await text(had + "k")).length, had.length + 1, `${how}: Esc leads to the code`);
        }
        click(page);
        await wait(300);
        x("key", "alt+1");
        await shows("read", `${how}: Alt+1`);
        x("key", "alt+2");
        await shows("both", `${how}: Alt+2`);
        x("key", "ctrl+k");
        await wait(900);
        type("show only the code");
        await wait(300);
        x("key", "Return");
        await shows("code", `${how}: Ctrl+K, and what is typed then`);
        x("key", "alt+2");
        await shows("both", `${how}: and back`);
        if (path !== "/loop") continue;
        click(page);
        await wait(200);
        x("key", "ctrl+r");
        await wait(3600);
        const before = now();
        click(field);
        await wait(200);
        type("ab");
        x("key", "ctrl+a", "ctrl+x");
        click(code);
        await wait(200);
        x("key", "ctrl+End", "ctrl+v");
        assert.equal(await text(before + "ab"), before + "ab", "loaded again it lives: its field takes what is typed");
      }
    });
  },
);
