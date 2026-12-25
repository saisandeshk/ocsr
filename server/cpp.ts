// Types of C++ as one writes them, not as a compiler does.

/** What may stand between angle brackets, with more of them inside. */
const inner = (depth: number): string => (depth ? `(?:[^<>]|<${inner(depth - 1)}*>)` : "[^<>]");
const any = inner(5);
/** What the library adds to its containers. */
const extras = new RegExp(
  `, std::(?:allocator|char_traits|less|default_delete|equal_to|hash)<${any}*>(?: (?=>))?`,
  "g",
);
const texts =
  /(?:std::)?(?:__cxx11::)?\bbasic_(string|ostream|istream|iostream|ostringstream|istringstream|stringstream|ofstream|ifstream|string_view)<char ?>/g;
const steps = new RegExp(`(?:__gnu_cxx::)?__normal_iterator<(${any}*?) ?\\*, (?:std::)?(string|vector<${any}*>)>`, "g");

/** Without allocators and traits, with the short names of strings and streams, and iterators named after their container. */
export function plainly(s: string) {
  // From the inside out: an allocator may name a pair of strings that have allocators of their own.
  for (let before = ""; before !== s;) {
    before = s;
    s = s.replace(extras, "").replace(texts, "std::$1");
  }
  return s
    .replace(/std::__cxx11::/g, "std::")
    .replace(/(?<=>) >/g, ">")
    .replace(/\(anonymous namespace\)::/g, "")
    .replace(steps, (_, of, box) => `std::${box}::${/^const [^*]*$|\bconst$/.test(of) ? "const_" : ""}iterator`);
}
