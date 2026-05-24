"""Core metric computation functions for MP3 quality analysis."""

from pathlib import Path

import numpy as np
from mutagen.mp3 import MP3
from scipy import signal
from scipy.fft import rfft, rfftfreq


def get_file_info(file_path: Path) -> dict:
    """Extract metadata from MP3 file.

    Args:
        file_path: Path to MP3 file

    Returns:
        Dictionary with bitrate, sample_rate, duration, channels, encoding_mode
    """
    mp3 = MP3(str(file_path))
    info = mp3.info

    # Determine encoding mode (CBR vs VBR)
    # VBR files have bitrate_mode != 0 in mutagen
    # bitrate_mode: 0=unknown/CBR, 1=CBR, 2=VBR, 3=ABR
    if hasattr(info, "bitrate_mode"):
        if info.bitrate_mode == 2:
            encoding_mode = "VBR"
        elif info.bitrate_mode == 3:
            encoding_mode = "ABR"
        else:
            encoding_mode = "CBR"
    else:
        encoding_mode = "CBR"

    # mutagen returns bitrate in bps, convert to kbps
    bitrate_kbps = round(info.bitrate / 1000)

    return {
        "bitrate_kbps": bitrate_kbps,
        "sample_rate_hz": info.sample_rate,
        "duration_seconds": info.length,
        "channels": info.channels,
        "encoding_mode": encoding_mode,
    }


def estimate_frequency_cutoff(audio: np.ndarray, sr: int) -> float:
    """Estimate the high-frequency cutoff of audio.

    MP3 encoding typically removes frequencies above a threshold to save bits.
    This function estimates where that cutoff occurs.

    Args:
        audio: Audio samples as numpy array (mono or first channel used)
        sr: Sample rate in Hz

    Returns:
        Estimated cutoff frequency in Hz
    """
    # Use first channel if stereo
    if audio.ndim > 1:
        audio = audio[0] if audio.shape[0] <= 2 else audio[:, 0]

    # Compute power spectrum using Welch's method for smoothing
    freqs, psd = signal.welch(audio, sr, nperseg=4096)

    # Convert to dB
    psd_db = 10 * np.log10(psd + 1e-10)

    # Find the maximum power level (typically in low-mid frequencies)
    max_db = np.max(psd_db)

    # Look for where power drops significantly below max (threshold: -60 dB from max)
    threshold = max_db - 60

    # Find frequencies above 10 kHz where power is still significant
    high_freq_mask = freqs > 10000
    high_freq_indices = np.where(high_freq_mask)[0]

    if len(high_freq_indices) == 0:
        return sr / 2  # Return Nyquist if no high frequencies

    # Find the highest frequency with power above threshold
    cutoff_freq = 10000.0  # Default
    for i in reversed(high_freq_indices):
        if psd_db[i] > threshold:
            cutoff_freq = freqs[i]
            break

    return float(cutoff_freq)


def detect_pre_echo(audio: np.ndarray, sr: int) -> dict:
    """Detect pre-echo artifacts in audio.

    Pre-echo occurs when MP3 encoding causes quantization noise to spread
    before transients (sudden loud sounds like drum hits).

    Args:
        audio: Audio samples as numpy array
        sr: Sample rate in Hz

    Returns:
        Dictionary with transient_count, pre_echo_score, worst_pre_echo_time
    """
    # Use first channel if stereo
    if audio.ndim > 1:
        audio = audio[0] if audio.shape[0] <= 2 else audio[:, 0]

    # Compute envelope using Hilbert transform
    analytic_signal = signal.hilbert(audio)
    envelope = np.abs(analytic_signal)

    # Smooth envelope
    window_size = int(sr * 0.005)  # 5ms window
    if window_size > 0:
        envelope = np.convolve(envelope, np.ones(window_size) / window_size, mode='same')

    # Find transients (sharp increases in envelope)
    # Compute derivative of envelope
    envelope_diff = np.diff(envelope)

    # Find peaks in the derivative (transients)
    # Threshold: significant increase relative to local RMS
    rms = np.sqrt(np.mean(envelope ** 2))
    transient_threshold = rms * 3

    # Find transient locations
    transient_indices = signal.find_peaks(
        envelope_diff,
        height=transient_threshold,
        distance=int(sr * 0.05)  # Minimum 50ms between transients
    )[0]

    transient_count = len(transient_indices)

    if transient_count == 0:
        return {
            "transient_count": 0,
            "pre_echo_score": 0.0,
            "worst_pre_echo_time": None,
            "rating": "none",
        }

    # Analyze pre-echo for each transient
    pre_echo_scores = []
    pre_echo_window = int(sr * 0.020)  # 20ms before transient
    analysis_window = int(sr * 0.005)  # 5ms analysis

    for idx in transient_indices:
        if idx < pre_echo_window:
            continue

        # Energy just before transient (potential pre-echo region)
        pre_start = idx - pre_echo_window
        pre_end = idx - analysis_window
        if pre_end <= pre_start:
            continue

        pre_energy = np.mean(envelope[pre_start:pre_end] ** 2)

        # Energy at transient
        trans_end = min(idx + analysis_window, len(envelope))
        transient_energy = np.mean(envelope[idx:trans_end] ** 2)

        if transient_energy > 0:
            # Ratio of pre-echo energy to transient energy
            score = pre_energy / transient_energy
            pre_echo_scores.append((score, idx / sr))

    if not pre_echo_scores:
        return {
            "transient_count": transient_count,
            "pre_echo_score": 0.0,
            "worst_pre_echo_time": None,
            "rating": "none",
        }

    # Average pre-echo score
    avg_score = np.mean([s[0] for s in pre_echo_scores])

    # Find worst pre-echo
    worst_score, worst_time = max(pre_echo_scores, key=lambda x: x[0])

    # Rate the pre-echo (lower is better)
    if avg_score < 0.05:
        rating = "low"
    elif avg_score < 0.15:
        rating = "moderate"
    else:
        rating = "high"

    return {
        "transient_count": transient_count,
        "pre_echo_score": round(avg_score, 3),
        "worst_pre_echo_time": round(worst_time, 3),
        "rating": rating,
    }


def get_quality_rating(cutoff_hz: float) -> str:
    """Rate audio quality based on frequency cutoff.

    Args:
        cutoff_hz: Estimated frequency cutoff in Hz

    Returns:
        Quality rating string
    """
    if cutoff_hz >= 20000:
        return "excellent"
    elif cutoff_hz >= 18000:
        return "good"
    elif cutoff_hz >= 16000:
        return "fair"
    else:
        return "poor"
