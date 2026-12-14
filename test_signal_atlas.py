import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from signal_atlas import fft, read_wav


class SignalAtlasTest(unittest.TestCase):
    def test_fft_finds_known_tone(self):
        samples = [math.sin(2 * math.pi * 17 * i / 256) for i in range(256)]
        bins = fft(samples)
        self.assertEqual(max(range(128), key=lambda index: abs(bins[index])), 17)
        self.assertAlmostEqual(abs(bins[17]), 128)

    def test_cli_renders_demo_png(self):
        with tempfile.TemporaryDirectory() as folder:
            wav = Path(folder) / "demo.wav"
            png = Path(folder) / "demo.png"
            script = Path(__file__).with_name("signal_atlas.py")
            subprocess.run([sys.executable, script, wav, png, "--demo", "--width", "128"],
                           check=True, capture_output=True)
            rate, samples = read_wav(wav)
            self.assertEqual(rate, 8000)
            self.assertGreater(len(samples), rate)
            image = png.read_bytes()
            self.assertEqual(image[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", image[16:24]), (128, 513))
