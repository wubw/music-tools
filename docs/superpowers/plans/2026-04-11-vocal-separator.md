# Vocal Separator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a CLI tool that separates vocals from instrumental audio in MP3 files using Demucs.

**Architecture:** A Python CLI wraps Demucs's htdemucs model. The CLI accepts an MP3 file, loads it with torchaudio, runs separation to get 4 stems (vocals, drums, bass, other), combines non-vocal stems into instrumental, and saves both as WAV files.

**Tech Stack:** Python 3.9+, Demucs, torchaudio, argparse

---

## File Structure

| File | Responsibility |
|------|----------------|
| `pyproject.toml` | Package metadata, dependencies, CLI entry point |
| `src/separate_vocals/__init__.py` | Package marker, version |
| `src/separate_vocals/separator.py` | Core separation logic: load audio, run Demucs, save outputs |
| `src/separate_vocals/cli.py` | Argument parsing, input validation, orchestration |
| `tests/test_separator.py` | Unit tests for separator module |
| `tests/test_cli.py` | Integration tests for CLI |
| `tests/fixtures/test.mp3` | Short test audio file |

---

## Task 1: Project Setup

**Files:**
- Create: `pyproject.toml`
- Create: `src/separate_vocals/__init__.py`

- [ ] **Step 1: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "separate-vocals"
version = "0.1.0"
description = "Separate vocals from instrumental audio in MP3 files"
requires-python = ">=3.9"
dependencies = [
    "demucs>=4.0.0",
    "torchaudio>=2.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
]

[project.scripts]
separate-vocals = "separate_vocals.cli:main"

[tool.setuptools.packages.find]
where = ["src"]
```

- [ ] **Step 2: Create package __init__.py**

```python
"""Vocal separator tool using Demucs."""

__version__ = "0.1.0"
```

- [ ] **Step 3: Create directory structure**

Run:
```bash
mkdir -p src/separate_vocals tests/fixtures
```

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml src/separate_vocals/__init__.py
git commit -m "chore: initialize project structure with pyproject.toml"
```

---

## Task 2: Separator Module - Audio Loading

**Files:**
- Create: `src/separate_vocals/separator.py`
- Create: `tests/test_separator.py`

- [ ] **Step 1: Write failing test for load_audio**

```python
# tests/test_separator.py
import pytest
from pathlib import Path


def test_load_audio_returns_tensor_and_sample_rate():
    from separate_vocals.separator import load_audio

    # This will fail until we have a test fixture and implementation
    audio, sr = load_audio(Path("tests/fixtures/test.mp3"))

    assert sr == 44100
    assert audio.dim() == 2  # (channels, samples)
    assert audio.shape[0] == 2  # stereo


def test_load_audio_file_not_found():
    from separate_vocals.separator import load_audio

    with pytest.raises(FileNotFoundError):
        load_audio(Path("nonexistent.mp3"))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pip install -e ".[dev]" && pytest tests/test_separator.py -v`

Expected: FAIL with "cannot import name 'load_audio'"

- [ ] **Step 3: Create a short test MP3 fixture**

Run:
```bash
pip install pydub
python -c "
from pydub import AudioSegment
from pydub.generators import Sine

# Generate 1 second of 440Hz sine wave (stereo)
tone = Sine(440).to_audio_segment(duration=1000)
stereo = AudioSegment.from_mono_audiosegments(tone, tone)
stereo.export('tests/fixtures/test.mp3', format='mp3')
print('Created tests/fixtures/test.mp3')
"
```

- [ ] **Step 4: Write minimal implementation**

```python
# src/separate_vocals/separator.py
"""Audio separation using Demucs."""

from pathlib import Path

import torch
import torchaudio


def load_audio(file_path: Path) -> tuple[torch.Tensor, int]:
    """Load audio file and return tensor with sample rate.

    Args:
        file_path: Path to MP3 file

    Returns:
        Tuple of (audio tensor [channels, samples], sample rate)

    Raises:
        FileNotFoundError: If file doesn't exist
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    audio, sr = torchaudio.load(file_path)

    # Ensure stereo
    if audio.shape[0] == 1:
        audio = audio.repeat(2, 1)

    # Resample to 44100 if needed
    if sr != 44100:
        resampler = torchaudio.transforms.Resample(sr, 44100)
        audio = resampler(audio)
        sr = 44100

    return audio, sr
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_separator.py -v`

Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/separate_vocals/separator.py tests/test_separator.py tests/fixtures/test.mp3
git commit -m "feat: add audio loading with stereo conversion and resampling"
```

---

## Task 3: Separator Module - Core Separation

**Files:**
- Modify: `src/separate_vocals/separator.py`
- Modify: `tests/test_separator.py`

- [ ] **Step 1: Write failing test for separate function**

Add to `tests/test_separator.py`:

```python
def test_separate_returns_vocals_and_instrumental():
    from separate_vocals.separator import separate

    vocals, instrumental = separate(Path("tests/fixtures/test.mp3"))

    # Both should be tensors with shape (channels, samples)
    assert vocals.dim() == 2
    assert instrumental.dim() == 2
    assert vocals.shape[0] == 2  # stereo
    assert instrumental.shape[0] == 2  # stereo
    # Both should have same length
    assert vocals.shape[1] == instrumental.shape[1]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_separator.py::test_separate_returns_vocals_and_instrumental -v`

Expected: FAIL with "cannot import name 'separate'"

- [ ] **Step 3: Write minimal implementation**

Add to `src/separate_vocals/separator.py`:

```python
from demucs.pretrained import get_model
from demucs.apply import apply_model


def separate(file_path: Path) -> tuple[torch.Tensor, torch.Tensor]:
    """Separate vocals from instrumental.

    Args:
        file_path: Path to MP3 file

    Returns:
        Tuple of (vocals tensor, instrumental tensor)
    """
    audio, sr = load_audio(file_path)

    # Load model
    model = get_model("htdemucs")
    model.cpu()
    model.eval()

    # Demucs expects (batch, channels, samples)
    audio_batch = audio.unsqueeze(0)

    # Run separation
    with torch.no_grad():
        sources = apply_model(model, audio_batch, device="cpu")

    # sources shape: (batch, num_sources, channels, samples)
    # htdemucs sources order: drums, bass, other, vocals
    sources = sources[0]  # remove batch dim

    drums = sources[0]
    bass = sources[1]
    other = sources[2]
    vocals = sources[3]

    # Combine non-vocal stems
    instrumental = drums + bass + other

    return vocals, instrumental
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_separator.py::test_separate_returns_vocals_and_instrumental -v`

Expected: PASS (note: first run downloads ~300MB model)

- [ ] **Step 5: Commit**

```bash
git add src/separate_vocals/separator.py tests/test_separator.py
git commit -m "feat: add core vocal separation using Demucs htdemucs model"
```

---

## Task 4: Separator Module - Save Output

**Files:**
- Modify: `src/separate_vocals/separator.py`
- Modify: `tests/test_separator.py`

- [ ] **Step 1: Write failing test for save_audio**

Add to `tests/test_separator.py`:

```python
import tempfile


def test_save_audio_creates_wav_file():
    from separate_vocals.separator import load_audio, save_audio

    audio, sr = load_audio(Path("tests/fixtures/test.mp3"))

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "output.wav"
        save_audio(audio, output_path)

        assert output_path.exists()

        # Verify it's readable
        loaded, loaded_sr = torchaudio.load(output_path)
        assert loaded_sr == 44100
        assert loaded.shape == audio.shape
```

Add import at top of file:
```python
import torchaudio
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_separator.py::test_save_audio_creates_wav_file -v`

Expected: FAIL with "cannot import name 'save_audio'"

- [ ] **Step 3: Write minimal implementation**

Add to `src/separate_vocals/separator.py`:

```python
def save_audio(audio: torch.Tensor, output_path: Path) -> None:
    """Save audio tensor to WAV file.

    Args:
        audio: Audio tensor (channels, samples)
        output_path: Path to save WAV file
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    torchaudio.save(output_path, audio, 44100)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_separator.py::test_save_audio_creates_wav_file -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/separate_vocals/separator.py tests/test_separator.py
git commit -m "feat: add save_audio function for WAV output"
```

---

## Task 5: Separator Module - High-Level API

**Files:**
- Modify: `src/separate_vocals/separator.py`
- Modify: `tests/test_separator.py`

- [ ] **Step 1: Write failing test for process_file**

Add to `tests/test_separator.py`:

```python
def test_process_file_creates_vocal_and_instrumental_files():
    from separate_vocals.separator import process_file

    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)

        process_file(
            input_path=Path("tests/fixtures/test.mp3"),
            output_dir=output_dir,
            vocals_only=False,
            instrumental_only=False,
        )

        assert (output_dir / "test_vocals.wav").exists()
        assert (output_dir / "test_instrumental.wav").exists()


def test_process_file_vocals_only():
    from separate_vocals.separator import process_file

    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)

        process_file(
            input_path=Path("tests/fixtures/test.mp3"),
            output_dir=output_dir,
            vocals_only=True,
            instrumental_only=False,
        )

        assert (output_dir / "test_vocals.wav").exists()
        assert not (output_dir / "test_instrumental.wav").exists()


def test_process_file_instrumental_only():
    from separate_vocals.separator import process_file

    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)

        process_file(
            input_path=Path("tests/fixtures/test.mp3"),
            output_dir=output_dir,
            vocals_only=False,
            instrumental_only=True,
        )

        assert not (output_dir / "test_vocals.wav").exists()
        assert (output_dir / "test_instrumental.wav").exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_separator.py::test_process_file_creates_vocal_and_instrumental_files -v`

Expected: FAIL with "cannot import name 'process_file'"

- [ ] **Step 3: Write minimal implementation**

Add to `src/separate_vocals/separator.py`:

```python
def process_file(
    input_path: Path,
    output_dir: Path,
    vocals_only: bool = False,
    instrumental_only: bool = False,
    verbose: bool = False,
) -> None:
    """Process an MP3 file and save separated tracks.

    Args:
        input_path: Path to input MP3 file
        output_dir: Directory to save output files
        vocals_only: Only save vocals track
        instrumental_only: Only save instrumental track
        verbose: Print progress info
    """
    stem = input_path.stem

    if verbose:
        print(f"Loading {input_path}...")

    vocals, instrumental = separate(input_path)

    if verbose:
        print("Separation complete. Saving files...")

    if not instrumental_only:
        vocals_path = output_dir / f"{stem}_vocals.wav"
        save_audio(vocals, vocals_path)
        if verbose:
            print(f"Saved: {vocals_path}")

    if not vocals_only:
        instrumental_path = output_dir / f"{stem}_instrumental.wav"
        save_audio(instrumental, instrumental_path)
        if verbose:
            print(f"Saved: {instrumental_path}")
```

- [ ] **Step 4: Run all process_file tests**

Run: `pytest tests/test_separator.py -k "process_file" -v`

Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/separate_vocals/separator.py tests/test_separator.py
git commit -m "feat: add process_file high-level API with output options"
```

---

## Task 6: CLI Module - Argument Parsing

**Files:**
- Create: `src/separate_vocals/cli.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing test for argument parsing**

```python
# tests/test_cli.py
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py -v`

Expected: FAIL with "cannot import name 'parse_args'"

- [ ] **Step 3: Write minimal implementation**

```python
# src/separate_vocals/cli.py
"""Command-line interface for vocal separation."""

import argparse
import sys
from pathlib import Path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Arguments to parse (defaults to sys.argv[1:])

    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        prog="separate-vocals",
        description="Separate vocals from instrumental audio in MP3 files",
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Input MP3 file",
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("."),
        help="Output directory (default: current directory)",
    )

    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "--vocals-only",
        action="store_true",
        help="Only produce vocals file",
    )
    output_group.add_argument(
        "--instrumental-only",
        action="store_true",
        help="Only produce instrumental file",
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show progress info",
    )

    return parser.parse_args(argv)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/separate_vocals/cli.py tests/test_cli.py
git commit -m "feat: add CLI argument parsing with mutually exclusive output options"
```

---

## Task 7: CLI Module - Input Validation

**Files:**
- Modify: `src/separate_vocals/cli.py`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Write failing test for input validation**

Add to `tests/test_cli.py`:

```python
import tempfile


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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py::test_validate_input_file_not_found -v`

Expected: FAIL with "cannot import name 'validate_input'"

- [ ] **Step 3: Write minimal implementation**

Add to `src/separate_vocals/cli.py`:

```python
def validate_input(input_path: Path) -> str | None:
    """Validate input file.

    Args:
        input_path: Path to input file

    Returns:
        Error message if invalid, None if valid
    """
    if not input_path.exists():
        return f"File not found: {input_path}"

    if input_path.suffix.lower() != ".mp3":
        return f"Not an MP3 file: {input_path} (expected .mp3 extension)"

    return None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py -k "validate_input" -v`

Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/separate_vocals/cli.py tests/test_cli.py
git commit -m "feat: add input file validation for existence and MP3 extension"
```

---

## Task 8: CLI Module - Main Entry Point

**Files:**
- Modify: `src/separate_vocals/cli.py`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Write failing test for main function**

Add to `tests/test_cli.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py::test_main_success -v`

Expected: FAIL with "cannot import name 'main'"

- [ ] **Step 3: Write minimal implementation**

Add to `src/separate_vocals/cli.py`:

```python
from separate_vocals.separator import process_file


def main(argv: list[str] | None = None) -> int:
    """Main entry point.

    Args:
        argv: Command-line arguments

    Returns:
        Exit code (0=success, 1=input error, 2=processing error)
    """
    args = parse_args(argv)

    # Validate input
    error = validate_input(args.input)
    if error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    # Process
    try:
        process_file(
            input_path=args.input,
            output_dir=args.output,
            vocals_only=args.vocals_only,
            instrumental_only=args.instrumental_only,
            verbose=args.verbose,
        )
    except Exception as e:
        print(f"Error during separation: {e}", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run all CLI tests**

Run: `pytest tests/test_cli.py -v`

Expected: PASS (all tests)

- [ ] **Step 5: Commit**

```bash
git add src/separate_vocals/cli.py tests/test_cli.py
git commit -m "feat: add main entry point with error handling and exit codes"
```

---

## Task 9: End-to-End Test

**Files:**
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Write end-to-end test**

Add to `tests/test_cli.py`:

```python
import subprocess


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
```

- [ ] **Step 2: Run end-to-end tests**

Run: `pytest tests/test_cli.py::test_cli_end_to_end -v`

Expected: PASS

- [ ] **Step 3: Run all tests**

Run: `pytest tests/ -v`

Expected: All tests PASS

- [ ] **Step 4: Commit**

```bash
git add tests/test_cli.py
git commit -m "test: add end-to-end CLI tests"
```

---

## Task 10: Final Verification

- [ ] **Step 1: Reinstall package**

Run:
```bash
pip install -e ".[dev]"
```

- [ ] **Step 2: Run full test suite**

Run:
```bash
pytest tests/ -v
```

Expected: All tests pass

- [ ] **Step 3: Test with a real MP3 file (manual)**

Run:
```bash
separate-vocals path/to/your/song.mp3 -o ./output -v
```

Expected: Creates `song_vocals.wav` and `song_instrumental.wav` in `./output`

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "chore: complete vocal separator implementation"
```
