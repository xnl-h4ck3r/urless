"""Which URLs are output, and that they are the same as the input."""

import time

import pytest


@pytest.mark.parametrize(
    "url",
    [
        "https://a.com",
        "https://a.com/x?token=YWJjZA==",
        "https://a.com/go?url=https://b.com/p?id=5&z=1",
        "https://a.com/x?id[]=1&id[]=2",
        "https://a.com/x?a=1#frag",
        "https://a.com/x?a&b=",
        "https://a.com/#/login",
        "https://a.com/login?next=/",
        "https://a.com/go?u=https://b.com/",
        "https://a.com/go?u=https://b.com/?c",
        "https://a.com/page;jsessionid=1",
        "https://a.com/app;v=2/list;admin=true?x=1",
        "https://a.com/{EMPTY}?x={EMPTY}",
        "https://a.com/c++/x",
        "https://user:pass@a.com:8443/x",
        "https://[::1]:8443/x",
        "a.com/x?y=1",
        "a.com:8080/admin",
        "localhost:3000",
        "/api/v1/users",
        "123/settings",
        "mailto:a@a.com",
        "file:///etc/hosts",
    ],
)
def test_urls_are_not_changed(runner, url):
    assert runner.urls([url]) == [url]


@pytest.mark.parametrize(
    "url, expected",
    [
        ("http://a.com:80/x", "http://a.com/x"),
        ("https://a.com:443/x", "https://a.com/x"),
        ("a.com:443/x", "a.com/x"),
        ("https://a.com/", "https://a.com"),
        ("https://a.com/x/", "https://a.com/x"),
        ("https://a.com/x/?a=1", "https://a.com/x?a=1"),
        ("https://a.com/x?utm_source=b&a=1&_=2#c", "https://a.com/x?a=1#c"),
        ("https://a.com/x?utm_source=b", "https://a.com/x"),
        ("https://a.com/x?utm_source", "https://a.com/x"),
    ],
)
def test_unwanted_parts_are_removed(runner, url, expected):
    assert runner.urls([url]) == [expected]


GUIDS = ["5d7db808-d531-4f28-a534-38e2cfaa3495", "0b1c2d3e-0000-1111-2222-333344445555"]


@pytest.mark.parametrize("ids", [("111", "222"), GUIDS, ("en", "fr"), ("U-1A", "U-2B")])
def test_one_id_for_each_domain(runner, ids):
    first, second = ids
    urls = [
        f"https://a.com/user/{first}/edit",
        f"https://a.com/user/{second}/edit",
        f"https://b.com/user/{second}/edit",
        f"https://b.com/user/{first}/edit",
        f"https://dev.a.com/user/{second}/edit",
        f"https://a.com/other/{second}",
    ]
    assert runner.urls(urls, "-lang", "-rcid", r"U-\d[A-Z]") == [
        urls[0],
        urls[5],
        urls[2],
        urls[4],
    ]


def test_ids_without_a_scheme(runner):
    urls = ["a.com/user/1", "a.com/user/2", "b.com/user/3", "b.com:81/user/4"]
    assert runner.urls(urls) == [urls[0], urls[2], urls[3]]


def test_urls_with_new_parameters_keep_their_own_id(runner):
    urls = [
        "https://a.com/user/111",
        "https://a.com/user/222?tab=a",
        "https://a.com/user/333?tab=b",
        "https://a.com/user/444?tab=a&admin=b",
        "https://a.com/user/555#top",
    ]
    assert runner.urls(urls) == [urls[1], urls[3], urls[4]]


def test_only_names_of_parameters_are_compared(runner):
    urls = ["https://a.com/x?a=1", "https://a.com/x?a=2", "https://a.com/x?a"]
    assert runner.urls(urls) == [urls[0], urls[2]]

    urls = [
        "https://a.com/x;jsessionid=A",
        "https://a.com/x;jsessionid=B",
        "https://a.com/x;v=1",
    ]
    assert runner.urls(urls) == [urls[0], urls[2]]


def test_custom_ids(runner):
    urls = [
        "https://target.com/blah/U-61723A/settings",
        "https://target.com/blah/U-63352B/settings",
        "https://target.com/blah/U-61351A/profile",
        "https://target.com/blah/U-61723A/settings",
        "https://target.com/blah/U-64135C/profile",
    ]
    expected = [urls[0], urls[2]]
    assert runner.urls(urls, "-rcid", "U-[0-9]{5}[A-Z]") == expected
    assert runner.urls(urls, "-rcid", "^U-[0-9]{5}[A-Z]$") == expected

    # All of the alternatives have to match the whole part of the path
    urls = [f"https://a.com/{part}/x" for part in ("U-1", "V-1", "U-1b", "bV-1")]
    assert runner.urls(urls, "-rcid", r"U-\d|V-\d") == [urls[0], urls[2], urls[3]]

    # A Custom ID can have more than 3 dashes
    url = "https://a.com/A-1-2-3-4/x"
    assert runner.urls([url], "-rcid", r"A(-\d){4}") == [url]
    assert runner.urls([url]) == []

    _, errors = runner.run("", "-rcid", "(")
    assert "Valid regex must be passed" in errors


def test_unwanted_content(runner):
    urls = [
        "https://a.com/how-to-hack-the-planet",
        "https://a.com/2019/06/post",
        "https://a.com/2021/12/",
        "https://a.com/blog/x",
        "https://a.com/style.CSS",
        "https://a.com/style.css;v=1",
    ]
    others = [
        "https://a.com/a-b-c-d",
        "https://a.com/2019/13/x",
        "https://a.com/1234/567/y",
    ]
    assert runner.urls(urls + others) == others
    assert runner.urls(urls[:1], "-khw") == urls[:1]
    assert runner.urls(urls[1:2], "-kym") == urls[1:2]

    # They are kept if they have a parameter, unless -dp is passed
    urls = [url.rstrip("/") + "?x=1" for url in urls]
    assert runner.urls(urls) == urls[:4]
    assert runner.urls(urls, "-dp") == []


def test_keep_slash(runner):
    urls = [
        "https://a.com/x",
        "https://a.com/x/",
        "https://a.com/y/?a=1",
        "https://a.com/y?a=1",
    ]
    assert runner.urls(urls) == [urls[0], urls[3]]
    assert runner.urls(urls, "-ks") == urls


def test_ignore_querystring(runner):
    urls = ["https://a.com/x/?a=1#b", "https://a.com/x#c", "https://a.com/x?d=2"]
    assert runner.urls(urls, "-iq") == ["https://a.com/x"]
    assert runner.urls(urls, "-iq", "-fnp") == ["https://a.com/x", "https://a.com/x#c"]


def test_fragment_not_param(runner):
    urls = [
        "https://a.com/x?a=1#top",
        "https://a.com/#/user/1",
        "https://a.com/#/user/2",
        "https://a.com/blog#top",
        "https://a.com/x.css#top",
    ]
    assert runner.urls(urls, "-fnp") == urls[:2]
    assert runner.urls(urls) == urls[:4]


def test_blank_lines_are_ignored(runner):
    assert runner.urls(["https://a.com/x", "", "  ", "https://a.com/y"]) == [
        "https://a.com/x",
        "https://a.com/y",
    ]


def test_invalid_urls_are_only_reported_if_verbose(runner):
    text = "https://a.com:port/x\nhttps://a.com/y\n"
    assert runner.run(text) == ("https://a.com/y\n", "")
    output, errors = runner.run(text, "-v")
    assert output == "https://a.com/y\n"
    assert "Value Error and was not included: https://a.com:port/x" in errors


def test_long_lists_are_not_slow(runner):
    ids = [f"https://a.com/page{n}x/{n}" for n in range(30000)]
    params = [f"https://a.com/x?param{n}=1" for n in range(30000)]
    start = time.perf_counter()
    assert runner.urls(ids + params) == ids + params
    assert time.perf_counter() - start < 5
