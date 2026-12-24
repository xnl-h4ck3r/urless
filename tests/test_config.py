"""Values from the config file, and the arguments that override them."""

import pytest

URLS = [
    "https://a.com/x",
    "https://a.com/en/y",
    "https://a.com/FR/y",
    "https://a.com/blog",
    "https://a.com/secret",
    "https://a.com/x.css",
    "https://a.com/z?_=1&q=1",
]
FILTERED = URLS[:3] + URLS[4:5] + ["https://a.com/z?q=1"]


@pytest.fixture
def config(tmp_path):
    def write(text):
        path = tmp_path / "config.yml"
        path.write_text(text, encoding="utf-8")
        return "-c", str(path)

    return write


def test_defaults(runner):
    assert runner.urls(URLS) == FILTERED


def test_blank_items_are_ignored(runner, config):
    text = "FILTER_KEYWORDS: 'blog, ,secret,'\nFILTER_EXTENSIONS: '.png, .CSS,'\nREMOVE_PARAMS: 'a, _,'\n"
    expected = URLS[:3] + ["https://a.com/z?q=1"]
    assert runner.urls(URLS, *config(text)) == expected


def test_filters_can_be_turned_off(runner, config):
    blank = config("FILTER_KEYWORDS: ''\nFILTER_EXTENSIONS: ''\nREMOVE_PARAMS: ''\n")
    assert runner.urls(URLS, *blank) == URLS
    assert runner.urls(URLS, "-fk", "", "-fe", "", "-rp", "") == URLS


@pytest.mark.parametrize(
    "text, message",
    [
        (None, "Cannot find file"),
        ("FILTER_KEYWORDS: [", "Unable to read file"),
        ("", "Unable to read file"),
    ],
)
def test_config_that_cannot_be_read(runner, config, tmp_path, text, message):
    args = ("-c", str(tmp_path / "missing.yml")) if text is None else config(text)
    lines = "\n".join(URLS)

    output, errors = runner.run(lines, *args)
    assert output.splitlines() == FILTERED
    assert errors.count("WARNING") == 1
    assert message in errors

    # The arguments are still used
    output, _ = runner.run(
        lines, *args, "-lang", "-fk", "secret", "-fe", ".js", "-rp", "q"
    )
    expected = [URLS[0], URLS[1], URLS[3], URLS[5], "https://a.com/z?_=1"]
    assert output.splitlines() == expected


def test_missing_keys_use_the_defaults(runner, config):
    output, errors = runner.run(
        "\n".join(URLS), *config("FILTER_EXTENSIONS: .css"), "-lang"
    )
    assert output.splitlines() == URLS[:2] + URLS[4:5] + ["https://a.com/z?q=1"]
    assert errors.splitlines() == [
        "No value for FILTER_KEYWORDS in config.yml - default set",
        "No value for LANGUAGE in config.yml - default set",
    ]


@pytest.mark.parametrize("name", ["-fk", "--filter-keywords", "--filter_keywords"])
def test_filter_keywords(runner, name):
    expected = URLS[:4] + ["https://a.com/z?q=1"]
    assert runner.urls(URLS, name, "SECRET") == expected
    assert runner.urls(URLS, name, "s[a-z]+t") == expected


def test_keyword_that_is_not_a_valid_regex(runner):
    urls = ["https://a.com/c++(x)", "https://a.com/blog", "https://a.com/y"]
    output, errors = runner.run("\n".join(urls), "-fk", "c++(,blog")
    assert output.splitlines() == urls[2:]
    assert '"c++(" is not a valid regex' in errors


def test_options_that_are_shown(runner, tmp_path):
    path = tmp_path / "input.txt"
    path.write_text("https://a.com/x\n")
    args = ("-i", str(path), "-v")
    assert "-iq: True" in runner.run("", *args, "-iq", terminal=True)[1]
    assert "-iq: True" not in runner.run("", *args, "-kym", terminal=True)[1]
