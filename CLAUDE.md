# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A collection of command-line tools for audio processing:
- **separate-vocals**: Separates vocals from instrumental audio in MP3 files using the Demucs ML model
- **analyze-mp3**: Analyzes MP3 audio quality metrics (bitrate, encoding, spectral analysis, pre-echo detection)

## Commands

```bash
# Install in development mode
pip install -e ".[dev]"

# Run tests (requires test fixture at tests/fixtures/test.mp3)
pytest

# Run a single test
pytest tests/test_cli.py::test_parse_args_minimal

# Use the CLI
separate-vocals input.mp3                     # Output to current directory
separate-vocals input.mp3 -o ./output         # Output to specific directory
separate-vocals input.mp3 --vocals-only       # Only output vocals track
separate-vocals input.mp3 --instrumental-only # Only output instrumental track

# Analyze MP3 quality
analyze-mp3 input.mp3                         # Basic analysis (text output)
analyze-mp3 input.mp3 --json                  # JSON output
analyze-mp3 input.mp3 --detailed              # Include spectral/pre-echo analysis
analyze-mp3 /path/to/folder -o results.csv    # Batch analyze folder to CSV
```

## Architecture

**Entry point:** `separate-vocals` CLI command → `src/separate_vocals/cli.py:main()`

**Processing flow:**
1. `cli.py` - Parses args, validates input file (must exist, must be .mp3)
2. `separator.py:process_file()` - High-level API coordinating the separation
3. `separator.py:load_audio()` - Loads MP3 via pydub, converts to stereo 44.1kHz tensor
4. `separator.py:separate()` - Runs htdemucs model, extracts vocals + combines other stems to instrumental
5. `separator.py:save_audio()` - Writes WAV files using soundfile

**Exit codes:** 0=success, 1=input error, 2=processing error

**Model:** htdemucs outputs 4 stems (drums, bass, other, vocals). Instrumental = drums + bass + other.

## Testing Notes

- Tests require a real MP3 file at `tests/fixtures/test.mp3`
- End-to-end CLI tests run via subprocess (require package to be installed)
- Separation tests are slow (CPU inference)
