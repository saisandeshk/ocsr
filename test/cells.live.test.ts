// What a running session knows, in the editor itself: the list, the pointer, the parameters of a call, and `name?`.
import assert, { deepStrictEqual as same } from "node:assert";
import { after, before, test } from "node:test";
import { Win } from "./lib/cells.ts";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let ws = "";
const source = `# %%
import functools
def seen(f):
    @functools.wraps(f)
    def inner(*a, **k): return f(*a, **k)
    return inner
@seen
def mix(size, deep=False):
    "Mixes it."
config = {"lr": 0.1, "net a": 1, "net size": {"in": 4}}
exec("hidden_size = 16; late = lambda a, b=2: a")
late.__doc__ = "In short.\\n\\nAt length."

# %%
`;
before(async () => {
  d = await startDesk();
  a = await openApp(d);
  a.page.setDefaultTimeout(8000 * patience);
  ws = (await d.api("POST", "/workspaces", { name: "Live" })).data.id;
  const files = { "a.py": source, "data/train.csv": "a\n1\n" };
  await d.api("POST", `/workspaces/${ws}/files`, { do: "write", path: "", files });
  await d.api("PATCH", "/workspaces/" + ws, { view: "code", ide: { tabs: ["a.py"], active: "a.py" } });
  // The editor's helper in the background answers so many ms later, as it does in a long file.
  await a.page.addInitScript(() => {
    const late = (f: any) => (e: any) => void setTimeout(() => f(e), (window as any).slow ?? 0);
    window.Worker = class extends Worker {
      set onmessage(f: any) {
        super.onmessage = f && late(f);
      }
      addEventListener(type: string, f: any, o?: any) {
        super.addEventListener(type, type === "message" ? late(f) : f, o);
      }
    };
  });
  await a.go("/w/" + ws);
  await a.page.reload();
  await a.page.locator(".view-line", { hasText: "functools" }).first().click();
  await press("Shift+Enter");
  await shown(a.page, a.page.locator("footer button", { hasText: /^\s*Python \d/ }));
});
after(async () => {
  await a.browser.close();
  await d.stop();
});

const press = async (...keys: string[]) => {
  for (const k of keys) await a.page.keyboard.press(k);
};
/** Writes in the last cell, in place of what stands there. */
async function write(text: string) {
  await press("Escape", "Escape", "Control+End", "Shift+Home", "Delete");
  await a.page.keyboard.type(text, { delay: 15 });
}
/** The last line. The editor keeps them in no order. */
const line = () =>
  a.page.evaluate(() => {
    const top = (l: Element) => parseFloat((l as HTMLElement).style.top);
    const all = [...document.querySelectorAll(".view-line")].sort((a, b) => top(a) - top(b));
    return all.at(-1)!.textContent!.replace(/\u00a0/g, " ");
  });
/** The last line comes to this. It is drawn a moment after the key, and later on a machine that is busy. */
async function stands(want: string | RegExp) {
  const fits = async () => (typeof want === "string" ? (await line()) === want : want.test(await line()));
  for (let i = 0; i < 60 * patience && !(await fits()); i++) await new Promise((r) => setTimeout(r, 50));
  if (typeof want === "string") same(await line(), want);
  else assert.match(await line(), want);
}
const row = (name: string | RegExp) => a.page.locator(".suggest-widget.visible .monaco-list-row", { hasText: name });
/** Writes something and waits for a row in the list. On a machine that is busy the session may be too late for it: once more. */
async function offered(text: string, name: string | RegExp) {
  for (let i = 0; i < 3; i++) {
    await write(text);
    const came = row(name)
      .first()
      .waitFor({ timeout: 2500 * patience });
    if (await came.then(() => true, () => false)) return; // prettier-ignore
  }
  await shown(a.page, row(name));
}
async function until(f: () => Promise<unknown>) {
  for (let i = 0; i < 100 * patience; i++) {
    if (await f()) return;
    await new Promise((r) => setTimeout(r, 50));
  }
  throw new Error("It did not come to that: " + f);
}
/** Rests the pointer on a word that stands somewhere, and gives the help that has these words in it. */
async function over(place: RegExp, word: string, says: string) {
  await press("Escape");
  await a.page.mouse.move(5, 5);
  const line = a.page.locator(".view-line", { hasText: place }).first();
  const b = await line.getByText(word, { exact: true }).first().boundingBox();
  await a.page.mouse.move(b!.x + 2, b!.y + b!.height / 2);
  await a.page.mouse.move(b!.x + 4, b!.y + b!.height / 2);
  const help = a.page.locator(".monaco-hover:visible", { hasText: says });
  await shown(a.page, help);
  return help.innerText();
}

test("keys are chosen from a list, and the quote and the bracket close behind them", async () => {
  await offered('config["', "float 0.1");
  same(await row(/lr|net a|net size/).count(), 3);
  await a.page.keyboard.type("net si");
  await until(async () => (await row(/./).count()) === 1);
  await press("Tab");
  await stands('config["net size"]');
  await a.page.keyboard.type('["');
  await shown(a.page, row("int 4"));
  await press("Tab");
  await stands('config["net size"]["in"]');
  // A space is no end of a name.
  await offered('config["net s', "dict of 1 key");
  await press("Tab");
  await stands('config["net size"]');
});

test("whoever writes on while a list is being put in order gets the next one", async () => {
  // `[` asks for a list and `"` for another. When the first was in order a moment later, Monaco called off the second.
  await a.page.evaluate(() => ((window as any).slow = 80));
  for (const pause of [20, 50]) {
    await write('config["net size"]');
    await press("Escape");
    await a.page.waitForTimeout(200);
    await a.page.keyboard.type('["', { delay: pause });
    await shown(a.page, row("int 4"));
  }
  await a.page.evaluate(() => ((window as any).slow = 0));
});

test("a folder and then a file in it, a magic, and a name that no text shows", async () => {
  await offered('open("da', "data/");
  await press("Tab");
  await shown(a.page, row("train.csv"));
  await press("Tab");
  await stands(/^open\((file=)?"data\/train\.csv"\)$/);
  await offered("%timei", /^%timeit/);
  await offered("hidden", "hidden_size");
  // Whoever else knows it: it stands there once, and says what it is.
  same([await row("hidden_size").count(), await row("int 16").count()], [1, 1]);
  // What the server has to say of it, and below that what it is now.
  await offered("confi", /^config/);
  await shown(a.page, a.page.locator(".suggest-details", { hasText: "Now dict, 3 keys" }));
});

test("what a name is now", async () => {
  await write("");
  assert.match(await over(/^config/, "config", "Now dict, 3 keys"), /lr\s+0\.1\s+net a\s+1\s+net size\s+{'in': 4}/);
  await write("mix");
  const words = await over(/^mix$/, "mix", "Mixes it.");
  same(words.split("Mixes it.").length, 2, "both know it, and it is said once");
  await write("late");
  assert.match(await over(/^late$/, "late", "a, b=2"), /\(a, b=2\)\s+In short\.\s+Read all of it/);
  // The link leads to the panel, and the help does not stay in front of it.
  await a.page.locator(".monaco-hover:visible a", { hasText: "Read all of it" }).click();
  await shown(a.page, a.page.locator(".about", { hasText: "At length." }));
  await until(async () => !(await a.page.locator(".monaco-hover:visible").count()));
});

test("a line that is drawn anew under the pointer still has its help", async () => {
  await write("");
  // Between the editor's own hearing of a move and Monaco's look at where it went: the word is another element by then.
  await a.page.evaluate(() => {
    const anew = (e: MouseEvent) => (e.target as Element).replaceWith((e.target as Element).cloneNode(true));
    const around = document.querySelector<HTMLElement>(".monaco-editor")!.parentElement!;
    around.addEventListener("mousemove", ((window as any).anew = anew));
  });
  await over(/^config/, "config", "Now dict, 3 keys");
  await a.page.evaluate(() => {
    const around = document.querySelector<HTMLElement>(".monaco-editor")!.parentElement!;
    around.removeEventListener("mousemove", (window as any).anew);
  });
});

test("the parameters of a call that the text says nothing about", async () => {
  await write("late(");
  const hint = a.page.locator(".parameter-hints-widget.visible");
  await shown(a.page, hint.locator(".signature", { hasText: "(a, b=2)" }));
  await a.page.keyboard.type("1, ");
  await shown(a.page, hint.locator(".parameter.active", { hasText: "b=2" }));
});

test("name?? is answered in a panel, and leads to the place", async () => {
  await write("mix??");
  await press("Escape", "Control+Enter");
  const about = a.page.locator(".about");
  await shown(a.page, about.locator("pre", { hasText: "def mix(size, deep=False):" }));
  assert.match(await about.innerText(), /^mix\s+function/);
  same(await a.page.locator(".results", { hasText: "Mixes it." }).count(), 0);
  await about.locator("header button").click();
  await until(() => a.page.locator("footer button", { hasText: /^\s*[78]:\d+\s*$/ }).count());
});

test("another window ends the session, and its names are gone at once", async () => {
  const w = await new Win(d, ws, "a.py").open();
  w.say({ do: "end" });
  await w.until(() => w.session.phase === "none");
  await write('config["');
  await a.page.waitForTimeout(400);
  same(await row("float 0.1").count(), 0);
  w.close();
});

test("nothing went wrong on the way", () => {
  same(a.errors, []);
});
