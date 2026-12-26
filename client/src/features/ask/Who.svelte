<script lang="ts" module>
  let show: ((then: (chosen: boolean) => void) => void) | undefined;
  /** Asks who should help, once. True when somebody was chosen. */
  export const choose = () => new Promise<boolean>((done) => (show ? show(done) : done(false)));
</script>

<script lang="ts">
  // The first time somebody wants help: who gives it, what they are sent, and what to do when nobody is there.
  import { ArrowRight, RotateCw } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { on } from "../../core/events.svelte";
  import { settled } from "../../core/prefs.svelte";
  import Button from "../../ui/Button.svelte";
  import Dialog from "../../ui/Dialog.svelte";
  import { asking } from "./ask.svelte";
  let open = $state(false);
  let looking = $state(false);
  let end: (chosen: boolean) => void = () => {};
  show = (then) => {
    end(false);
    end = then;
    open = true;
    void look();
  };
  async function look() {
    looking = true;
    await asking.look();
    looking = false;
  }
  /** The first one has the keys, and the arrows go on from there. */
  function key(e: KeyboardEvent & { currentTarget: HTMLElement }) {
    const all = [...e.currentTarget.querySelectorAll("button")];
    const at = all.indexOf(document.activeElement as HTMLButtonElement);
    const to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: all.length - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    all[Math.max(0, Math.min(to, all.length - 1))].focus();
  }
  $effect(() => on("reconnected", () => void (open && look())));
  async function pick(using: string) {
    asking.choose({ using });
    const done = end;
    end = () => {};
    open = false;
    await settled();
    done(true);
  }
</script>

<Dialog bind:open title="Who should help you?" width={468} onclose={() => (end(false), (end = () => {}))}>
  <div class="who">
    {#if asking.people.length}<p>
        Ask about what you read, be quizzed on it, get exercises made for it. Claude does this through a command on your
        machine, on the plan that it is signed in to.
      </p>
      <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
      <ul onkeydown={key}>
        {#each asking.people as p, i (p.value)}<li>
            <!-- svelte-ignore a11y_autofocus --><button autofocus={i === 0} onclick={() => pick(p.value)}>
              <code>{p.label}</code>{#if asking.spent[p.value]}<span>{asking.spent[p.value]}</span>{/if}<ArrowRight
                size={14}
                strokeWidth={1.75}
              />
            </button>
          </li>{/each}
      </ul>
      <p class="small">
        Nothing is sent before you ask for something, and then only what you see named there. The settings change it at
        any time.
      </p>
    {:else if looking}<p>Looking who is here.</p>
    {:else if asking.unheard}<p>{asking.unheard}</p>
      <div class="acts"><Button icon={RotateCw} autofocus onclick={look}>Look again</Button></div>
    {:else}<p>
        Claude can answer questions about what you read, quiz you on it, and make exercises for it. It needs the
        <code>claude</code> command on your machine, and there is none yet. In a terminal there:
      </p>
      <pre>curl -fsSL https://claude.ai/install.sh | bash
claude</pre>
      <p class="small">
        The second line signs you in, with a Claude plan. Another program can help instead: name it as
        <code>ask.command</code> in config.json. It reads a text and writes the answer.
      </p>
      <div class="acts">
        <Button icon={RotateCw} autofocus onclick={look}>Look again</Button>
        <Button
          look="quiet"
          onclick={() => {
            open = false;
            void run("terminal.new");
          }}
        >
          Open a terminal
        </Button>
      </div>{/if}
  </div>
</Dialog>

<style>
  .who {
    display: grid;
    gap: 12px;
  }
  p {
    color: var(--ink-2);
    font: var(--t-ui);
    line-height: 1.6;
  }
  .small {
    color: var(--ink-4);
  }
  code {
    color: var(--ink);
    font: 500 12.5px/1.4 var(--mono);
  }
  ul {
    display: grid;
    max-height: 40vh;
    margin: 0 -8px;
    overflow: auto;
  }
  li button {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    height: 38px;
    padding: 0 10px;
    border-radius: var(--r-2);
    color: var(--ink-4);
    text-align: left;
  }
  li button > code {
    flex: 1;
  }
  li button > span {
    font: var(--t-ui);
    font-size: 12px;
  }
  li button:hover,
  li button:focus-visible {
    background: var(--hover);
    color: var(--ink);
  }
  pre {
    padding: 11px 13px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
    color: var(--ink);
    font: 400 12.5px/1.7 var(--mono);
    white-space: pre-wrap;
    user-select: all;
  }
  .acts {
    display: flex;
    gap: 6px;
  }
</style>
