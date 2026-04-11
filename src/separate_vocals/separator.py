"""Audio separation using Demucs."""

from pathlib import Path

import soundfile as sf
import torch
import torchaudio
from demucs.pretrained import get_model
from demucs.apply import apply_model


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


def save_audio(audio: torch.Tensor, output_path: Path) -> None:
    """Save audio tensor to WAV file.

    Args:
        audio: Audio tensor (channels, samples)
        output_path: Path to save WAV file
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Convert tensor to numpy and transpose from (channels, samples) to (samples, channels)
    audio_np = audio.cpu().numpy().T
    sf.write(str(output_path), audio_np, 44100)
