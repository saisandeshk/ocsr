import { svelte } from "@sveltejs/vite-plugin-svelte";
import { defineConfig } from "vite";
import { chunks, cut } from "./chunks.ts";
const dir = import.meta.dirname;
export default defineConfig({
  root: dir,
  plugins: [svelte({ configFile: dir + "/svelte.config.js" }), cut],
  worker: { format: "es" },
  // monaco-vim still asks for Monaco's old addresses.
  resolve: { alias: [{ find: /^monaco-editor\/esm\/vs\/(.*?)(\.js)?$/, replacement: "monaco-editor/$1.js" }] },
  build: {
    outDir: dir + "/dist",
    emptyOutDir: true,
    target: "chrome130",
    chunkSizeWarningLimit: 6000,
    sourcemap: false,
    rolldownOptions: { output: { codeSplitting: { groups: [chunks], includeDependenciesRecursively: false } } },
  },
  optimizeDeps: { exclude: ["@lucide/svelte"] },
});
