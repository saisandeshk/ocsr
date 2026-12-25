// What libraries leave open in their types, said to the language server. By torch's own words, calling a layer gives Any, and so does
// a batch of a DataLoader: then no editor knows anything of what a network returns. So the server gets a few files of the library with
// some of their lines said better, in its memory alone. Every line keeps its number, and what is added stands below the last one.
import { existsSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

export type Lent = { file: string; says: [was: RegExp, is: string][]; below: string };
/** A type that takes everything, as Any does, and still has the names that one is likely to want: it helps and never complains. */
const files: Record<string, Lent[]> = {
  torch: [
    {
      file: "torch/nn/modules/module.py",
      says: [
        // A layer takes what its `forward` takes, and gives what that gives, also where nobody wrote it down.
        [/__call__: Callable\[\.\.\., Any\] = _wrapped_call_impl/, '__call__: "_lent.Call" = _wrapped_call_impl'],
        // What `register_buffer` made is a tensor.
        [/(def __getattr__\(self, name: str\)) -> [^\n]*:/, '$1 -> "_lent.Tensor":'],
      ],
      below: `
from typing import Protocol as _Protocol
from typing_extensions import ParamSpec as _ParamSpec
_Given = _ParamSpec("_Given")
_Gives = TypeVar("_Gives", covariant=True)
_Tensor, _Module = Tensor, Module
class _HasForward(_Protocol[_Given, _Gives]):
    def forward(self, *args: _Given.args, **kwargs: _Given.kwargs) -> _Gives: ...
class _lent:
    class Tensor(_Tensor, Any): ...
    class Batch(_Tensor, Any):
        def __iter__(self) -> "Iterator[_lent.Tensor]": ...
        def __getitem__(self, key: Any) -> "_lent.Tensor": ...
    class Module(_Module, Any):
        def __call__(self, *args: Any, **kwargs: Any) -> "_lent.Tensor": ...
    class Call:
        @overload
        def __get__(self, obj: None, owner: type) -> Callable[..., Any]: ...
        @overload
        def __get__(self, obj: _HasForward[_Given, _Gives], owner: type) -> Callable[_Given, _Gives]: ...
`,
    },
    {
      file: "torch/nn/modules/container.py",
      says: [
        [/(def forward\(self, input\)):/, '$1 -> "_lent.Tensor":'],
        [/(def __iter__\(self\)) -> Iterator\[Module\]:/g, '$1 -> Iterator["_lent.Module"]:'],
        [/(def __getitem__\(self, (?:idx: int|key: str)\)) -> Module:/g, '$1 -> "_lent.Module":'],
        [/(def __getitem__\(self, idx: slice \| int\)) -> Sequential \| Module:/, '$1 -> "_lent.Module":'],
        [/View\[(str, )?Module\]/g, 'View[$1"_lent.Module"]'],
      ],
      below: "\nfrom .module import _lent\n",
    },
    {
      file: "torch/utils/data/dataloader.py",
      says: [[/(def __next__\(self\)) -> Any:/, '$1 -> "_lent.Batch":']],
      below: "\nfrom torch.nn.modules.module import _lent\n",
    },
  ],
  matplotlib: [
    {
      file: "matplotlib/pyplot.py",
      says: [[/-> tuple\[Figure, Any\]:/g, '-> tuple[Figure, "_lent.ndarray"]:']],
      below: `
from collections.abc import Iterator as _Iterator
_Axes = Axes
class _lent:
    class Axes(_Axes, Any): ...
    class ndarray(np.ndarray, Any):
        def __getitem__(self, key: Any) -> "_lent.Axes": ...
        def __iter__(self) -> "_Iterator[_lent.Axes]": ...
        def ravel(self, *args: Any, **kwargs: Any) -> "_lent.ndarray": ...
        def flatten(self, *args: Any, **kwargs: Any) -> "_lent.ndarray": ...
        def reshape(self, *args: Any, **kwargs: Any) -> "_lent.ndarray": ...
        @property
        def flat(self) -> "_lent.ndarray": ...
        @property
        def T(self) -> "_lent.ndarray": ...
`,
    },
  ],
};
/** Of two types with one name the server writes the whole way to each: `torch._tensor.Tensor | torch.nn.modules.module._lent.Tensor`.
 *  For the reader both are a Tensor. */
export const clear = (said: string) =>
  said.includes("_lent.")
    ? said
        .replace(/\b(?:\w+\.)+_lent\.(\w+)/g, "$1")
        .replace(
          /\b(?:torch\._tensor|torch\.nn\.modules\.module|matplotlib\.axes\._axes|numpy|transformers\.\w+)\.(Tensor|Module|Axes|ndarray|PreTrained\w+|PretrainedConfig|ProcessorMixin)\b/g,
          "$1",
        )
        .replace(/\b(Tensor|Module|Axes|ndarray|PreTrained\w+)(?: \| \1\b)+/g, "$1")
        .replace(/ -> \((\w+)\)/g, " -> $1")
    : said;
/** What was made of a file, as long as it stays as it is. */
const made = new Map<string, { at: number; text?: string }>();
/** The files for what a program imports, as the server gets them. `site`: the folders that hold the packages of its Python. */
export function lent(imports: string[], site: string[]): Map<string, string> {
  const out = new Map<string, string>();
  for (const l of Object.keys(files).flatMap((p) => (imports.includes(p) ? files[p] : []))) {
    const path = site.map((d) => join(d, l.file)).find((f) => existsSync(f));
    if (!path) continue;
    const at = statSync(path).mtimeMs;
    if (made.get(path)?.at !== at) made.set(path, { at, text: said(readFileSync(path, "utf8"), l) });
    const { text } = made.get(path)!;
    if (text !== undefined) out.set(path, text);
  }
  return out;
}
/** A file as it is lent. Nothing if it says all this already, or something else, as another version may. */
export function said(was: string, { says, below }: Lent) {
  let text = was;
  for (const [from, to] of says) text = text.replace(from, to);
  return text === was ? undefined : `${text.replace(/\n?$/, "\n")}${below}`;
}
