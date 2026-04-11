"""Audio separation using Demucs."""

from pathlib import Path

import soundfile as sf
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

    # Load audio using soundfile
    audio_data, sr = sf.read(str(file_path), always_2d=True)
    # Convert to tensor and transpose to [channels, samples]
    audio = torch.from_numpy(audio_data.T).float()

    # Ensure stereo
    if audio.shape[0] == 1:
        audio = audio.repeat(2, 1)

    # Resample to 44100 if needed
    if sr != 44100:
        resampler = torchaudio.transforms.Resample(sr, 44100)
        audio = resampler(audio)
        sr = 44100

    return audio, sr
