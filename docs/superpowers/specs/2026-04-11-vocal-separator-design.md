# Vocal Separator Tool - Design Specification

## Overview

A command-line tool that separates vocals from instrumental audio in MP3 files, producing clean WAV outputs for each.

## Requirements

- **Use case:** Personal/hobby project
- **Interface:** Command-line tool
- **Language:** Python
- **Input:** MP3 files
- **Output:** WAV files (vocals + instrumental)
- **Quality:** Best available technology (Demucs htdemucs model)
- **Hardware:** CPU only (no GPU required)

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    CLI Entry Point                   │
│         (argparse: input file, output dir)          │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                   Audio Loader                       │
│        (Load MP3 → convert to tensor/array)         │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                  Demucs Separator                    │
│     (Run htdemucs model, extract vocals + other)    │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                   Audio Writer                       │
│         (Save separated tracks as WAV files)        │
└─────────────────────────────────────────────────────┘
```

**Components:**
1. **CLI module** (`cli.py`) - Parse arguments, validate input file exists
2. **Separator module** (`separator.py`) - Wraps Demucs, handles the actual separation
3. **Output handler** - Writes WAV files with clear naming (part of separator module)

## CLI Interface

**Tool name:** `separate-vocals`

**Usage:**
```bash
separate-vocals input.mp3                     # Output to current directory
separate-vocals input.mp3 -o ./output         # Output to specific directory
separate-vocals input.mp3 --vocals-only       # Only output vocals track
separate-vocals input.mp3 --instrumental-only # Only output instrumental track
```

**Output files:**
```
input_vocals.wav        # Isolated vocals
input_instrumental.wav  # Everything except vocals
```

**Options:**

| Flag | Description |
|------|-------------|
| `-o, --output` | Output directory (default: current directory) |
| `--vocals-only` | Only produce vocals file |
| `--instrumental-only` | Only produce instrumental file |
| `-v, --verbose` | Show progress/debug info |

**Exit codes:**
- `0` - Success
- `1` - Input file not found or invalid
- `2` - Separation failed

## Dependencies & Installation

**Python version:** 3.9+

**Core dependencies:**

| Package | Purpose |
|---------|---------|
| `demucs` | The separation model (includes PyTorch) |
| `torchaudio` | Audio loading/saving |

**Installation:**
```bash
pip install .
```

**First run behavior:**
- Demucs automatically downloads the `htdemucs` model (~300MB) on first use
- Model cached in `~/.cache/torch/hub/` for subsequent runs

## Project Structure

```
music/
├── pyproject.toml           # Package config, dependencies
├── src/
│   └── separate_vocals/
│       ├── __init__.py
│       ├── cli.py           # CLI entry point
│       └── separator.py     # Demucs wrapper
└── README.md                # Basic usage instructions
```

## Core Separation Logic

**Model:** `htdemucs` - hybrid transformer model, best quality for vocal separation.

**Processing flow:**
1. Load MP3 using `torchaudio` (handles decoding automatically)
2. Ensure audio is stereo and at 44.1kHz (Demucs requirement)
3. Run separation - Demucs outputs 4 stems: vocals, drums, bass, other
4. Combine drums + bass + other → instrumental track
5. Save vocals and instrumental as WAV

**Progress feedback:** Show a simple progress indicator during separation since CPU processing can take a few minutes.

## Error Handling

**Input validation:**
- Check file exists before processing
- Verify file has `.mp3` extension
- Validate file is readable and not corrupted (catch decode errors)

**Error scenarios:**

| Scenario | Behavior |
|----------|----------|
| File not found | Print error, exit code 1 |
| Not an MP3 file | Print error, exit code 1 |
| Corrupted/unreadable MP3 | Print decode error, exit code 1 |
| Output directory doesn't exist | Create it automatically |
| Output file already exists | Overwrite without prompt |
| Separation fails (model error) | Print error details, exit code 2 |
| Disk full during write | Print error, exit code 2 |

**Design decisions:**
- No retry logic - user can re-run the command if needed
- No partial output cleanup - keeps code simple, user can delete manually

## Technology Choice Rationale

**Why Demucs over alternatives:**
- Best separation quality currently available
- Works well on CPU (just slower than GPU)
- Actively maintained by Meta
- Well-documented, pip-installable

**Alternatives considered:**
- Spleeter (Deezer): Faster but lower quality, more artifacts
- Open-Unmix: Decent quality but smaller community, less documentation
