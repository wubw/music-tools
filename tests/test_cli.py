import pytest
import tempfile
import subprocess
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


def test_main_success(capsys):
    from separate_vocals.cli import main

    with tempfile.TemporaryDirectory() as tmpdir:
        exit_code = main([
            "tests/fixtures/test.mp3",
            "-o", tmpdir,
            "-v"
        ])

        assert exit_code == 0
        assert Path(tmpdir, "test_vocals.wav").exists()
        assert Path(tmpdir, "test_instrumental.wav").exists()


def test_main_file_not_found(capsys):
    from separate_vocals.cli import main

    exit_code = main(["nonexistent.mp3"])

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "not found" in captured.err.lower()


def test_main_not_mp3(capsys):
    from separate_vocals.cli import main

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(b"fake")
        path = f.name

    try:
        exit_code = main([path])
        assert exit_code == 1
        captured = capsys.readouterr()
        assert "mp3" in captured.err.lower()
    finally:
        Path(path).unlink()


def test_cli_end_to_end():
    """Test the CLI as an installed command."""
    with tempfile.TemporaryDirectory() as tmpdir:
        result = subprocess.run(
            [
                "separate-vocals",
                "tests/fixtures/test.mp3",
                "-o", tmpdir,
            ],
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0
        assert Path(tmpdir, "test_vocals.wav").exists()
        assert Path(tmpdir, "test_instrumental.wav").exists()


def test_cli_vocals_only():
    """Test --vocals-only flag."""
    with tempfile.TemporaryDirectory() as tmpdir:
        result = subprocess.run(
            [
                "separate-vocals",
                "tests/fixtures/test.mp3",
                "-o", tmpdir,
                "--vocals-only",
            ],
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0
        assert Path(tmpdir, "test_vocals.wav").exists()
        assert not Path(tmpdir, "test_instrumental.wav").exists()
