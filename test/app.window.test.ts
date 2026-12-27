// The desk in the application on the laptop: every site is a view of its own beside the code, and stays outside of the desk.
import assert from "node:assert/strict";
import { once } from "node:events";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { noApp, openInApp } from "./lib/app.ts";
import { type Desk, patience, root, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";
import { town } from "./lib/town.ts";

test("a window that was on a screen which is gone now opens on the one that is there", { skip: noApp }, async () => {
  const dir = join(scratch("ocsr-app"), "ocsr");
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, "app.json"), JSON.stringify({ x: 2900, y: 1300, width: 2400, height: 1300, full: false }));
  const h = await openInApp(null, { dir });
  const past = await h.page.evaluate(() => [
    -screenX,
    -screenY,
    screenX + outerWidth - screen.availWidth,
    screenY + outerHeight - screen.availHeight,
  ]);
  await h.close();
  assert.ok(Math.max(...past) <= 8, `past the sides of the screen by ${past}`);
});

describe("the app", { skip: noApp, timeout: 180_000 * patience }, () => {
  let d: Desk;
  let t: Awaited<ReturnType<typeof town>>;
  let h: Awaited<ReturnType<typeof openInApp>>;
  let ws = "";
  before(async () => {
    d = await startDesk({
      env: { OCSR_ALLOW_PRIVATE: "1", NODE_OPTIONS: `--import ${join(import.meta.dirname, "lib/names.mjs")}` },
    });
    t = await town();
    ws = (await d.api("POST", "/workspaces", { name: "Reading" })).data.id;
    writeFileSync(join(d.home, "workspaces", ws, "a.py"), "print(1)\n");
    await d.api("PATCH", "/workspaces/" + ws, {
      ide: { tabs: ["a.py"], active: "a.py" },
      sources: [{ id: "one", kind: "site", title: "One", url: t.url + "/" }],
      active: "one",
    });
    // What to keep out: two rules of our own in the place of the long lists.
    const dir = join(scratch("ocsr-app"), "ocsr");
    const { FiltersEngine } = createRequire(join(root, "app/quiet.js"))("@ghostery/adblocker");
    mkdirSync(join(dir, "app"), { recursive: true });
    writeFileSync(join(dir, "app/quiet.bin"), FiltersEngine.parse("/ads/*\n##.ad-banner\n").serialize());
    h = await openInApp(d, { dir });
    await h.ready();
    await a().evaluate((id) => void (location.hash = "#/w/" + id), ws);
  });
  after(async () => {
    await h?.close();
    t?.close();
    await d?.stop();
  });
  const a = () => h.app();
  const tabs = () =>
    a()
      .locator(".pane [role=tab][draggable]")
      .allInnerTexts()
      .then((l) => l.map((x) => x.trim()));
  const address = () => a().locator('.on input[aria-label="Address"]').inputValue();
  const at = (path: string) => h.site(t.url + path);
  const go = (url: string) => h.go(url);

  /** By its name, as with F1. */
  const choose = async (name: string) => {
    await a().locator(".view-lines").first().click();
    await h.page.keyboard.press("F1");
    await a().locator("dialog[open] input").fill(name);
    await a().getByRole("option", { name }).first().click();
  };

  test("a site is a view of its own; its title, links and history work as in a tab", async () => {
    const first = await at("/");
    await h.until(async () => (await tabs())[0] === "The first page", "the title on the tab");
    assert.equal(await first.evaluate(() => window.top === window), true, "it is nobody's frame");
    await first.locator("#two").click();
    await h.until(async () => (await address()).endsWith("/two"), "the address follows");
    await a().locator('.on [aria-label="Back"]').click();
    await h.until(async () => (await tabs())[0] === "The first page", "Back");
    await (await at("/")).locator("#push").click();
    await h.until(
      async () => (await address()).endsWith("/app/view"),
      "a page that changes its own address is followed",
    );
  });

  test("what refuses to lie in a frame opens, and stays signed in, also when the app is opened again", async () => {
    await go(t.url + "/deny");
    await h.until(
      async () => (await (await at("/deny")).locator("h1").innerText()) === "Shown all the same",
      "a page that says no",
    );
    await go(t.url + "/login");
    await h.until(async () => (await tabs())[0] === "Signed in", "the sign-in");
    await go(t.url + "/me");
    await h.until(
      async () => /lax=1.*strict=1.*plain=1/.test(await (await at("/me")).locator("#me").innerText()),
      "its cookies, whatever they allow",
    );
  });

  test("an address that one has begun stays when another window comes in front, and one goes on writing it", async () => {
    await go(t.url + "/three");
    const field = a().locator('.on input[aria-label="Address"]');
    await h.until(async () => (await tabs())[0] === "Page three", "the page");
    await h.page.waitForTimeout(100);
    await field.fill(t.url + "/t");
    // The field hears that the focus is gone and that it is back, and is the one that has it all the time.
    await field.evaluate((e) => ["blur", "focus"].forEach((x) => e.dispatchEvent(new FocusEvent(x))));
    assert.equal(await field.inputValue(), t.url + "/t");
    await field.press("End");
    await field.pressSequentially("wo");
    await field.press("Enter", { timeout: 3000 }).catch(() => {});
    const two = await at("/two");
    // Whoever goes on in the page instead finds its address there, and not what they once began.
    await field.fill("somewhere else");
    await two.evaluate(() => (location.href = "/me"));
    await at("/me");
    await h.until(async () => {
      await field.evaluate((e) => ["blur", "focus"].forEach((x) => e.dispatchEvent(new FocusEvent(x))));
      return (await field.inputValue()) === t.url + "/me";
    }, "the address of the page that is there");
  });

  test("keys in a page: letters are the page's, shortcuts the desk's, Esc leads back to the code", async () => {
    await go(t.url + "/");
    const f = await at("/");
    await f.locator("#name").click();
    await f.keyboard.type("abc");
    assert.equal(await f.locator("#name").inputValue(), "abc");
    await f.locator("h1").click();
    await f.keyboard.press("Control+k");
    await a().locator("dialog[open] input").waitFor();
    await h.page.keyboard.press("Escape");
    await h.until(async () => (await a().locator("dialog[open]").count()) === 0, "the palette is closed");
    await h.until(
      () => h.page.evaluate(() => document.activeElement?.localName === "webview"),
      "the page has them back",
    );
    await f.locator("h1").click();
    await f.keyboard.press("Escape");
    await h.until(
      () => a().evaluate(() => !!document.activeElement?.closest(".monaco-editor")),
      "the editor has the keys",
    );
  });

  test("a click into the code gives it the keyboard, also when the window takes it away once more", async () => {
    await a().locator(".monaco-editor").first().waitFor();
    // On a busy laptop the focus comes back to the desk after the click, and is with nobody there: at once, or a little later.
    for (const ms of [0, 120]) {
      await a().evaluate(async (ms) => {
        const lines = document.querySelector(".monaco-editor .view-lines")!;
        lines.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true }));
        await new Promise((r) => setTimeout(r, ms));
        (document.activeElement as HTMLElement).blur();
      }, ms);
      await h.until(
        () => a().evaluate(() => !!document.activeElement?.closest(".monaco-editor")),
        `the code has the keyboard, taken away after ${ms} ms`,
        2000 * patience,
      );
    }
  });
  test("a shortcut that only the window around the desk has heard is for the desk all the same", async () => {
    const view = async () => (await d.api("GET", "/workspaces/" + ws)).data.view;
    const before = await view();
    const code = await h.app().evaluate(() => document.querySelector(".view-lines")?.textContent);
    // So it is for a moment when a site that has no page yet was given the keyboard.
    await h.page.evaluate(() => {
      (document.activeElement as HTMLElement | null)?.blur();
      document.body.tabIndex = -1;
      document.body.focus();
    });
    await h.page.keyboard.press("Alt+1");
    await h.until(async () => (await view()) === "read", "the page alone");
    await h.page.evaluate(() => document.body.focus());
    await h.page.keyboard.press("Alt+2");
    await h.until(async () => (await view()) === "both", "both again");
    // A letter was meant for the site, and is written nowhere.
    await h.page.evaluate(() => document.body.focus());
    await h.page.keyboard.press("z");
    await h.page.waitForTimeout(300);
    assert.equal(await h.app().evaluate(() => document.querySelector(".view-lines")?.textContent), code);
    await h.page.evaluate(() => document.body.removeAttribute("tabindex"));
    if (before !== "both") await d.api("PATCH", "/workspaces/" + ws, { view: before });
  });
  test("a small window can speak with the page that opened it; a new tab opens beside the code", async () => {
    await go(t.url + "/windows");
    const f = await at("/windows");
    await f.locator("#small").click();
    await h.until(async () => (await f.locator("#said").innerText()) === "signed in", "the word of the small window");
    await f.locator("#tab").click();
    await h.until(async () => (await tabs()).some((x) => x === "Page three"), "a tab beside this one");
    await a().locator(".pane [role=tab][draggable]").first().click();
  });

  test("a file that a page leads to goes into the workspace, not to the laptop", async () => {
    await go(t.url + "/files");
    const f = await at("/files");
    await f.locator("#get").click();
    const file = join(d.home, "workspaces", ws, "given.c");
    await h.until(() => existsSync(file), "the file");
    assert.equal(readFileSync(file, "utf8"), "int given;\n");
  });

  test("no page reaches the desk, the window or another page", async () => {
    await go(t.url + "/spy");
    const f = await at("/spy");
    const tried = await f.evaluate(async (desk) => {
      const get = (u: string, o?: RequestInit) =>
        fetch(u, o).then(
          (r) => r.status + r.type,
          () => "refused",
        );
      const socket = new Promise((done) => {
        const s = new WebSocket(desk.replace("http", "ws") + "/ws/events");
        s.onopen = () => done("open");
        s.onerror = () => done("refused");
      });
      const picture = new Promise((done) => {
        const i = new Image();
        i.onload = () => done("loaded");
        i.onerror = () => done("refused");
        i.src = desk + "/favicon.svg";
      });
      return {
        api: await get(desk + "/api/about"),
        blind: await get(desk + "/api/workspaces", { mode: "no-cors", method: "POST", body: "{}" }),
        ports: await get(desk + "/api/ports/go?to=http://localhost:1/", { mode: "no-cors" }),
        socket: await socket,
        picture: await picture,
        shell: typeof (window as any).shell + typeof (window as any).require + typeof (window as any).ipcRenderer,
        chrome: typeof (window as any).ocsr,
        window: await get("ocsr://window/desk.js"),
      };
    }, d.base);
    assert.deepEqual(tried, {
      api: "refused",
      blind: "refused",
      ports: "refused",
      socket: "refused",
      picture: "refused",
      shell: "undefinedundefinedundefined",
      chrome: "undefined",
      window: "refused",
    });
    assert.equal((await d.api("GET", "/workspaces")).data.length, 1);
    // Going there itself does not help either: it is a site, and brings no key.
    await f.evaluate((desk) => void (location.href = desk + "/"), d.base);
    await h.page.waitForTimeout(400);
    assert.ok(
      !h.browser
        .contexts()
        .flatMap((c) => c.pages())
        .some((p) => p !== h.page && p.url().startsWith(d.base)),
    );
  });

  test("a site that asks for a name by itself gets it from a dialog, and says when it was wrong", async () => {
    await go(t.url + "/members");
    const box = h.page.locator("dialog.ask");
    await box.getByText("town.test asks who you are").waitFor();
    await box.getByText("Solutions of the course").waitFor();
    await box.getByLabel("Name").fill("ada");
    await box.getByLabel("Password").fill("wrong");
    await h.page.keyboard.press("Enter");
    await box.getByText("That was not accepted.").waitFor();
    await box.getByLabel("Name").fill("ada");
    await box.getByLabel("Password").fill("engine");
    await box.getByRole("button", { name: "Sign in" }).click();
    await h.until(async () => (await tabs())[0] === "Members", "the page behind it");
    await go(t.url.replace("town", "other") + "/pretender");
    await h.until(async () => (await tabs())[0] === "Pretender", "another site");
    await h.page.waitForTimeout(400);
    assert.equal(await box.count(), 0, "a picture asks in vain");
  });

  test("advertising stays out, and comes back for a site where it is wanted", async () => {
    await go(t.url + "/noisy");
    await h.until(async () => (await tabs())[0] === "Noisy", "the page");
    const f = await at("/noisy");
    assert.equal(await f.locator(".ad-banner").isVisible(), false);
    await a().getByRole("button", { name: "More" }).first().click();
    await a().getByRole("menuitemradio", { name: "Advertising" }).click();
    await h.until(async () => (await tabs())[0] === "An advertisement ran", "what was kept out");
    await (await at("/noisy")).locator(".ad-banner").waitFor(); // it is seen once the page has its dark look
  });

  test("a page that is too wide becomes smaller, and another tab of the same site keeps its own size", async () => {
    const room = async (path: string) => (await at(path)).evaluate(() => innerWidth);
    const tab = (n: number) => a().locator(".pane [role=tab][draggable]").nth(n).click();
    await go(t.url + "/three");
    await h.until(async () => (await tabs())[0] === "Page three", "a page like any other");
    const usual = await room("/three");
    await h.again(`ocsr://open?url=${encodeURIComponent(t.url + "/course/1")}`);
    await h.until(async () => (await room("/course/1")) > usual + 100, "the whole text of the wide one");
    const wide = await room("/course/1");
    const n = (await tabs()).indexOf("The course 1");
    for (let i = 0; i < 2; i++) {
      await tab(0);
      await h.until(async () => Math.abs((await room("/three")) - usual) < 3, "its own size");
      await tab(n);
      await h.until(async () => Math.abs((await room("/course/1")) - wide) < 12, "smaller again");
    }
    await h.again(`ocsr://open?url=${encodeURIComponent(t.url + "/slow")}`);
    await tab(n);
    await h.until(async () => (await tabs()).includes("Slow"), "one that arrives behind it");
    await h.page.waitForTimeout(300);
    assert.ok(Math.abs((await room("/course/1")) - wide) < 12, "and leaves the one in front as it is");
    await tab(0);
    await go(t.url + "/noisy");
    await h.until(
      async () => Math.abs((await room("/noisy")) - usual) < 3,
      "the next page of the site in its own size",
    );
  });

  test("everything becomes larger, the page beside the code too, and it stays so", async () => {
    const f = await at("/noisy");
    const wide = () => h.page.evaluate(() => innerWidth);
    const [was, inside] = [await wide(), await f.evaluate(() => devicePixelRatio)];
    await choose("Everything larger");
    await h.until(async () => (await wide()) < was, "a larger window's page");
    await h.until(async () => (await f.evaluate(() => devicePixelRatio)) > inside, "a larger site");
    assert.equal(JSON.parse(readFileSync(join(h.dir, "app.json"), "utf8")).zoom, 1.1);
    const bar = () => h.page.evaluate(() => (navigator as any).windowControlsOverlay.getTitlebarAreaRect().height);
    await h.until(async () => Math.abs((await bar()) - 43) < 1.5, "the system's buttons grow with the bar");
    await choose("Everything at its own size");
    await h.until(async () => (await wide()) === was, "its own size");
    // The plus as it stands on its key, with Shift, and the one among the numbers: in the code for the code, in a page for the page.
    const code = a().locator(".view-lines").first();
    const size = () => code.evaluate((x) => parseFloat(getComputedStyle(x).fontSize));
    const own = await size();
    await code.click();
    for (const plus of ["Control+Shift+Equal", "Control+NumpadAdd"]) {
      await h.page.keyboard.press(plus);
      await h.until(async () => (await size()) > own, "larger code");
      await h.page.keyboard.press("Control+0");
      await h.until(async () => (await size()) === own, "code in its own size");
    }
    await f.locator("body").click();
    await f.keyboard.press("Control+NumpadAdd");
    await h.until(async () => (await f.evaluate(() => devicePixelRatio)) > inside, "a larger page");
    await f.keyboard.press("Control+0");
    await h.until(async () => (await f.evaluate(() => devicePixelRatio)) === inside, "the page in its own size");
    assert.equal(await wide(), was, "and the desk as it was");
  });

  test("a page that names no colors has white paper under it, as in a browser, and none when it is made dark", async () => {
    const under = () =>
      h.page.evaluate(() => document.querySelector<HTMLElement>(".site.shown")!.style.backgroundColor);
    await go(t.url + "/bare");
    await at("/bare");
    await h.until(async () => (await under()) === "", "the desk's own under a page that the desk recolors");
    // In the window itself, as the reader does it: what it keeps of other sites is on its way to the machine meanwhile.
    const dark = "Turn the dark look of this site on or off";
    await choose(dark);
    await h.until(async () => (await under()) === "rgb(255, 255, 255)", "white paper");
    await choose(dark);
    await h.until(async () => (await under()) === "", "dark again");
  });

  test("a page that is dark by itself keeps its colors, and has no white bar beside it", async () => {
    const night = t.url.replace("town.", "night.") + "/night"; // the other host has been told to be dark
    await go(night);
    const f = await h.site(night);
    const of = (name: string) =>
      f.evaluate((n) => getComputedStyle(document.documentElement).getPropertyValue(n), name);
    await h.until(async () => (await of("scrollbar-color")) !== "auto", "a dark bar");
    assert.equal(await of("background-color"), "rgb(21, 21, 21)");
  });

  test("a page whose styles are late shows no white meanwhile, and the color of its body is that of the whole page", async () => {
    await go(t.url + "/pending");
    const f = await at("/pending");
    const seen = new Set<string>();
    const sheet = () => f.evaluate(() => getComputedStyle(document.body ?? document.documentElement).backgroundColor);
    await h.until(async () => {
      const under = await h.page.evaluate(
        () => document.querySelector<HTMLElement>(".site.shown")!.style.backgroundColor,
      );
      if (seen.size || !under) seen.add(under); // for a moment it is still that of the page before
      return !["rgba(0, 0, 0, 0)", "rgb(253, 246, 227)"].includes(await sheet());
    }, "its dark look");
    assert.deepEqual([...seen], [""]);
    assert.equal(
      await f.evaluate(() => getComputedStyle(document.documentElement).backgroundColor),
      "rgba(0, 0, 0, 0)",
      "nothing of its own behind the body",
    );
  });

  test("a page that does not answer keeps its address, and comes when it is there again", async () => {
    const later = createServer((_, r) => void r.end("<title>There again</title>")).listen(0);
    await once(later, "listening");
    const { port } = later.address() as AddressInfo;
    later.close();
    const url = `http://later.test:${port}/page`;
    await go(url);
    const again = a().locator(".on").getByRole("button", { name: "Try again" });
    await again.waitFor();
    // What the browser shows in the place of the page would have spoken by now.
    await h.page.waitForTimeout(400);
    assert.match(await address(), /later\.test/);
    assert.equal(
      await h.page.evaluate(() => (document.activeElement as HTMLIFrameElement).name),
      "ocsr-app",
      "its keys are the desk's",
    );
    later.listen(port);
    await again.click();
    await h.until(async () => (await tabs()).includes("There again"), "the page");
    later.close();
    await h.until(async () => {
      const { sources, active } = (await d.api("GET", "/workspaces/" + ws)).data;
      return sources.find((s: { id: string }) => s.id === active).url === url;
    }, "its address, kept");
  });

  test("a link from another program opens beside the code, in the window that is there", async () => {
    const n = (await tabs()).length;
    await h.again(`ocsr://open?url=${encodeURIComponent(t.url + "/two")}`);
    await h.until(async () => (await tabs()).includes("The second page"), "the page it names");
    assert.equal((await tabs()).length, n + 1);
    await h.again("ocsr://open?url=file:///etc/passwd", "ocsr://run?command=rm", "--", "http://not.ours.test/");
    await h.page.waitForTimeout(300);
    assert.equal((await tabs()).length, n + 1, "and nothing else that comes this way");
  });

  test("files dropped on the icon come into the workspace, and a book opens", async () => {
    const dir = scratch("ocsr-dropped");
    writeFileSync(join(dir, "from the laptop.c"), "int laptop;\n");
    writeFileSync(
      join(dir, "A small book.pdf"),
      "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n",
    );
    await h.again(join(dir, "from the laptop.c"), join(dir, "A small book.pdf"));
    const file = join(d.home, "workspaces", ws, "from the laptop.c");
    await h.until(
      () => existsSync(file) && readFileSync(file, "utf8") === "int laptop;\n",
      "the file in the workspace",
    );
    await a().locator(".view-lines", { hasText: "laptop" }).waitFor();
    await h.until(async () => (await tabs()).some((x) => /small book/i.test(x)), "the book, open beside the code");
  });

  test("the top bar is the window's: its empty places move it, and the system's buttons have their room", async () => {
    const area = await h.page.evaluate(() => (navigator as any).windowControlsOverlay.getTitlebarAreaRect().toJSON());
    // A book has just opened, and its buttons come into the bar. The window hears of it a moment later.
    await h.until(async () => {
      const [grips, taken]: DOMRect[][] = await Promise.all([
        h.page.locator(".grip").evaluateAll((g) => g.map((x) => x.getBoundingClientRect().toJSON())),
        a()
          .locator("header.bar button")
          .evaluateAll((b) => b.map((x) => x.getBoundingClientRect().toJSON())),
      ]);
      return (
        grips.length >= 2 &&
        taken.length > 0 &&
        grips.every((g) => taken.every((b) => g.right <= b.left || g.left >= b.right)) &&
        taken.every((b) => b.right <= area.right)
      );
    }, "places left and right of the search, none of them over a button, and room for those of the system");
    assert.deepEqual(
      h.errors.filter((e) => !/404|403|Failed to load/.test(e)),
      [],
    );
  });
});
