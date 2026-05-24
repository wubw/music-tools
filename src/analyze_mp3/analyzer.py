"""High-level audio quality analysis orchestration."""

import csv
import io
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from analyze_mp3.metrics import (
    get_file_info,
    estimate_frequency_cutoff,
    detect_pre_echo,
    get_quality_rating,
)


def find_mp3_files(directory: Path) -> list[Path]:
    """Recursively find all MP3 files in a directory.

    Args:
        directory: Directory to search

    Returns:
        List of paths to MP3 files, sorted alphabetically
    """
    mp3_files = list(directory.rglob("*.mp3"))
    mp3_files.extend(directory.rglob("*.MP3"))  # Case-insensitive on some systems
    # Remove duplicates and sort
    mp3_files = sorted(set(mp3_files))
    return mp3_files


def analyze_batch(
    file_paths: list[Path],
    detailed: bool = False,
    progress_callback: callable = None,
) -> list[dict]:
    """Analyze multiple MP3 files.

    Args:
        file_paths: List of paths to MP3 files
        detailed: If True, include spectral and pre-echo analysis
        progress_callback: Optional callback(current, total, file_path) for progress

    Returns:
        List of analysis results dictionaries
    """
    results = []
    total = len(file_paths)

    for i, file_path in enumerate(file_paths):
        if progress_callback:
            progress_callback(i + 1, total, file_path)

        try:
            result = analyze_mp3(file_path, detailed=detailed)
            # Add full path for batch results
            result["path"] = str(file_path)
            result["status"] = "ok"
        except Exception as e:
            result = {
                "file": file_path.name,
                "path": str(file_path),
                "status": "error",
                "error": str(e),
            }

        results.append(result)

    return results


def load_audio(file_path: Path) -> tuple[np.ndarray, int]:
    """Load MP3 file as numpy array.

    Uses ffmpeg to decode MP3 to WAV, then reads with soundfile.

    Args:
        file_path: Path to MP3 file

    Returns:
        Tuple of (audio array [channels, samples], sample rate)
    """
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        # Use ffmpeg to decode MP3 to WAV
        subprocess.run(
            [
                "ffmpeg",
                "-y",  # Overwrite output
                "-i", str(file_path),
                "-acodec", "pcm_s16le",  # 16-bit PCM
                tmp_path,
            ],
            capture_output=True,
            check=True,
        )

        # Read the WAV file
        audio, sr = sf.read(tmp_path, dtype="float32")

        # soundfile returns (samples, channels), transpose to (channels, samples)
        if audio.ndim == 1:
            audio = audio.reshape(1, -1)  # Mono: (samples,) -> (1, samples)
        else:
            audio = audio.T  # Stereo: (samples, channels) -> (channels, samples)

        return audio, sr
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def analyze_mp3(file_path: Path, detailed: bool = False) -> dict:
    """Analyze MP3 audio quality.

    Args:
        file_path: Path to MP3 file
        detailed: If True, include spectral and pre-echo analysis

    Returns:
        Dictionary with analysis results
    """
    # Get basic file info
    info = get_file_info(file_path)

    results = {
        "file": file_path.name,
        "duration_seconds": round(info["duration_seconds"], 2),
        "bitrate_kbps": info["bitrate_kbps"],
        "sample_rate_hz": info["sample_rate_hz"],
        "channels": info["channels"],
        "encoding": info["encoding_mode"],
    }

    if detailed:
        # Load audio for spectral analysis
        audio, sr = load_audio(file_path)

        # Frequency cutoff analysis
        cutoff = estimate_frequency_cutoff(audio, sr)
        results["spectral"] = {
            "frequency_cutoff_hz": round(cutoff),
            "quality_rating": get_quality_rating(cutoff),
        }

        # Pre-echo detection
        pre_echo = detect_pre_echo(audio, sr)
        results["pre_echo"] = {
            "transient_count": pre_echo["transient_count"],
            "score": pre_echo["pre_echo_score"],
            "rating": pre_echo["rating"],
        }
        if pre_echo["worst_pre_echo_time"] is not None:
            results["pre_echo"]["worst_time_seconds"] = pre_echo["worst_pre_echo_time"]

    return results


def format_duration(seconds: float) -> str:
    """Format duration as M:SS or H:MM:SS.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted duration string
    """
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes}:{secs:02d}"


def format_results(results: dict, output_format: str = "text") -> str:
    """Format analysis results for output.

    Args:
        results: Analysis results dictionary
        output_format: "text" or "json"

    Returns:
        Formatted string
    """
    if output_format == "json":
        return json.dumps(results, indent=2)

    # Text format
    lines = [
        f"File: {results['file']}",
        f"Duration: {format_duration(results['duration_seconds'])}",
        f"Bitrate: {results['bitrate_kbps']} kbps",
        f"Sample Rate: {results['sample_rate_hz']} Hz",
        f"Channels: {'Stereo' if results['channels'] == 2 else 'Mono'}",
        f"Encoding: {results['encoding']}",
    ]

    if "spectral" in results:
        lines.append("")
        lines.append("Spectral Analysis:")
        lines.append(f"  Frequency Cutoff: ~{results['spectral']['frequency_cutoff_hz']} Hz")
        lines.append(f"  Quality Rating: {results['spectral']['quality_rating'].title()}")

    if "pre_echo" in results:
        lines.append("")
        lines.append("Pre-echo Analysis:")
        lines.append(f"  Transients Detected: {results['pre_echo']['transient_count']}")
        lines.append(f"  Pre-echo Score: {results['pre_echo']['score']} ({results['pre_echo']['rating'].title()})")

    return "\n".join(lines)


def results_to_csv_row(results: dict, detailed: bool = False) -> dict:
    """Flatten results dictionary to a single-level dict for CSV.

    Args:
        results: Analysis results dictionary
        detailed: Whether detailed fields are included

    Returns:
        Flattened dictionary suitable for CSV row
    """
    row = {
        "file": results.get("file", ""),
        "path": results.get("path", ""),
        "status": results.get("status", "ok"),
        "duration_seconds": results.get("duration_seconds", ""),
        "bitrate_kbps": results.get("bitrate_kbps", ""),
        "sample_rate_hz": results.get("sample_rate_hz", ""),
        "channels": results.get("channels", ""),
        "encoding": results.get("encoding", ""),
    }

    if results.get("status") == "error":
        row["error"] = results.get("error", "")

    if detailed:
        spectral = results.get("spectral", {})
        row["frequency_cutoff_hz"] = spectral.get("frequency_cutoff_hz", "")
        row["quality_rating"] = spectral.get("quality_rating", "")

        pre_echo = results.get("pre_echo", {})
        row["transient_count"] = pre_echo.get("transient_count", "")
        row["pre_echo_score"] = pre_echo.get("score", "")
        row["pre_echo_rating"] = pre_echo.get("rating", "")

    return row


def format_results_csv(results_list: list[dict], detailed: bool = False) -> str:
    """Format batch results as CSV string.

    Args:
        results_list: List of analysis results dictionaries
        detailed: Whether detailed fields are included

    Returns:
        CSV formatted string
    """
    if not results_list:
        return ""

    # Define column order
    columns = [
        "file",
        "path",
        "status",
        "duration_seconds",
        "bitrate_kbps",
        "sample_rate_hz",
        "channels",
        "encoding",
    ]

    if detailed:
        columns.extend([
            "frequency_cutoff_hz",
            "quality_rating",
            "transient_count",
            "pre_echo_score",
            "pre_echo_rating",
        ])

    # Check if any errors occurred
    has_errors = any(r.get("status") == "error" for r in results_list)
    if has_errors:
        columns.append("error")

    # Write CSV to string
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()

    for results in results_list:
        row = results_to_csv_row(results, detailed=detailed)
        writer.writerow(row)

    return output.getvalue()


def write_results_csv(
    results_list: list[dict],
    output_path: Path,
    detailed: bool = False,
) -> None:
    """Write batch results to CSV file.

    Args:
        results_list: List of analysis results dictionaries
        output_path: Path to output CSV file
        detailed: Whether detailed fields are included
    """
    csv_content = format_results_csv(results_list, detailed=detailed)
    output_path.write_text(csv_content, encoding="utf-8")
