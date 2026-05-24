"""Tests for analyze_mp3.analyzer module."""

import pytest
import numpy as np
from pathlib import Path


def test_get_file_info_returns_metadata():
    """Test that get_file_info extracts MP3 metadata."""
    from analyze_mp3.metrics import get_file_info

    info = get_file_info(Path("tests/fixtures/test.mp3"))

    assert "bitrate_kbps" in info
    assert "sample_rate_hz" in info
    assert "duration_seconds" in info
    assert "channels" in info
    assert "encoding_mode" in info

    assert info["bitrate_kbps"] > 0
    assert info["sample_rate_hz"] > 0
    assert info["duration_seconds"] > 0
    assert info["channels"] in (1, 2)
    assert info["encoding_mode"] in ("CBR", "VBR", "ABR")


def test_estimate_frequency_cutoff():
    """Test frequency cutoff estimation."""
    from analyze_mp3.metrics import estimate_frequency_cutoff

    sr = 44100
    # Create test signal with frequencies up to 15kHz
    t = np.linspace(0, 1, sr, dtype=np.float32)
    # Sum of sine waves at various frequencies
    audio = (
        np.sin(2 * np.pi * 1000 * t) +  # 1kHz
        np.sin(2 * np.pi * 5000 * t) +  # 5kHz
        np.sin(2 * np.pi * 10000 * t) + # 10kHz
        np.sin(2 * np.pi * 15000 * t)   # 15kHz
    ) / 4

    cutoff = estimate_frequency_cutoff(audio, sr)

    # Should detect energy up to at least 15kHz
    assert cutoff >= 14000
    assert cutoff <= sr / 2


def test_estimate_frequency_cutoff_stereo():
    """Test frequency cutoff with stereo audio."""
    from analyze_mp3.metrics import estimate_frequency_cutoff

    sr = 44100
    t = np.linspace(0, 1, sr, dtype=np.float32)
    mono = np.sin(2 * np.pi * 10000 * t)
    stereo = np.stack([mono, mono])  # (2, samples)

    cutoff = estimate_frequency_cutoff(stereo, sr)

    assert cutoff > 0
    assert cutoff <= sr / 2


def test_detect_pre_echo():
    """Test pre-echo detection."""
    from analyze_mp3.metrics import detect_pre_echo

    sr = 44100
    # Create signal: silence + transient + decay
    silence = np.zeros(sr // 2, dtype=np.float32)
    transient = np.zeros(sr // 2, dtype=np.float32)
    transient[0:100] = np.linspace(1, 0, 100)  # Sharp attack with decay

    audio = np.concatenate([silence, transient])

    result = detect_pre_echo(audio, sr)

    assert "transient_count" in result
    assert "pre_echo_score" in result
    assert "rating" in result
    assert result["rating"] in ("none", "low", "moderate", "high")


def test_detect_pre_echo_no_transients():
    """Test pre-echo detection with no transients."""
    from analyze_mp3.metrics import detect_pre_echo

    sr = 44100
    # Constant low-level noise
    audio = np.random.randn(sr).astype(np.float32) * 0.001

    result = detect_pre_echo(audio, sr)

    assert result["transient_count"] == 0
    assert result["pre_echo_score"] == 0.0
    assert result["rating"] == "none"


def test_get_quality_rating():
    """Test quality rating based on cutoff frequency."""
    from analyze_mp3.metrics import get_quality_rating

    assert get_quality_rating(22000) == "excellent"
    assert get_quality_rating(20000) == "excellent"
    assert get_quality_rating(19000) == "good"
    assert get_quality_rating(18000) == "good"
    assert get_quality_rating(17000) == "fair"
    assert get_quality_rating(16000) == "fair"
    assert get_quality_rating(14000) == "poor"


def test_load_audio():
    """Test audio loading."""
    from analyze_mp3.analyzer import load_audio

    audio, sr = load_audio(Path("tests/fixtures/test.mp3"))

    assert isinstance(audio, np.ndarray)
    assert audio.ndim == 2  # (channels, samples)
    assert audio.shape[0] in (1, 2)  # mono or stereo
    assert sr > 0


def test_analyze_mp3_returns_dict():
    """Test analyze_mp3 returns expected structure."""
    from analyze_mp3.analyzer import analyze_mp3

    results = analyze_mp3(Path("tests/fixtures/test.mp3"))

    assert "file" in results
    assert "duration_seconds" in results
    assert "bitrate_kbps" in results
    assert "sample_rate_hz" in results
    assert "channels" in results
    assert "encoding" in results


def test_analyze_mp3_detailed():
    """Test analyze_mp3 with detailed flag."""
    from analyze_mp3.analyzer import analyze_mp3

    results = analyze_mp3(Path("tests/fixtures/test.mp3"), detailed=True)

    assert "spectral" in results
    assert "frequency_cutoff_hz" in results["spectral"]
    assert "quality_rating" in results["spectral"]

    assert "pre_echo" in results
    assert "transient_count" in results["pre_echo"]
    assert "score" in results["pre_echo"]
    assert "rating" in results["pre_echo"]


def test_format_duration():
    """Test duration formatting."""
    from analyze_mp3.analyzer import format_duration

    assert format_duration(65) == "1:05"
    assert format_duration(3661) == "1:01:01"
    assert format_duration(0) == "0:00"
    assert format_duration(59) == "0:59"


def test_format_results_text():
    """Test text formatting of results."""
    from analyze_mp3.analyzer import format_results

    results = {
        "file": "test.mp3",
        "duration_seconds": 180.5,
        "bitrate_kbps": 320,
        "sample_rate_hz": 44100,
        "channels": 2,
        "encoding": "CBR",
    }

    output = format_results(results, "text")

    assert "test.mp3" in output
    assert "320 kbps" in output
    assert "44100 Hz" in output
    assert "Stereo" in output
    assert "CBR" in output


def test_format_results_json():
    """Test JSON formatting of results."""
    import json
    from analyze_mp3.analyzer import format_results

    results = {
        "file": "test.mp3",
        "duration_seconds": 180.5,
        "bitrate_kbps": 320,
        "sample_rate_hz": 44100,
        "channels": 2,
        "encoding": "CBR",
    }

    output = format_results(results, "json")
    parsed = json.loads(output)

    assert parsed == results


def test_format_results_detailed():
    """Test text formatting with detailed results."""
    from analyze_mp3.analyzer import format_results

    results = {
        "file": "test.mp3",
        "duration_seconds": 180.5,
        "bitrate_kbps": 320,
        "sample_rate_hz": 44100,
        "channels": 2,
        "encoding": "CBR",
        "spectral": {
            "frequency_cutoff_hz": 20100,
            "quality_rating": "excellent",
        },
        "pre_echo": {
            "transient_count": 47,
            "score": 0.12,
            "rating": "low",
        },
    }

    output = format_results(results, "text")

    assert "Spectral Analysis" in output
    assert "20100 Hz" in output
    assert "Excellent" in output
    assert "Pre-echo Analysis" in output
    assert "47" in output
    assert "0.12" in output


def test_find_mp3_files():
    """Test recursive MP3 file discovery."""
    from analyze_mp3.analyzer import find_mp3_files

    mp3_files = find_mp3_files(Path("tests/fixtures"))

    assert len(mp3_files) >= 1
    assert all(f.suffix.lower() == ".mp3" for f in mp3_files)
    assert Path("tests/fixtures/test.mp3") in mp3_files


def test_find_mp3_files_empty_dir(tmp_path):
    """Test find_mp3_files with empty directory."""
    from analyze_mp3.analyzer import find_mp3_files

    mp3_files = find_mp3_files(tmp_path)

    assert mp3_files == []


def test_analyze_batch():
    """Test batch analysis of multiple files."""
    from analyze_mp3.analyzer import analyze_batch

    files = [Path("tests/fixtures/test.mp3")]
    results = analyze_batch(files)

    assert len(results) == 1
    assert results[0]["status"] == "ok"
    assert "path" in results[0]
    assert "file" in results[0]


def test_analyze_batch_with_progress():
    """Test batch analysis with progress callback."""
    from analyze_mp3.analyzer import analyze_batch

    progress_calls = []

    def callback(current, total, path):
        progress_calls.append((current, total, path))

    files = [Path("tests/fixtures/test.mp3")]
    results = analyze_batch(files, progress_callback=callback)

    assert len(progress_calls) == 1
    assert progress_calls[0][0] == 1  # current
    assert progress_calls[0][1] == 1  # total


def test_analyze_batch_handles_errors(tmp_path):
    """Test batch analysis handles invalid files gracefully."""
    from analyze_mp3.analyzer import analyze_batch

    # Create a fake MP3 file
    fake_mp3 = tmp_path / "fake.mp3"
    fake_mp3.write_text("not a real mp3")

    files = [fake_mp3]
    results = analyze_batch(files)

    assert len(results) == 1
    assert results[0]["status"] == "error"
    assert "error" in results[0]


def test_results_to_csv_row():
    """Test flattening results to CSV row."""
    from analyze_mp3.analyzer import results_to_csv_row

    results = {
        "file": "test.mp3",
        "path": "/path/to/test.mp3",
        "status": "ok",
        "duration_seconds": 180.5,
        "bitrate_kbps": 320,
        "sample_rate_hz": 44100,
        "channels": 2,
        "encoding": "CBR",
    }

    row = results_to_csv_row(results)

    assert row["file"] == "test.mp3"
    assert row["path"] == "/path/to/test.mp3"
    assert row["bitrate_kbps"] == 320


def test_results_to_csv_row_detailed():
    """Test flattening detailed results to CSV row."""
    from analyze_mp3.analyzer import results_to_csv_row

    results = {
        "file": "test.mp3",
        "path": "/path/to/test.mp3",
        "status": "ok",
        "duration_seconds": 180.5,
        "bitrate_kbps": 320,
        "sample_rate_hz": 44100,
        "channels": 2,
        "encoding": "CBR",
        "spectral": {
            "frequency_cutoff_hz": 20100,
            "quality_rating": "excellent",
        },
        "pre_echo": {
            "transient_count": 47,
            "score": 0.12,
            "rating": "low",
        },
    }

    row = results_to_csv_row(results, detailed=True)

    assert row["frequency_cutoff_hz"] == 20100
    assert row["quality_rating"] == "excellent"
    assert row["transient_count"] == 47
    assert row["pre_echo_score"] == 0.12


def test_format_results_csv():
    """Test CSV formatting of batch results."""
    from analyze_mp3.analyzer import format_results_csv

    results_list = [
        {
            "file": "test1.mp3",
            "path": "/path/to/test1.mp3",
            "status": "ok",
            "duration_seconds": 180.5,
            "bitrate_kbps": 320,
            "sample_rate_hz": 44100,
            "channels": 2,
            "encoding": "CBR",
        },
        {
            "file": "test2.mp3",
            "path": "/path/to/test2.mp3",
            "status": "ok",
            "duration_seconds": 240.0,
            "bitrate_kbps": 256,
            "sample_rate_hz": 44100,
            "channels": 2,
            "encoding": "VBR",
        },
    ]

    csv_output = format_results_csv(results_list)

    assert "file,path,status" in csv_output
    assert "test1.mp3" in csv_output
    assert "test2.mp3" in csv_output
    assert "320" in csv_output
    assert "256" in csv_output


def test_format_results_csv_empty():
    """Test CSV formatting with empty results."""
    from analyze_mp3.analyzer import format_results_csv

    csv_output = format_results_csv([])

    assert csv_output == ""


def test_write_results_csv(tmp_path):
    """Test writing CSV to file."""
    from analyze_mp3.analyzer import write_results_csv

    results_list = [
        {
            "file": "test.mp3",
            "path": "/path/to/test.mp3",
            "status": "ok",
            "duration_seconds": 180.5,
            "bitrate_kbps": 320,
            "sample_rate_hz": 44100,
            "channels": 2,
            "encoding": "CBR",
        },
    ]

    output_path = tmp_path / "results.csv"
    write_results_csv(results_list, output_path)

    assert output_path.exists()
    content = output_path.read_text()
    assert "test.mp3" in content
    assert "320" in content
