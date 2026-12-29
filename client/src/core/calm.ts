// Whether what moves should stand still: because the laptop is set so, or because it was chosen here.
const wish = matchMedia("(prefers-reduced-motion: reduce)");
export const calm = () => wish.matches || document.documentElement.dataset.calm !== undefined;
