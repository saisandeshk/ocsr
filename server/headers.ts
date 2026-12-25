// The headers that programs in C and C++ include: what each is for, and, of libraries that a machine may lack, in which package of
// Debian and Ubuntu they are, what a program is linked with, and where they are described. Run, the editor and the desk's own copies
// (libs.ts) all look here, so that what one of them has got the others know.

export type Library = {
  /** What a program includes first of it. */ main: string;
  /** Which headers are its own, by how they begin. */ own: RegExp;
  package: string;
  links: string[];
  name: string;
  what: string;
  url: string;
  /** Only for C++. */ plus: boolean;
};
const forCpp =
  /pp$|^(Eigen|armadillo|absl|SFML|gtest|gmock|catch2|doctest|fmt|spdlog|nlohmann|benchmark|yaml-cpp|tbb|criterion)/;
const table: [main: string, own: RegExp, pack: string, links: string, name: string, what: string, url: string][] = [
  ["readline/readline.h", /^readline\//, "libreadline-dev", "-lreadline", "Readline", "asks for a line of text, with editing and a history", "https://tiswww.case.edu/php/chet/readline/readline.html"],
  ["ncurses.h", /^(n?curses|panel|menu|form|term)\.h$|^ncursesw?\//, "libncurses-dev", "-lncurses", "ncurses", "draws in the terminal and reads single keys", "https://invisible-island.net/ncurses/man/ncurses.3x.html"],
  ["openssl/ssl.h", /^openssl\//, "libssl-dev", "-lssl -lcrypto", "OpenSSL", "encrypts, signs and hashes, and speaks TLS", "https://docs.openssl.org/master/"],
  ["curl/curl.h", /^curl\//, "libcurl4-openssl-dev", "-lcurl", "libcurl", "fetches and sends over HTTP and other protocols", "https://curl.se/libcurl/c/"],
  ["sqlite3.h", /^sqlite3(ext)?\.h$/, "libsqlite3-dev", "-lsqlite3", "SQLite", "a database in one file", "https://www.sqlite.org/c3ref/intro.html"],
  ["zlib.h", /^(zlib|zconf)\.h$/, "zlib1g-dev", "-lz", "zlib", "makes data smaller, as gzip does", "https://zlib.net/manual.html"],
  ["bzlib.h", /^bzlib\.h$/, "libbz2-dev", "-lbz2", "bzip2", "makes data smaller", "https://sourceware.org/bzip2/manual/manual.html"],
  ["lzma.h", /^lzma(\/|\.h$)/, "liblzma-dev", "-llzma", "liblzma", "makes data smaller, as xz does", "https://tukaani.org/xz/"],
  ["zstd.h", /^zstd(_errors)?\.h$/, "libzstd-dev", "-lzstd", "Zstandard", "makes data smaller, and fast", "https://facebook.github.io/zstd/doc/api_manual_latest.html"],
  ["lz4.h", /^lz4(hc|frame)?\.h$/, "liblz4-dev", "-llz4", "LZ4", "makes data smaller, very fast", "https://github.com/lz4/lz4"],
  ["gmp.h", /^gmp(xx)?\.h$/, "libgmp-dev", "-lgmp", "GMP", "numbers of any size", "https://gmplib.org/manual/"],
  ["mpfr.h", /^mpfr\.h$/, "libmpfr-dev", "-lmpfr -lgmp", "MPFR", "floating-point numbers of any precision", "https://www.mpfr.org/mpfr-current/mpfr.html"],
  ["gsl/gsl_math.h", /^gsl\/gsl_/, "libgsl-dev", "-lgsl -lgslcblas", "GSL", "GNU's collection of numerical methods", "https://www.gnu.org/software/gsl/doc/html/"],
  ["fftw3.h", /^fftw3\.h$/, "libfftw3-dev", "-lfftw3", "FFTW", "Fourier transforms", "https://www.fftw.org/fftw3_doc/"],
  ["cblas.h", /^(cblas|lapacke)\.h$/, "libopenblas-dev", "-lopenblas", "OpenBLAS", "fast vectors and matrices", "https://www.openblas.net/"],
  ["CL/cl.h", /^CL\//, "ocl-icd-opencl-dev", "-lOpenCL", "OpenCL", "computes on graphics cards", "https://registry.khronos.org/OpenCL/sdk/3.0/docs/man/html/"],
  ["mpi.h", /^mpi\.h$/, "libopenmpi-dev", "-lmpi", "Open MPI", "one program on many machines", "https://docs.open-mpi.org/"],
  ["SDL2/SDL.h", /^SDL2\/SDL(?!_(image|ttf|mixer|net)\b)/, "libsdl2-dev", "-lSDL2", "SDL2", "windows, pictures, sound and keys, for games", "https://wiki.libsdl.org/SDL2/CategoryAPI"],
  ["SDL2/SDL_image.h", /^SDL2\/SDL_image\.h$/, "libsdl2-image-dev", "-lSDL2_image -lSDL2", "SDL_image", "loads pictures for SDL2", "https://wiki.libsdl.org/SDL2_image/"],
  ["SDL2/SDL_ttf.h", /^SDL2\/SDL_ttf\.h$/, "libsdl2-ttf-dev", "-lSDL2_ttf -lSDL2", "SDL_ttf", "writes text with SDL2", "https://wiki.libsdl.org/SDL2_ttf/"],
  ["SDL2/SDL_mixer.h", /^SDL2\/SDL_mixer\.h$/, "libsdl2-mixer-dev", "-lSDL2_mixer -lSDL2", "SDL_mixer", "plays sounds with SDL2", "https://wiki.libsdl.org/SDL2_mixer/"],
  ["SFML/Graphics.hpp", /^SFML\//, "libsfml-dev", "-lsfml-graphics -lsfml-window -lsfml-audio -lsfml-network -lsfml-system", "SFML", "windows, pictures and sound, for games", "https://www.sfml-dev.org/documentation/"],
  ["allegro5/allegro.h", /^allegro5\//, "liballegro5-dev", "-lallegro", "Allegro", "windows, pictures and sound, for games", "https://liballeg.org/a5docs/trunk/"],
  ["GLFW/glfw3.h", /^GLFW\//, "libglfw3-dev", "-lglfw", "GLFW", "a window for OpenGL", "https://www.glfw.org/docs/latest/"],
  ["GL/glew.h", /^GL\/glew\.h$/, "libglew-dev", "-lGLEW -lGL", "GLEW", "the newer parts of OpenGL", "https://glew.sourceforge.net/basic.html"],
  ["GL/glut.h", /^GL\/(free)?glut/, "freeglut3-dev", "-lglut -lGLU -lGL", "GLUT", "a window for OpenGL", "https://freeglut.sourceforge.net/docs/api.php"],
  ["GL/glu.h", /^GL\/glu\.h$/, "libglu1-mesa-dev", "-lGLU -lGL", "GLU", "helpers for OpenGL", "https://registry.khronos.org/OpenGL-Refpages/gl2.1/"],
  ["GL/gl.h", /^GL\/gl/, "libgl-dev", "-lGL", "OpenGL", "draws with the graphics card", "https://registry.khronos.org/OpenGL-Refpages/gl4/"],
  ["glm/glm.hpp", /^glm\//, "libglm-dev", "", "GLM", "vectors and matrices for graphics", "https://glm.g-truc.net/"],
  ["X11/Xlib.h", /^X11\//, "libx11-dev", "-lX11", "Xlib", "windows on X11", "https://www.x.org/releases/current/doc/libX11/libX11/libX11.html"],
  ["png.h", /^png(conf)?\.h$/, "libpng-dev", "-lpng", "libpng", "reads and writes PNG pictures", "http://www.libpng.org/pub/png/libpng-manual.txt"],
  ["jpeglib.h", /^(jpeglib|turbojpeg)\.h$/, "libjpeg-dev", "-ljpeg", "libjpeg", "reads and writes JPEG pictures", "https://libjpeg-turbo.org/Documentation/Documentation"],
  ["portaudio.h", /^portaudio\.h$/, "portaudio19-dev", "-lportaudio", "PortAudio", "records and plays sound", "https://files.portaudio.com/docs/v19-doxydocs/"],
  ["pcap/pcap.h", /^pcap(\/|\.h$)/, "libpcap0.8-dev", "-lpcap", "libpcap", "looks at what goes over the network", "https://www.tcpdump.org/manpages/pcap.3pcap.html"],
  ["uv.h", /^uv(\/|\.h$)/, "libuv1-dev", "-luv", "libuv", "waits for many things at once, as Node does", "https://docs.libuv.org/"],
  ["event2/event.h", /^event2\//, "libevent-dev", "-levent", "libevent", "waits for many things at once", "https://libevent.org/doc/"],
  ["liburing.h", /^liburing(\/|\.h$)/, "liburing-dev", "-luring", "liburing", "reads and writes without waiting, with io_uring", "https://man7.org/linux/man-pages/man7/io_uring.7.html"],
  ["zmq.h", /^zmq\.h$/, "libzmq3-dev", "-lzmq", "ZeroMQ", "messages between programs", "https://libzmq.readthedocs.io/"],
  ["microhttpd.h", /^microhttpd\.h$/, "libmicrohttpd-dev", "-lmicrohttpd", "libmicrohttpd", "a web server in a program", "https://www.gnu.org/software/libmicrohttpd/manual/"],
  ["sodium.h", /^sodium(\/|\.h$)/, "libsodium-dev", "-lsodium", "libsodium", "encrypts, signs and hashes", "https://doc.libsodium.org/"],
  ["seccomp.h", /^seccomp\.h$/, "libseccomp-dev", "-lseccomp", "libseccomp", "says which system calls a program may make", "https://man7.org/linux/man-pages/man3/seccomp_init.3.html"],
  ["sys/capability.h", /^sys\/capability\.h$/, "libcap-dev", "-lcap", "libcap", "what a program may do of what root may", "https://man7.org/linux/man-pages/man3/libcap.3.html"],
  ["fuse3/fuse.h", /^fuse3\//, "libfuse3-dev", "-lfuse3", "FUSE", "a file system that is a program", "https://libfuse.github.io/doxygen/"],
  ["uuid/uuid.h", /^uuid\//, "uuid-dev", "-luuid", "libuuid", "names that nobody else has", "https://man7.org/linux/man-pages/man3/uuid.3.html"],
  ["ffi.h", /^ffi\.h$/, "libffi-dev", "-lffi", "libffi", "calls functions that are known only while it runs", "https://sourceware.org/libffi/"],
  ["libxml/parser.h", /^libxml\//, "libxml2-dev", "-lxml2", "libxml2", "reads XML and HTML", "https://gnome.pages.gitlab.gnome.org/libxml2/html/"],
  ["glib.h", /^glib(\.h$|\/)/, "libglib2.0-dev", "-lglib-2.0", "GLib", "lists, tables, texts and much more for C", "https://docs.gtk.org/glib/"],
  ["cjson/cJSON.h", /^cjson\//, "libcjson-dev", "-lcjson", "cJSON", "reads and writes JSON", "https://github.com/DaveGamble/cJSON"],
  ["jansson.h", /^jansson\.h$/, "libjansson-dev", "-ljansson", "Jansson", "reads and writes JSON", "https://jansson.readthedocs.io/"],
  ["libpq-fe.h", /^libpq-fe\.h$/, "libpq-dev", "-lpq", "libpq", "talks to PostgreSQL", "https://www.postgresql.org/docs/current/libpq.html"],
  ["mysql/mysql.h", /^mysql\//, "default-libmysqlclient-dev", "-lmysqlclient", "MySQL's client", "talks to MySQL", "https://dev.mysql.com/doc/c-api/en/"],
  ["check.h", /^check\.h$/, "check", "-lcheck -lsubunit -lrt", "Check", "tests for C", "https://libcheck.github.io/check/doc/check_html/"],
  ["cmocka.h", /^cmocka\.h$/, "libcmocka-dev", "-lcmocka", "cmocka", "tests for C", "https://api.cmocka.org/"],
  ["CUnit/CUnit.h", /^CUnit\//, "libcunit1-dev", "-lcunit", "CUnit", "tests for C", "https://cunit.sourceforge.net/doc/"],
  ["criterion/criterion.h", /^criterion\//, "libcriterion-dev", "-lcriterion", "Criterion", "tests for C", "https://criterion.readthedocs.io/"],
  ["gmock/gmock.h", /^gmock\//, "libgmock-dev", "-lgmock_main -lgmock -lgtest", "GoogleMock", "stand-ins for tests", "https://google.github.io/googletest/gmock_for_dummies.html"],
  ["gtest/gtest.h", /^gtest\//, "libgtest-dev", "-lgtest_main -lgtest", "GoogleTest", "tests for C++", "https://google.github.io/googletest/"],
  ["catch2/catch_all.hpp", /^catch2\//, "catch2", "-lCatch2Main -lCatch2", "Catch2", "tests for C++", "https://github.com/catchorg/Catch2/tree/devel/docs"],
  ["doctest/doctest.h", /^doctest\//, "doctest-dev", "", "doctest", "tests for C++", "https://github.com/doctest/doctest/tree/master/doc/markdown"],
  ["benchmark/benchmark.h", /^benchmark\//, "libbenchmark-dev", "-lbenchmark", "Google Benchmark", "measures how long small pieces of code take", "https://google.github.io/benchmark/user_guide.html"],
  ["fmt/core.h", /^fmt\//, "libfmt-dev", "-lfmt", "{fmt}", "puts values into text, as std::format does", "https://fmt.dev/latest/api/"],
  ["spdlog/spdlog.h", /^spdlog\//, "libspdlog-dev", "-lspdlog -lfmt", "spdlog", "writes logs", "https://github.com/gabime/spdlog/wiki"],
  ["nlohmann/json.hpp", /^nlohmann\//, "nlohmann-json3-dev", "", "nlohmann's JSON", "reads and writes JSON", "https://json.nlohmann.me/api/basic_json/"],
  ["yaml-cpp/yaml.h", /^yaml-cpp\//, "libyaml-cpp-dev", "-lyaml-cpp", "yaml-cpp", "reads and writes YAML", "https://github.com/jbeder/yaml-cpp/wiki"],
  ["Eigen/Dense", /^Eigen\//, "libeigen3-dev", "", "Eigen", "vectors, matrices and linear algebra", "https://libeigen.gitlab.io/eigen/docs-nightly/"],
  ["armadillo", /^armadillo$/, "libarmadillo-dev", "-larmadillo", "Armadillo", "vectors, matrices and linear algebra", "https://arma.sourceforge.net/docs.html"],
  ["opencv2/opencv.hpp", /^opencv2\//, "libopencv-dev", "-lopencv_core -lopencv_imgproc -lopencv_imgcodecs -lopencv_highgui -lopencv_videoio", "OpenCV", "works on pictures and video", "https://docs.opencv.org/4.x/"],
  ["tbb/tbb.h", /^(tbb|oneapi)\//, "libtbb-dev", "-ltbb", "oneTBB", "loops and tasks on all cores", "https://oneapi-src.github.io/oneTBB/"],
  ["absl/strings/str_cat.h", /^absl\//, "libabsl-dev", "", "Abseil", "Google's additions to C++", "https://abseil.io/docs/cpp/"],
  ["CLI/CLI.hpp", /^CLI\//, "libcli11-dev", "", "CLI11", "reads the options of a command", "https://cliutils.github.io/CLI11/book/"],
  ["cxxopts.hpp", /^cxxopts\.hpp$/, "libcxxopts-dev", "", "cxxopts", "reads the options of a command", "https://github.com/jarro2783/cxxopts"],
  ["range/v3/all.hpp", /^range\/v3\//, "librange-v3-dev", "", "range-v3", "ranges, more than the standard has", "https://ericniebler.github.io/range-v3/"],
  ...["filesystem", "program_options", "thread", "serialization", "json", "url", "timer", "locale", "log", "iostreams"].map((part): any => [
    `boost/${part}.hpp`, new RegExp(`^boost/${part}(/|\\.hpp$)`), `libboost-${part.replace("_", "-")}-dev`, `-lboost_${part}`, `Boost.${part[0].toUpperCase()}${part.slice(1)}`, "a part of Boost", `https://www.boost.org/doc/libs/latest/libs/${part}/`]),
  ["boost/asio.hpp", /^boost\/(asio|beast)(\/|\.hpp$)/, "libboost-dev", "", "Boost.Asio", "waits for many things at once: network, timers, files", "https://www.boost.org/doc/libs/latest/doc/html/boost_asio.html"],
  ["boost/version.hpp", /^boost\//, "libboost-dev", "", "Boost", "a collection of libraries for C++", "https://www.boost.org/doc/libs/latest/"],
]; // prettier-ignore
export const libraries: Library[] = table.map(([main, own, pack, links, name, what, url]) => ({
  main,
  own,
  package: pack,
  links: links ? links.split(" ") : [],
  name,
  what,
  url,
  plus: forCpp.test(main),
}));
export const libraryOf = (header: string) => libraries.find((l) => l.own.test(header));
/** The headers that C++ has from C. There <string.h> is called <cstring>. */
export const inherited =
  /^c(assert|complex|ctype|errno|fenv|float|inttypes|iso646|limits|locale|math|setjmp|signal|stdalign|stdarg|stdbool|stddef|stdint|stdio|stdlib|string|tgmath|time|uchar|wchar|wctype)$/;
/** The header to write for one in which something was found: some libraries are only included whole, and C has its own names for what
 *  C++ calls <cstring>. */
export const proper = (h: string, plain = false) =>
  plain && inherited.test(h)
    ? h.slice(1) + ".h"
    : /^(curl\/|glib\/|SDL2\/SDL_(?!image|ttf|mixer|net)|Eigen\/src\/|nlohmann\/json_fwd|fmt\/base)/.test(h)
      ? libraryOf(h)!.main
      : h;

/** Names that only a library has, and which of its headers a program includes for them. In C++ that is its namespace. */
const names: [RegExp, string][] = [
  [/^(curl_|CURL)/, "curl/curl.h"],
  [/^(sqlite3?(_|$)|fts5_|Fts5[A-Z])/, "sqlite3.h"],
  [/^(initscr|endwin|getch|mvprintw|printw|noecho|cbreak|keypad|curs_set|start_color|init_pair|stdscr|newwin)$/, "ncurses.h"],
  [/^readline$/, "readline/readline.h"],
  [/^add_history$/, "readline/history.h"],
  [/^(z_stream|zlibVersion|crc32|adler32|compress2|uncompress|(de|in)flate(Init2?|End)?|gz(open|read|write|close|gets|puts|printf))$/, "zlib.h"],
  [/^(SSL|TLS)_/, "openssl/ssl.h"],
  [/^EVP_/, "openssl/evp.h"],
  [/^ERR_/, "openssl/err.h"],
  [/^RAND_/, "openssl/rand.h"],
  [/^BIO_/, "openssl/bio.h"],
  [/^BN_/, "openssl/bn.h"],
  [/^SHA(1|224|256|384|512)(_|$)/, "openssl/sha.h"],
  [/^mp[zqf]_/, "gmp.h"],
  [/^mpfr_/, "mpfr.h"],
  [/^fftw_/, "fftw3.h"],
  [/^cblas_/, "cblas.h"],
  [/^MPI_/, "mpi.h"],
  [/^omp_/, "omp.h"],
  [/^ZSTD_/, "zstd.h"],
  [/^LZ4_/, "lz4.h"],
  [/^SDL_/, "SDL2/SDL.h"],
  [/^(glfw|GLFW)/, "GLFW/glfw3.h"],
  [/^glut[A-Z]/, "GL/glut.h"],
  [/^(gl[A-Z]|GL_)/, "GL/gl.h"],
  [/^png_/, "png.h"],
  [/^uv_/, "uv.h"],
  [/^io_uring_/, "liburing.h"],
  [/^cJSON/, "cjson/cJSON.h"],
  [/^json_(t|object|array|string|integer|dumps|loads|decref)$/, "jansson.h"],
  [/^(PQ[a-z]|PG(conn|result)$)/, "libpq-fe.h"],
  [/^(g_[a-z]|G(List|SList|HashTable|String|Array|PtrArray|Error)$)/, "glib.h"],
  [/^uuid_(t|generate|unparse)$/, "uuid/uuid.h"],
  [/^zmq_/, "zmq.h"],
  [/^fmt$/, "fmt/core.h"],
  [/^nlohmann$/, "nlohmann/json.hpp"],
  [/^Eigen$/, "Eigen/Dense"],
  [/^spdlog$/, "spdlog/spdlog.h"],
  [/^cv$/, "opencv2/opencv.hpp"],
  [/^arma$/, "armadillo"],
  [/^YAML$/, "yaml-cpp/yaml.h"],
  [/^glm$/, "glm/glm.hpp"],
  [/^cxxopts$/, "cxxopts.hpp"],
  [/^(TEST_CASE|REQUIRE|CHECK)$/, "catch2/catch_all.hpp"],
  [/^(testing|TEST|TEST_F|EXPECT_\w+|ASSERT_\w+)$/, "gtest/gtest.h"],
]; // prettier-ignore
export const libraryWith = (name: string) => names.find(([r]) => r.test(name))?.[1];
/** The headers of a library that a program may include: `add_history` is not in readline's first. */
export const headersOf = (l: Library) => [
  ...new Set([l.main, ...names.map(([, h]) => h).filter((h) => l.own.test(h))]),
];

/** Headers that other systems have, and what does here what people want from them. */
export const elsewhere: Record<string, [system: string, instead: string]> = {
  "conio.h": ["Windows and Turbo C", "Here ncurses.h reads single keys and draws in the terminal."],
  "graphics.h": ["Turbo C", "Here SDL2/SDL.h draws."],
  "dos.h": ["Turbo C", "Here unistd.h has sleep and usleep."],
  "windows.h": ["Windows", "Here unistd.h has sleep, and pthread.h threads."],
  "io.h": ["Windows", "Here unistd.h has read, write and close."],
  "direct.h": ["Windows", "Here sys/stat.h has mkdir, and unistd.h chdir."],
  "process.h": ["Windows", "Here unistd.h has fork and exec, and pthread.h threads."],
  "tchar.h": ["Windows", "Here text is char, with wchar.h for wide characters."],
  "winsock.h": ["Windows", "Here sys/socket.h and arpa/inet.h have connections."],
  "winsock2.h": ["Windows", "Here sys/socket.h and arpa/inet.h have connections."],
  "ws2tcpip.h": ["Windows", "Here netdb.h and arpa/inet.h have addresses."],
};

/** What comes with every compiler, in a few words. First C's own, then what Linux and other systems like it add, then C++. */
const words = (text: string) =>
  Object.fromEntries(
    text
      .trim()
      .split("\n")
      .map((l) => l.trim().split(/ — /) as [string, string]),
  );
export const inC = words(`
  assert.h — stops the program where something is not so
  complex.h — complex numbers
  ctype.h — asks what a character is: letter, digit, space
  errno.h — why a call has failed
  fenv.h — how floating-point numbers are rounded
  float.h — how large and how exact floating-point numbers are
  inttypes.h — prints and reads integers of a fixed size
  limits.h — the largest and the smallest value of each type
  locale.h — how numbers and dates are written in a country
  math.h — roots, powers, sines and rounding
  setjmp.h — jumps out of several functions at once
  signal.h — what happens when a program is interrupted
  stdalign.h — where in memory something may stand
  stdarg.h — functions with any number of arguments
  stdatomic.h — values that several threads change
  stdbit.h — counts and finds bits
  stdbool.h — bool, true and false
  stddef.h — size_t, NULL and offsetof
  stdint.h — integers of a fixed size, as int32_t
  stdio.h — prints, reads, and works with files
  stdlib.h — memory, numbers from text, random numbers, sorting, exit
  stdnoreturn.h — functions that never come back
  string.h — copies, compares and searches text and memory
  tgmath.h — mathematics for any kind of number
  threads.h — threads, as C itself has them
  time.h — dates, clocks and waiting
  uchar.h — characters of Unicode
  wchar.h — text in wide characters
  wctype.h — asks what a wide character is
`);
export const inUnix = words(`
  aio.h — reads and writes without waiting
  arpa/inet.h — internet addresses from text, and back
  dirent.h — lists what is in a folder
  dlfcn.h — loads a library while the program runs
  fcntl.h — opens files, and says how
  fnmatch.h — names that fit a pattern
  getopt.h — reads the options of a command
  glob.h — files that fit a pattern
  grp.h — groups of users
  ifaddrs.h — the network addresses of this machine
  libgen.h — the folder and the name in a path
  mqueue.h — queues of messages between programs
  net/if.h — network interfaces
  netdb.h — addresses of names on the internet
  netinet/in.h — addresses for the internet
  netinet/tcp.h — settings of TCP
  poll.h — waits for one of several files
  pthread.h — threads, locks and conditions
  pwd.h — who a user is
  regex.h — regular expressions
  sched.h — how the processor is shared
  semaphore.h — counts who may go on
  spawn.h — starts another program
  strings.h — compares text whatever its case
  sys/epoll.h — waits for one of many connections
  sys/inotify.h — hears when files change
  sys/ioctl.h — settings of a device
  sys/ipc.h — keys for memory and queues that programs share
  sys/mman.h — files as memory, and memory that is shared
  sys/ptrace.h — looks into another program, as a debugger does
  sys/random.h — random numbers from the system
  sys/resource.h — how much a program may use, and has used
  sys/select.h — waits for one of several files
  sys/sem.h — counts who may go on, between programs
  sys/shm.h — memory that programs share
  sys/socket.h — connections between programs and machines
  sys/stat.h — what a file is, how large, and whose
  sys/statvfs.h — how full a disk is
  sys/syscall.h — the numbers of the system calls
  sys/time.h — the time in microseconds
  sys/types.h — pid_t, off_t and other types of the system
  sys/uio.h — reads into several places at once
  sys/un.h — connections on the same machine
  sys/utsname.h — the name of the system
  sys/wait.h — waits for a child to end
  syslog.h — writes into the log of the system
  termios.h — how the terminal behaves
  ucontext.h — changes between places in a program
  unistd.h — fork, exec, read, write, sleep and other calls of the system
  utime.h — when a file was changed
`);
export const inCpp = words(`
  algorithm — sorts, searches, counts and copies
  any — one value of any type
  array — an array whose size is fixed
  atomic — values that several threads change
  barrier — lets threads wait for each other, again and again
  bit — counts, turns and reads bits
  bitset — a fixed number of bits
  cassert — stops the program where something is not so
  cctype — asks what a character is: letter, digit, space
  cerrno — why a call has failed
  cfloat — how large and how exact floating-point numbers are
  charconv — numbers from text and back, fast
  chrono — clocks, times and dates
  climits — the largest and the smallest value of each type
  cmath — roots, powers, sines and rounding
  codecvt — changes how characters are written
  compare — what <=> gives
  complex — complex numbers
  concepts — what a type has to be able to do
  condition_variable — lets a thread wait until something is so
  coroutine — functions that pause and go on
  csignal — what happens when a program is interrupted
  cstdarg — functions with any number of arguments
  cstddef — size_t, byte and offsetof
  cstdint — integers of a fixed size, as int32_t
  cstdio — printf, scanf and the files of C
  cstdlib — exit, abs, and what else C has of this kind
  cstring — copies and compares memory and the text of C
  ctime — dates and clocks of C
  deque — a list that grows at both ends
  exception — what all exceptions have in common
  execution — runs algorithms on several cores
  expected — a value, or why there is none
  filesystem — paths, files and folders
  flat_map — a map in two sorted arrays
  flat_set — a set in a sorted array
  format — puts values into text
  forward_list — a list that leads one way
  fstream — reads and writes files
  functional — functions as values, and what compares and hashes
  future — results that come later
  generator — a function that gives one value after the other
  initializer_list — values in braces
  iomanip — width, digits and base of what is printed
  ios — what all streams have in common
  iosfwd — names of the streams, and nothing else
  iostream — cout, cin and cerr
  istream — what is read from
  iterator — goes through what holds values
  latch — lets threads wait for each other once
  limits — the largest and the smallest value of each type
  list — a list in which one can insert anywhere
  locale — how numbers and dates are written in a country
  map — finds a value by its key, in order
  mdspan — sees an array as a table
  memory — unique_ptr, shared_ptr and other owners of memory
  memory_resource — says where containers get their memory
  mutex — locks
  new — how memory is asked for
  numbers — pi, e and others
  numeric — sums, products, gcd and iota
  optional — a value, or none
  ostream — what is written to
  print — prints, with the pattern of std::format
  queue — first in, first out; and the largest first
  random — random numbers
  ranges — algorithms and views that are put one after the other
  ratio — fractions that the compiler reduces
  regex — regular expressions
  scoped_allocator — passes on where memory comes from
  semaphore — counts who may go on
  set — values in order, each once
  shared_mutex — many may read, or one may write
  source_location — where in the source something stands
  span — looks at a row of values without owning them
  sstream — reads from text and writes into it
  stack — last in, first out
  stacktrace — by which calls the program came here
  stdexcept — runtime_error, out_of_range and others
  stop_token — asks a thread to stop
  streambuf — how streams keep what they have
  string — text that grows
  string_view — looks at text without owning it
  syncstream — several threads print, line by line
  system_error — errors of the system as exceptions
  thread — threads
  tuple — several values of different types
  type_traits — asks what a type is
  typeindex — types as keys
  typeinfo — which type something has while it runs
  unordered_map — finds a value by its key, fast
  unordered_set — values, each once, found fast
  utility — pair, move, swap and forward
  valarray — arithmetic with whole arrays
  variant — a value of one of several types
  vector — an array that grows
  version — which parts of the standard are there
`);
/** Whether every compiler here has it. */
export const comesWith = (name: string) => !!(inCpp[name] ?? inC[name] ?? inUnix[name]);
/** Headers that POSIX does not have, with the page that says most about them. */
const onLinux: Record<string, string> = {
  "getopt.h": "3/getopt.3",
  "ifaddrs.h": "3/getifaddrs.3",
  "sys/epoll.h": "7/epoll.7",
  "sys/inotify.h": "7/inotify.7",
  "sys/ioctl.h": "2/ioctl.2",
  "sys/ptrace.h": "2/ptrace.2",
  "sys/random.h": "2/getrandom.2",
  "sys/syscall.h": "2/syscall.2",
  "ucontext.h": "3/getcontext.3",
};
/** What most programs begin with. */
export const often = {
  c: "stdio.h stdlib.h string.h math.h ctype.h stdbool.h stdint.h time.h unistd.h pthread.h errno.h assert.h limits.h".split(" "),
  cpp: "iostream vector string algorithm map unordered_map memory cmath utility numeric functional fstream sstream set queue thread chrono format".split(" "),
}; // prettier-ignore
/** The page of a header that comes with the compiler. */
export function headerPage(name: string): string | undefined {
  if (inCpp[name]) return `https://en.cppreference.com/w/cpp/header/${name}`;
  if (inC[name]) return `https://en.cppreference.com/w/c/header/${name.replace(/\.h$/, "")}`;
  if (inUnix[name])
    return `https://man7.org/linux/man-pages/man${onLinux[name] ?? `0/${name.replaceAll("/", "_")}.0p`}.html`;
}
/** A header in a few words, whoever it comes from. */
export const about = (name: string): { what: string; url?: string } | undefined => {
  const own = inCpp[name] ?? inC[name] ?? inUnix[name];
  if (own) return { what: own, url: headerPage(name) };
  const l = libraryOf(name);
  return l && { what: `${l.name}: ${l.what}`, url: l.url };
};
