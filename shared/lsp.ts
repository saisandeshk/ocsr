// What the server says to an open editor about a language server, beside the language server protocol itself.

/** Which servers look after which languages. The first is the one shown in the status bar. */
export const serversFor: Record<string, string[]> = {
  c: ["clangd"],
  cpp: ["clangd"],
  python: ["basedpyright", "ruff"],
  notebook: ["basedpyright", "ruff"],
  rust: ["rust-analyzer"],
  zig: ["zls"],
  go: ["gopls"],
  bash: ["bash-language-server"],
  javascript: ["typescript"],
  jsx: ["typescript"],
  typescript: ["typescript"],
  tsx: ["typescript"],
};
/** The protocol's names for our languages, where they differ. */
export const protocolName: Record<string, string> = {
  jsx: "javascriptreact",
  tsx: "typescriptreact",
  bash: "shellscript",
  notebook: "python",
};

/** Sent as "ocsr/state" when it changes, and to every window that connects. `caps` comes with "ready"; `message` says what went wrong. */
export type ServerState = { phase: "starting" | "ready" | "failed"; version?: string; caps?: any; message?: string };
/** The answer to "ocsr/docs": the page that describes what is under the cursor. */
export type DocsPage = { name: string; title: string; url: string; site: string };

/**
 * Whose a suggestion is, where that is known: "own" is made or imported in this file. The others are not at hand, and bring an import. "known" is
 * what nearly everyone means by that name, "maybe" the same where somebody may just be making a name, "any" whatever else is called so.
 */
export type Whose = "own" | "known" | "maybe" | "any";

/** Before a formula in the code of a documentation: in the line, or by itself. A window sets it; anywhere else it reads as TeX. */
export const MATH = "\u2062";
export const DISPLAY = "\u2063";
