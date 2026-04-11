import pytest
import tempfile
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


def test_validate_input_file_not_found():
    from separate_vocals.cli import validate_input

    result = validate_input(Path("nonexistent.mp3"))

    assert result is not None
    assert "not found" in result.lower()


def test_validate_input_not_mp3():
    from separate_vocals.cli import validate_input

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(b"fake audio")
        path = Path(f.name)

    try:
        result = validate_input(path)
        assert result is not None
        assert "mp3" in result.lower()
    finally:
        path.unlink()


def test_validate_input_valid():
    from separate_vocals.cli import validate_input

    result = validate_input(Path("tests/fixtures/test.mp3"))

    assert result is None  # None means valid
