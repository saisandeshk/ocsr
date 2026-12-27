import os
import stat

import pytest
from serving import fail, preload, run

TYPES = {stat.S_IFREG: "file", stat.S_IFDIR: "folder", stat.S_IFLNK: "link"}


@pytest.fixture
def tree(tmp_path):
    folder = tmp_path / "tree"
    folder.mkdir()
    yield folder
    for at, folders, _ in os.walk(folder):
        for name in folders:
            if not os.path.islink(path := os.path.join(at, name)):
                os.chmod(path, 0o700)  # so that it can be removed


def looks(tree, status=0, env=None):
    """The lines about entries as a dictionary from path to the rest, and the sets of names for one file."""
    r = run(tree.name, cwd=tree.parent, env={**os.environ, **(env or {})})
    if r.returncode != status:
        fail(f"The program should end with status {status}, but it ends with {r.returncode}. On standard error: {r.stderr.decode(errors='replace')[:300]!r}")
    entries, same = {}, []
    for line in os.fsdecode(r.stdout).splitlines():
        if line.startswith("same "):
            same.append(line.removeprefix("same ").split(" = "))
            continue
        about, path = line.split(" ", 4)[:4], line.split(" ", 4)[4:]
        if len(about) != 4 or not path or not all(n.isdigit() for n in about[1:]):
            fail(f"This line does not have the form TYPE SIZE LINKS INODE PATH: {line!r}")
        if path[0] in entries:
            fail(f"There are two lines for {path[0]}.")
        entries[path[0]] = tuple(about)
    return entries, sorted(sorted(names) for names in same)


def truth(tree):
    """The same, as the system tells it."""
    entries, names = {}, {}
    for at, folders, files in os.walk(tree):
        for name in folders + files:
            path = os.path.join(at, name)
            s = os.lstat(path)
            shown = os.path.relpath(path, tree.parent)
            entries[shown] = (TYPES.get(stat.S_IFMT(s.st_mode), "other"), str(s.st_size), str(s.st_nlink), str(s.st_ino))
            if stat.S_ISREG(s.st_mode):
                names.setdefault((s.st_dev, s.st_ino), []).append(shown)
    return entries, sorted(sorted(n) for n in names.values() if len(n) > 1)


def compare(tree, env=None):
    entries, same = looks(tree, env=env)
    want, want_same = truth(tree)
    if missing := sorted(want.keys() - entries.keys()):
        fail(f"There is no line for {short(missing[0])}." + (f" {len(missing)} entries are missing." if len(missing) > 1 else ""))
    if more := sorted(entries.keys() - want.keys()):
        fail(f"There is a line for {short(more[0])}, which should not be there.")
    for path, about in want.items():
        if entries[path] != about:
            fail(f"The line for {short(path)} should begin with {' '.join(about)}, but it begins with {' '.join(entries[path])}.")
    if same != want_same:
        fail(f"These names lead to the same files: {want_same}. But the program says: {same}.")


def short(path):
    return repr(path) if len(path) < 100 else f"{path[:40]!r}… with {len(path)} bytes"


def test_a_file_with_its_size(tree):
    (tree / "a").write_text("hello")
    compare(tree)


def test_an_empty_folder(tree):
    assert looks(tree) == ({}, [])


def test_files_folders_and_what_is_in_them(tree):
    (tree / "notes").mkdir()
    (tree / "notes" / "old").mkdir()
    (tree / "a").write_text("one")
    (tree / "notes" / "b").write_text("two and more")
    (tree / "notes" / "old" / "c").write_text("")
    compare(tree)


def test_two_names_for_one_file(tree):
    (tree / "notes").mkdir()
    (tree / "a").write_text("the same bytes")
    (tree / "notes" / "b").hardlink_to(tree / "a")
    compare(tree)


def test_equal_bytes_do_not_make_one_file(tree):
    (tree / "a").write_text("the same bytes")
    (tree / "b").write_text("the same bytes")
    compare(tree)


def test_after_one_name_is_removed_the_other_one_stands_alone(tree):
    (tree / "a").write_text("hello")
    (tree / "b").hardlink_to(tree / "a")
    compare(tree)
    (tree / "a").unlink()
    compare(tree)


def test_several_files_with_several_names(tree):
    for i in range(5):
        (tree / f"file{i}").write_text("x" * i)
        for j in range(i):
            (tree / f"also{i}{j}").hardlink_to(tree / f"file{i}")
    compare(tree)


def test_a_name_outside_of_the_tree_is_counted_but_not_named(tree):
    (tree / "a").write_text("hello")
    (tree.parent / "outside").hardlink_to(tree / "a")
    compare(tree)


def test_a_symbolic_link_is_told_as_itself(tree):
    (tree / "a").write_text("hello, this is longer than the link")
    (tree / "to-a").symlink_to("a")
    (tree / "to-nothing").symlink_to("no such file")
    compare(tree)


def test_symbolic_links_to_folders_are_not_followed(tree):
    (tree / "notes").mkdir()
    (tree / "notes" / "a").write_text("hello")
    (tree / "also").symlink_to("notes")
    (tree / "notes" / "round").symlink_to("..")
    compare(tree)


def test_names_that_begin_with_dots(tree):
    for name in (".hidden", "...", "..data", ".git"):
        (tree / name).mkdir()
        (tree / name / ".a").write_text("hello")
    compare(tree)


def test_names_with_spaces_and_other_letters(tree):
    for name in ("two words", " in front", "percent %s %n", "größe", "a=b"):
        (tree / name).write_text(name)
    os.link(tree / "two words", tree / "three words now")
    compare(tree)


def test_a_file_that_is_neither(tree):
    os.mkfifo(tree / "pipe")
    compare(tree)


def test_a_file_of_five_gigabytes(tree):
    with open(tree / "large", "wb") as f:
        f.truncate(5_000_000_000)  # it is a hole, and takes no space
    compare(tree)


def test_many_entries_in_one_folder(tree):
    for i in range(3000):
        (tree / f"entry {i}").touch()
    os.link(tree / "entry 7", tree / "the last one")
    compare(tree)


def test_a_long_path(tree):
    at = tree
    for _ in range(15):
        at = at / ("n" * 200)
        at.mkdir()
    (at / "a").write_text("hello")
    (at / "b").hardlink_to(at / "a")
    compare(tree)


# Some file systems do not say the type in the entry: then it is DT_UNKNOWN.
NO_TYPES = r"""
#include <dirent.h>
struct dirent *readdir(DIR *d) { REAL(readdir); struct dirent *e = real(d); if (e) e->d_type = DT_UNKNOWN; return e; }
struct dirent64 *readdir64(DIR *d) { REAL(readdir64); struct dirent64 *e = real(d); if (e) e->d_type = DT_UNKNOWN; return e; }
"""


def test_entries_that_do_not_say_their_type(tree):
    (tree / "notes").mkdir()
    (tree / "notes" / "a").write_text("hello")
    (tree / "b").symlink_to("notes")
    (tree / "c").hardlink_to(tree / "notes" / "a")
    compare(tree, preload("no-types", NO_TYPES))


# Two files with the same inode number, on two devices, as when another disk is mounted inside of the tree.
TWO_DISKS = r"""
#include <string.h>
#include <sys/stat.h>
static int twist(int r, const char *path, struct stat *s)
{
    const char *at = strstr(path, "on-disk-");
    if (r == 0 && at) { s->st_ino = 77; s->st_dev = at[8]; }
    return r;
}
int lstat(const char *path, struct stat *s) { REAL(lstat); return twist(real(path, s), path, s); }
int stat(const char *path, struct stat *s) { REAL(stat); return twist(real(path, s), path, s); }
int fstatat(int at, const char *path, struct stat *s, int flags) { REAL(fstatat); return twist(real(at, path, s, flags), path, s); }
int lstat64(const char *path, struct stat64 *s) { REAL(lstat64); return twist(real(path, s), path, (struct stat *)s); }
int stat64(const char *path, struct stat64 *s) { REAL(stat64); return twist(real(path, s), path, (struct stat *)s); }
int fstatat64(int at, const char *path, struct stat64 *s, int flags) { REAL(fstatat64); return twist(real(at, path, s, flags), path, (struct stat *)s); }
"""


def test_the_same_inode_number_on_two_devices_is_not_the_same_file(tree):
    (tree / "on-disk-1").write_text("hello")
    (tree / "on-disk-2").write_text("hello")
    (tree / "a").write_text("x")
    (tree / "b").hardlink_to(tree / "a")
    _, same = looks(tree, env=preload("two-disks", TWO_DISKS))
    if same != [["tree/a", "tree/b"]]:
        fail(f"Two files have the same inode number, but on two devices. Only tree/a and tree/b are one file. The program says: {same}")


def test_a_folder_that_cannot_be_read(tree):
    if os.geteuid() == 0:
        return  # root can read everything
    names = ("a", "m", "z")
    for name in names:
        (tree / name).mkdir()
        (tree / name / "file").write_text("hello")
    # The one that readdir names first: whoever gives up there misses all the others, whatever their order is.
    locked = next(os.scandir(tree)).name
    (tree / locked).chmod(0)
    entries, _ = looks(tree, status=1)
    want = {f"tree/{name}" for name in names} | {f"tree/{name}/file" for name in names if name != locked}
    if entries.keys() != want:
        fail(f"tree/{locked} cannot be read. There should still be lines for {sorted(want)}, but there are lines for {sorted(entries)}.")


def test_a_folder_that_is_not_there(tree):
    (tree / "a").touch()
    compare(tree)
    r = run("nothing", cwd=tree.parent)
    assert (r.returncode, r.stdout, r.stderr != b"") == (1, b"", True)
