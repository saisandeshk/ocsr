// Which language goes with something one reads or watches, by the words in its title and its description. A guess, for the
// first suggestion of an empty editor: where nothing speaks for one of them, nothing is said.
const signs: [lang: string, weight: number, words: RegExp][] = [
  ["python", 3, /\b(python|pytorch|numpy|pandas|jupyter|colab|tensorflow|keras|scikit|sklearn|jax|matplotlib|django|flask|\w+\.ipynb|kaggle)\b/gi],
  ["python", 1, /\b(neural net\w*|deep learning|machine learning|language model\w*|llms?|gpt\w*|transformers?|attention|backprop\w*|gradient\w*|reinforcement learning|diffusion|data science|statistics|linear algebra)\b/gi],
  ["cpp", 3, /(\bC\+\+(?!\w)|\bcppcon\b|\bcuda\b|\bSTL\b)/gi],
  ["rust", 3, /\b(rust|rustlings|cargo|rustacean\w*|borrow checker)\b/gi],
  ["go", 3, /(\bgolang\b|\bgo (programming|language|by example)\b|\bin Go\b)/g],
  ["zig", 3, /\bzig\b/gi],
  ["javascript", 3, /\b(javascript|node\.?js|react|vue|svelte|npm)\b/gi],
  ["typescript", 3, /\btypescript\b/gi],
  ["sql", 2, /\b(sql|postgres\w*|sqlite|mysql|databases?|relational)\b/gi],
  ["bash", 2, /\b(bash|shell|command line|missing semester)\b/gi],
  ["asm", 2, /\b(assembly|assembler|x86(-64)?|risc-?v)\b/gi],
  ["c", 3, /(\bC ([Pp]rogramming|[Ll]anguage|[Tt]utorial)\b|\bin C\b|\bmalloc\b|\bK&R\b|\bANSI C\b)/g],
  ["c", 1, /\b(operating systems?|kernel|xv6|systems programming|memory allocator|15-213|cs ?107|6\.1810|6\.s081)\b/gi],
]; // prettier-ignore
export function tongueOf(text: string): string {
  const points = new Map<string, number>();
  for (const [lang, weight, words] of signs) {
    // Said ten times it is hardly surer than said three times.
    const n = Math.min(3, text.slice(0, 20_000).match(words)?.length ?? 0);
    if (n) points.set(lang, (points.get(lang) ?? 0) + n * weight);
  }
  const [first, second] = [...points].sort((a, b) => b[1] - a[1]);
  return first && first[1] >= 2 && first[1] > (second?.[1] ?? 0) ? first[0] : "";
}
