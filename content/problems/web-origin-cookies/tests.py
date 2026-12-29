import pytest

from _load import load_solution

mod = load_solution(__file__)
origin, cookies_for, Cookie = mod.origin, mod.cookies_for, mod.Cookie


def goes(url, **about):
    """Whether one cookie, set by a.example, goes along to this address."""
    return cookies_for([Cookie("c", **{"host": "a.example", **about})], url) == ["c"]


def test_the_port_follows_from_the_scheme():
    assert origin("https://a.example/x") == ("https", "a.example", 443)
    assert origin("http://a.example") == ("http", "a.example", 80)


def test_a_port_that_is_named_counts():
    assert origin("https://a.example:8443/x") == ("https", "a.example", 8443)
    assert origin("http://a.example:80/") == origin("http://a.example/")
    assert origin("http://a.example:443") != origin("https://a.example")


def test_large_letters_make_no_other_host():
    assert origin("HTTPS://Shop.EXAMPLE/Cart") == ("https", "shop.example", 443)


def test_the_name_before_the_at_sign_is_not_the_host():
    assert origin("https://bank.example@b.example/") == ("https", "b.example", 443)
    assert origin("https://bank.example:443@b.example:8443/x")[1:] == (
        "b.example",
        8443,
    )
    assert not goes("https://a.example@b.example/")


def test_other_schemes_are_refused():
    for url in ("ftp://a.example/", "file:///etc/hosts", "a.example/x"):
        with pytest.raises(ValueError):
            origin(url)
        with pytest.raises(ValueError):
            cookies_for([], url)


def test_without_a_domain_only_the_same_host_gets_it():
    assert goes("http://a.example/")
    assert not goes("http://www.a.example/") and not goes("http://example/")
    assert goes("http://A.Example/", host="a.EXAMPLE")


def test_with_a_domain_the_hosts_below_get_it_too():
    for domain in ("a.example", ".a.example", "A.example"):
        assert goes("http://a.example/", domain=domain)
        assert goes("http://x.y.a.example/", domain=domain)
        assert not goes("http://example/", domain=domain)


def test_a_name_that_only_ends_alike_does_not_get_it():
    assert not goes("http://bada.example/", domain="a.example")
    assert not goes("http://bada.example/", domain=".a.example")
    assert not goes("http://a.example.b.example/", domain="a.example")


def test_a_number_address_has_nothing_above_it():
    assert not goes("http://10.0.0.1/", domain="0.0.1")
    assert goes("http://10.0.0.1/", domain="10.0.0.1")
    assert goes("http://10.0.0.1/", host="10.0.0.1")


def test_a_path_ends_at_a_slash():
    assert goes("http://a.example/shop", path="/shop")
    assert goes("http://a.example/shop/cart", path="/shop")
    assert not goes("http://a.example/shopping", path="/shop")
    assert not goes("http://a.example/Shop", path="/shop")
    assert not goes("http://a.example/", path="/shop")


def test_a_path_with_a_slash_at_its_end():
    assert goes("http://a.example/shop/cart", path="/shop/")
    assert goes("http://a.example/shop/", path="/shop/")
    assert not goes("http://a.example/shop", path="/shop/")


def test_what_follows_the_path_does_not_count():
    assert goes("http://a.example?next=/x") and goes("http://a.example#top")
    assert goes("http://a.example/shop?from=/blog", path="/shop")
    assert not goes("http://a.example/?/shop/", path="/shop")


def test_a_secure_cookie_needs_https_and_no_certain_port():
    assert goes("https://a.example/", secure=True)
    assert goes("https://a.example:8443/", secure=True)
    assert not goes("http://a.example/", secure=True)
    assert not goes("http://a.example:443/", secure=True)


def test_the_longest_path_comes_first():
    jar = [
        Cookie("one", "a.example"),
        Cookie("two", "a.example", path="/shop/cart"),
        Cookie("three", "b.example", path="/shop/cart"),
        Cookie("four", "a.example", path="/shop"),
        Cookie("five", "a.example"),
    ]
    url = "http://a.example/shop/cart"
    assert cookies_for(jar, url) == ["two", "four", "one", "five"]
