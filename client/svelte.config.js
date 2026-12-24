import { vitePreprocess } from "@sveltejs/vite-plugin-svelte";
export default {
  preprocess: vitePreprocess(),
  compilerOptions: { runes: true },
  onwarn: (w, next) => {
    if (!/^a11y_(no_static|click_events|no_noninteractive)/.test(w.code)) next(w);
  },
};
