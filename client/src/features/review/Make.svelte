<script lang="ts" module>
  let show: ((o: { front?: string; back?: string; ref?: string; id?: string }) => void) | undefined;
  export const make = (o: { front?: string; back?: string; ref?: string } = {}) => show?.(o);
</script>

<script lang="ts">
  // A card of your own. Markdown and formulas work, as in the notes.
  import { api } from "../../core/api";
  import { fail, toast } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import Dialog from "../../ui/Dialog.svelte";
  let open = $state(false);
  let front = $state("");
  let back = $state("");
  let ref = $state("");
  show = (o) => {
    front = o.front ?? "";
    back = o.back ?? "";
    ref = o.ref ?? "";
    open = true;
  };
  async function save(e?: Event) {
    e?.preventDefault();
    if (!front.trim()) return;
    try {
      const { id } = await api.post<{ id: string }>("/review/cards", { front, back, ref });
      open = false;
      toast("Added to your reviews", {
        action: { label: "Undo", run: () => void api.del("/review/cards?id=" + encodeURIComponent(id)).catch(fail) },
      });
    } catch (x) {
      fail(x);
    }
  }
</script>

<Dialog bind:open title="A card for your reviews" width={520}>
  <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
  <form
    onsubmit={save}
    onkeydown={(e) => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) void save(e);
    }}
  >
    <!-- svelte-ignore a11y_autofocus --><label>
      <span>Question</span><textarea autofocus rows="3" bind:value={front} placeholder="What do you want to be asked?"
      ></textarea>
    </label><label><span>Answer</span><textarea rows="6" bind:value={back}></textarea></label>
    <div class="end"><Button look="solid" type="submit" disabled={!front.trim()}>Add the card</Button></div>
  </form>
</Dialog>

<style>
  form,
  label {
    display: grid;
    gap: 6px;
  }
  form {
    gap: 14px;
  }
  span {
    color: var(--ink-3);
    font-size: 12.5px;
  }
  textarea {
    width: 100%;
    padding: 9px 11px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
    color: var(--ink);
    font: 400 14px/1.55 var(--sans);
    resize: vertical;
    outline: none;
  }
  textarea:focus {
    border-color: var(--path-mid);
  }
  textarea::placeholder {
    color: var(--ink-4);
  }
  .end {
    display: flex;
    justify-content: flex-end;
  }
</style>
