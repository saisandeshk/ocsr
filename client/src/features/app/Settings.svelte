<script lang="ts">
  // What belongs to this laptop: the app itself, and the machines it can open.
  import { Trash2 } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  import Step from "../../ui/Step.svelte";
  import { helper, shell } from "../site/helper.svelte";
  const s = $derived(helper.state);
  const u = $derived(s?.update);
  let sure = $state("");
  function forget(name: string) {
    if (sure !== name) {
      sure = name;
      setTimeout(() => (sure = ""), 4000);
      return;
    }
    sure = "";
    shell({ app: "forget", name });
  }
</script>

{#if s}
  <div class="row">
    <span>
      ocsr on this laptop <span class="num">{s.version}</span><small>
        {u?.state === "ready"
          ? `Version ${u.version} is here. It is used from the next start on.`
          : u?.state === "fetching"
            ? "A newer version is on its way"
            : u?.state === "found"
              ? `Version ${u.version} is out. Paste the line that set ocsr up here once more to get it.`
              : "It keeps itself up to date"}
      </small>
    </span>
    {#if u?.state === "ready"}<Button look="solid" onclick={() => shell({ app: "renew" })}>Restart</Button>{/if}
  </div>
  <div class="row">
    <span>Size of everything<small>Of the desk and the pages in it, on this screen</small></span><Step
      label="Size of everything"
      value={Math.round(s.zoom * 100)}
      min={67}
      max={200}
      show={(n) => n + "%"}
      onset={(n) => shell({ app: "zoom", by: n > Math.round(s.zoom * 100) ? 1 : -1 })}
    />
  </div>
  <label class="row">
    <span>
      Quiet pages<small>
        Keeps advertising, trackers and cookie notices away. A page's menu has a switch for its site.
      </small>
    </span><input
      type="checkbox"
      class="switch"
      checked={s.quiet}
      onchange={(e) => shell({ app: "quiet", on: e.currentTarget.checked })}
    />
  </label>
  {#if s.machines.length}<div class="head">
      <h3 class="label">Machines</h3>
      <Button look="quiet" size="s" onclick={() => shell({ app: "add" })}>Add another</Button>
    </div>
    {#each s.machines as m (m.name)}<div class="row">
        <span>{m.name}<small>{m.to}</small></span>{#if m.used}<span class="here">open now</span>{:else}<span
            class="end"
          >
            <Button size="s" onclick={() => shell({ app: "use", name: m.name })}>Open</Button><Button
              look="quiet"
              size="s"
              icon={Trash2}
              label={sure === m.name ? "Forget it for good" : `Forget ${m.name}`}
              pressed={sure === m.name || undefined}
              onclick={() => forget(m.name)}
            />
          </span>{/if}
      </div>{/each}{/if}
{/if}

<style>
  .num {
    color: var(--ink-3);
    font: 400 12px/1 var(--mono);
  }
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 18px;
  }
  .end {
    display: flex;
    gap: 6px;
  }
  .here {
    color: var(--ink-4);
    font: var(--t-control);
  }
</style>
