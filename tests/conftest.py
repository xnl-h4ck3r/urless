"""Run urless with a given input and arguments."""

import importlib
import io
import re
import sys

import pytest

import urless.urless


class Runner:
    def __init__(self, monkeypatch, capfdbinary, home):
        self.monkeypatch = monkeypatch
        self.capture = capfdbinary
        self.home = home
        monkeypatch.setenv("HOME", str(home))
        monkeypatch.setenv("APPDATA", str(home))

    def run(self, text, *args, terminal=False):
        """
        Pass text (or bytes) to STDIN and return what was written to STDOUT and STDERR.
        If terminal is True then there is nothing in STDIN because it is a terminal
        """
        # The module keeps everything in global variables, so start again for every run
        module = importlib.reload(urless.urless)
        self.monkeypatch.setattr(module, "showVersion", lambda: None)
        data = text if isinstance(text, bytes) else text.encode("utf-8")
        stdin = io.TextIOWrapper(io.BufferedReader(io.BytesIO(data)), encoding="utf-8")
        stdin.isatty = lambda: terminal
        self.monkeypatch.setattr(sys, "stdin", stdin)
        stdout = open(1, "w", encoding="utf-8", closefd=False)
        stderr = open(
            2, "w", encoding="utf-8", errors="backslashreplace", closefd=False
        )
        self.monkeypatch.setattr(sys, "stdout", stdout)
        self.monkeypatch.setattr(sys, "stderr", stderr)
        self.monkeypatch.setattr(sys, "argv", ["urless", *args])
        self.exit_code = 0
        try:
            module.main()
        except SystemExit as e:
            self.exit_code = e.code or 0
        stdout.flush()
        stderr.flush()
        self.raw_output, errors = self.capture.readouterr()
        output = self.raw_output.decode("utf-8", "surrogateescape")
        return output, re.sub(r"\x1b\[\d*m", "", errors.decode("utf-8", "replace"))

    def urls(self, urls, *args):
        """Pass a list of URLs and return the list of URLs that are output. There shouldn't be any errors"""
        output, errors = self.run("\n".join(urls) + "\n", *args)
        assert errors == ""
        return output.splitlines()


@pytest.fixture
def runner(monkeypatch, capfdbinary, tmp_path):
    runner = Runner(monkeypatch, capfdbinary, tmp_path)
    runner.run("")  # Create the config file
    return runner
