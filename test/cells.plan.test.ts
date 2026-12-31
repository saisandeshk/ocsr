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

test("a program that reads a file runs behind the ones that write it, and an answer gets the lesson's files too", async () => {
  const blocks: [info: string, text: string][] = [
    ["python run copy=data,kettle.py", 'import kettle\nkettle.sales().to_pickle("sales.pkl")'], // c1
    ["python run", 'import pandas as pd\npd.read_pickle("sales.pkl").head().to_csv("top.csv")'], // c2
    ["python run", 'print(open("top.csv").read())'], // c3: needs c2, and c2 needs c1
    ["python run", 'open("own.txt", "w").write("a")\nprint(open("own.txt").read())'], // c4: nobody
    ["python run", 'from pathlib import Path\nraw = Path("raw/may")\nraw.mkdir(parents=True)\n(raw / "1.json").write_text("{}")'], // c5
    ["python run", 'from pathlib import Path\nprint(list(Path("raw/may").glob("*.json")))'], // c6: the folder of c5
    ["python run", 'print(open("data/may.csv").read())'], // c7: was copied, nobody wrote it
    ["python", 'import pandas as pd\nprint(len(pd.read_pickle("sales.pkl")))'], // c8: an answer that reads
    ["python", "from kettle import sales\nprint(sales())"], // c9: an answer that imports
    ["python run", 'import duckdb\nduckdb.sql("copy (select 1) to \'one.parquet\'")'], // c10
    ["python run", 'import duckdb\nprint(duckdb.sql("from \'one.parquet\'"))'], // c11
    ["python run copy=forge", 'import forge\nforge.save_checkpoint(forge.model(2), "m.ckpt")'], // c12
    ["python run", 'import forge\nprint(forge.load("m.ckpt"))'], // c13
    ["bash run", "make -s -C forge/csrc"], // c14
    ["bash run", "rm forge/old.py"], // c15
    ["bash run", "ls forge"], // c16: changes nothing
    ["python run", "import forge\nprint(forge.fast)"], // c17
  ]; // prettier-ignore
  const fences = blocks.map(([info, text]) => ({ t: "fence" as const, info, text }));
  const plans = (await planCourse("some-course", [{ ref: "some-course/one", fences }], new Map()))["some-course/one"];
  assert.deepEqual(
    plans.map((p) => p?.uses?.join(" ") ?? ""),
    ["", "c1", "c1 c2", "", "", "c5", "", "c1", "", "", "c10", "", "c12", "", "", "", "c14 c15"],
  );
  assert.deepEqual(
    [plans[8]?.mode === "show", plans[8]?.work?.length],
    [false, 2],
    "kettle.py and the data lie beside it",
  );
});
