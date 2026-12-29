import json
from html.parser import HTMLParser
from urllib.parse import unquote

import pytest

from _load import load_solution

mod = load_solution(__file__)
place, escape, render = mod.place, mod.escape, mod.render

NASTY = '</script><b x="1">\'&amp; {{y}} \u2028é'


class Reader(HTMLParser):
    """Reads a page like a browser: its tags with their attributes, and its texts."""

    def __init__(self, page):
        super().__init__()
        self.tags, self.texts = [], []
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.texts.append(data)


def test_a_place_in_the_text():
    assert place("") == place("Hello ") == place("<p>Hello ") == "html"
    assert place('<p class="x">a</p>\n<br>') == "html"


def test_a_place_in_an_attribute():
    assert place('<p class="') == place('<p class="big ') == "html"
    assert place('<a href="/x" title="') == "html"
    assert place('<p\n  data-id="') == "html"


def test_the_beginning_of_an_address_and_a_later_part():
    for name in ("href", "src", "action", "HREF"):
        assert place(f'<a id="1" {name}="') == "url"
        assert place(f'<a {name}="/find?q=') == "part"
    # The part before may be a place itself.
    assert place('<a href="{{base}}/') == "part"


def test_a_place_in_a_script_and_after_it():
    assert place("<script>") == place("<SCRIPT>let a = ") == "script"
    assert place('<script type="module">if (1 < 2) f(') == "script"
    assert place("<script>f(1)</script><p>") == "html"
    assert place("<script>f(1)</script><script>") == "script"
    assert place('<script src="') == "url"


def test_places_where_nothing_helps_are_refused():
    for before in ("<a ", "<", '<a title="x" ', "<a title=", '<b title="a=" '):
        with pytest.raises(ValueError):
            place(before)
    for name in ("onclick", "onload", "OnClick", "style"):
        with pytest.raises(ValueError):
            place(f'<p {name}="')


def test_five_characters_are_escaped_in_the_text():
    assert escape("<a b=\"c\" d='e'>&amp;", "html") == (
        "&lt;a b=&quot;c&quot; d=&#x27;e&#x27;&gt;&amp;amp;"
    )
    assert escape(12, "html") == "12"


def test_addresses_with_a_known_scheme_stay():
    assert (
        escape("https://a.example/?a=1&b=2", "url") == "https://a.example/?a=1&amp;b=2"
    )
    for url in (
        "HTTP://a.example",
        "mailto:bo@a.example",
        "/a:b",
        "a/b:c",
        "?t=1:2",
        "#a:b",
        "",
    ):
        assert escape(url, "url") == url


def test_spaces_do_not_hide_a_known_scheme():
    for url in (" https://a.example", "ht\ntps://a.example", "\tmailto:bo@a.example"):
        assert escape(url, "url") == url


def test_addresses_with_another_scheme_are_blocked():
    for url in ("javascript:f()", "JavaScript:f()", "data:text/html,x", "x:", ":x"):
        assert escape(url, "url") == "#"
    for url in (" javascript:f()", "java\nscript:f()", "\x01javascript\t:f()"):
        assert escape(url, "url") == "#"


def test_a_part_of_an_address_cannot_leave_its_place():
    assert escape("a b&c=d/e?f#g", "part") == "a%20b%26c%3Dd%2Fe%3Ff%23g"
    assert escape("é-_.~", "part") == "%C3%A9-_.~"
    assert escape(7, "part") == "7"


def test_a_value_in_a_script_is_the_same_value():
    for value in (NASTY, 7, None, True, ["<", {"a": "&"}]):
        text = escape(value, "script")
        assert json.loads(text) == value and not set("<>&") & set(text)
    assert escape("<&>", "script") == '"\\u003c\\u0026\\u003e"'


def test_the_browser_reads_what_was_meant():
    page = render(
        '<p title="{{x}}">{{x}}</p><a href="/f?q={{x}}&p=1">z</a><a href="{{x}}">z</a>'
        "<script>f({{x}})</script><i>{{y}}</i>",
        {"x": NASTY, "y": "end"},
    )
    read = Reader(page)
    assert [t for t, _ in read.tags] == ["p", "a", "a", "script", "i"]
    assert read.tags[0][1] == {"title": NASTY}
    href = read.tags[1][1]["href"]
    assert href.endswith("&p=1") and unquote(href[5:-4]) == NASTY
    assert read.tags[2][1] == {"href": NASTY}
    assert "".join(read.texts).startswith(NASTY)
    assert json.loads(read.texts[-2][2:-1]) == NASTY and read.texts[-1] == "end"


def test_a_value_is_not_read_as_a_template():
    assert render("{{a}}{{b}}", {"a": "{{b}}", "b": "{{a}}"}) == "{{b}}{{a}}"
    # Nor does a value change what the next place is.
    assert render("{{a}}{{b}}", {"a": "<script>", "b": "x"}) == "&lt;script&gt;x"


def test_a_missing_name_raises_a_key_error():
    with pytest.raises(KeyError):
        render("<p>{{name}}</p>", {"Name": "Bo"})
    assert render("<p>no places</p>", {}) == "<p>no places</p>"
