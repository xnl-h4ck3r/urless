"""Reading the input and writing the output."""

import os
import subprocess
import sys

import pytest

URLS = ["https://a.com/x", "https://a.com/y"]
TEXT = "https://a.com/x\nhttps://a.com/y\n"


@pytest.fixture
def input_file(tmp_path):
    path = tmp_path / "input.txt"
    path.write_text(TEXT)
    return str(path)


@pytest.mark.parametrize("terminal", [True, False])
def test_input_file_is_used_if_passed(runner, input_file, terminal):
    text = "" if terminal else "https://a.com/other\n"
    output, _ = runner.run(text, "-i", input_file, terminal=terminal)
    assert output == TEXT


def test_stdin_is_not_read_if_there_is_an_input_file(runner, input_file):
    # e.g. while read f; do urless -i $f; done < files.txt
    code = "import sys, urless.urless as u; sys.argv = ['urless', '-i', sys.argv[1]]; u.main(); print(input())"
    command = [sys.executable, "-c", code, input_file]
    result = subprocess.run(command, input="next.txt\n", capture_output=True, text=True)
    assert result.stdout == TEXT + "next.txt\n"


def test_input_file_with_no_stdin(runner, input_file):
    command = f"'{sys.executable}' -m urless.urless -i '{input_file}' <&-"
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    assert (result.stdout, result.stderr) == (TEXT, "")


def test_only_urls_are_written_to_stdout(runner, input_file, tmp_path):
    output, errors = runner.run("", "-i", input_file, "-v", terminal=True)
    assert output == TEXT
    assert "by Xnl-h4ck3r" in errors
    assert "Input reduced from 2 to 2 lines" in errors

    path = tmp_path / "output.txt"
    output, errors = runner.run("", "-i", input_file, "-o", str(path), terminal=True)
    assert output == ""
    assert "Output successfully written to file: " + str(path) in errors
    assert path.read_text() == TEXT


def test_no_input(runner):
    assert "need to provide an input" in runner.run("", terminal=True)[1]


def test_missing_input_file(runner, tmp_path):
    path = tmp_path / "output.txt"
    path.write_text("existing")
    _, errors = runner.run("", "-i", str(tmp_path / "missing.txt"), "-o", str(path))
    assert "Unable to read the input file" in errors
    assert runner.exit_code == 1
    assert path.read_text() == "existing"


def test_urls_are_not_lost_if_the_output_file_cannot_be_written(runner, tmp_path):
    output, errors = runner.run(TEXT, "-o", str(tmp_path / "missing" / "output.txt"))
    assert output == TEXT
    assert "Unable to write to the output file" in errors


@pytest.mark.parametrize("use_file", [True, False])
def test_every_line_is_kept_whatever_the_encoding(runner, tmp_path, use_file):
    lines = [b"https://a.com/page%dx" % n for n in range(20000)]
    lines[12000] = "https://a.com/café/привет".encode()
    lines[12001] = "https://a.com/café?x=é".encode("cp1252")
    lines[12002] = b"https://\xff.com/\xfe"
    data = b"\n".join(lines) + b"\n"
    path = tmp_path / "input.txt"
    path.write_bytes(data)
    runner.run(b"" if use_file else data, *(["-i", str(path)] if use_file else []))
    assert sorted(runner.raw_output.splitlines()) == sorted(lines)

    output = tmp_path / "output.txt"
    runner.run(data, "-o", str(output))
    assert sorted(output.read_bytes().splitlines()) == sorted(lines)


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-16"])
def test_files_made_on_windows(runner, encoding):
    text = "https://a.com/café\r\nhttps://a.com/y\r\n"
    output, errors = runner.run(text.encode(encoding))
    assert (output, errors) == ("https://a.com/café\nhttps://a.com/y\n", "")


def test_output_piped_to_a_program_that_stops(runner, tmp_path):
    path = tmp_path / "input.txt"
    path.write_text("".join(f"https://a.com/page{n}x\n" for n in range(50000)))
    process = subprocess.Popen(
        [sys.executable, "-m", "urless.urless", "-i", str(path)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=dict(os.environ),
    )
    assert process.stdout.readline() == b"https://a.com/page0x\n"
    process.stdout.close()
    assert process.stderr.read() == b""
    process.stderr.close()
    process.wait()
