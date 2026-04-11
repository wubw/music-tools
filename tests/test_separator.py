import pytest
from pathlib import Path
import tempfile
import soundfile as sf
import torch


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


def test_separate_returns_vocals_and_instrumental():
    from separate_vocals.separator import separate

    vocals, instrumental = separate(Path("tests/fixtures/test.mp3"))

    # Both should be tensors with shape (channels, samples)
    assert vocals.dim() == 2
    assert instrumental.dim() == 2
    assert vocals.shape[0] == 2  # stereo
    assert instrumental.shape[0] == 2  # stereo
    # Both should have same length
    assert vocals.shape[1] == instrumental.shape[1]


def test_save_audio_creates_wav_file():
    from separate_vocals.separator import load_audio, save_audio

    audio, sr = load_audio(Path("tests/fixtures/test.mp3"))

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "output.wav"
        save_audio(audio, output_path)

        assert output_path.exists()

        # Verify it's readable
        loaded_np, loaded_sr = sf.read(output_path, always_2d=True)
        loaded = torch.from_numpy(loaded_np.T).float()
        assert loaded_sr == 44100
        assert loaded.shape == audio.shape
