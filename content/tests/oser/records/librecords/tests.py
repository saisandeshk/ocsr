import os
import subprocess
from pathlib import Path

import pytest

FOLDER = Path(os.environ["SOURCE"]).parent
SIX = b"\0\2Hi\0\0"


def compiled(folder, compiler, *args):
    """Compiles in a folder of its own. A failure says what the compiler said."""
    r = subprocess.run([*compiler.split(), "-I", FOLDER, *map(str, args)], cwd=folder, capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr[:1500], pytrace=False)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """records and firsthex, each linked with librecords.a and hex.o."""
    to = tmp_path_factory.mktemp("built")
    for name in ("librecords.h", "records.cpp", "firsthex.cpp", "hex.h", "hex.c"):
        if not (FOLDER / name).exists():
            pytest.fail(f"There is no {name} beside librecords.cpp.", pytrace=False)
    compiled(to, "g++ -std=c++20", "-c", FOLDER / "librecords.cpp")
    compiled(to, "gcc -std=c17", "-c", FOLDER / "hex.c")
    subprocess.run(["ar", "rcs", "librecords.a", "librecords.o"], cwd=to, check=True)
    for name in ("records", "firsthex"):
        compiled(to, "g++ -std=c++20", "-o", name, FOLDER / f"{name}.cpp", "librecords.a", "hex.o")
    return to


@pytest.fixture
def client(built, tmp_path):
    """Runs a client with these bytes, from a file and from memory. Both have to do the same."""

    def run(name, data):
        (tmp_path / "bytes").write_bytes(data)
        file, memory = (
            subprocess.run([built / name, kind, "bytes"], cwd=tmp_path, capture_output=True, text=True, timeout=10)
            for kind in ("file", "memory")
        )
        assert (file.stdout, file.returncode) == (memory.stdout, memory.returncode)
        assert ("offset" in file.stderr) == ("offset" in memory.stderr)
        return file

    return run


def test_records_prints_the_lengths(client):
    r = client("records", SIX)
    assert (r.stdout, r.returncode) == ("2 records: 2 0\n", 0)


def test_records_of_an_empty_file(client):
    r = client("records", b"")
    assert (r.stdout.rstrip(), r.returncode) == ("0 records:", 0)


def test_firsthex_prints_the_first_payload(client):
    assert client("firsthex", SIX).stdout == "48 69\n"
    assert client("firsthex", b"\0\4\0\x0f\xf0\xff\0\1x").stdout == "00 0f f0 ff\n"


def test_firsthex_with_the_longest_payload(client):
    assert client("firsthex", b"\x10\0" + bytes(4096)).stdout == " ".join(["00"] * 4096) + "\n"


def test_firsthex_without_records(client):
    r = client("firsthex", b"")
    assert (r.stdout.strip(), r.returncode) == ("", 0)


def test_a_truncated_last_record_reports_its_offset(client):
    r = client("records", SIX + b"\0\5cut")
    assert r.stdout == "2 records: 2 0\n"
    assert "offset 6" in r.stderr
    assert r.returncode == 1


def test_nothing_of_a_truncated_payload_is_printed(client):
    r = client("firsthex", b"\0\5cut")
    assert r.stdout == ""
    assert "offset 0" in r.stderr
    assert r.returncode == 1


@pytest.mark.parametrize("name", ["records", "firsthex"])
def test_a_file_that_is_missing(built, tmp_path, name):
    for kind in ("file", "memory"):
        r = subprocess.run([built / name, kind, "none"], cwd=tmp_path, capture_output=True, text=True, timeout=10)
        assert (r.stdout, r.returncode) == ("", 1)
        assert r.stderr != ""


def test_two_files_of_one_program_include_the_header(built, tmp_path):
    (tmp_path / "one.cpp").write_text('#include "librecords.h"\n#include "librecords.h"\nint more();\nint main() { source_reader r(std::make_unique<memory_source>(std::span<const std::byte>())); return more(); }\n')
    (tmp_path / "two.cpp").write_text('#include "librecords.h"\nint more() { source_reader r(std::make_unique<memory_source>(std::span<const std::byte>())); return std::holds_alternative<clean_end>(r.next()) ? 0 : 1; }\n')
    compiled(tmp_path, "g++ -std=c++20", "-o", "both", "one.cpp", "two.cpp", built / "librecords.a")
    assert subprocess.run([tmp_path / "both"], timeout=10).returncode == 0


FORMATTER = r"""
#include "hex.h"
#include <stdio.h>
#include <string.h>
int main(void)
{
    unsigned char bytes[] = { 0x48, 0x69, 0xff };
    char to[16];
    memset(to, '#', sizeof to);
    printf("%d ", format_hex(bytes, 3, to, 9));
    printf("%s %c|", to, to[9]);
    printf("%d ", format_hex(bytes, 0, to, 1));
    printf("%s|", to);
    printf("%d ", format_hex(bytes, 3, to, 8));
    printf("%d", format_hex(bytes, 1, to, 0));
    return 0;
}
"""


@pytest.mark.parametrize("language", ["C", "C++"])
def test_the_formatter_can_be_called_from(built, tmp_path, language):
    name, compiler = {"C": ("use.c", "gcc -std=c17"), "C++": ("use.cpp", "g++ -std=c++20")}[language]
    (tmp_path / name).write_text(FORMATTER)
    compiled(tmp_path, compiler, "-o", "use", name, built / "hex.o")
    assert subprocess.run([tmp_path / "use"], capture_output=True, text=True, timeout=10).stdout == "0 48 69 ff #|0 |-1 -1"
