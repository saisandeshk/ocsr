import { svelte } from "@sveltejs/vite-plugin-svelte";
import { defineConfig } from "vite";
const dir = import.meta.dirname;
export default defineConfig({
  root: dir,
  plugins: [svelte({ configFile: dir + "/svelte.config.js" })],
  worker: { format: "es" },
  // monaco-vim still asks for Monaco's old addresses.
  resolve: { alias: [{ find: /^monaco-editor\/esm\/vs\/(.*?)(\.js)?$/, replacement: "monaco-editor/$1.js" }] },
  build: {
    outDir: dir + "/dist",
    emptyOutDir: true,
    target: "chrome130",
    chunkSizeWarningLimit: 6000,
    sourcemap: false,
    // Every request crosses the tunnel. What every screen needs comes in a few files instead of a hundred crumbs.
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            { name: "icons", test: /node_modules\/@lucide\// },
            { name: "svelte", test: /node_modules\/svelte\// },
            {
              name: "base",
              test: /client\/src\/(core|ui)\/|\/shared\/(syntax|progress|search|types|review|practice)\.ts/,
            },
          ],
        },
      },
    },
  },
  optimizeDeps: { exclude: ["@lucide/svelte"] },
});
