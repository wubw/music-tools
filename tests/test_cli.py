import pytest
from pathlib import Path


def test_parse_args_minimal():
    from separate_vocals.cli import parse_args

    args = parse_args(["input.mp3"])

    assert args.input == Path("input.mp3")
    assert args.output == Path(".")
    assert args.vocals_only is False
    assert args.instrumental_only is False
    assert args.verbose is False


def test_parse_args_all_options():
    from separate_vocals.cli import parse_args

    args = parse_args([
        "song.mp3",
        "-o", "./output",
        "--vocals-only",
        "-v"
    ])

    assert args.input == Path("song.mp3")
    assert args.output == Path("./output")
    assert args.vocals_only is True
    assert args.verbose is True


def test_parse_args_mutually_exclusive():
    from separate_vocals.cli import parse_args

    with pytest.raises(SystemExit):
        parse_args(["input.mp3", "--vocals-only", "--instrumental-only"])
