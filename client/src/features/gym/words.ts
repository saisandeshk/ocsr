/** A name or a question as its words with a space before each: "A Short-Link Service" is found by "short-link" and by "short link". */
export const plain = (s: string) =>
  " " +
  s
    .toLowerCase()
    .replace(/[^\p{L}\p{N}+#]+/gu, " ")
    .trim();
/** The words somebody asks for. */
export const asked = (q: string) => plain(q).split(" ").filter(Boolean);
