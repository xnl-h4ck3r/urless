#!/usr/bin/env python
# Python 3
# urless - by @Xnl-h4ck3r: De-clutter a list of URLs
# Full help here: https://github.com/xnl-h4ck3r/urless/blob/main/README.md
# Good luck and good hunting! If you really love the tool (or any others), or they helped you find an awesome bounty, consider BUYING ME A COFFEE! (https://ko-fi.com/xnlh4ck3r) ☕ (I could use the caffeine!)


import argparse
import codecs
import io
import os
import re
import sys
from pathlib import Path
from signal import SIGINT, signal
from urllib.parse import urlsplit

import yaml
from termcolor import colored

try:
    import warnings

    from . import __version__

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import requests
except Exception:
    pass

# Default values if config.yml not found
DEFAULT_FILTER_EXTENSIONS = ".css,.ico,.jpg,.jpeg,.png,.bmp,.svg,.img,.gif,.mp4,.flv,.ogv,.webm,.webp,.mov,.mp3,.m4a,.m4p,.scss,.tif,.tiff,.ttf,.otf,.woff,.woff2,.bmp,.ico,.eot,.htc,.rtf,.swf,.image"
DEFAULT_FILTER_KEYWORDS = "blog,article,news,bootstrap,jquery,captcha,node_modules"
DEFAULT_LANGUAGE = "en,en-us,en-gb,fr,de,pl,nl,fi,sv,it,es,pt,ru,pt-br,es-mx,zh-tw,ja,ko,gb-en,ca-en,au-en,fr-fr,ca-fr,es-es,mx-es,de-de,it-it,br-pt,pt-pt,jp-ja,cn-zh,tw-zh,kr-ko,sa-ar,in-hi,ru-ru"
DEFAULT_REMOVE_PARAMS = "_,cachebuster,cacheBuster,utm_source,utm_medium,utm_campaign,utm_content,utm_term,utm_adgroup,utm_custom,utm_name"

# Variables to hold config.yml values
FILTER_EXTENSIONS = ""
FILTER_KEYWORDS = ""
LANGUAGE = ""
REMOVE_PARAMS = ""
reFilterKeywords = ""
badExtensions = ()
removeParams = set()


# Regex for a path folder of integer
reIntPart = re.compile(r"\d+")

# Regex for a path folder of GUID
reGuidPart = re.compile(
    r"[({]?[a-fA-F0-9]{8}[-]?([a-fA-F0-9]{4}[-]?){3}[a-fA-F0-9]{12}[})]?"
)

# Regex for a path folder of a Custom ID, if -rcid / --regex-custom-id is passed
reCustomIDPart = None

# Regex for path of YYYY/MM
reYYYYMM = re.compile(r"/(19|20)\d{2}/(0[1-9]|1[0-2])(/|$)")

# Regex for path of language code, if -lang / --language is passed
reLangPart = None

# Regex for a host and port without a scheme, e.g. example.com:8080/path
reHostAndPort = re.compile(r"[^/?#:@\s]+:\d{1,5}(?=[/?#]|$)")

# Regex for any parameters in the path, e.g. ;jsessionid=1
rePathParams = re.compile(r";[^/]*")

# Global variables
args = None
urlmap = {}
linesOrigCount = 0
linesFinalCount = 0
usingConfigDefaults = False


class UrlGroup:
    """
    The URLs for a host that will be output for a pattern (see createPattern)
    """

    __slots__ = ("url", "paramNames", "urlsWithParams")

    def __init__(self, url=None):
        self.url = url  # Only output if there aren't any with parameters
        self.paramNames = set()
        self.urlsWithParams = []


def verbose():
    """
    Functions used when printing messages dependant on verbose option
    """
    return args.verbose


def write(text=""):
    """
    Always print one line to stdout.
    The --no-banner flag and -o/--output already give users
    control over noise and redirection, so extra TTY checks only
    break non-interactive usage (Docker, CI, cron).
    """
    sys.stdout.write(text + "\n")


def writerr(text=""):
    """
    Always print one line to stderr.
    """
    sys.stderr.write(text + "\n")


def stdinIsTerminal():
    """
    Checks if urless is being run by a user, instead of having input piped to it or being run by a script
    """
    return sys.stdin is not None and sys.stdin.isatty()


def showVersion():
    try:
        try:
            resp = requests.get(
                "https://raw.githubusercontent.com/xnl-h4ck3r/urless/main/urless/__init__.py",
                timeout=3,
            )
        except Exception:
            writerr(
                "Current urless version "
                + __version__
                + " (unable to check if latest)\n"
            )
        if __version__ == resp.text.split("=")[1].replace('"', "").strip():
            writerr(
                "Current urless version "
                + __version__
                + " ("
                + colored("latest", "green")
                + ")\n"
            )
        else:
            writerr(
                "Current urless version "
                + __version__
                + " ("
                + colored("outdated", "red")
                + ")\n"
            )
    except Exception:
        pass


def showBanner():
    writerr("")
    writerr(colored(r"  __  _ ____  _   ___  ___ ____ ", "red"))
    writerr(colored(r" | | | |  _ \| | / _ \/ __/ __/ ", "yellow"))
    writerr(colored(r" | | | | |_) | ||  __/\__ \__ \ ", "green"))
    writerr(colored(r" | |_| |  _ <| |_\___/\___/___/ ", "cyan"))
    writerr(
        colored(r"  \___/|_| \_\___/", "magenta") + colored("by Xnl-h4ck3r", "white")
    )
    writerr("")
    showVersion()


def getConfig():
    """
    Try to get the values from the config file, otherwise use the defaults
    """
    global FILTER_EXTENSIONS, FILTER_KEYWORDS, LANGUAGE, REMOVE_PARAMS, reLangPart, usingConfigDefaults, reFilterKeywords, badExtensions, removeParams
    try:

        # Try to get the config file values
        try:
            # Put config in global location based on the OS.
            urlessPath = (
                Path(os.path.join(os.getenv("APPDATA", ""), "urless"))
                if os.name == "nt"
                else (
                    Path(os.path.join(os.path.expanduser("~"), ".config", "urless"))
                    if os.name == "posix"
                    else (
                        Path(
                            os.path.join(
                                os.path.expanduser("~"),
                                "Library",
                                "Application Support",
                                "urless",
                            )
                        )
                        if os.name == "darwin"
                        else None
                    )
                )
            )

            urlessPath.absolute
            if args.config is None:
                if urlessPath == "":
                    configPath = "config.yml"
                else:
                    configPath = Path(urlessPath / "config.yml")
            else:
                configPath = Path(args.config)
            config = yaml.safe_load(open(configPath))

            # If the user provided the --filter-extensions argument then it overrides the config value
            if args.filter_keywords:
                FILTER_KEYWORDS = args.filter_keywords
            else:
                try:
                    FILTER_KEYWORDS = config.get("FILTER_KEYWORDS")
                    if str(FILTER_KEYWORDS) == "None":
                        writerr(
                            colored(
                                "No value for FILTER_KEYWORDS in config.yml - default set",
                                "yellow",
                            )
                        )
                        FILTER_KEYWORDS = DEFAULT_FILTER_KEYWORDS
                except Exception:
                    writerr(
                        colored(
                            "Unable to read FILTER_EXTENSIONS from config.yml - default set",
                            "red",
                        )
                    )
                    FILTER_KEYWORDS = DEFAULT_FILTER_KEYWORDS
            reFilterKeywords = re.compile(
                FILTER_KEYWORDS.replace(",", "|"), re.IGNORECASE
            )

            # If the user provided the --filter-extensions argument then it overrides the config value
            if args.filter_extensions:
                FILTER_EXTENSIONS = args.filter_extensions
            else:
                try:
                    FILTER_EXTENSIONS = config.get("FILTER_EXTENSIONS")
                    if str(FILTER_EXTENSIONS) == "None":
                        writerr(
                            colored(
                                "No value for FILTER_EXTENSIONS in config.yml - default set",
                                "yellow",
                            )
                        )
                        FILTER_EXTENSIONS = DEFAULT_FILTER_EXTENSIONS
                except Exception:
                    writerr(
                        colored(
                            "Unable to read FILTER_EXTENSIONS from config.yml - default set",
                            "red",
                        )
                    )
                    FILTER_EXTENSIONS = DEFAULT_FILTER_EXTENSIONS
            badExtensions = tuple(ext.lower() for ext in FILTER_EXTENSIONS.split(","))

            # If the user provided the --language argument then create the regex for language codes
            if args.language:
                # Get the language codes
                try:
                    LANGUAGE = config.get("LANGUAGE")
                    if str(LANGUAGE) == "None":
                        writerr(
                            colored(
                                "No value for LANGUAGE in config.yml - default set",
                                "yellow",
                            )
                        )
                        LANGUAGE = DEFAULT_LANGUAGE
                except Exception:
                    writerr(
                        colored(
                            "Unable to read LANGUAGE from config.yml - default set",
                            "red",
                        )
                    )
                    LANGUAGE = DEFAULT_LANGUAGE
                # Set the language regex
                try:
                    reLangPart = re.compile(LANGUAGE.replace(",", "|"))
                except Exception as e:
                    writerr(colored("ERROR getConfig 2: " + str(e), "red"))

            # If the user provided the --remove-params argument then it overrides the config value
            if args.remove_params:
                REMOVE_PARAMS = args.remove_params
            else:
                try:
                    REMOVE_PARAMS = config.get("REMOVE_PARAMS")
                    if str(REMOVE_PARAMS) == "None":
                        if verbose():
                            writerr(
                                colored(
                                    "No value for REMOVE_PARAMS in config.yml - default set",
                                    "yellow",
                                )
                            )
                        REMOVE_PARAMS = DEFAULT_REMOVE_PARAMS
                except Exception:
                    if verbose():
                        writerr(
                            colored(
                                "Unable to read REMOVE_PARAMS from config.yml - default set",
                                "red",
                            )
                        )
                    REMOVE_PARAMS = DEFAULT_REMOVE_PARAMS

        except Exception:
            if args.config is None:
                writerr(
                    colored(
                        'WARNING: Cannot find file "config.yml", so using default values',
                        "yellow",
                    )
                )
            else:
                writerr(
                    colored(
                        'WARNING: Cannot find file "'
                        + args.config
                        + '", so using default values',
                        "yellow",
                    )
                )
            usingConfigDefaults = True
            FILTER_EXTENSIONS = DEFAULT_FILTER_EXTENSIONS
            FILTER_KEYWORDS = DEFAULT_FILTER_KEYWORDS
            LANGUAGE = DEFAULT_LANGUAGE
            REMOVE_PARAMS = DEFAULT_REMOVE_PARAMS
            reFilterKeywords = re.compile(
                FILTER_KEYWORDS.replace(",", "|"), re.IGNORECASE
            )
            badExtensions = tuple(ext.lower() for ext in FILTER_EXTENSIONS.split(","))

        removeParams = set(REMOVE_PARAMS.split(","))

    except Exception as e:
        writerr(colored("ERROR getConfig 1: " + str(e), "red"))


def ensureConfig():
    """
    Ensure the config.yml file exists in the default config directory.
    If not, create the directory and write the default config.
    This is called before argument parsing so the file is created
    even when running 'urless' or 'urless -h'.
    """
    try:
        # Determine the config directory based on OS
        if os.name == "nt":
            urlessPath = Path(os.path.join(os.getenv("APPDATA", ""), "urless"))
        elif os.name == "posix":
            urlessPath = Path(
                os.path.join(os.path.expanduser("~"), ".config", "urless")
            )
        else:
            urlessPath = Path(
                os.path.join(
                    os.path.expanduser("~"),
                    "Library",
                    "Application Support",
                    "urless",
                )
            )

        configPath = urlessPath / "config.yml"

        # If the config file doesn't exist, create it with default values
        if not configPath.exists():
            try:
                urlessPath.mkdir(parents=True, exist_ok=True)
                with open(configPath, "w") as f:
                    f.write(f"FILTER_KEYWORDS: {DEFAULT_FILTER_KEYWORDS}\n")
                    f.write(f"FILTER_EXTENSIONS: {DEFAULT_FILTER_EXTENSIONS}\n")
                    f.write(f"LANGUAGE: {DEFAULT_LANGUAGE}\n")
                    f.write(f"REMOVE_PARAMS: {DEFAULT_REMOVE_PARAMS}\n")
            except Exception as e:
                writerr(
                    colored("WARNING: Could not create config.yml: " + str(e), "yellow")
                )
    except Exception as e:
        writerr(colored("ERROR ensureConfig: " + str(e), "red"))


def handler(signal_received, frame):
    """
    This function is called if Ctrl-C is called by the user
    An attempt will be made to try and clean up properly
    """
    writerr(colored('>>> "Oh my God, they killed Kenny... and urless!" - Kyle', "red"))
    sys.exit()


def isUnwantedContent(path: str) -> bool:
    """
    Checks any potentially unwanted patterns (unless specified otherwise) such as blog/news content
    """
    if not args.keep_human_written:
        # If the path has more than 3 dashes '-' AND isn't a GUID AND (if specified) isn't a Custom ID, then assume it's human written content, e.g. blog
        for part in path.split("/"):
            if (
                part.count("-") > 3
                and not reGuidPart.fullmatch(part)
                and not isCustomID(part)
            ):
                return True

    # If it contains a year and month in the path then assume like blog/news content, e.g. .../2019/06/...
    return not args.keep_yyyymm and reYYYYMM.search(path) is not None


def isCustomID(part: str) -> bool:
    """
    Checks if a part of a path is a Custom ID, if the -rcid / --regex-custom-id argument was passed
    """
    return reCustomIDPart is not None and reCustomIDPart.fullmatch(part) is not None


def getParamName(param: str) -> str:
    """
    Get the name of a parameter. The = is included so that a parameter with a value is different to one without
    """
    name, equals, _ = param.partition("=")
    return name + equals


def createPattern(path: str) -> str:
    """
    Creates a pattern for a path by replacing any Custom ID, GUID, integer and language code with the type.
    If URLs for the same host have the same pattern, then those are the only differences in the paths
    """
    newParts = []
    for part in path.split("/"):
        # Only compare the names of any parameters in the path, e.g. ;jsessionid=1
        name, *params = part.split(";")
        if name == "":
            pass
        elif isCustomID(name):
            name = "\0CUSTOM"
        elif reGuidPart.fullmatch(name):
            name = "\0GUID"
        elif reIntPart.fullmatch(name):
            name = "\0INT"
        elif reLangPart is not None and reLangPart.fullmatch(name.lower()):
            name = "\0LANG"
        newParts.append(";".join([name] + [getParamName(param) for param in params]))
    return "/".join(newParts)


def hasFilterKeyword(path: str) -> bool:
    """
    checks if the url matches the blacklist regex
    """
    global reFilterKeywords
    try:
        return reFilterKeywords.search(path)
    except Exception as e:
        writerr(colored("ERROR hasFilterKeyword 1: " + str(e), "red"))


def hasBadExtension(path: str) -> bool:
    """
    checks if a url has a blacklisted extension
    """
    global badExtensions
    try:
        return path.lower().endswith(badExtensions)
    except Exception as e:
        writerr(colored("ERROR hasBadExtension 1: " + str(e), "red"))


def processUrl(line):
    """
    Process a line from the input, and add the URL to the map if it is wanted. The URL is not changed, apart from
    the default ports, unwanted parameters and trailing slash being removed
    """
    try:
        line = line.strip()

        # If the -iq / --ignore-querystring argument was passed, remove any querystring and fragment (unless -fnp is passed, in which case the fragment is only removed if a query string exists too)
        if args.ignore_querystring:
            line = line.split("?")[0]
            if not args.fragment_not_param:
                line = line.split("#")[0]

        # Ignore blank lines
        if line == "":
            return

        # If there is a port but no scheme, then make sure the host isn't mistaken for a scheme
        if reHostAndPort.match(line):
            parsed = urlsplit("//" + line)
        else:
            parsed = urlsplit(line)

        # If the link specifies port 80 or 443, e.g. http://example.com:80, then remove the port
        host = parsed.netloc
        if parsed.port in (80, 443):
            host = host.rsplit(":", 1)[0]

        # If there is no scheme then the host can't be identified, so it is just the start of the path
        path = parsed.path
        if parsed.scheme == "":
            path = host + path
            host = ""
        elif host != "" or line[len(parsed.scheme) :].startswith("://"):
            host = parsed.scheme + "://" + host
        else:
            host = parsed.scheme + ":"

        # Remove any trailing slash, unless the -ks / --keep-slash argument was passed
        if not args.keep_slash:
            if parsed.query and path.endswith("/"):
                path = path[:-1]
            elif not parsed.query and not parsed.fragment:
                path = path.rstrip("/")

        # Any parameters in the path are not checked by the filters
        filterPath = rePathParams.sub("", path)

        # If the path has an extension we want to exclude, then just return to continue with the next line
        if hasBadExtension(filterPath):
            return

        # Get the parameters, without any that should be removed
        params = [
            param
            for param in parsed.query.split("&")
            if parsed.query and param.split("=")[0] not in removeParams
        ]
        paramNames = {getParamName(param) for param in params}
        query = "?" + "&".join(params) if params else ""

        # If there is a fragment...
        #   if arg -fnp / --fragment-not-param was passed, it is part of the path,
        #   else, it is treated like a parameter
        fragment = "#" + parsed.fragment if parsed.fragment else ""
        pattern = createPattern(path)
        if fragment and args.fragment_not_param:
            filterPath = filterPath + fragment
            pattern = createPattern(path + fragment)
        elif fragment:
            paramNames.add(fragment)

        # If there are no parameters (or the --disregard-params argument was passed) and path isn't empty,
        # and it's unwanted content or has a keyword to be excluded, then just return to continue with the next line
        if (not paramNames or args.disregard_params) and filterPath != "":
            if isUnwantedContent(filterPath) or hasFilterKeyword(filterPath):
                return

        # Only keep the first URL for each pattern, and then any others that have a new parameter
        url = host + path + query + fragment
        patterns = urlmap.setdefault(host, {})
        if not paramNames:
            patterns.setdefault(pattern, UrlGroup(url))
        else:
            group = patterns.setdefault(pattern, UrlGroup())
            if not paramNames <= group.paramNames:
                group.paramNames |= paramNames
                group.urlsWithParams.append(url)

    except ValueError:
        if verbose():
            writerr(
                colored(
                    "This URL caused a Value Error and was not included: " + line, "red"
                )
            )
    except Exception as e:
        writerr(colored("ERROR processUrl 1: " + str(e), "red"))


def processInput():
    """
    Process every line of the -i / --input file if it was passed, otherwise every line of STDIN
    """
    global linesOrigCount
    if args.input is None:
        source = sys.stdin.buffer
    else:
        try:
            source = open(os.path.expanduser(args.input), "rb")
        except Exception as e:
            writerr(colored("ERROR: Unable to read the input file: " + str(e), "red"))
            sys.exit(1)

    # Any characters that aren't valid UTF-8 are kept as they are (see setOutputEncoding)
    encoding, errors = "utf-8-sig", "surrogateescape"
    if source.peek(2)[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE):
        encoding, errors = "utf-16", "replace"
    lines = io.TextIOWrapper(source, encoding=encoding, errors=errors)
    try:
        for line in lines:
            linesOrigCount += 1
            processUrl(line)
    except Exception as e:
        writerr(colored("ERROR processInput 1: " + str(e), "red"))
    lines.detach()  # Otherwise STDIN would be closed


def setOutputEncoding():
    """
    Make sure that any URL can be written to STDOUT, whatever characters it has
    """
    try:
        if sys.stdout.isatty():
            sys.stdout.reconfigure(errors="replace")
        else:
            sys.stdout.reconfigure(encoding="utf-8", errors="surrogateescape")
    except Exception:
        pass


def processOutput():
    global linesFinalCount
    try:
        # If an output file was specified, open it. If that fails then the URLs are written to STDOUT so they aren't lost
        outFile = None
        if args.output is not None:
            try:
                outFile = open(
                    os.path.expanduser(args.output),
                    "w",
                    encoding="utf-8",
                    errors="surrogateescape",
                )
            except Exception as e:
                writerr(
                    colored(
                        "ERROR: Unable to write to the output file, so writing to STDOUT instead: "
                        + str(e),
                        "red",
                    )
                )

        # Output all URLs
        for patterns in urlmap.values():
            for group in patterns.values():
                for url in group.urlsWithParams or [group.url]:
                    linesFinalCount = linesFinalCount + 1
                    if outFile is not None:
                        outFile.write(url + "\n")
                    else:
                        write(url)
        sys.stdout.flush()

        if verbose() and stdinIsTerminal():
            writerr(
                colored(
                    "\nInput reduced from "
                    + str(linesOrigCount)
                    + " to "
                    + str(linesFinalCount)
                    + " lines 🤘",
                    "cyan",
                )
            )

        # Close the output file if it was opened
        if outFile is not None:
            outFile.close()
            writerr(
                colored("Output successfully written to file: ", "cyan")
                + colored(args.output, "white")
                + "\n"
            )

    except BrokenPipeError:
        # The program that the output is piped to doesn't want any more, e.g. head. Don't let Python try to write the rest
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except Exception as e:
        writerr(colored("ERROR processOutput 1: " + str(e), "red"))


def showOptionsAndConfig():
    global FILTER_EXTENSIONS, FILTER_KEYWORDS, LANGUAGE, REMOVE_PARAMS, usingConfigDefaults
    try:
        writerr(colored("Selected options and config:", "cyan"))
        writerr(
            colored("-i: " + args.input, "magenta")
            + colored(" The input file of URLs to de-clutter.", "white")
        )
        if args.output is not None:
            writerr(
                colored("-o: " + args.output, "magenta")
                + colored(
                    " The output file that the de-cluttered URL list will be written to.",
                    "white",
                )
            )
        else:
            writerr(
                colored("-o: <STDOUT>", "magenta")
                + colored(
                    " An output file wasn't given, so output will be written to STDOUT.",
                    "white",
                )
            )

        if args.disregard_params:
            writerr(
                colored("-dp: True", "magenta")
                + colored(
                    " When filtering the URLs, they will not be treated differently just because they have parameters.",
                    "white",
                )
            )

        if args.config:
            if usingConfigDefaults:
                writerr(
                    colored("-config: " + args.config, "magenta")
                    + colored(" The path of the YML config file.", "white")
                    + colored(" WARNING: Not found, so using default values.", "yellow")
                )
            else:
                writerr(
                    colored("-config: " + args.config, "magenta")
                    + colored(" The path of the YML config file.", "white")
                )

        if args.filter_keywords:
            writerr(
                colored("-fk (Keywords to Filter): ", "magenta")
                + colored(args.filter_keywords, "white")
            )
        else:
            writerr(
                colored("Filter Keywords (from Config.yml): ", "magenta")
                + colored(FILTER_KEYWORDS, "white")
            )

        if args.filter_extensions:
            writerr(
                colored("-fe (Extensions to Filter): ", "magenta")
                + colored(args.filter_extensions, "white")
            )
        else:
            writerr(
                colored("Filter Extensions (from Config.yml): ", "magenta")
                + colored(FILTER_EXTENSIONS, "white")
            )

        if args.language:
            writerr(
                colored("Languages (from Config.yml): ", "magenta")
                + colored(LANGUAGE, "white")
            )
            writerr(
                colored("-lang: True", "magenta")
                + colored(
                    "If there are multiple URLs with different language codes as a part of the path, only one version of the URL will be output.",
                    "white",
                )
            )

        if args.remove_params:
            writerr(
                colored("-rp (Params to Remove): ", "magenta")
                + colored(args.remove_params, "white")
            )
        else:
            writerr(
                colored("Remove Params (from Config.yml): ", "magenta")
                + colored(REMOVE_PARAMS, "white")
            )

        if args.keep_slash:
            writerr(
                colored("-ks: True", "magenta")
                + colored(
                    "A trailing slash at the end of a URL in input will not be removed. Therefore there may be identical URLs output, one with and one without a trailing slash.",
                    "white",
                )
            )

        if args.keep_human_written:
            writerr(
                colored("-khw: True", "magenta")
                + colored(
                    "Prevent URLs with a path part that contains 3 or more dashes (-) from being removed (e.g. blog post)",
                    "white",
                )
            )

        if args.keep_yyyymm:
            writerr(
                colored("-kym: True", "magenta")
                + colored(
                    "Prevent URLs with a path part that contains a year and month in the format `/YYYY/DD` (e.g. blog or news)",
                    "white",
                )
            )

        if args.regex_custom_id:
            writerr(
                colored("-rcid: '" + args.regex_custom_id + "'", "magenta")
                + colored(" USE WITH CAUTION! ", "red")
                + colored(
                    "Regex for a Custom ID that your target uses. Ensure the value is passed in quotes. See the README for more details on this.",
                    "white",
                )
            )

        if args.keep_yyyymm:
            writerr(
                colored("-iq: True", "magenta")
                + colored(
                    " Remove the query string (including URL fragments `#`) so output is unique paths only.",
                    "white",
                )
            )

        writerr("")

    except Exception as e:
        writerr(colored("ERROR showOptionsAndConfig 1: " + str(e), "red"))


def argCheckRegexCustomID(value):
    global reCustomIDPart
    try:
        # The regex has to match the whole part of the path, so it doesn't matter if it has ^ and $ or not
        if value != "":
            reCustomIDPart = re.compile(value)
        return value
    except Exception:
        raise argparse.ArgumentTypeError("Valid regex must be passed.")


def main():

    global args, urlmap

    # Ensure config.yml exists before anything else
    ensureConfig()

    # Tell Python to run the handler() function when SIGINT is received
    signal(SIGINT, handler)

    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="urless - by @Xnl-h4ck3r: De-clutter a list of URLs."
    )
    parser.add_argument(
        "-i",
        "--input",
        action="store",
        help="A file of URLs to de-clutter. If not passed, the URLs are read from STDIN.",
    )
    parser.add_argument(
        "-o",
        "--output",
        action="store",
        help="The output file that will contain the de-cluttered list of URLs (default: STDOUT).",
    )
    parser.add_argument(
        "-fk",
        "--filter_keywords",
        action="store",
        help="A comma separated list of keywords to exclude links (if there no parameters). This will override the FILTER_KEYWORDS list specified in config.yml",
        metavar="<comma separated list>",
    )
    parser.add_argument(
        "-fe",
        "--filter-extensions",
        action="store",
        help="A comma separated list of file extensions to exclude. This will override the FILTER_EXTENSIONS list specified in config.yml",
        metavar="<comma separated list>",
    )
    parser.add_argument(
        "-rp",
        "--remove-params",
        action="store",
        help="A comma separated list of case sensitive parameters to remove from all URLs. This will override the REMOVE_PARAMS list specified in config.yml. This can be useful for cache buster parameters for example.",
        metavar="<comma separated list>",
    )
    parser.add_argument(
        "-ks",
        "--keep-slash",
        action="store_true",
        help="A trailing slash at the end of a URL in input will not be removed. Therefore there may be identical URLs output, one with and one without a trailing slash.",
    )
    parser.add_argument(
        "-khw",
        "--keep-human-written",
        action="store_true",
        help="By default, any URL with a path part that contains more than 3 dashes (-) are removed because it is assumed to be human written content (e.g. blog post) and not interesting. Passing this argument will keep them in the output.",
    )
    parser.add_argument(
        "-kym",
        "--keep-yyyymm",
        action="store_true",
        help="By default, any URL with a path containing /YYYY/MM (where YYYY is a year and MM month) are removed because it is assumed to be blog/news content, and not interesting. Passing this argument will keep them in the output.",
    )
    parser.add_argument(
        "-rcid",
        "--regex-custom-id",
        action="store",
        help="USE WITH CAUTION! Regex for a Custom ID that your target uses. Ensure the value is passed in quotes. See the README for more details on this.",
        default="",
        metavar="REGEX",
        type=argCheckRegexCustomID,
    )
    parser.add_argument(
        "-iq",
        "--ignore-querystring",
        action="store_true",
        help="Remove the query string (including URL fragments `#`) so output is unique paths only.",
    )
    parser.add_argument(
        "-fnp",
        "--fragment-not-param",
        action="store_true",
        help="Don't treat URL fragments `#` in the same way as parameters, e.g. if a link has a filter keyword and a fragment (or param) it is usually kept, but if this argument is passed and a link has a filter word and fragment, it will be removed.",
    )
    parser.add_argument(
        "-lang",
        "--language",
        action="store_true",
        help='If passed, and there are multiple URLs with different language codes as a part of the path, only one version of the URL will be output. The codes are specified in the "LANGUAGE" section of "config.yml".',
    )
    parser.add_argument(
        "-c",
        "--config",
        action="store",
        help="Path to the YML config file. If not passed, it looks for file 'config.yml' in the default config directory, e.g. '~/.config/urless/'.",
    )
    parser.add_argument(
        "-dp",
        "--disregard-params",
        action="store_true",
        help="There is certain filtering that is not done if the URLs have parameters, because by default we want to see all possible parameters. If this argument is passed, then the filtering will be done, regardless of the existence of any parameters.",
    )
    parser.add_argument(
        "-nb", "--no-banner", action="store_true", help="Hides the tool banner."
    )
    parser.add_argument("--version", action="store_true", help="Show version number")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output.")
    args = parser.parse_args()

    # If --version was passed, display version and exit
    if args.version:
        write(colored("urless - v" + __version__, "cyan"))
        sys.exit()

    setOutputEncoding()

    try:
        # If no input was given, raise an error
        if args.input is None and (sys.stdin is None or stdinIsTerminal()):
            writerr(
                colored(
                    "You need to provide an input with -i argument or through <stdin>.",
                    "red",
                )
            )
            sys.exit()

        # Get the config settings from the config.yml file
        getConfig()

        # If run from a terminal, show the banner, and if --verbose option was chosen show options and config values
        if stdinIsTerminal():
            # Show banner unless requested to hide
            if not args.no_banner:
                showBanner()
            if verbose():
                showOptionsAndConfig()

        # Process the input given on -i (--input), or <stdin>
        processInput()

        # Output the saved urls with parameters
        processOutput()

    except Exception as e:
        writerr(colored("ERROR main 1: " + str(e), "red"))

    # Show ko-fi link if verbose and not piped
    try:
        if verbose() and stdinIsTerminal():
            writerr(
                colored(
                    "✅ Want to buy me a coffee? ☕ https://ko-fi.com/xnlh4ck3r 🤘",
                    "green",
                )
            )
    except Exception:
        pass

    finally:  # Clean up
        urlmap = None


if __name__ == "__main__":
    main()
