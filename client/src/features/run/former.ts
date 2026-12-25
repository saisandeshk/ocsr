// Libraries change their names, and most notebooks and answers on the web are older than the library that runs them. For what is
// gone: what does the same now. And for what was never here, because it belongs to Colab or Kaggle or a graphics card: what to
// do instead. Tried on the last line of an error, as Python says it, with the line of the program behind it. Every entry was
// checked against the libraries of 2026 (test/notebooks.test.ts has their words).

type Entry = [when: RegExp, now: string | ((m: RegExpExecArray) => string)];
/** One name for another, in a module that said it has none: `np.product` → `np.prod`. */
const moved = (module: string, pairs: Record<string, string>): Entry => [
  new RegExp(`module '${module.replaceAll(".", "\\.")}' has no attribute '(${Object.keys(pairs).join("|")})'`),
  (m) => `It is \`${pairs[m[1]]}\` now.`,
];
const from = (module: string, pairs: Record<string, string>): Entry => [
  new RegExp(`cannot import name '(${Object.keys(pairs).join("|")})' from '${module.replaceAll(".", "\\.")}'`),
  (m) => `It is \`${pairs[m[1]]}\` now.`,
];
/** What a DataFrame or a Series could do once. */
const table = (name: string, now: string): Entry => [
  new RegExp(`'(?:DataFrame|Series)' object has no attribute '${name}'`),
  now,
];
const ABC = "Iterable|Iterator|Mapping|MutableMapping|Sequence|MutableSequence|Callable|Hashable|Sized|Set|Container";

const entries: Entry[] = [
  /* matplotlib */
  [
    /'(seaborn[\w-]*)' is not a valid package style/,
    (m) => `matplotlib calls this style \`${m[1].replace("seaborn", "seaborn-v0_8")}\` now.`,
  ],
  moved("matplotlib.cm", { get_cmap: "plt.get_cmap" }),
  [/gca\(\) got an unexpected keyword argument 'projection'/, "Say it as `fig.add_subplot(projection='3d')` now."],
  [/unexpected keyword argument 'axisbg'/, "It is `facecolor` now."],
  [/unexpected keyword argument 'normed'/, "It is `density` now."],
  moved("seaborn", { factorplot: "sns.catplot", tsplot: "sns.lineplot" }),

  /* pandas */
  table("append", "pandas has no `append` any more: `pd.concat([a, b])` puts one below the other."),
  table("ix", "pandas has no `.ix` any more: `.loc` goes by names, `.iloc` by numbers."),
  table("iteritems", "It is `.items()` now."),
  table("as_matrix", "It is `.to_numpy()` now."),
  table("(?:get|set)_value", "It is `.at[row, column]` now."),
  table("sort", "It is `.sort_values(by=…)` now."),
  [/Cannot perform reduction '(\w+)' with string dtype/, (m) => `Leave the text out: \`.${m[1]}(numeric_only=True)\`.`],
  [/module 'pandas' has no attribute 'rolling_(\w+)'/, (m) => `It is \`.rolling(window).${m[1]}()\` now.`],
  moved("pandas", {
    datetime: "datetime.datetime",
    Int64Index: "pd.Index",
    scatter_matrix: "pd.plotting.scatter_matrix",
  }),
  [/No module named 'pandas\.tools/, "What was in `pandas.tools.plotting` is in `pandas.plotting` now."],

  /* scikit-learn */
  [
    /No module named 'sklearn\.(?:cross_validation|grid_search|learning_curve)'/,
    "What was in it is in `sklearn.model_selection` now.",
  ],
  [/No module named 'sklearn\.datasets\.\w+'/, "Import it from `sklearn.datasets`."],
  [
    /'joblib' from 'sklearn\.externals'|No module named 'sklearn\.externals/,
    "It is a package of its own: `import joblib`.",
  ],
  from("sklearn.preprocessing", { Imputer: "sklearn.impute.SimpleImputer" }),
  from("sklearn.datasets", { fetch_mldata: "sklearn.datasets.fetch_openml" }),
  from("sklearn.mixture", { GMM: "sklearn.mixture.GaussianMixture" }),
  from("sklearn.metrics", {
    plot_confusion_matrix: "ConfusionMatrixDisplay.from_estimator",
    plot_roc_curve: "RocCurveDisplay.from_estimator",
    plot_precision_recall_curve: "PrecisionRecallDisplay.from_estimator",
  }),
  [/unexpected keyword argument 'squared'/, "For the root there is `root_mean_squared_error` now."],
  [/OneHotEncoder\.__init__\(\) got an unexpected keyword argument 'sparse'/, "It is `sparse_output` now."],
  [/object has no attribute 'get_feature_names'/, "It is `get_feature_names_out()` now."],

  /* NumPy and SciPy. NumPy says itself what became of most names. */
  moved("numpy", {
    product: "np.prod",
    cumproduct: "np.cumprod",
    alltrue: "np.all",
    sometrue: "np.any",
    in1d: "np.isin",
    trapz: "np.trapezoid",
    row_stack: "np.vstack",
    asscalar: "a.item()",
  }),
  from("scipy.misc", {
    imread: "imageio.v3.imread",
    imsave: "imageio.v3.imwrite",
    comb: "scipy.special.comb",
    factorial: "scipy.special.factorial",
    logsumexp: "scipy.special.logsumexp",
  }),
  from("scipy.integrate", { trapz: "scipy.integrate.trapezoid", simps: "scipy.integrate.simpson" }),
  from("scipy", { interp: "np.interp" }),

  /* Python itself */
  [new RegExp(`module 'collections' has no attribute '(${ABC})'`), (m) => `It is \`collections.abc.${m[1]}\` now.`],
  [new RegExp(`cannot import name '(${ABC})' from 'collections'`), (m) => `It is \`collections.abc.${m[1]}\` now.`],
  moved("time", { clock: "time.perf_counter" }),
  moved("inspect", { getargspec: "inspect.getfullargspec" }),
  [/No module named 'imp'/, "What it did, `importlib` does now."],

  /* Elsewhere */
  [
    /No module named 'google(?:\.colab)?'[^]*\bgoogle\.colab\b/,
    "This belongs to Colab. Here a notebook reads and writes the files beside it, so leave it out.",
  ],
  [
    /No such file or directory: '\/kaggle\/input\/([\w-]+)/,
    (m) =>
      `This file is on Kaggle. Download the data of \`${m[1]}\` there, put it beside the notebook, and read it from here.`,
  ],
  [
    /No such file or directory: '\/content\/(?:drive\/(?:My ?Drive\/)?)?([^']+)/,
    (m) => `\`/content\` is Colab's. Put \`${m[1].split("/").pop()}\` beside the notebook, and leave the folders out.`,
  ],
  [
    /Torch not compiled with CUDA enabled|No CUDA GPUs are available|Cannot access accelerator device when none is available|Found no NVIDIA driver/,
    "There is no graphics card here that PyTorch can use. Leave `.cuda()` out, or use `.to(device)` with `device = 'cuda' if torch.cuda.is_available() else 'cpu'`.",
  ],

  /* TensorFlow 1 */
  [
    /module 'tensorflow' has no attribute '(?:Session|placeholder|global_variables_initializer|get_variable|app|flags)'|No module named 'tensorflow\.contrib/,
    "This was written for TensorFlow 1. Version 2 runs it when it begins with `import tensorflow.compat.v1 as tf` and `tf.disable_v2_behavior()`.",
  ],
];

/** What became of something that is gone, in one sentence. Names stand between backticks. `line`: where it was asked for. */
export function former(error: string, line = ""): string | null {
  if (line) error += "\n" + line;
  for (const [when, now] of entries) {
    const m = when.exec(error);
    if (m) return typeof now === "string" ? now : now(m);
  }
  return null;
}
