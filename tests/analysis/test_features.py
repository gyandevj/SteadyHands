"""Unit tests for spectral feature extraction and dominant peak recovery."""

import unittest
import math
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../analysis/src")))

from steadyhand_signal.spectral import compute_summed_psd
from steadyhand_signal.features import extract_features
from steadyhand_signal.state import classify_motion


class TestFeatures(unittest.TestCase):
    def test_5hz_peak_recovery(self):
        """Pure 5.0 Hz oscillation recovers dominant frequency 5.0 +- 0.3 Hz."""
        fs = 100.0
        n = 150  # 1.5s window
        amp = 0.04  # 40 mg amplitude
        freq = 5.0

        ax = [amp * math.sin(2 * math.pi * freq * (i / fs)) for i in range(n)]
        ay = [0.0] * n
        az = [1.0] * n  # 1g static gravity

        freqs, psd_sum = compute_summed_psd(ax, ay, az, fs=fs)
        features = extract_features(freqs, psd_sum, band_min_hz=3.0, band_max_hz=12.0)

        self.assertIsNotNone(features.dominant_hz)
        self.assertAlmostEqual(features.dominant_hz, 5.0, delta=0.3)
        self.assertGreater(features.band_rms_g, 0.02)
        self.assertGreater(features.peak_concentration, 0.50)
        self.assertGreater(features.band_power_ratio, 0.70)

    def test_8hz_peak_recovery(self):
        """Pure 8.0 Hz oscillation recovers dominant frequency 8.0 +- 0.3 Hz."""
        fs = 100.0
        n = 150
        amp = 0.03
        freq = 8.0

        ax = [0.0] * n
        ay = [amp * math.sin(2 * math.pi * freq * (i / fs)) for i in range(n)]
        az = [1.0] * n

        freqs, psd_sum = compute_summed_psd(ax, ay, az, fs=fs)
        features = extract_features(freqs, psd_sum, band_min_hz=3.0, band_max_hz=12.0)

        self.assertIsNotNone(features.dominant_hz)
        self.assertAlmostEqual(features.dominant_hz, 8.0, delta=0.3)
        self.assertGreater(features.peak_concentration, 0.50)


    def test_peak_concentration_at_band_edges(self):
        freqs = list(map(float, range(16)))
        for peak, neighbour, outside in [(3, 4, 2), (12, 11, 13)]:
            for outside_power in (0.0, 9.0, 100.0):
                with self.subTest(peak=peak, outside_power=outside_power):
                    psd = [1.0 if 3 <= f <= 12 else 0.0 for f in freqs]
                    psd[peak] = 10.0
                    psd[neighbour] = 0.0
                    psd[outside] = outside_power
                    features = extract_features(freqs, psd)
                    self.assertAlmostEqual(
                        features.peak_concentration, 10.0 / 18.0, places=4
                    )

    def test_interior_peak_concentration_is_unchanged(self):
        freqs = list(map(float, range(16)))
        psd = [1.0 if 3 <= f <= 12 else 0.0 for f in freqs]
        psd[5:8] = [6.0, 10.0, 8.0]
        features = extract_features(freqs, psd)
        self.assertAlmostEqual(features.peak_concentration, 24.0 / 31.0, places=4)

    def test_edge_power_does_not_classify_broadband_motion_as_periodic(self):
        fs = 100.0
        tones = [(2.2, 0.020), (10 / 3, 0.030)] + [
            (f / 3, 0.026) for f in (16, 22, 28, 34)
        ]
        ax = [
            sum(a * math.sin(2 * math.pi * f * i / fs) for f, a in tones)
            for i in range(150)
        ]
        freqs, psd = compute_summed_psd(ax, [0.0] * 150, [1.0] * 150, fs)
        features = extract_features(freqs, psd)
        self.assertAlmostEqual(features.dominant_hz, 3.18, places=2)
        self.assertAlmostEqual(features.peak_concentration, 0.2250, places=4)
        self.assertEqual(classify_motion(features), "broadband_motion")

    def test_above_band_peak_remains_above_band(self):
        fs = 100.0
        ax = [0.08 * math.sin(2 * math.pi * 12.10 * i / fs) for i in range(150)]
        freqs, psd = compute_summed_psd(ax, [0.0] * 150, [1.0] * 150, fs)
        features = extract_features(freqs, psd)
        self.assertGreater(features.dominant_hz, 12.0)
        self.assertEqual(classify_motion(features), "broadband_motion")


if __name__ == "__main__":
    unittest.main()
