import pytest

from _load import load_solution

mod = load_solution(__file__)
parse, moving = mod.parse, mod.moving

DIGEST = "sha256:" + "0123456789abcdef" * 4


def parts(reference):
    got = parse(reference)
    assert set(got) == {"registry", "name", "tag", "digest"}
    return got["registry"], got["name"], got["tag"], got["digest"]


def test_a_bare_name_is_filled_in():
    assert parts("python") == ("docker.io", "library/python", "latest", None)


def test_a_name_with_a_tag():
    assert parts("python:3.12-slim") == (
        "docker.io",
        "library/python",
        "3.12-slim",
        None,
    )
    assert parts("team/app:1.4") == ("docker.io", "team/app", "1.4", None)


def test_a_port_is_not_a_tag():
    assert parts("localhost:5000/app") == ("localhost:5000", "app", "latest", None)
    assert parts("registry:80/team/app:2") == ("registry:80", "team/app", "2", None)


def test_which_first_part_is_a_registry():
    assert parts("ghcr.io/team/sub/app:v1") == ("ghcr.io", "team/sub/app", "v1", None)
    assert parts("localhost/app") == ("localhost", "app", "latest", None)
    assert parts("my-team/app") == ("docker.io", "my-team/app", "latest", None)


def test_a_dot_in_the_tag_makes_no_registry():
    assert parts("team/app:1.4.2") == ("docker.io", "team/app", "1.4.2", None)
    assert parts("nginx:1.27") == ("docker.io", "library/nginx", "1.27", None)


def test_the_folder_library_only_on_docker_io():
    assert (
        parts("docker.io/python") == parts("python")
        and parts("quay.io/python")[1] == "python"
    )
    assert parts("docker.io/library/python") == parts("python")


def test_a_digest_with_and_without_a_tag():
    assert parts("python@" + DIGEST) == ("docker.io", "library/python", None, DIGEST)
    assert parts("localhost:5000/team/app:1.4@" + DIGEST) == (
        "localhost:5000",
        "team/app",
        "1.4",
        DIGEST,
    )


def test_a_digest_that_is_none_is_an_error():
    for wrong in (
        "sha256:abc",
        DIGEST + "0",
        DIGEST.upper(),
        "md5:" + "0" * 64,
        "",
        DIGEST[:-1] + "g",
        DIGEST + "\n",
    ):
        with pytest.raises(ValueError):
            parse("python@" + wrong)


def test_only_a_digest_holds_an_image_in_place():
    names = ["redis", "python:3.12@" + DIGEST, "ghcr.io/a/b:sha256", "app@" + DIGEST]
    assert moving(names) == ["redis", "ghcr.io/a/b:sha256"] and moving([]) == []
