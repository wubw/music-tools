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
