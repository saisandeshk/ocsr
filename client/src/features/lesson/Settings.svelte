<script lang="ts">
  import { prefs, setPref } from "../../core/prefs.svelte";
  import Choice from "../../ui/Choice.svelte";
  const now = $derived(prefs.predict ?? "asked");
</script>

<div class="row">
  <span>
    Hide what a program prints until you have guessed<small>Predicting first is the part that makes it stick</small>
  </span>
  <Choice
    label="When to guess"
    value={now}
    options={[
      { value: "asked", label: "When asked" },
      { value: "always", label: "Always" },
      { value: "never", label: "Never" },
    ]}
    onpick={(v) => setPref("predict", v)}
  />
</div>
