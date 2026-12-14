"""Generate a PNG spectrogram from an uncompressed 16-bit PCM WAV."""
import argparse
from array import array
import cmath
import math
from pathlib import Path
import struct
import sys
import wave
import zlib


def fft(samples):
    """Compute the radix-2 discrete Fourier transform."""
    size = len(samples)
    if not size or size & (size - 1):
        raise ValueError("FFT size must be a power of two")
    bins = [complex(sample) for sample in samples]
    reverse = 0
    for index in range(1, size):
        bit = size >> 1
        while reverse & bit:
            reverse ^= bit
            bit >>= 1
        reverse ^= bit
        if index < reverse:
            bins[index], bins[reverse] = bins[reverse], bins[index]
    span = 2
    while span <= size:
        half = span // 2
        for offset in range(half):
            rotation = cmath.exp(-2j * math.pi * offset / span)
            for index in range(offset, size, span):
                even = bins[index]
                odd = rotation * bins[index + half]
                bins[index], bins[index + half] = even + odd, even - odd
        span *= 2
    return bins


def read_wav(path):
    with wave.open(str(path), "rb") as audio:
        if audio.getsampwidth() != 2:
            raise ValueError("Use a 16-bit PCM WAV file")
        rate = audio.getframerate()
        channels = audio.getnchannels()
        if audio.getnframes() > rate * 120:
            raise ValueError("Use a clip up to 120 seconds long")
        samples = array("h", audio.readframes(audio.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    mono = [sum(samples[i:i + channels]) / (32768 * channels)
            for i in range(0, len(samples) - channels + 1, channels)]
    if not mono:
        raise ValueError("WAV file contains no samples")
    return rate, mono


def spectrum(samples, size, width, highest_bin):
    window = [0.5 - 0.5 * math.cos(2 * math.pi * i / (size - 1)) for i in range(size)]
    last_start = max(0, len(samples) - size)
    columns = []
    for column in range(width):
        start = round(last_start * column / max(1, width - 1))
        frame = samples[start:start + size]
        frame.extend([0.0] * (size - len(frame)))
        bins = fft([value * weight for value, weight in zip(frame, window)])
        columns.append([abs(value) * (4 / size) for value in bins[:highest_bin + 1]])
    return columns


PALETTE = [(11, 10, 30), (36, 22, 80), (110, 38, 128),
           (208, 57, 106), (252, 139, 75), (255, 244, 179)]


def color(amplitude):
    db = 20 * math.log10(max(amplitude, 1e-10))
    position = max(0, min(1, (db + 65) / 65)) * (len(PALETTE) - 1)
    low = min(int(position), len(PALETTE) - 2)
    fraction = position - low
    return bytes(round(a + (b - a) * fraction) for a, b in zip(PALETTE[low], PALETTE[low + 1]))


def png_chunk(kind, payload):
    data = kind + payload
    return struct.pack(">I", len(payload)) + data + struct.pack(">I", zlib.crc32(data))


def write_png(path, columns):
    width = len(columns)
    height = len(columns[0])
    pixels = bytearray()
    for row in reversed(range(height)):
        pixels.append(0)
        for column in columns:
            pixels.extend(color(column[row]))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header)
                     + png_chunk(b"IDAT", zlib.compress(pixels)) + png_chunk(b"IEND", b""))


GLYPHS = {
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
}


def make_demo(path):
    rate = 8000
    segment = 1400
    grid = [left + "00" + right for left, right in zip(GLYPHS["H"], GLYPHS["I"])]
    audio = array("h")
    for column in range(len(grid[0])):
        frequencies = [3100 - row * 390 for row, line in enumerate(grid) if line[column] == "1"]
        for index in range(segment):
            envelope = min(1, index / 80, (segment - index - 1) / 80)
            sample = sum(math.sin(2 * math.pi * frequency * index / rate) for frequency in frequencies)
            audio.append(round(sample * envelope * 3800))
    if sys.byteorder != "little":
        audio.byteswap()
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(audio.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wav", type=Path, help="input WAV, or destination WAV with --demo")
    parser.add_argument("png", type=Path, help="destination PNG")
    parser.add_argument("--demo", action="store_true", help="synthesize a WAV containing spectral lettering")
    parser.add_argument("--fft-size", type=int, choices=(512, 1024, 2048, 4096), default=1024)
    parser.add_argument("--width", type=int, choices=range(64, 1601), metavar="64..1600", default=900)
    parser.add_argument("--max-hz", type=int, default=4000)
    args = parser.parse_args()
    try:
        if args.wav.resolve() == args.png.resolve():
            raise ValueError("WAV and PNG paths must be different")
        if args.max_hz < 1:
            raise ValueError("--max-hz must be positive")
        if args.demo:
            make_demo(args.wav)
        rate, samples = read_wav(args.wav)
        highest_bin = min(args.fft_size // 2, args.max_hz * args.fft_size // rate)
        columns = spectrum(samples, args.fft_size, args.width, highest_bin)
        write_png(args.png, columns)
    except (OSError, EOFError, wave.Error, ValueError) as error:
        parser.exit(1, f"signal-atlas: {error}\n")
    print(f"{args.png} | {len(samples) / rate:.2f} s | 0–{highest_bin * rate / args.fft_size:g} Hz")


if __name__ == "__main__":
    main()
