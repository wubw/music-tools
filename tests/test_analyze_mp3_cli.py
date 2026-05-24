"""Tests for analyze_mp3.cli module."""

import pytest
import subprocess
import tempfile
from pathlib import Path


def test_parse_args_minimal():
    """Test parsing minimal arguments."""
    from analyze_mp3.cli import parse_args

    args = parse_args(["input.mp3"])

    assert args.input == Path("input.mp3")
    assert args.json is False
    assert args.detailed is False


def test_parse_args_all_options():
    """Test parsing all arguments."""
    from analyze_mp3.cli import parse_args

    args = parse_args(["song.mp3", "--json", "--detailed"])

    assert args.input == Path("song.mp3")
    assert args.json is True
    assert args.detailed is True


def test_validate_input_file_not_found():
    """Test validation rejects missing files."""
    from analyze_mp3.cli import validate_input

    result = validate_input(Path("nonexistent.mp3"))

    assert result is not None
    assert "not found" in result.lower()


def test_validate_input_not_mp3():
    """Test validation rejects non-MP3 files."""
    from analyze_mp3.cli import validate_input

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
    """Test validation accepts valid MP3."""
    from analyze_mp3.cli import validate_input

    result = validate_input(Path("tests/fixtures/test.mp3"))

    assert result is None  # None means valid


def test_main_success(capsys):
    """Test main returns success for valid file."""
    from analyze_mp3.cli import main

    exit_code = main(["tests/fixtures/test.mp3"])

    assert exit_code == 0
    captured = capsys.readouterr()
    assert "test.mp3" in captured.out
    assert "kbps" in captured.out


def test_main_file_not_found(capsys):
    """Test main returns error for missing file."""
    from analyze_mp3.cli import main

    exit_code = main(["nonexistent.mp3"])

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "not found" in captured.err.lower()


def test_main_not_mp3(capsys):
    """Test main returns error for non-MP3."""
    from analyze_mp3.cli import main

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


def test_main_json_output(capsys):
    """Test main with JSON output."""
    import json
    from analyze_mp3.cli import main

    exit_code = main(["tests/fixtures/test.mp3", "--json"])

    assert exit_code == 0
    captured = capsys.readouterr()
    # Should be valid JSON
    data = json.loads(captured.out)
    assert "file" in data
    assert "bitrate_kbps" in data


def test_main_detailed(capsys):
    """Test main with detailed output."""
    from analyze_mp3.cli import main

    exit_code = main(["tests/fixtures/test.mp3", "--detailed"])

    assert exit_code == 0
    captured = capsys.readouterr()
    assert "Spectral Analysis" in captured.out
    assert "Pre-echo Analysis" in captured.out


def test_cli_end_to_end():
    """Test the CLI as an installed command."""
    result = subprocess.run(
        ["analyze-mp3", "tests/fixtures/test.mp3"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "test.mp3" in result.stdout
    assert "kbps" in result.stdout


def test_cli_json_output():
    """Test CLI with JSON output."""
    import json

    result = subprocess.run(
        ["analyze-mp3", "tests/fixtures/test.mp3", "--json"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert "file" in data


def test_cli_detailed():
    """Test CLI with detailed output."""
    result = subprocess.run(
        ["analyze-mp3", "tests/fixtures/test.mp3", "--detailed"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "Spectral Analysis" in result.stdout
    assert "Pre-echo Analysis" in result.stdout


def test_cli_detailed_json():
    """Test CLI with both detailed and JSON flags."""
    import json

    result = subprocess.run(
        ["analyze-mp3", "tests/fixtures/test.mp3", "--detailed", "--json"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert "spectral" in data
    assert "pre_echo" in data


def test_parse_args_directory():
    """Test parsing directory input with output option."""
    from analyze_mp3.cli import parse_args

    args = parse_args(["./music", "-o", "results.csv"])

    assert args.input == Path("./music")
    assert args.output == Path("results.csv")


def test_parse_args_quiet():
    """Test parsing quiet flag."""
    from analyze_mp3.cli import parse_args

    args = parse_args(["./music", "-q"])

    assert args.quiet is True


def test_validate_input_directory():
    """Test validation accepts directories."""
    from analyze_mp3.cli import validate_input

    result = validate_input(Path("tests/fixtures"))

    assert result is None  # None means valid


def test_main_directory_mode(capsys):
    """Test main with directory input."""
    from analyze_mp3.cli import main

    with tempfile.TemporaryDirectory() as tmpdir:
        output_csv = Path(tmpdir) / "results.csv"

        exit_code = main([
            "tests/fixtures",
            "-o", str(output_csv),
            "-q",  # Quiet mode
        ])

        assert exit_code == 0
        assert output_csv.exists()

        content = output_csv.read_text()
        assert "test.mp3" in content
        assert "bitrate_kbps" in content


def test_main_directory_detailed(capsys):
    """Test main with directory input and detailed flag."""
    from analyze_mp3.cli import main

    with tempfile.TemporaryDirectory() as tmpdir:
        output_csv = Path(tmpdir) / "results.csv"

        exit_code = main([
            "tests/fixtures",
            "-o", str(output_csv),
            "--detailed",
            "-q",
        ])

        assert exit_code == 0
        assert output_csv.exists()

        content = output_csv.read_text()
        assert "frequency_cutoff_hz" in content
        assert "pre_echo_score" in content


def test_main_directory_no_mp3s(capsys):
    """Test main with directory containing no MP3s."""
    from analyze_mp3.cli import main

    with tempfile.TemporaryDirectory() as tmpdir:
        exit_code = main([tmpdir])

        assert exit_code == 1
        captured = capsys.readouterr()
        assert "no mp3 files" in captured.err.lower()


def test_main_directory_default_output(capsys):
    """Test main creates default output CSV in directory."""
    import shutil
    from analyze_mp3.cli import main

    with tempfile.TemporaryDirectory() as tmpdir:
        # Copy test file to temp directory
        shutil.copy("tests/fixtures/test.mp3", tmpdir)

        exit_code = main([tmpdir, "-q"])

        assert exit_code == 0
        default_csv = Path(tmpdir) / "quality_analysis.csv"
        assert default_csv.exists()


def test_cli_directory_end_to_end():
    """Test CLI with directory input as installed command."""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_csv = Path(tmpdir) / "results.csv"

        result = subprocess.run(
            [
                "analyze-mp3",
                "tests/fixtures",
                "-o", str(output_csv),
                "-q",
            ],
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0
        assert output_csv.exists()

        content = output_csv.read_text()
        assert "test.mp3" in content


def test_cli_directory_with_progress():
    """Test CLI shows progress in directory mode."""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_csv = Path(tmpdir) / "results.csv"

        result = subprocess.run(
            [
                "analyze-mp3",
                "tests/fixtures",
                "-o", str(output_csv),
            ],
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0
        # Progress goes to stderr
        assert "Analyzing" in result.stderr
        assert "Complete" in result.stderr
