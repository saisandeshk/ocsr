// What an IDE knows of shell scripts beyond the language server: files that a script takes in, variables that every shell has, and
// programs that are not on this machine.
import { basename, dirname, relative } from "node:path";
import { which } from "../../tools.ts";
import { getting } from "./absent.ts";
import type { Around, Place } from "./servers.ts";
import type { Message } from "./session.ts";
import { change, closest, shell } from "./slips.ts";

/** Programs that scripts use and that a new machine does not have. Any other name may be one that comes with the script. */
const programs =
  "cmake convert curl dot entr ffmpeg fzf gdb git gnuplot htop jq lsof make nasm nc ncdu ninja nmap pandoc parallel pv rg rlwrap rsync screen socat sqlite3 strace tcpdump tmux tree unzip valgrind wget xmllint yq zip".split(
    " ",
  );
/** One of them where a command stands. */
const command = new RegExp(
  `(^|[|;&(\`]|\\b(?:then|do|else|if|while|until|sudo|exec|time|xargs|env)\\s)\\s*(?:\\w+=\\S*\\s+)*(${programs.join("|")})(?=\\s|$)`,
  "g",
);
/** Those that one needs most stand first. */
const variables: Record<string, string> = {
  HOME: "your own folder",
  PATH: "folders in which programs are looked for",
  PWD: "the folder it is in",
  OLDPWD: "the folder it was in before",
  USER: "who runs it",
  SHELL: "the shell one logs in with",
  EDITOR: "the editor that programs open",
  HOSTNAME: "the name of this machine",
  LANG: "the language of messages",
  TMPDIR: "where files go that nobody keeps",
  IFS: "what separates words",
  RANDOM: "a number from 0 to 32767, new each time",
  SECONDS: "how long it has run",
  LINENO: "the line it is at",
  BASH_SOURCE: "the file this is written in",
  BASH_REMATCH: "what =~ has matched",
  PIPESTATUS: "how each part of the last pipe ended",
  EUID: "the number of the user, 0 for root",
  REPLY: "what read has read",
  OPTARG: "what stands behind an option, in getopts",
  OPTIND: "how far getopts is",
};

/** A text without what is no command: comments, texts in quotes and those that go to a program. All places stay. */
export const bare = (text: string) =>
  text
    .replace(/<<-?\s*(["']?)(\w+)\1[^\n]*\n(?:[^]*?^\t*\2$|[^]*)/gm, (m) => m.replace(/[^\n]/g, " "))
    .replace(/'[^']*'|"(?:\\[^]|[^"\\])*"/g, (m) => m.replace(/[^\n]/g, "_"))
    .replace(/(^|\s)#.*$/gm, (m) => " ".repeat(m.length));

const scripts = (path: string, p: Place) =>
  p
    .files()
    .filter((f) => f !== path && (/\.(ba|z)?sh$|\.env$/.test(f) || !basename(f).includes(".")))
    .map((f) => relative(dirname(path), f))
    .map((f) => (f.startsWith("..") ? f : "./" + f));

export function told(list: any[], text: string, path: string, p: Place) {
  const lines = text.split("\n");
  const out = shell(list, text).map((d) => {
    const [, lost, folder] = /^Not following: (.+?): openBinaryFile: (?:does not exist|(inappropriate type))/.exec(d.message) ?? []; // prettier-ignore
    if (!lost) return d;
    if (folder) return { ...d, said: d.message, message: `${lost} is a folder. A file has to stand here.` };
    const { line, character } = d.range.start;
    const near = scripts(path, p);
    const meant = closest(lost, near) || near.find((f) => basename(f) === basename(lost));
    // It goes on without the file, and does not know what is in there.
    return {
      ...d,
      severity: 2,
      said: d.message,
      message: `There is no file ${lost} here.${meant ? ` Did you mean ${meant}?` : ""}`,
      fixes: meant && lines[line].startsWith(lost, character) ? [change(line, character, character + lost.length, meant, `Change to ${meant}`)] : [], // prettier-ignore
    };
  });
  const code = bare(text);
  const own = new Set([...code.matchAll(/^\s*(?:function\s+)?([\w-]+)\s*\(\)|\balias\s+([\w-]+)=/gm)].map((m) => m[1] ?? m[2])); // prettier-ignore
  const met = new Set<string>();
  code.split("\n").forEach((l, n) => {
    for (const m of l.matchAll(command)) {
      const name = m[2];
      // A script that asks for it first knows what to do without it.
      if (own.has(name) || met.has(name) || which(name) || new RegExp(`\\b(command -v|which|type|hash) ${name}\\b`).test(text)) continue; // prettier-ignore
      met.add(name);
      const character = m.index + m[0].length - name.length;
      out.push({
        range: { start: { line: n, character }, end: { line: n, character: character + name.length } },
        severity: 2,
        source: "ocsr",
        message: `${name} is not on this machine.`,
        fixes: getting(":" + name, `Get ${name}`, p),
      });
    }
  });
  return out;
}

export const around: Record<string, (x: Around) => Promise<Message>> = {
  async "textDocument/completion"({ place: p, path, text, params, ask }) {
    const { line, character } = params.position;
    const before = (text.split("\n")[line] ?? "").slice(0, character);
    const typed = /(?:^|[;&|]|\s)(?:source|\.)\s+(["']?)([^\s"']*)$/.exec(before)?.[2];
    const from = (n: number) => ({ start: { line, character: character - n }, end: params.position });
    if (typed !== undefined)
      return {
        result: scripts(path, p).map((f) => ({
          label: f,
          kind: 17,
          filterText: typed && !typed.startsWith(".") ? f.replace(/^\.\//, "") : f,
          textEdit: { range: from(typed.length), newText: f },
        })),
      };
    const r = await ask();
    const name = /\$\{?(\w*)$/.exec(before)?.[1];
    if (name === undefined) return r;
    // Behind a $ stands a variable, and no program.
    const list: any[] = (Array.isArray(r.result) ? r.result : (r.result?.items ?? [])).filter((i: any) => i.kind === 6);
    const there = new Set(list.map((i) => i.label));
    const all = Object.entries(variables).filter(([n]) => !there.has(n));
    return {
      result: [
        ...list,
        ...all.map(([label, description], n) => ({ label, kind: 6, sortText: "~" + String(n).padStart(2, "0"), labelDetails: { description }, textEdit: { range: from(name.length), newText: label } })), // prettier-ignore
      ],
    };
  },
};
