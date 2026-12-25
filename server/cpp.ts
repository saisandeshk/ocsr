/** What the library adds to its containers, and nobody writes. */
const extras = /, std::(?:allocator|char_traits|less|default_delete|equal_to|hash)<(?:[^<>]|<(?:[^<>]|<[^<>]*>)*>)*>/g;
/** Types of C++ without allocators and traits, and with the short names of strings and streams. */
export function plainly(s: string) {
  // From the inside out: an allocator may name a pair of strings that have allocators of their own.
  for (let before = ""; before !== s;) {
    before = s;
    s = s
      .replace(extras, "")
      .replace(
        /(?:std::)?(?:__cxx11::)?\bbasic_(string|ostream|istream|iostream|ostringstream|istringstream|stringstream|ofstream|ifstream|string_view)<char ?>/g,
        "std::$1",
      );
  }
  return s
    .replace(/std::__cxx11::/g, "std::")
    .replace(/ >/g, ">")
    .replace(/\(anonymous namespace\)::/g, "");
}
