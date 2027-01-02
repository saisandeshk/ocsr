// What people write most, the likeliest first. A list of six hundred names in the order of the alphabet hides the twenty that are
// wanted. Counted in the programs and notebooks of courses, and put in order by hand where those had too few.

const modules: Record<string, string> = {
  // The packages themselves.
  "": "torch numpy pandas matplotlib sklearn math random collections os sys time json re typing functools itertools pathlib dataclasses datetime scipy seaborn transformers torchvision tqdm heapq bisect copy string statistics subprocess threading asyncio argparse logging csv sqlite3 pickle contextlib enum abc operator requests pytest unittest einops datasets polars sympy networkx PIL cv2 io shutil glob struct socket queue multiprocessing concurrent tempfile textwrap timeit decimal fractions inspect traceback warnings uuid hashlib base64 urllib http ast shlex platform zipfile importlib ctypes weakref secrets atexit tomllib resource numbers pprint selectors tracemalloc tarfile difflib unicodedata gzip zlib linecache faulthandler fcntl cProfile",
  torch:
    "tensor zeros ones randn arange cat stack Tensor nn no_grad matmul rand randint manual_seed linspace eye optim float32 long where full sum mean max argmax exp log sqrt softmax sigmoid relu tanh einsum device cuda from_numpy zeros_like ones_like randn_like save load topk clamp bmm tril triu norm equal allclose multinomial randperm empty Generator utils float64 int64 bool abs sort unique split chunk flatten unsqueeze squeeze meshgrid autograd compile inference_mode outer cumsum",
  "torch.nn":
    "Module Linear Sequential ReLU Conv2d CrossEntropyLoss Dropout Embedding LayerNorm Parameter MSELoss BatchNorm2d MaxPool2d Flatten ModuleList functional GELU Softmax Sigmoid Tanh BCEWithLogitsLoss LSTM GRU RNN MultiheadAttention TransformerEncoderLayer AdaptiveAvgPool2d BatchNorm1d Conv1d init Identity AvgPool2d GroupNorm SiLU utils BCELoss ModuleDict Buffer NLLLoss L1Loss RMSNorm LeakyReLU ConvTranspose2d TransformerEncoder Transformer",
  "torch.nn.functional":
    "softmax relu cross_entropy mse_loss gelu dropout log_softmax pad one_hot linear conv2d max_pool2d sigmoid tanh normalize layer_norm scaled_dot_product_attention embedding nll_loss binary_cross_entropy_with_logits interpolate silu softplus conv1d cosine_similarity avg_pool2d kl_div leaky_relu",
  "torch.nn.init":
    "xavier_uniform_ kaiming_normal_ normal_ zeros_ constant_ kaiming_uniform_ xavier_normal_ uniform_ ones_ trunc_normal_ orthogonal_",
  "torch.optim": "Adam SGD AdamW lr_scheduler RMSprop Adagrad Optimizer LBFGS",
  "torch.optim.lr_scheduler":
    "StepLR CosineAnnealingLR LambdaLR ReduceLROnPlateau OneCycleLR ExponentialLR MultiStepLR LinearLR SequentialLR",
  "torch.utils.data": "DataLoader Dataset TensorDataset random_split Subset ConcatDataset IterableDataset Sampler",
  "torch.utils": "data tensorboard checkpoint",
  torchvision: "datasets transforms models utils io ops",
  "torchvision.datasets": "MNIST FashionMNIST CIFAR10 CIFAR100 ImageFolder ImageNet",
  "torchvision.transforms":
    "Compose ToTensor Normalize Resize RandomHorizontalFlip RandomCrop CenterCrop RandomResizedCrop RandomRotation ColorJitter Grayscale Lambda ToPILImage",
  numpy:
    "array zeros arange ones random mean linspace dot sum exp sqrt eye linalg max argmax concatenate abs where log ndarray sin cos pi std min full stack vstack hstack argsort unique float64 asarray allclose maximum clip isclose round all any nan inf cumsum sort meshgrid outer var argmin array_equal einsum power int64 float32 zeros_like ones_like diff tile repeat isnan expand_dims median percentile reshape transpose histogram empty matmul bincount searchsorted column_stack",
  "numpy.linalg": "norm inv solve svd eig eigh det matrix_rank pinv qr lstsq cholesky eigvals matrix_power",
  "numpy.random":
    "default_rng seed randn rand randint normal choice uniform shuffle permutation random binomial Generator",
  pandas:
    "DataFrame read_csv Series concat to_datetime merge date_range get_dummies cut qcut isna read_parquet read_excel read_json read_sql Timestamp to_numeric pivot_table crosstab Timedelta MultiIndex Categorical melt set_option",
  matplotlib: "pyplot cm colors animation patches ticker gridspec",
  "matplotlib.pyplot":
    "plot subplots figure show title xlabel ylabel legend scatter imshow hist bar savefig grid subplot tight_layout xlim ylim axis colorbar xticks yticks close style cm text axhline axvline fill_between contourf contour suptitle semilogy loglog errorbar boxplot pie barh annotate gca gcf",
  seaborn:
    "heatmap set_theme scatterplot lineplot histplot barplot boxplot pairplot countplot kdeplot regplot violinplot set_style",
  scipy: "stats optimize linalg signal sparse integrate interpolate special spatial fft",
  "scipy.stats": "norm ttest_ind pearsonr linregress spearmanr chi2 chi2_contingency t uniform binom poisson bootstrap",
  "scipy.optimize": "minimize curve_fit linprog root brentq fsolve least_squares linear_sum_assignment",
  sklearn: "datasets linear_model model_selection metrics preprocessing ensemble tree svm neighbors cluster pipeline",
  "sklearn.model_selection":
    "train_test_split cross_val_score GridSearchCV KFold StratifiedKFold RandomizedSearchCV cross_validate learning_curve",
  "sklearn.metrics":
    "accuracy_score confusion_matrix classification_report mean_squared_error f1_score roc_auc_score r2_score precision_score recall_score mean_absolute_error ConfusionMatrixDisplay roc_curve log_loss",
  "sklearn.linear_model": "LinearRegression LogisticRegression Ridge Lasso SGDClassifier SGDRegressor ElasticNet",
  "sklearn.preprocessing": "StandardScaler OneHotEncoder MinMaxScaler LabelEncoder PolynomialFeatures",
  "sklearn.ensemble":
    "RandomForestClassifier RandomForestRegressor GradientBoostingClassifier GradientBoostingRegressor HistGradientBoostingClassifier HistGradientBoostingRegressor",
  "sklearn.feature_extraction.text": "TfidfVectorizer CountVectorizer",
  "sklearn.datasets":
    "load_iris load_digits make_classification make_blobs make_moons fetch_california_housing load_breast_cancer make_regression",
  "sklearn.cluster": "KMeans DBSCAN AgglomerativeClustering",
  "sklearn.decomposition": "PCA TruncatedSVD NMF",
  "sklearn.tree": "DecisionTreeClassifier DecisionTreeRegressor plot_tree",
  "sklearn.svm": "SVC SVR LinearSVC",
  "sklearn.neighbors": "KNeighborsClassifier KNeighborsRegressor NearestNeighbors",
  "sklearn.pipeline": "Pipeline make_pipeline",
  transformers:
    "AutoTokenizer AutoModelForCausalLM AutoModel pipeline Trainer TrainingArguments AutoConfig AutoModelForSequenceClassification GPT2LMHeadModel",
  cv2: "imread imshow cvtColor resize imwrite waitKey destroyAllWindows VideoCapture COLOR_BGR2GRAY COLOR_BGR2RGB GaussianBlur Canny threshold rectangle circle line putText findContours drawContours flip rotate addWeighted warpAffine getRotationMatrix2D inRange bitwise_and dilate erode morphologyEx FONT_HERSHEY_SIMPLEX THRESH_BINARY THRESH_OTSU INTER_AREA IMREAD_GRAYSCALE medianBlur Sobel matchTemplate dnn split merge normalize calcHist",
  PIL: "Image ImageDraw ImageFont ImageFilter ImageOps ImageEnhance",
  "PIL.Image": "open fromarray new Image merge blend composite Resampling frombytes",
  requests: "get post Session put delete head patch request codes exceptions Response RequestException",
  "jax.numpy":
    "array zeros arange ones mean linspace dot sum exp sqrt eye linalg max argmax concatenate abs where log ndarray sin cos pi std min stack float32 einsum matmul reshape square tanh maximum clip argsort isnan inf",
  sympy:
    "symbols Symbol solve diff integrate simplify expand factor limit sin cos exp log pi sqrt oo Matrix Eq Rational lambdify series summation latex pprint Function dsolve I S",
  einops: "rearrange repeat reduce einsum pack unpack",
  pytest: "raises fixture mark approx param skip fail main warns importorskip xfail MonkeyPatch CaptureFixture",
  hypothesis: "given settings strategies assume example note HealthCheck Phase find",
  "hypothesis.strategies":
    "integers lists floats text booleans tuples sampled_from composite one_of data dictionaries just builds sets none binary permutations characters",
  "plotly.express":
    "scatter line bar histogram box imshow pie density_heatmap scatter_3d violin area choropleth sunburst treemap scatter_matrix data colors",
  flask:
    "Flask request jsonify render_template redirect url_for session Blueprint abort Response current_app flash g make_response",
  fastapi:
    "FastAPI HTTPException Depends APIRouter Request Response Query Path Body File UploadFile Form Header WebSocket BackgroundTasks status",
  yaml: "safe_load safe_dump dump load YAMLError safe_load_all",
  "safetensors.torch": "save_file load_file safe_open load save load_model save_model",
  "statsmodels.api":
    "OLS add_constant Logit GLM WLS families stats tsa qqplot datasets GLS Poisson MixedLM Probit RLM graphics",
  "statsmodels.formula.api": "ols logit glm wls mixedlm probit poisson",
  typing:
    "Any Callable Literal NamedTuple Protocol TypeVar Optional Union Iterator Iterable TypedDict Generic Self TYPE_CHECKING IO ClassVar Final cast overload",
  "collections.abc":
    "Iterable Iterator Callable Sequence Mapping Generator MutableMapping Hashable Sized Collection Container Iterable Reversible Set MutableSequence Awaitable Coroutine AsyncIterator",
  types: "SimpleNamespace ModuleType MappingProxyType TracebackType FrameType FunctionType MethodType",
  io: "StringIO BytesIO TextIOWrapper",
  fractions: "Fraction",
  decimal: "Decimal getcontext localcontext ROUND_HALF_UP ROUND_HALF_EVEN",
  bisect: "bisect_left bisect_right insort bisect insort_left insort_right",
  copy: "deepcopy copy",
  tempfile: "TemporaryDirectory NamedTemporaryFile mkdtemp TemporaryFile gettempdir mkstemp",
  shutil: "rmtree copyfile copy2 copytree which move",
  textwrap: "dedent indent fill shorten wrap",
  inspect: "signature getsource isclass isfunction Parameter",
  traceback: "print_exc format_exc",
  warnings: "warn catch_warnings simplefilter filterwarnings",
  argparse: "ArgumentParser Namespace",
  logging: "getLogger basicConfig StreamHandler FileHandler",
  csv: "DictReader DictWriter reader writer QUOTE_MINIMAL",
  sqlite3: "connect Row IntegrityError OperationalError",
  socket: "socket AF_INET SOCK_STREAM create_connection create_server",
  multiprocessing: "Process Pool cpu_count Queue Manager",
  "multiprocessing.shared_memory": "SharedMemory",
  queue: "Queue Empty PriorityQueue SimpleQueue LifoQueue Full",
  uuid: "uuid4 UUID uuid5",
  hashlib: "sha256 md5 sha1 blake2b",
  base64: "b64encode b64decode urlsafe_b64encode",
  secrets: "token_hex token_urlsafe",
  weakref: "WeakKeyDictionary WeakValueDictionary WeakSet",
  unittest: "TestCase main mock",
  "unittest.mock": "MagicMock Mock patch AsyncMock",
  "urllib.parse": "urlparse urlencode urljoin urlsplit parse_qs parse_qsl quote unquote",
  "urllib.request": "urlopen urlretrieve Request",
  "urllib.error": "HTTPError URLError",
  "http.server": "BaseHTTPRequestHandler HTTPServer ThreadingHTTPServer SimpleHTTPRequestHandler",
  "scipy.sparse": "csr_matrix coo_matrix csc_matrix lil_matrix hstack vstack",
  "scipy.special": "expit logsumexp softmax",
  dataclasses: "dataclass field asdict replace",
  pathlib: "Path",
  abc: "ABC abstractmethod",
  enum: "Enum IntEnum auto StrEnum",
  contextlib: "contextmanager suppress redirect_stdout",
  "concurrent.futures": "ThreadPoolExecutor ProcessPoolExecutor as_completed Future",
  os: "path environ listdir makedirs getcwd getenv remove walk mkdir system cpu_count getpid rename sep stat scandir chdir",
  "os.path": "join exists dirname basename isfile isdir abspath splitext getsize expanduser",
  sys: "argv exit stdin path stdout stderr version maxsize getsizeof executable modules setrecursionlimit platform",
  math: "sqrt pi exp log sin cos floor ceil inf pow log2 gcd factorial comb isclose tan atan2 prod e hypot isnan fabs log10 radians dist",
  random: "randint random choice shuffle seed sample uniform choices gauss randrange Random",
  itertools:
    "product combinations permutations chain islice count zip_longest accumulate groupby cycle repeat pairwise",
  functools: "lru_cache partial wraps reduce cache cached_property cmp_to_key singledispatch total_ordering",
  collections: "defaultdict Counter deque OrderedDict namedtuple abc ChainMap",
  json: "loads dumps load dump JSONDecodeError",
  re: "compile sub search findall match split fullmatch finditer escape IGNORECASE MULTILINE",
  time: "time perf_counter sleep strftime monotonic perf_counter_ns process_time localtime",
  datetime: "datetime timedelta date timezone time",
  asyncio: "run sleep gather create_task Queue Lock Semaphore Event wait_for TaskGroup to_thread get_running_loop",
  subprocess: "run PIPE Popen check_output CalledProcessError DEVNULL",
  heapq: "heappush heappop heapify nlargest nsmallest heapreplace",
  threading: "Thread Lock Event Condition Semaphore current_thread Barrier local",
  operator: "itemgetter attrgetter add mul",
  string: "ascii_lowercase ascii_uppercase ascii_letters digits punctuation Template",
};

/** Of things: whoever has the first name is of this kind. The last is for all others. */
const things: [mark: string, names: string][] = [
  [
    "resize_token_embeddings", // a model of transformers
    "generate config device eval to parameters train save_pretrained dtype forward from_pretrained get_input_embeddings num_parameters state_dict generation_config",
  ],
  [
    "convert_ids_to_tokens", // its tokenizer
    "encode decode apply_chat_template batch_decode tokenize vocab_size eos_token_id eos_token pad_token pad_token_id bos_token_id convert_ids_to_tokens convert_tokens_to_ids get_vocab add_special_tokens save_pretrained padding_side",
  ],
  [
    "raise_for_status", // an answer from the web
    "json status_code text content headers ok raise_for_status url cookies encoding iter_content iter_lines history elapsed reason request close",
  ],
  [
    "update_layout", // a figure of plotly
    "update_layout show add_trace update_traces update_xaxes update_yaxes write_html write_image add_hline add_vline add_annotation data layout add_scatter add_bar to_html",
  ],
  [
    "get_json", // what somebody asks a server of Flask
    "args form json method files headers cookies get_json path url values data endpoint remote_addr is_json user_agent host",
  ],
  [
    "getextrema", // a picture
    "show size resize save convert crop mode rotate copy thumbnail paste getpixel putpixel transpose split filter point histogram format load width height getbbox tobytes close",
  ],
  [
    "unsqueeze", // a tensor
    "shape size view reshape mean sum dtype device item to max min unsqueeze squeeze T transpose permute backward grad detach clone numpy tolist float long argmax flatten std expand softmax norm masked_fill contiguous requires_grad requires_grad_ numel dim ndim abs exp log sqrt sigmoid relu clamp cpu cuda matmul pow eq any all repeat topk split chunk var int bool",
  ],
  [
    "iterrows", // a data frame
    "head shape columns loc iloc groupby describe info sort_values dropna fillna isna drop merge apply index dtypes values mean sum plot rename reset_index set_index to_csv to_numpy query copy tail value_counts pivot_table sample corr agg assign astype max min median std duplicated drop_duplicates nunique iterrows itertuples melt",
  ],
  [
    "to_frame", // a series
    "mean sum value_counts unique max min str values apply map isin isna fillna dropna astype to_numpy plot head sort_values index dt loc iloc median std describe nunique count cumsum rolling shift diff between tolist name dtype shape quantile idxmax round",
  ],
  ["ngroup", "mean sum agg count size apply transform max min first filter median std groups get_group"],
  [
    "argpartition", // an array
    "shape reshape mean sum max min dtype astype T tolist copy ndim size flatten argmax argmin std ravel transpose dot sort cumsum any all item round clip argsort nonzero var repeat fill strides nbytes tobytes",
  ],
  [
    "load_state_dict", // a module of a network, or its optimizer
    "forward parameters train eval step zero_grad to state_dict load_state_dict named_parameters param_groups apply modules children training requires_grad_ register_buffer cuda float named_modules",
  ],
  [
    "set_xlabel", // axes
    "plot scatter bar hist set_title set_xlabel set_ylabel legend imshow set_xlim set_ylim grid axis annotate text fill_between axhline axvline errorbar contour contourf set_xticks set_yticks set_xticklabels twinx boxplot barh semilogy set_aspect loglog",
  ],
  [
    "add_subplot",
    "savefig tight_layout colorbar suptitle add_subplot show set_size_inches axes subplots_adjust legend",
  ],
  [
    "get_params", // an estimator
    "fit predict transform fit_transform score predict_proba coef_ intercept_ feature_importances_ classes_ set_params get_params decision_function",
  ],
  [
    "standard_normal", // a generator of random numbers
    "normal integers random choice uniform permutation shuffle standard_normal randint randn rand binomial poisson exponential",
  ],
  [
    "is_symlink", // a path
    "name exists read_text write_text parent stem suffix mkdir glob iterdir resolve is_file is_dir open joinpath rglob unlink parts with_suffix relative_to read_bytes write_bytes parents stat absolute as_posix",
  ],
  [
    "casefold", // text
    "split join strip format replace startswith endswith lower upper find count encode splitlines isdigit isalpha rstrip lstrip title index zfill capitalize removeprefix removesuffix partition isalnum rsplit ljust rjust center",
  ],
  ["popitem", "items keys values get pop update setdefault copy clear most_common elements move_to_end"],
  ["popleft", "append popleft appendleft pop extend rotate clear maxlen extendleft"],
  [
    "symmetric_difference",
    "add remove discard union intersection difference update issubset pop issuperset clear copy",
  ],
  ["insert", "append extend pop sort insert remove index reverse count copy clear"],
  ["readline", "read write readlines readline close seek flush writelines tell name buffer"],
  ["groupdict", "group groups start end span groupdict string"],
  [
    "add_argument",
    "add_argument parse_args add_subparsers add_mutually_exclusive_group add_argument_group set_defaults",
  ],
  [
    "",
    "append shape items sum mean get name read write close run start fit predict parameters index count value values data keys add update copy join plot size text path id wait result submit put acquire release set state forward backward step group",
  ],
];
const ranks = (names: string) => new Map(names.split(" ").map((n, i) => [n, i]));
const ofModules = new Map(Object.entries(modules).map(([m, names]) => [m, ranks(names)]));
/** Which place a name has among those that people take from a module, if they do. */
export const place = (module: string, name: string) => ofModules.get(module)?.get(name);
const ofThings = things.map(([mark, names]) => [mark, ranks(names)] as const);
const anything = ofThings.at(-1)![1];

/** How likely each name of a list is, 0 being the likeliest. Of a module, or of whatever has these members. `use`: how much the
 *  documentation of its package uses a name. That orders what is not in order here, whatever package it is. */
export function popular(
  module: string | undefined,
  names: Iterable<string>,
  use: (name: string) => number = () => 0,
): Map<string, number> {
  const has = new Set(names);
  const known = module !== undefined ? ofModules.get(module) : ofThings.find(([mark]) => mark && has.has(mark))?.[1];
  const out = new Map(known);
  const rest = [...has].filter((n) => !out.has(n) && n[0] !== "_").map((n) => [n, use(n)] as const);
  for (const [n, k] of rest.sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))) if (k) out.set(n, out.size);
  if (module === undefined && !known) for (const n of anything.keys()) if (!out.has(n)) out.set(n, out.size);
  return out;
}
/** The members of some thing in the order in which people want them. */
export function usualFirst<T>(all: T[], name: (one: T) => string): T[] {
  const at = popular(undefined, all.map(name));
  return all.toSorted((a, b) => (at.get(name(a)) ?? 999) - (at.get(name(b)) ?? 999));
}
