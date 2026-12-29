<script lang="ts">
  // How many questions come on each of the next two weeks' days: nobody has to wonder whether it piles up.
  import { days } from "../../../../shared/days";
  import { api } from "../../core/api";
  let list = $state.raw<number[]>([]);
  const now = Date.now();
  $effect(() => {
    void api.get<number[]>("/review/ahead").then(
      (l) => (list = l),
      () => {},
    );
  });
  const most = $derived(Math.max(1, ...list));
  const total = $derived(list.reduce((a, b) => a + b, 0));
  const name = (i: number) =>
    i < 2 ? ["Today", "Tomorrow"][i] : new Date(days(now, i)).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }); // prettier-ignore
  const short = (i: number) => new Date(days(now, i)).toLocaleDateString("en-GB", { weekday: "narrow" });
</script>

{#if total}<section aria-label="The next two weeks">
    <p class="label">The next two weeks</p>
    <ol>
      {#each list as n, i}<li aria-label="{name(i)}: {n} {n === 1 ? 'question' : 'questions'}">
          <span class="num">{n || ""}</span><i style:height="{n ? 4 + (n / most) * 44 : 1}px"></i><small>
            {short(i)}
          </small>
        </li>{/each}
    </ol>
  </section>{/if}

<style>
  section {
    margin-top: 34px;
  }
  ol {
    display: grid;
    grid-template-columns: repeat(14, minmax(0, 30px));
    align-items: end;
    gap: 4px;
    margin-top: 10px;
  }
  li {
    display: grid;
    justify-items: center;
    gap: 5px;
  }
  .num {
    font-size: 11px;
  }
  i {
    width: 100%;
    border-radius: 3px 3px 0 0;
    background: var(--path-mid);
  }
  li:first-child i {
    background: var(--path);
  }
  small {
    color: var(--ink-4);
    font: 400 11px/1 var(--mono);
  }
</style>
