# Signal Atlas

Signal Atlas turns a WAV recording into a spectrogram using only the Python standard library. The demo synthesizes a short sound that spells **HI** in the frequency domain.

![Spectrogram with HI spelled out in horizontal bands](demo.png)

## Run it

Use Python 3.10 or newer. Generate the demo from scratch:

```sh
python3 signal_atlas.py --demo demo.wav demo.png
```

Analyze your own uncompressed 16-bit PCM WAV recording of up to two minutes:

```sh
python3 signal_atlas.py recording.wav recording.png --max-hz 6000
```

Time runs left to right, frequency increases from bottom to top, and brighter pixels mean stronger energy. The command prints the clip duration and the frequency range shown. Choose a larger `--fft-size` to distinguish closer frequencies or a smaller one to distinguish shorter events.

## How it works

1. Decode PCM samples and average channels into mono.
2. Sample overlapping or spaced frames across the recording and apply a Hann window.
3. Run an iterative radix-2 FFT on each frame.
4. Convert magnitudes to decibels and encode the heatmap as a PNG with CRC-checked chunks.

The demo does the reverse conceptually. Each lit pixel in a letter selects a sine tone for that time slice, with lower rows assigned lower frequencies. Short fades soften transitions between slices.

## Tests

```sh
python3 -m unittest -v
```

The suite verifies that the FFT recovers a known tone and that the command produces a PNG of the expected size from synthesized audio.
