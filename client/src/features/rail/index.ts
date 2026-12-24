import { desk } from "../../core/desk.svelte";
import { registerSlot } from "../../core/registry";
registerSlot({
  place: "rail",
  id: "line",
  order: 10,
  when: () => !!desk.ws?.topic,
  load: () => import("./Rail.svelte"),
});
