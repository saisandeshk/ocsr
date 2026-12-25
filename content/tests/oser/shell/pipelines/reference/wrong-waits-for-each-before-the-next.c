#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

struct shell {
    bool done;   /* set by exit */
    bool traces; /* started with -t */
};

static void cannot(const char *what, const char *why)
{
    fprintf(stderr, "msh: %s: %s\n", what, why);
}

/* ── From a line to commands ─────────────────────────────────────────────── */

#define BLANKS " \t\n"
#define OPERATORS "<>|&"
#define MOST_WORDS 128
#define MOST_COMMANDS 64

struct token {
    enum { WORD, OPERATOR, END } kind;
    union {
        char *word;  /* WORD */
        char symbol; /* OPERATOR */
    };
};

struct command {
    char *words[MOST_WORDS + 1]; /* NULL after the last */
    int count;
    char *input, *output; /* NULL when there is none */
};

struct pipeline {
    struct command commands[MOST_COMMANDS];
    int count;
    char *text; /* what the words point into */
};

/* The token at *at, which moves behind it. A word is copied to *room, which moves too. */
static struct token next(const char **at, char **room)
{
    struct token t = { .kind = END };
    const char *s = *at + strspn(*at, BLANKS);
    if (*s && strchr(OPERATORS, *s)) {
        t.kind = OPERATOR;
        t.symbol = *s++;
    } else if (*s) {
        size_t length = strcspn(s, BLANKS OPERATORS);
        t.kind = WORD;
        t.word = memcpy(*room, s, length);
        t.word[length] = '\0';
        *room += length + 1;
        s += length;
    }
    *at = s;
    return t;
}

/* Fills in the pipeline, whose text the caller frees. Returns NULL, or what is wrong with the line. */
static const char *parse(const char *line, struct pipeline *p)
{
    memset(p, 0, sizeof *p);
    char *room = p->text = malloc(2 * strlen(line) + 1);
    if (!room)
        return strerror(errno);
    struct token t = next(&line, &room);
    if (t.kind == END)
        return NULL;
    struct command *c = &p->commands[p->count++];
    for (;; t = next(&line, &room)) {
        if (t.kind == WORD) {
            if (c->count == MOST_WORDS)
                return "too many words";
            c->words[c->count++] = t.word;
        } else if (t.kind == OPERATOR && (t.symbol == '<' || t.symbol == '>')) {
            struct token file = next(&line, &room);
            if (file.kind != WORD)
                return "a redirection needs a file name";
            *(t.symbol == '<' ? &c->input : &c->output) = file.word;
        } else {
            if (c->count == 0)
                return "a command is missing";
            if (t.kind == END)
                return NULL;
            if (t.symbol == '&')
                return "there are no background jobs yet";
            if (p->count == MOST_COMMANDS)
                return "too many commands";
            c = &p->commands[p->count++];
        }
    }
}

/* ── Descriptors ─────────────────────────────────────────────────────────── */

/* Makes a descriptor known under another number, and only under that one. -1 stands for nothing to do. */
static bool place(int fd, int to)
{
    if (fd < 0 || fd == to)
        return true;
    bool ok = dup2(fd, to) >= 0;
    close(fd);
    return ok;
}

/* Opens the files of a command as its input and output. */
static bool redirect(const struct command *c)
{
    int fd;
    if (c->input && ((fd = open(c->input, O_RDONLY | O_CLOEXEC)) < 0 || !place(fd, STDIN_FILENO))) {
        cannot(c->input, strerror(errno));
        return false;
    }
    if (c->output && ((fd = open(c->output, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0666)) < 0 || !place(fd, STDOUT_FILENO))) {
        cannot(c->output, strerror(errno));
        return false;
    }
    return true;
}

/* ── Built-ins, which run in the shell itself ────────────────────────────── */

typedef void builtin(struct shell *shell, char **words);

static void run_cd(struct shell *shell, char **words)
{
    (void)shell;
    if (chdir(words[1]) < 0)
        cannot(words[1], strerror(errno));
}

static void run_pwd(struct shell *shell, char **words)
{
    (void)shell;
    char *here = getcwd(NULL, 0);
    if (here)
        puts(here);
    else
        cannot(words[0], strerror(errno));
    free(here);
}

static void run_set(struct shell *shell, char **words)
{
    (void)shell;
    if (setenv(words[1], words[2], 1) < 0)
        cannot(words[1], strerror(errno));
}

static void run_get(struct shell *shell, char **words)
{
    (void)shell;
    const char *value = getenv(words[1]);
    if (value)
        puts(value);
    else
        cannot(words[1], "not set");
}

static void run_exit(struct shell *shell, char **words)
{
    (void)words;
    shell->done = true;
}

static const struct entry {
    const char *name;
    int count; /* of words, with the name */
    builtin *run;
} table[] = {
    { "cd", 2, run_cd }, { "pwd", 1, run_pwd }, { "set", 3, run_set }, { "get", 2, run_get }, { "exit", 1, run_exit },
};

static const struct entry *find_builtin(const char *name)
{
    for (size_t i = 0; i < sizeof table / sizeof *table; i++)
        if (strcmp(table[i].name, name) == 0)
            return &table[i];
    return NULL;
}

static void run_builtin(struct shell *shell, const struct entry *b, struct command *c)
{
    if (c->count != b->count) {
        cannot(b->name, "wrong number of arguments");
        return;
    }
    int input = fcntl(STDIN_FILENO, F_DUPFD_CLOEXEC, 10), output = fcntl(STDOUT_FILENO, F_DUPFD_CLOEXEC, 10);
    if (redirect(c))
        b->run(shell, c->words);
    fflush(stdout); /* what is buffered belongs to the file */
    place(input, STDIN_FILENO);
    place(output, STDOUT_FILENO);
}

/* ── Programs, which run in children ─────────────────────────────────────── */

/* The child: takes its ends of the pipes, then its files, then the program. */
static void become(struct command *c, int input, int output)
{
    if (!place(input, STDIN_FILENO) || !place(output, STDOUT_FILENO) || !redirect(c))
        _exit(1);
    execvp(c->words[0], c->words);
    cannot(c->words[0], strerror(errno));
    _exit(127);
}

static void run_programs(const struct shell *shell, struct pipeline *p)
{
    int input = -1, started = 0; /* input: the reading end of the pipe before this command */
    for (int i = 0; i < p->count; i++) {
        int ends[2] = { -1, -1 };
        if (i + 1 < p->count && pipe2(ends, O_CLOEXEC) < 0) {
            cannot("pipe", strerror(errno));
            break;
        }
        pid_t pid = fork();
        if (pid == 0)
            become(&p->commands[i], input, ends[1]);
        if (pid < 0)
            cannot("fork", strerror(errno));
        else
            started++;
        if (pid > 0 && shell->traces)
            fprintf(stderr, "%d %s reads %d writes %d\n", (int)pid, p->commands[i].words[0], input, ends[1]);
        /* The child has its copies. One left open here would keep a reader or a writer waiting for ever. */
        if (input >= 0)
            close(input);
        if (ends[1] >= 0)
            close(ends[1]);
        input = ends[0];
        if (pid > 0 && waitpid(pid, NULL, 0) == pid)
            started--;
    }
    if (input >= 0)
        close(input);
    while (started > 0)
        if (wait(NULL) > 0)
            started--;
        else if (errno != EINTR)
            break;
}

static void run_line(struct shell *shell, const char *line)
{
    static struct pipeline p;
    const char *wrong = parse(line, &p);
    if (wrong) {
        cannot("this line does nothing", wrong);
    } else if (p.count > 0) {
        const struct entry *b = p.count == 1 ? find_builtin(p.commands[0].words[0]) : NULL;
        if (b)
            run_builtin(shell, b, &p.commands[0]);
        else
            run_programs(shell, &p);
    }
    free(p.text);
}

int main(int argc, char **argv)
{
    struct shell shell = { .traces = argc > 1 && strcmp(argv[1], "-t") == 0 };
    char *line = NULL;
    size_t room = 0;
    while (!shell.done) {
        if (isatty(STDIN_FILENO))
            fputs("msh$ ", stderr);
        if (getline(&line, &room, stdin) < 0)
            break;
        run_line(&shell, line);
    }
    free(line);
    return 0;
}
