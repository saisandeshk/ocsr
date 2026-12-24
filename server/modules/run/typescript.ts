// Loaded before someone's TypeScript program (run/build.ts). Node runs such a file by leaving the types out. Enums,
// namespaces and parameter properties need more than that, so files that have them go through the TypeScript compiler.
import { readFileSync } from "node:fs";
import { createRequire, registerHooks, stripTypeScriptTypes } from "node:module";
import { fileURLToPath } from "node:url";

registerHooks({
  load(url, context, next) {
    if (!/^file:.*\.[mc]?ts$/.test(url) || url.includes("/node_modules/")) return next(url, context);
    const path = fileURLToPath(url);
    const text = readFileSync(path, "utf8");
    try {
      stripTypeScriptTypes(text);
      return next(url, context);
    } catch (e: any) {
      if (e.code !== "ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX") return next(url, context); // Node says better what is wrong with it
    }
    const ts: typeof import("typescript") = createRequire(import.meta.url)("typescript");
    const module =
      /\.mts$/.test(url) ||
      (!/\.cts$/.test(url) && !context.format?.startsWith("commonjs") && !/\brequire\(|\bmodule\.exports\b/.test(text));
    const { outputText: source } = ts.transpileModule(text, {
      fileName: path,
      compilerOptions: {
        target: ts.ScriptTarget.ESNext,
        module: module ? ts.ModuleKind.ESNext : ts.ModuleKind.CommonJS,
        inlineSourceMap: true,
        inlineSources: true,
        experimentalDecorators: true,
      },
    });
    return { format: module ? "module" : "commonjs", source, shortCircuit: true };
  },
});
