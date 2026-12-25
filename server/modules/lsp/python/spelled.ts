// transformers, said to the language server so that one can work with it. The package takes its names from some six hundred files, `from
// .bert import *`: to know a single one the server read them all, for ten seconds. And what it says of its own types is not so: by that
// `model.to("cuda")` is a mistake, and a model that writes has no `generate`. The desk keeps a few of its files in a folder of its own,
// with every name written out and some lines said better, in the form that Python has for what others say about a part of a package
// (PEP 561). The server reads them where they are needed, and looks for no mistakes in them, as it does in a text that is open.
import { existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { said, type Lent } from "./lent.ts";
import type { Names } from "./names.ts";

const FORM = 2; // of what is written here: with another one it is written again
const any = "\nfrom typing import Any as _Any\n";
/** `AutoModel.from_pretrained("gpt2")` gives a class that is known when it runs. What all of them have is said here. */
const auto = (file: string, name: string, from: string): Lent => ({
  file: `models/auto/${file}.py`,
  says: [[/(def from_pretrained\(\s*cls,[^)]*\*\*kwargs,?\s*\))(?: ->[^:]*)?:/, `$1 -> "_lent.${name}":`]],
  below: `${any}from ...${from} import ${name} as _Known\nclass _lent:\n    class ${name}(_Known, _Any): ...\n`,
});
/** Every line keeps its number. */
const files: Lent[] = [
  auto("tokenization_auto", "PreTrainedTokenizerBase", "tokenization_utils_base"),
  auto("configuration_auto", "PretrainedConfig", "configuration_utils"),
  auto("processing_auto", "ProcessorMixin", "processing_utils"),
  auto("auto_factory", "PreTrainedModel", "modeling_utils"),
  {
    file: "models/auto/modeling_auto.py",
    says: [[/(class _BaseModelWithGenerate\(PreTrainedModel, GenerationMixin)\):/, "$1, _Any):"]],
    below: any,
  },
  // By its word a model writes only if it is of a kind that none is.
  {
    file: "generation/utils.py",
    says: [
      [/\bself: "GenerativePreTrainedModel"/g, "self"],
      // Whoever does not ask for more gets numbers.
      [/\) -> GenerateOutput \| torch\.LongTensor:/g, ') -> "_lent.LongTensor":'],
    ],
    below: `${any}class _lent:\n    class LongTensor(torch.LongTensor, _Any): ...\n`,
  },
  {
    file: "modeling_utils.py",
    says: [
      [/@wraps\(torch\.nn\.Module\.\w+\)(\n[ \t]+def \w+\(self, \*args, \*\*kwargs\)):/g, '#$1 -> "_Self":'],
      [/^([ \t]+def (?:half|float|eval|train)\(self[^)\n]*\)):/gm, '$1 -> "_Self":'],
    ],
    below: "\nfrom typing_extensions import Self as _Self\n",
  },
  {
    // One text gives one text. What else it may be depends on what is asked for, and nobody writes that down in a program.
    file: "tokenization_utils_base.py",
    says: [
      [/(def decode\([^)]*\)) -> str \| list\[str\]:/, "$1 -> str:"],
      [/\bBatchEncoding\[[^\]\n]+\]/g, "BatchEncoding[_Any]"],
      [/^(.*\)) -> (?:(?:str|int) \| .*|Union\[(?:str|int), .*\]):$/gm, '$1 -> "_Any":'],
    ],
    below: any,
  },
];
/** What a package takes only for those who read its types. */
const types = /^if TYPE_CHECKING:\n(?:[ \t]+.*\n|\n)+?(?=else:)/m;
/** All names, each with the file that it is in. Nothing if the package writes them out itself. */
function spelled(text: string, names: Names) {
  const block = types.exec(text)?.[0] ?? "";
  if (!/^[ \t]+from \.models import \*/m.test(block)) return;
  const lines = ["__version__: str"];
  for (const m of names.parts("transformers.models")) {
    const all = [...(names.all(`transformers.models.${m}`) ?? [])].filter(([, kind]) => kind !== "m");
    if (all.length) lines.push(`from .models.${m} import ${all.map(([n]) => `${n} as ${n}`).join(", ")}`);
  }
  for (const [, from, what] of block.matchAll(/^[ \t]+from (\.[\w.]*) import (\([^)]*\)|[^\n#*]+)/gm))
    for (const [, name, as = name] of what.matchAll(/(\w+)(?:\s+as\s+(\w+))?/g))
      lines.push(`from ${from} import ${name} as ${as}`);
  return lines.join("\n") + "\n";
}
/** Writes it down for one Python, once for each version. Gives the folder to look into. */
export function spell(folder: string, site: string[], names: Names): string[] {
  const at = site.map((d) => join(d, "transformers")).find((d) => existsSync(join(d, "__init__.py")));
  if (!at || !names.parts("transformers.models").length) return [];
  const dir = join(folder, "spelled");
  const mark = join(dir, "of");
  const of = `${FORM} ${at} ${statSync(join(at, "__init__.py")).mtimeMs}`;
  if (existsSync(mark) && readFileSync(mark, "utf8") === of) return [dir];
  const to = join(dir, "transformers-stubs");
  rmSync(to, { recursive: true, force: true });
  const put = (file: string, text: string | undefined) => {
    if (text === undefined) return;
    mkdirSync(dirname(join(to, file)), { recursive: true });
    writeFileSync(join(to, file), text);
  };
  put("py.typed", "partial\n");
  put("__init__.pyi", spelled(readFileSync(join(at, "__init__.py"), "utf8"), names));
  for (const l of files)
    if (existsSync(join(at, l.file))) put(l.file + "i", said(readFileSync(join(at, l.file), "utf8"), l));
  writeFileSync(mark, of);
  return [dir];
}
