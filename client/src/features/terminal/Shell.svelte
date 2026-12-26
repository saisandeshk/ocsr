<script lang="ts">
  // One shell. A dropped tunnel only makes it wait: the shell goes on, and what it printed meanwhile is drawn when the way is back.
  import { onMount } from "svelte";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { socket } from "../../core/line";
  import { Post } from "../../core/post";
  import { look, prefs } from "../../core/prefs.svelte";
  import { toast } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Find from "./Find.svelte";
  import { fileAt } from "./paths";
  import { Screen } from "./screen";
  import { terminals } from "./terminals.svelte";
  import { get, mayGet } from "../run/libraries";
  let { id, name, active }: { id: string; name: string; active: boolean } = $props();
  let host: HTMLElement;
  let screen = $state.raw<Screen>();
  let away = $state(false);
  let cwd = "";
  let over = $state(false);
  /** When a command was last started here. What a shell says after a reload is old. */
  let entered = 0;
  /** `valgrind` is not here, and only an administrator could install it for everybody. */
  async function offer(name: string) {
    if (await mayGet())
      toast(`${name} is not on this machine`, {
        ms: 15_000,
        action: { label: "Get it for me alone", run: () => void get(":" + name) },
      });
  }
  onMount(() => {
    const workspace = desk.ws!.id;
    let ws: WebSocket | null = null;
    let tries = 0;
    let timer = 0;
    let look_ = 0;
    let quiet = 0;
    let gone = false;
    const post = new Post();
    const send = (m: object) => ws?.readyState === 1 && ws.send(JSON.stringify(m));
    // Paths in the output are relative to where the shell stands, so that is asked again whenever it has said something.
    const where = () => {
      clearTimeout(look_);
      look_ = window.setTimeout(
        () =>
          void api.get<{ cwd: string }>(`/terminals/${workspace}/${id}`).then(
            (r) => (cwd = r.cwd),
            () => {},
          ),
        400,
      );
    };
    const t = new Screen(host, {
      label: `Terminal ${name}`,
      shell: true,
      onInput: (text) => {
        if (text.includes("\r")) entered = Date.now();
        return post.send({ in: text });
      },
      onSize: (cols, rows) => send({ size: [cols, rows] }),
      onDrawn: (n) => send({ drawn: n }),
      find: (p) => fileAt(p, cwd),
      open: (at) => void ide.open(at.path, at),
      onSearch: () => (terminals.finding = true),
    });
    screen = t;
    terminals.screens.set(id, t);
    const connect = () => {
      const w = (ws = socket(`/ws/terminal/${workspace}/${id}`));
      w.binaryType = "arraybuffer";
      w.onopen = () => {
        tries = 0;
        away = false;
        t.announce();
        post.open(w);
      };
      w.onmessage = (e) => {
        if (typeof e.data === "string" && !e.data.startsWith('{"replay"')) {
          const m = JSON.parse(e.data);
          if (m.got) {
            post.got(m.got);
            t.got(m.got, !!m.prompt);
          } else gone = !!m.ended;
          return;
        }
        t.receive(e.data);
        where();
        // The shell says that a program is not here, and that an administrator could install it.
        if (typeof e.data !== "string" && e.data.byteLength < 2000 && Date.now() - entered < 8000) {
          const name = /Command '([\w.+-]+)' not found, but can be installed/.exec(
            new TextDecoder().decode(e.data),
          )?.[1];
          if (name) void offer(name);
        }
        // What is to be typed waits for the prompt: a shell that is still starting would show it twice.
        if (typeof e.data === "string") return;
        clearTimeout(quiet);
        quiet = window.setTimeout(() => {
          const first = terminals.typed(id);
          if (first) post.send({ in: first });
        }, 120);
      };
      w.onclose = () => {
        if (gone || ws !== w) return;
        if (tries) away = true;
        timer = window.setTimeout(connect, Math.min(6000, 250 * 1.7 ** tries++));
      };
    };
    connect();
    if (terminals.wanted()) requestAnimationFrame(() => t.focus());
    return () => {
      gone = true;
      clearTimeout(timer);
      clearTimeout(look_);
      clearTimeout(quiet);
      ws?.close();
      terminals.screens.delete(id);
      t.end();
    };
  });
  $effect(() => screen?.front(active));
  $effect(() => {
    look.dark;
    prefs.terminalSize;
    prefs.fontSize;
    desk.ws?.path;
    screen?.look();
  });
  const quote = (p: string) => (/^[\w@%+=:,./-]+$/.test(p) ? p : `'${p.replaceAll("'", `'\\''`)}'`);
  function drop(e: DragEvent) {
    over = false;
    const p = e.dataTransfer?.getData("ocsr/path") || e.dataTransfer?.getData("text/plain");
    if (!p) return;
    e.preventDefault();
    screen?.paste(
      quote(
        cwd && p.startsWith(cwd + "/") ? p.slice(cwd.length + 1) : cwd ? "../".repeat(cwd.split("/").length) + p : p,
      ) + " ",
    );
    screen?.focus();
  }
</script>

<div
  class={["shell", { over }]}
  hidden={!active}
  role="group"
  aria-label={name}
  ondragover={(e) => {
    if (e.dataTransfer?.types.some((t) => t === "ocsr/path" || t === "text/plain")) {
      e.preventDefault();
      over = true;
    }
  }}
  ondragleave={() => (over = false)}
  ondrop={drop}
>
  {#if away}<p class="away">Connecting again. The shell goes on.</p>{/if}
  {#if terminals.finding && active && screen}<Find
      {screen}
      onclose={() => {
        terminals.finding = false;
        screen?.focus();
      }}
    />{/if}
  <div class="term" bind:this={host}></div>
</div>

<style>
  .shell {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
  }
  .term {
    flex: 1;
    min-height: 0;
    padding: 8px 0 2px 13px;
  }
  .over {
    box-shadow: inset 0 0 0 1px var(--path-mid);
  }
  .away {
    flex: none;
    padding: 6px 13px;
    border-bottom: 1px solid var(--line);
    color: var(--warn);
    font-size: 12px;
  }
</style>
