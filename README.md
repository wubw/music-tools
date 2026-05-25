# Media Tools

A collection of command-line tools for media file analysis:

- **separate-vocals**: Separates vocals from instrumental audio in MP3 files using the Demucs ML model
- **analyze-mp3**: Analyzes MP3 audio quality metrics (bitrate, encoding, spectral analysis, pre-echo detection)
- **analyze-ebook**: Analyzes PDF files to detect if content is text-based or scanned images

## Quick Start

```bash
# 1. Create and activate conda environment
conda env create -f environment.yml
conda activate music-tools

# 2. Analyze a single MP3 file
analyze-mp3 song.mp3

# 3. Analyze all MP3s in a folder (outputs CSV)
analyze-mp3 /path/to/music -o results.csv

# 4. Separate vocals from a song
separate-vocals song.mp3 -o output/

# 5. Analyze a PDF ebook
analyze-ebook book.pdf

# 6. Run tests
pytest -v
```

## Requirements

- [Conda](https://docs.conda.io/en/latest/miniconda.html) or [Mamba](https://mamba.readthedocs.io/)
- [FFmpeg](https://ffmpeg.org/) (installed automatically via conda)

## Dependencies

| Package | Purpose |
|---------|---------|
| `demucs` | ML model for vocal separation |
| `PyMuPDF` | PDF parsing and analysis |
| `mutagen` | MP3 metadata extraction |
| `numpy` | Numerical operations |
| `scipy` | Signal processing |
| `soundfile` | Audio file I/O |
| `pydub` | Audio format conversion |

## Installation

### Option 1: Using Conda (Recommended)

```bash
# Create and activate the environment
conda env create -f environment.yml
conda activate music-tools
```

### Option 2: Using Mamba (Faster)

```bash
mamba env create -f environment.yml
conda activate music-tools
```

### Option 3: Manual Installation

Requires Python 3.9-3.12 (Python 3.13+ has compatibility issues with pydub).

```bash
# Create a virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/macOS)
source venv/bin/activate

# Install FFmpeg (required for MP3 processing)
# Windows: download from https://ffmpeg.org/download.html
# macOS: brew install ffmpeg
# Linux: sudo apt install ffmpeg

# Install dependencies
pip install -e ".[dev]"
```

## Usage

### Quality Analysis

Analyze MP3 audio quality for single files or entire directories.

#### Command Reference

```
analyze-mp3 <input> [options]

Arguments:
  input              MP3 file or directory to analyze

Options:
  -o, --output FILE  Output CSV file (for directory input)
  --json             Output as JSON (single file only)
  --detailed         Include spectral and pre-echo analysis
  -q, --quiet        Suppress progress output
  -h, --help         Show help message
```

#### Single File Analysis

```bash
# Basic analysis (text output)
analyze-mp3 song.mp3

# JSON output
analyze-mp3 song.mp3 --json

# Detailed analysis (includes spectral and pre-echo analysis)
analyze-mp3 song.mp3 --detailed

# Detailed analysis with JSON output
analyze-mp3 song.mp3 --detailed --json
```

#### Batch Analysis (Directory)

Analyze all MP3 files in a directory recursively and output results to CSV:

```bash
# Analyze all MP3s in a folder (outputs to quality_analysis.csv in the folder)
analyze-mp3 /path/to/music

# Specify output CSV file
analyze-mp3 /path/to/music -o results.csv

# Include detailed spectral and pre-echo analysis
analyze-mp3 /path/to/music -o results.csv --detailed

# Quiet mode (suppress progress output)
analyze-mp3 /path/to/music -o results.csv -q
```

**Batch Mode Progress Output:**
```
Found 156 MP3 file(s)
Output: results.csv

[1/156] Analyzing: song1.mp3
[2/156] Analyzing: song2.mp3
[3/156] Analyzing: subfolder/song3.mp3
...
[156/156] Analyzing: another/deep/folder/song156.mp3

Complete: 154 succeeded, 2 failed
Results saved to: results.csv
```

#### Output Examples

**Text Output (Single File):**
```
File: song.mp3
Duration: 3:42
Bitrate: 320 kbps
Sample Rate: 44100 Hz
Channels: Stereo
Encoding: CBR
```

**Detailed Text Output:**
```
File: song.mp3
Duration: 3:42
Bitrate: 320 kbps
Sample Rate: 44100 Hz
Channels: Stereo
Encoding: CBR

Spectral Analysis:
  Frequency Cutoff: ~20100 Hz
  Quality Rating: Excellent

Pre-echo Analysis:
  Transients Detected: 47
  Pre-echo Score: 0.12 (Low)
```

**JSON Output:**
```json
{
  "file": "song.mp3",
  "duration_seconds": 222.5,
  "bitrate_kbps": 320,
  "sample_rate_hz": 44100,
  "channels": 2,
  "encoding": "CBR",
  "spectral": {
    "frequency_cutoff_hz": 20100,
    "quality_rating": "excellent"
  },
  "pre_echo": {
    "transient_count": 47,
    "score": 0.12,
    "rating": "low"
  }
}
```

**CSV Output (Batch Mode):**
```csv
file,path,status,duration_seconds,bitrate_kbps,sample_rate_hz,channels,encoding,frequency_cutoff_hz,quality_rating,transient_count,pre_echo_score,pre_echo_rating
song1.mp3,/music/song1.mp3,ok,222.5,320,44100,2,CBR,20100,excellent,47,0.12,low
song2.mp3,/music/song2.mp3,ok,185.3,256,44100,2,VBR,19500,good,32,0.08,low
song3.mp3,/music/subfolder/song3.mp3,ok,301.2,128,44100,2,CBR,16000,fair,28,0.15,moderate
bad_file.mp3,/music/bad_file.mp3,error,,,,,,,,,,"Failed to read file"
```

### Vocal Separation

Separate vocals from instrumental audio using the Demucs ML model.

#### Command Reference

```
separate-vocals <input> [options]

Arguments:
  input                    Input MP3 file

Options:
  -o, --output DIR         Output directory (default: current directory)
  --vocals-only            Only output vocals track
  --instrumental-only      Only output instrumental track
  -v, --verbose            Show progress info
  -h, --help               Show help message
```

#### Examples

```bash
# Basic usage - outputs to current directory
separate-vocals song.mp3

# Specify output directory
separate-vocals song.mp3 -o ./output

# Only output vocals track
separate-vocals song.mp3 --vocals-only

# Only output instrumental track
separate-vocals song.mp3 --instrumental-only

# Show progress
separate-vocals song.mp3 -v
```

**Output:** Creates `{filename}_vocals.wav` and `{filename}_instrumental.wav` files.

### Ebook Analysis

Analyze PDF files to determine if they contain extractable text or scanned images.

#### Command Reference

```
analyze-ebook <input> [options]

Arguments:
  input              PDF file or directory to analyze

Options:
  -o, --output FILE  Output CSV file (for directory input)
  --json             Output as JSON (single file only)
  -q, --quiet        Suppress progress output
  -h, --help         Show help message
```

#### Single File Analysis

```bash
# Basic analysis (text output)
analyze-ebook book.pdf

# JSON output
analyze-ebook book.pdf --json
```

#### Batch Analysis (Directory)

Analyze all PDF files in a directory recursively and output results to CSV:

```bash
# Analyze all PDFs in a folder (outputs to ebook_analysis.csv in the folder)
analyze-ebook /path/to/ebooks

# Specify output CSV file
analyze-ebook /path/to/ebooks -o results.csv

# Quiet mode (suppress progress output)
analyze-ebook /path/to/ebooks -o results.csv -q
```

**Batch Mode Progress Output:**
```
Found 45 PDF file(s)
Output: results.csv

[1/45] Analyzing: book1.pdf
[2/45] Analyzing: book2.pdf
...
[45/45] Analyzing: subfolder/book45.pdf

Complete: 43 succeeded, 2 failed
  Text-based: 30
  Scanned: 10
  Mixed: 3
Results saved to: results.csv
```

#### Output Examples

**Text Output:**
```
File: book.pdf
Pages: 150

Content Type: TEXT (95% confidence)

Statistics:
  Total text characters: 450,000
  Avg text per page: 3,000 chars
  Total images: 25
  Avg image coverage: 5%
  Pages with text: 150/150 (100%)
  Pages with images: 20/150 (13%)

Recommendation: This PDF contains extractable text. No OCR needed.
```

**Scanned PDF Output:**
```
File: scanned_book.pdf
Pages: 200

Content Type: SCANNED (90% confidence)

Statistics:
  Total text characters: 500
  Avg text per page: 2 chars
  Total images: 200
  Avg image coverage: 95%
  Pages with text: 5/200 (2%)
  Pages with images: 200/200 (100%)

Recommendation: This PDF appears to be scanned images. Consider using OCR to extract text.
```

**JSON Output:**
```json
{
  "file": "book.pdf",
  "total_pages": 150,
  "content_type": "text",
  "confidence": 0.95,
  "statistics": {
    "total_text_chars": 450000,
    "avg_text_per_page": 3000,
    "total_images": 25,
    "avg_image_coverage": 0.05,
    "pages_with_text": 150,
    "pages_with_images": 20,
    "text_page_ratio": 1.0,
    "image_page_ratio": 0.13
  }
}
```

**CSV Output (Batch Mode):**
```csv
file,path,status,total_pages,content_type,confidence,total_text_chars,avg_text_per_page,total_images,avg_image_coverage,pages_with_text,pages_with_images,text_page_ratio,image_page_ratio
book1.pdf,/ebooks/book1.pdf,ok,150,text,0.95,450000,3000,25,0.05,150,20,1.0,0.13
book2.pdf,/ebooks/book2.pdf,ok,200,scanned,0.9,500,2,200,0.95,5,200,0.02,1.0
book3.pdf,/ebooks/subfolder/book3.pdf,ok,75,mixed,0.5,15000,200,50,0.4,40,50,0.53,0.67
```

## Running Tests

### Run All Tests

```bash
pytest
```

### Run Tests with Verbose Output

```bash
pytest -v
```

### Run Specific Test Files

```bash
# Vocal separation tests
pytest tests/test_cli.py tests/test_separator.py -v

# MP3 analyzer tests
pytest tests/test_analyze_mp3.py tests/test_analyze_mp3_cli.py -v

# Ebook analyzer tests
pytest tests/test_analyze_ebook.py -v
```

### Run a Single Test

```bash
pytest tests/test_cli.py::test_parse_args_minimal -v
```

### Test Coverage

```bash
pip install pytest-cov
pytest --cov=src --cov-report=html
```

**Note:** Tests require a test MP3 file at `tests/fixtures/test.mp3`. Some tests (especially vocal separation) may be slow due to ML model inference on CPU.

## Project Structure

```
media-tools/
├── src/
│   ├── separate_vocals/       # Vocal separation module
│   │   ├── __init__.py
│   │   ├── cli.py             # CLI entry point
│   │   └── separator.py       # Audio separation logic (Demucs)
│   │
│   ├── analyze_mp3/           # MP3 quality analysis module
│   │   ├── __init__.py
│   │   ├── cli.py             # CLI entry point
│   │   ├── analyzer.py        # High-level analysis orchestration
│   │   └── metrics.py         # Individual metric implementations
│   │
│   └── analyze_ebook/         # PDF ebook analysis module
│       ├── __init__.py
│       ├── cli.py             # CLI entry point
│       └── analyzer.py        # PDF content type detection
│
├── tests/
│   ├── fixtures/
│   │   └── test.mp3           # Test audio file
│   ├── test_cli.py            # Vocal separation CLI tests
│   ├── test_separator.py      # Separation logic tests
│   ├── test_analyze_mp3.py    # MP3 analyzer tests
│   ├── test_analyze_mp3_cli.py
│   └── test_analyze_ebook.py  # Ebook analyzer tests
│
├── docs/
│   └── mp3-audio-quality.md   # Documentation on MP3 quality metrics
│
├── environment.yml            # Conda environment specification
├── pyproject.toml             # Package configuration
├── CLAUDE.md                  # Development guidelines
└── README.md                  # This file
```

## Quality Metrics Explained

| Metric | Description | Good Values |
|--------|-------------|-------------|
| **Bitrate** | Data per second (kbps) | 256-320 kbps |
| **Sample Rate** | Samples per second (Hz) | 44100 Hz (CD quality) |
| **Encoding** | CBR (constant) or VBR (variable) | VBR typically more efficient |
| **Frequency Cutoff** | Highest preserved frequency | >18 kHz (good), >20 kHz (excellent) |
| **Pre-echo Score** | Artifacts before transients | <0.05 (low), <0.15 (moderate) |

### Quality Ratings

| Rating | Frequency Cutoff | Typical Bitrate |
|--------|------------------|-----------------|
| Excellent | >= 20 kHz | 320 kbps |
| Good | >= 18 kHz | 256 kbps |
| Fair | >= 16 kHz | 192 kbps |
| Poor | < 16 kHz | 128 kbps or lower |

### Pre-echo Ratings

| Rating | Score | Description |
|--------|-------|-------------|
| None | 0 | No transients detected |
| Low | < 0.05 | Minimal artifacts |
| Moderate | 0.05 - 0.15 | Some audible artifacts |
| High | > 0.15 | Significant artifacts |

See `docs/mp3-audio-quality.md` for detailed explanations.

## Ebook Content Type Detection

The `analyze-ebook` tool classifies PDFs into three categories:

| Content Type | Description | Indicators |
|--------------|-------------|------------|
| **TEXT** | Searchable, extractable text | High char count, >50% pages with text |
| **SCANNED** | Image-based pages (photos of text) | Low char count, >80% pages with images, high image coverage |
| **MIXED** | Combination of both | Some text pages, some scanned pages |

### When to Use OCR

| Content Type | OCR Needed? |
|--------------|-------------|
| TEXT | No - text is already extractable |
| SCANNED | Yes - use OCR tools like Tesseract or Adobe Acrobat |
| MIXED | Partial - only for scanned pages |

## Troubleshooting

### "No module named 'audioop'" Error

This occurs on Python 3.13+ where the `audioop` module was removed. Solution:
- Use Python 3.12 or earlier (recommended: use the conda environment)
- Or install `pyaudioop`: `pip install pyaudioop`

### FFmpeg Not Found

Ensure FFmpeg is installed and in your PATH:
- **Conda:** `conda install -c conda-forge ffmpeg`
- **Windows:** Download from https://ffmpeg.org/download.html
- **macOS:** `brew install ffmpeg`
- **Linux:** `sudo apt install ffmpeg`

### Slow Vocal Separation

Vocal separation uses CPU by default which is slow. For faster processing:
- Use a machine with a CUDA-capable GPU
- Install PyTorch with CUDA support

### CSV File Has Errors

If some files fail during batch analysis, the CSV will include rows with `status=error` and an `error` column with the failure reason. Common causes:
- Corrupted MP3 files
- Files with DRM protection
- Insufficient disk space for temporary files

## Test Summary

The project includes **84 automated tests** covering:
- 20 ebook analyzer tests
- 23 MP3 analyzer tests
- 23 MP3 analyzer CLI tests
- 11 vocal separation CLI tests
- 7 separator tests

## License

MIT
