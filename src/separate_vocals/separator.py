"""Audio separation using Demucs."""

from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio
from demucs.pretrained import get_model
from demucs.apply import apply_model
from pydub import AudioSegment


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

    # Load MP3 using pydub (wraps ffmpeg, handles MP3 reliably)
    audio_seg = AudioSegment.from_mp3(str(file_path))
    sr = audio_seg.frame_rate
    samples = np.array(audio_seg.get_array_of_samples(), dtype=np.float32)
    # Normalize from int16 range to [-1.0, 1.0]
    samples = samples / 32768.0
    # Reshape to (samples, channels) then transpose to (channels, samples)
    samples = samples.reshape(-1, audio_seg.channels)
    audio = torch.from_numpy(samples.T)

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
