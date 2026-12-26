import concurrent.futures
import html
import importlib.util
import json
import os
import re
import urllib.error
import urllib.request

import pytest
from serving import Program, free_port

COUNTS = {"the": 9, "alice": 5, "cat": 4, "tea": 4, "a": 3, "b": 3, "c": 3, "d": 2, "e": 2, "f": 2, "g": 2, "don't": 1}


@pytest.fixture(scope="module")
def ask():
    """answer() of the reader's file, for this small book."""
    spec = importlib.util.spec_from_file_location("serve", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return lambda address: module.answer(address, dict(COUNTS))


def seen(page):
    """What a reader sees of a page: its text without the tags, from the form on."""
    return html.unescape(re.sub(r"<[^>]*>", " ", page.partition("</form>")[2]))


def place(page, word, count):
    """Where the page says how often this word occurs: the word, and its number as the next one."""
    found = re.search(rf"(?<!\w){re.escape(word)}(?!\w)\D*?(?<!\d){count}(?!\d)", seen(page), re.I)
    if not found:
        pytest.fail(
            f"The page does not say that {word} occurs {count} times. The number has to stand behind the word.",
            pytrace=False,
        )
    return found.start()


def test_the_page_lists_the_ten_most_frequent_words(ask):
    status, kind, page = ask("/")
    assert (status, kind) == (200, "text/html")
    places = [place(page, w, COUNTS[w]) for w in ("the", "alice", "cat", "tea")]
    assert places == sorted(places), "the most frequent word comes first, and cat before tea"
    assert not re.search(r"\bg\b|don't", seen(page)), "only ten words"


def test_a_question_is_answered_on_the_page(ask):
    status, kind, page = ask("/?word=tea")
    assert (status, kind) == (200, "text/html")
    assert place(page, "tea", 4) < place(page, "the", 9), "the answer stands above the list"
    assert "<form" in page, "the form is still there, for the next question"


def test_capitals_make_no_difference(ask):
    page = ask("/?word=ALICE")[2]
    assert place(page, "alice", 5) < place(page, "the", 9)


def test_a_word_that_is_not_in_the_book_occurs_0_times(ask):
    place(ask("/?word=dragon")[2], "dragon", 0)


def test_a_question_without_a_word_is_the_plain_page(ask):
    for address in ("/?word=", "/?other=1"):
        assert ask(address) == ask("/"), f"{address} asks for nothing"


def test_what_somebody_types_never_becomes_a_part_of_the_page(ask):
    page = ask("/?word=%3Cimg+src%3Dx%3E%26amp%3B")[2]
    assert "<img" not in page, "the tag that somebody typed has become a tag of the page"
    assert "&lt;img src=x&gt;&amp;amp;" in page, "what was typed is shown as it was typed: <img src=x>&amp;"


def test_a_program_gets_json(ask):
    status, kind, text = ask("/words/alice")
    assert (status, kind) == (200, "application/json")
    assert json.loads(text) == {"word": "alice", "count": 5}


def test_an_address_may_be_written_with_percent_signs(ask):
    assert json.loads(ask("/words/don%27t")[2]) == {"word": "don't", "count": 1}


def test_a_word_it_has_not_is_404(ask):
    status, kind, text = ask("/words/dragon%22s")
    assert (status, kind) == (404, "application/json")
    assert json.loads(text) == {"word": 'dragon"s', "count": 0}


def test_any_other_address_is_404(ask):
    assert [ask(a)[0] for a in ("/nothing", "/word", "/index.php?word=tea")] == [404, 404, 404]


def test_browsers_get_these_answers_many_at_once(tmp_path):
    (tmp_path / "small.txt").write_text("The cat saw Alice. Alice ran.\n")
    port = free_port()

    def get(address):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{address}", timeout=10) as r:
                return r.status, r.headers["Content-Type"].split(";")[0], r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.headers["Content-Type"].split(";")[0], e.read().decode()

    with Program("small.txt", port, cwd=tmp_path) as p:
        p.opens(port)
        with concurrent.futures.ThreadPoolExecutor(12) as many:
            said = list(many.map(get, ["/words/alice", "/words/dog", "/"] * 12))
    assert [s[:2] for s in said[:3]] == [(200, "application/json"), (404, "application/json"), (200, "text/html")]
    assert json.loads(said[0][2]) == {"word": "alice", "count": 2}
    assert said[:3] * 12 == said, "the same question gets the same answer"
