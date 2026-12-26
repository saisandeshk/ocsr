// A formula in one line of plain text, for places that show words: search results, tab titles, reminders. "\frac{\partial f}{\partial x}" → "∂f/∂x".
const SIGN: Record<string, string> = Object.fromEntries(
  "alpha α beta β gamma γ delta δ epsilon ε varepsilon ε zeta ζ eta η theta θ iota ι kappa κ lambda λ mu μ nu ν xi ξ pi π rho ρ sigma σ tau τ upsilon υ phi φ varphi φ chi χ psi ψ omega ω Gamma Γ Delta Δ Theta Θ Lambda Λ Xi Ξ Pi Π Sigma Σ Phi Φ Psi Ψ Omega Ω partial ∂ nabla ∇ sum ∑ prod ∏ int ∫ infty ∞ times × cdot · div ÷ pm ± leq ≤ le ≤ geq ≥ ge ≥ neq ≠ ne ≠ approx ≈ equiv ≡ sim ∼ propto ∝ in ∈ notin ∉ subset ⊂ subseteq ⊆ cup ∪ cap ∩ emptyset ∅ forall ∀ exists ∃ to → rightarrow → Rightarrow ⇒ leftarrow ← iff ⇔ implies ⇒ mapsto ↦ mid | ldots … dots … cdots … circ ∘ odot ⊙ oplus ⊕ otimes ⊗ langle ⟨ rangle ⟩ top ᵀ perp ⊥ parallel ∥ neg ¬ land ∧ lor ∨ lfloor ⌊ rfloor ⌋ lceil ⌈ rceil ⌉ ell ℓ hbar ℏ star ⋆ ast ∗ prime ′ quad  qquad  "
    .split(" ")
    .reduce((l, w, i, all) => (i % 2 ? l : [...l, [w, all[i + 1] ?? ""]]), [] as [string, string][]),
);
const RAISED: Record<string, string> = Object.fromEntries(
  [..."0123456789+-n=()"].map((c, i) => [c, "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ⁼⁽⁾"[i]]),
);
const LOWERED: Record<string, string> = Object.fromEntries(
  [..."0123456789+-=()"].map((c, i) => [c, "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎"[i]]),
);
/** The letters that there are below the line. In a text that is searched they stay what one types: `d_k`. */
const LETTERS: Record<string, string> = Object.fromEntries(
  [..."aehijklmnoprstuvx"].map((c, i) => [c, "ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ"[i]]),
);
const all = (s: string, map: Record<string, string>) =>
  [...s].every((c) => map[c]) ? [...s].map((c) => map[c]).join("") : null;
const tight = (s: string) => (/^[\w∂∇α-ωΑ-Ω′₀-₉ₐ-ₜᵢᵣᵤᵥⱼ]+$|^[\w∂]+\([^()]*\)$/u.test(s) ? s : `(${s})`);
/** A title with formulas between dollar signs, as one reads it: "Divide by $\\sqrt{d_k}$" → "Divide by √dₖ". */
export const titled = (text: string) => text.replace(/\$([^$\n]+)\$/g, (_, tex) => readable(tex, true));
export function readable(tex: string, letters = false): string {
  const low = letters ? { ...LOWERED, ...LETTERS } : LOWERED;
  let t = tex
    .replace(/\\(?:left|right|big|Big|bigg|Bigg|displaystyle|textstyle|limits|nolimits)\b/g, "")
    .replace(
      /\\(?:mathbf|mathrm|mathit|mathsf|mathtt|mathcal|boldsymbol|bm|operatorname\*?|text(?:bf|it|rm|tt)?|hat|bar|vec|tilde|overline|underline|widehat)\s*\{([^{}]*)\}/g,
      "$1",
    )
    .replace(
      /\\mathbb\s*\{([A-Z])\}/g,
      (_, c) => ({ R: "ℝ", N: "ℕ", Z: "ℤ", Q: "ℚ", C: "ℂ", E: "𝔼", P: "ℙ" })[c as "R"] ?? c,
    );
  t = t
    .replace(/\\([A-Za-z]+)(\s?)/g, (m, w, gap) =>
      w in SIGN ? SIGN[w] : /^(?:d|t)?frac$|^sqrt$|^binom$/.test(w) ? m : w + gap,
    )
    .replace(/\\[,;:! ]|~|&/g, " ")
    .replace(/\\\\/g, "; ")
    .replace(/\\([{}%#$_|])/g, (_, c) => (c === "{" ? "⦃" : c === "}" ? "⦄" : c === "_" ? "⦁" : c));
  for (let k = 0; k < 6; k++)
    t = t
      .replace(/\\(?:d|t)?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, (_, a, b) => `${tight(a.trim())}/${tight(b.trim())}`)
      .replace(/\\sqrt\s*\{([^{}]*)\}/g, (_, a) => `√${tight(a.trim())}`)
      .replace(/\^\{([^{}]*)\}/g, (_, a) => all(a, RAISED) ?? `^${tight(a)}`)
      .replace(/_\{([^{}]*)\}/g, (_, a) => all(a, low) ?? `⦁${tight(a)}`)
      .replace(/(?<![\^_\\\w])\{([^{}]*)\}/g, "$1");
  return t
    .replace(/\^([0-9n])/g, (_, a) => RAISED[a])
    .replace(/_(\w)/g, (m, a) => low[a] ?? m)
    .replace(/\\([a-z]+)/gi, "$1")
    .replace(/[{}]/g, "")
    .replace(/⦃/g, "{")
    .replace(/⦄/g, "}")
    .replace(/⦁/g, "_")
    .replace(/\s+/g, " ")
    .trim();
}
