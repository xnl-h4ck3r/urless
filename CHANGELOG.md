## Changelog

- v2.8

  - Changed

    - BUG FIX: Some URLs were changed in the output. Everything after a second `=` in a parameter value was removed (e.g. `?token=YWJjZA==` and `?url=https://b.com/p?id=5`), only the last of any repeated parameters was kept (e.g. `?id[]=1&id[]=2`), `&` was added before a fragment, parameters in the path were removed (e.g. `;jsessionid=1`), and a `/` at the end of a parameter value was removed.
    - BUG FIX: The first ID found was used for every domain, and for URLs with different parameters, so URLs that weren't in the input could be output. For example, `a.com/user/111` and `b.com/user/222` gave `a.com/user/111` and `b.com/user/111`. There is still only one URL if an ID is the only difference, but now there is one for each domain and each URL keeps its own ID.
    - BUG FIX: The `/YYYY/MM` filter has not worked since v1.2. URLs with a year and month in the path are now removed again, unless `-kym` / `--keep-yyyymm` is passed.
    - BUG FIX: If there was no terminal, e.g. in a script, `cron` or Docker, then `-i` / `--input` was ignored and there was no output. Now `STDIN` is only read if `-i` is not passed.
    - BUG FIX: If the encoding of the input file was detected incorrectly, or there were any invalid characters in the input, then some or all of the URLs were lost. The encoding is no longer guessed, and any characters that aren't valid UTF-8 are output exactly as they were.
    - BUG FIX: The banner, and other messages, were included if the output was redirected to a file or another program, e.g. `urless -i input.txt > output.txt`. They are now written to `STDERR`.
    - BUG FIX: If the output file couldn't be written, all of the URLs were lost. They are now written to `STDOUT` instead.
    - BUG FIX: If the input file can't be read, an existing output file is no longer replaced with an empty one, and the exit code is 1.
    - BUG FIX: If `config.yml` couldn't be read, the `-fk`, `-fe` and `-rp` arguments were ignored, and `-lang` failed for every URL.
    - BUG FIX: If `FILTER_KEYWORDS` or `FILTER_EXTENSIONS` was blank, or ended with a comma, too many URLs were removed. A value of `""` can now be used to turn a filter off, in `config.yml` or as an argument, e.g. `-fk ""`.
    - BUG FIX: If a keyword wasn't a valid regex, all of the config was ignored with a message that `config.yml` can't be found. It is now matched as plain text, and a warning is shown.
    - BUG FIX: The argument `--filter-keywords` in the README didn't work because it was named `--filter_keywords`. Both can now be used.
    - BUG FIX: If `-rcid` / `--regex-custom-id` was passed, URLs with a Custom ID that has more than 3 dashes were removed, and a regex containing `|` matched parts of the path that it shouldn't.
    - BUG FIX: URLs with a port but no scheme, e.g. `a.com:8080/admin`, were output incorrectly.
    - BUG FIX: Parameters in `REMOVE_PARAMS` were not removed if they had no value, e.g. `?utm_source`.
    - BUG FIX: Blank lines in the input are now ignored.
    - BUG FIX: An error is no longer shown if the output is piped to a program that stops reading, e.g. `head`.
    - BUG FIX: `-iq` was shown in the options with `-v` if `-kym` was passed.
    - Input with a lot of different URLs that have IDs is now much quicker, e.g. 40,000 URLs took 15 seconds but now take less than 1 second.
    - Remove the dependencies `argparse`, `urlparse3` and `chardet`, because they aren't needed.
    - Correct the README. It said that URLs with unique parameter values are included, but it is unique parameter names. The example for `-rcid` also had the wrong output.
    - Added tests, which are run on GitHub with Python 3.9 to 3.14.

- v2.7

  - New
    - If the `config.yml` file is not found in the expected config directory (e.g. `~/.config/urless/` on Linux or `%APPDATA%/urless/` on Windows), it will be automatically created with default values. This fixes the issue where installing with `pipx` did not create the `config.yml` file.
    - Surpresses the warning about `requests` not being able to import `urllib3`.

- v2.6

  - Changed

    - BUG FIX: Change the type `js.ko` to `ja,ko` in `LANGUAGE` within `config.yml` and `DEFAULT_LANGUAGE` within `urless.py`
    - Set `DEFAULT_REMOVE_PARAMS` and the `REMOVE_PARAMS` in `config.yml` file to `_,cachebuster,cacheBuster,utm_source,utm_medium,utm_campaign,utm_content,utm_term,utm_adgroup,utm_custom,utm_name` in `urless.py`. These was a mismatch between the two files. Also, the Google Analytics parameters should be removed by default.

- v2.5

  - Changed

    - Fix the issue of it saying the version is outdated when it is the latest version.
    - Applied black code formatting to `__init__.py`, `setup.py`, and `urless.py` to ensure consistent code style.

- v2.4

  - Changed

    - Various optimizations to improve performance, e.g. Pre-compiled Regular Expressions, Optimized Extension Filtering and Memory-Efficient File Processing.

- v2.3

  - Fixed

    - Remove TTY-gating that silences output in non-TTY environments like Docker, CI, or cron jobs. The --no-banner flag and -o/--output already provide users control over output, so the extra TTY checks only broke non-interactive usage. Thanks to [@tavgar](https://github.com/tavgar) for the fix in [PR #15](https://github.com/xnl-h4ck3r/urless/pull/15).

- v2.2

  - New

    - Add argument `-c`/`--config` to specify a path to a custom `config.yml` file. This resolves [Issue 9](https://github.com/xnl-h4ck3r/urless/issues/9).
    - Add argument `-dp`/`--disregard-params`. There is certain filtering that is not done if the URLs have parameters, because by default we want to see all possible parameters. If this argument is passed, then the filtering will be done, regardless of the existence of any parameters. This resolves [Issue 11](https://github.com/xnl-h4ck3r/urless/issues/11) and [Issue 12](https://github.com/xnl-h4ck3r/urless/issues/12).

  - Changed

    - The description for argument `-khw`/`--keep-human-written` says `By default, any URL with a path part that contains 3 or more dashes (-) are removed` but this will be corrected to `contains more than 3 dashes`.
    - Correct the description for argument `-kym`/`--keep-yyyymm` on the `-h` output and `README.md`. It says `By default, any URL with a path containing 3 /YYYY/MM` but the `3` should be removed.

- v2.1

  - New

    - Add `long_description_content_type` to `setup.py` to upload to PyPi
    - Add `urless` to `PyPi` so can be installed with `pip install urless`

- v2.0

  - New

    - Add `REMOVE_PARAMS` to `config.yml`. This will be a comma separated list of case sensitive parameter names that you want removed completely from URLs. This can be useful to remove cache buster parameters, so will default to `cachebuster,cacheBuster` to show examples.
    - Add arg `-rp`/`--remove-params` which can be used to pass a comma separated list of parameter names to remove from URLs. This will override the `REMOVE_PARAMS` list in `config.yml`.
    - Show the current version of the tool in the banner, and whether it is the latest, or outdated.
    - Add arg `--version` to show the current version of the tool.
    - When installing `urless`, if the `config.yml` already exists then it will keep that one and create `config.yml.NEW` in case you need to replace the old config.

  - Changed

    - Fix a bug that meant defaults were not set correctly if `config.yml` keys are missing.

- v1.3

  - New

    - Add argument `-fnp`/`--fragment-not-param`. If passed the URL fragments `#` will NOT be treated in the same way as parameters, e.g. if a link has a filter keyword and a fragment (or param) the link is usually kept, but if this argument is passed and a link has a filter word and fragment, the link will be removed. Also, if this arg is passed and `-iq` / `--ignore-querystring` is used, the fragment will NOT be removed from links if no query string is in the link.

- v1.2

  - Changed

    - Changes to prevent `SyntaxWarning: invalid escape sequence` errors when Python 3.12 is used.

- v1.1

- Changed

  - Add support to automatically identify file encoding.

- v1.0

- Changed

  - Add support for quick install using pip or pipx.

- v0.9

- Changed

  - Add i18N language codes `gb-en,ca-en,au-en,fr-fr,ca-fr,es-es,mx-es,de-de,it-it,br-pt,pt-pt,jp-ja,cn-zh,tw-zh,kr-ko,sa-ar,in-hi,ru-ru`

- v0.8

  - New

    - Add `DEFAULT_LANGUAGE` constant and `LANGUAGE` key in `config.yml` with the most common language codes: `en,en-us,en-gb,fr,de,pl,nl,fi,sv,it,es,pt,ru,pt-br,es-mx,zh-tw,js.ko`
    - Add `-lang`/`--language` argument. If passed and there are multiple URLs with different language codes as a part of the path, only one version of the URL will be output. The codes are specific in the `LANGUAGE` key of `config.yml`

  - Changed

    - A URL can have a GUID, Integer, CustomID and Language Code in the same URL and be de-cluttered properly.
    - If the Custom Regex ID doesn't start with `^` and end in `$`, those will be added.
    - Fix bug where it added the last occurrence of a regex pattern instead of the first.
    - Simplify the code in `processUrl` and `createPattern` functions... I had some strange logic that was unnecessary!
    - Make sure case is ignored when any `FILTER_EXTENSIONS` in `config.yml` or passed with `-fe` are compared with input.

- v0.7

  - New

    - Add `-rcid` / `--regex-custom-id` argument to provide a regex expression for a Custom ID that your target uses.
    - Add `-nb` / `--no-banner` argument to hide the tool banner. This is only needed if you are not piping input to `urless`.
    - Add `-khw` / `--keep-human-written` argument to prevent URLs with a path part that contains 3 or more dashes (-) from being removed (e.g. blog post). These are normally removed by default.
    - Add `-kym` / `--keep-yyyymm` argument to prevent URLs with a path part that contains a year and month in the format `/YYYY/DD` (e.g. blog or news). These are normally removed by default.
    - Add `-iq` / `--ignore-querystring` argument to remove the query string (including URL fragments `#`) so output is unique paths only.

  - Changed

    - Fix bug where `/blah/1337` was not being treated differently to `/1337` for example.
    - When a Custom ID, GUID or Integer ID is found in a URL, and only one URL from many in the same format are returned in the output, use the first ID found in the input for that ID type.

- v0.6

  - New

    - By default, a trailing `/` will be removed from the end of a URL.
    - Added new argument `-ks`/`--keep-slash` that will ensure any links that do have a trailing slash in the input will not have the slash removed in the output, and therefore there may be identical URLs output, one with and one without a trailing slash.

- v0.5

  - Changed

    - Fixed Github Issue #3 to remove port 80 and 443 correctly

- v0.4

  - Changed

    - Various bug fixes

- v0.3

  - New

    - Add an `__init_.py` file to store the version, and move the image to a separate folder to make it cleaner.

  - Changed

    - If a line in the input throws an error due to not being a valid URL when parsed, then skip it, but output an error showing the URL if the `-v` arg is passed.

- v0.2

  - Fixed the bug `ERROR matchesPatterns 1: missing ), unterminated subpattern at position 237` by escaping the regex string before searching

- v0.1

  - Inital release. Please see README.md
