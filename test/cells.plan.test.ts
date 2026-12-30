// What a lesson's blocks need before they run, worked out from their text alone.
import assert from "node:assert/strict";
import { test } from "node:test";
import { planCourse } from "../server/modules/content/cells.ts";

test("a program for a graphics card says so, also when an earlier block brings the card in", async () => {
  const blocks = [
    "import triton\n\ndef kernel(x): return triton.jit(x)",
    "print(kernel(2))",
    "import torch\nx = torch.ones(3, device='cuda')",
    "import torch\ny = torch.ones(3, device='cuda' if torch.cuda.is_available() else 'cpu')",
    "print(1 + 1)",
  ];
  const fences = blocks.map((text) => ({ t: "fence" as const, info: "python", text }));
  const plans = (await planCourse("some-course", [{ ref: "some-course/one", fences }], new Map()))["some-course/one"];
  const card = "It needs an NVIDIA graphics card.";
  assert.deepEqual(
    plans.map((p) => p?.note),
    [card, card, card, undefined, undefined],
  );
});
