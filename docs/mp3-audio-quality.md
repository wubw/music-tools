# MP3 Audio Quality Analysis

This document covers the key dimensions for analyzing MP3 audio quality.

## Bitrate

Bitrate measures how many bits of data are used per second to store audio. Measured in kbps (kilobits per second).

- 320 kbps = 320,000 bits per second
- Higher bitrate = more data = closer to original quality

| Quality Level | Bitrate | Typical Use |
|---------------|---------|-------------|
| Low | 128 kbps | Streaming, voice |
| Medium | 192 kbps | Casual listening |
| High | 256 kbps | Quality listening |
| Maximum | 320 kbps | Archival, audiophile |

**Example:** A 3-minute song at 320 kbps:
```
320 kbps × 180 seconds = 57,600 kilobits = 7.2 MB
```

## Sample Rate

Sample rate measures how many times per second the audio waveform is captured. Measured in Hz.

- 44.1 kHz = 44,100 samples per second
- Determines the highest frequency that can be captured (Nyquist theorem: maximum frequency = half the sample rate)
- 44.1 kHz captures up to ~22 kHz, covering human hearing range (~20 Hz - 20 kHz)

| Sample Rate | Max Frequency | Typical Use |
|-------------|---------------|-------------|
| 22.05 kHz | ~11 kHz | Voice, low-quality |
| 44.1 kHz | ~22 kHz | CD quality, most music |
| 48 kHz | ~24 kHz | Video, professional |
| 96 kHz | ~48 kHz | High-resolution audio |

**Bitrate vs Sample Rate Analogy:**
- Sample rate = how often you take a photo of a moving object (temporal resolution)
- Bitrate = the JPEG quality setting for each photo (detail per sample)

**Example comparison:**

| Format | Sample Rate | Bitrate |
|--------|-------------|---------|
| CD (WAV) | 44.1 kHz | ~1411 kbps (uncompressed) |
| High-quality MP3 | 44.1 kHz | 320 kbps |
| Low-quality MP3 | 44.1 kHz | 128 kbps |

Both MP3s have the same sample rate, but the 128 kbps version discards more audio information to achieve smaller file size.

## CBR vs VBR Encoding

### CBR (Constant Bitrate)

Uses the same bitrate throughout the entire file.

- Simple passages and complex passages get identical data allocation
- Predictable file size
- Wastes bits on simple sections (silence, sustained notes)

### VBR (Variable Bitrate)

Adjusts bitrate dynamically based on audio complexity.

- Complex passages (drums, multiple instruments) get more bits
- Simple passages (silence, single voice) get fewer bits
- Specified by quality level (V0-V9 in LAME encoder, V0 = highest)

| Aspect | CBR | VBR |
|--------|-----|-----|
| Quality per file size | Lower | Higher |
| File size predictability | Exact | Approximate |
| Streaming compatibility | Better | Good (modern players) |
| Encoding efficiency | Lower | Higher |

**Example:** Encoding a song with dynamic range

```
Song section:        | Intro (quiet) | Chorus (loud) | Bridge (quiet) | Outro (loud) |
CBR 256 kbps:        |     256       |      256      |      256       |     256      |
VBR V2 (~190 avg):   |     128       |      280      |      140       |     260      |
```

VBR allocates bits where they matter most, achieving similar quality at smaller average file size.

**Recommendation:**
- VBR V0 (~245 kbps average) is typically indistinguishable from 320 kbps CBR
- Use CBR for streaming or when exact file size matters
- Use VBR for local storage and best quality-to-size ratio

## Spectral Analysis

Spectrograms visualize audio frequency content over time:
- X-axis: time
- Y-axis: frequency (0 Hz at bottom, higher frequencies toward top)
- Color/brightness: intensity (louder = brighter)

### High-Frequency Cutoff

The most visible MP3 artifact. Encoders remove frequencies above a threshold to save bits.

| Bitrate | Typical Cutoff |
|---------|----------------|
| 128 kbps | ~16 kHz |
| 192 kbps | ~18 kHz |
| 256 kbps | ~20 kHz |
| 320 kbps | ~20+ kHz |

In a spectrogram, this appears as a hard horizontal line where all content above disappears.

### Spectral Holes

Missing chunks of frequency content that existed in the original. Appears as dark spots or gaps where there should be signal.

### Generating a Spectrogram Comparison

```python
import librosa
import librosa.display
import matplotlib.pyplot as plt
import numpy as np

# Load both files
original, sr = librosa.load("original.wav", sr=None)
compressed, sr = librosa.load("compressed.mp3", sr=None)

# Compute and plot spectrograms
fig, axes = plt.subplots(2, 1, figsize=(12, 8))

for ax, audio, title in [(axes[0], original, "Original WAV"),
                          (axes[1], compressed, "MP3 128kbps")]:
    S = librosa.stft(audio)
    S_db = librosa.amplitude_to_db(abs(S), ref=np.max)
    librosa.display.specshow(S_db, sr=sr, x_axis='time', y_axis='hz', ax=ax)
    ax.set_title(title)
    ax.set_ylim(0, 22050)

plt.tight_layout()
plt.savefig("spectrogram_comparison.png")
```

**What to look for:**
- Sharp horizontal cutoff around 16 kHz in low-bitrate MP3
- Less "texture" in high frequencies
- Blurrier transients (vertical lines become less sharp)

## Pre-echo and Post-echo

### What Are Transients?

Sudden, sharp sounds with fast attack:
- Drum hits
- Piano key strikes
- Consonants in speech
- Pick attacks on guitar

### How Pre-echo Occurs

MP3 uses block-based processing (typically 576 or 1152 samples per block). When a transient occurs partway through a block, quantization noise spreads across the entire block:

```
Original audio:
    silence → silence → silence → DRUM HIT → decay
    [        block 1        ][       block 2       ]

Compressed audio:
    noise → noise → noise → DRUM HIT → decay
    [        block 1        ][       block 2       ]
           ↑
    Pre-echo: audible artifact before the hit
```

**Example:** A recording with 500ms silence, then a snare hit:

| Expected | Low-bitrate MP3 result |
|----------|------------------------|
| silence... CRACK | swish-CRACK |

The "swish" is pre-echo - a ghostly, watery sound appearing 5-20ms before the transient.

**Post-echo** is the same effect after the transient - noise smeared into what should be silence or clean decay.

### When Pre-echo Is Most Audible

- Quiet passage followed by loud transient
- Solo percussion with reverb tails
- Acoustic guitar picking
- Castanets, hand claps, rim shots

### When Pre-echo Is Masked

- Busy mixes (other sounds hide the artifact)
- Sustained sounds without sharp attacks
- Higher bitrates

### How Modern Encoders Mitigate Pre-echo

LAME and other modern encoders use:

1. **Short blocks** - Switch to smaller block size when transients detected
2. **Window switching** - Adapt analysis window shape
3. **Bit reservoir** - Borrow bits from simple passages for complex ones

```
With short blocks:
    [b1][b2][b3][b4][DRUM][b6][b7][b8]
                    ↑
    Noise confined to smaller window = less audible pre-echo
```

### Visualizing Pre-echo

```python
import numpy as np
import soundfile as sf
import matplotlib.pyplot as plt

# Create test signal: 1 second silence + impulse + 1 second silence
sr = 44100
silence = np.zeros(sr)
impulse = np.zeros(sr)
impulse[0] = 1.0  # Single sample spike

test_signal = np.concatenate([silence, impulse, silence])
sf.write("transient_test.wav", test_signal, sr)

# Encode to MP3: ffmpeg -i transient_test.wav -b:a 64k transient_test.mp3
# Decode back:   ffmpeg -i transient_test.mp3 transient_decoded.wav

# Load and compare
original, _ = sf.read("transient_test.wav")
decoded, _ = sf.read("transient_decoded.wav")

# Zoom into 50ms before and after the impulse
start = sr - 2205  # 50ms before
end = sr + 2205    # 50ms after

plt.figure(figsize=(12, 4))
plt.plot(original[start:end], label="Original", alpha=0.7)
plt.plot(decoded[start:end], label="MP3 64kbps", alpha=0.7)
plt.axvline(x=2205, color='r', linestyle='--', label="Transient")
plt.legend()
plt.title("Pre-echo Visualization")
plt.xlabel("Samples")
plt.ylabel("Amplitude")
plt.savefig("pre_echo.png")
```

The original shows a clean vertical spike; the MP3 version shows energy "leaking" to the left of the transient.

## Summary

| Dimension | What It Measures | Quality Indicator |
|-----------|------------------|-------------------|
| Bitrate | Data per second | Higher = better |
| Sample Rate | Samples per second | 44.1 kHz sufficient for music |
| CBR/VBR | Encoding strategy | VBR typically more efficient |
| Frequency Cutoff | Highest preserved frequency | Higher cutoff = better |
| Pre-echo | Artifacts before transients | Less = better |
