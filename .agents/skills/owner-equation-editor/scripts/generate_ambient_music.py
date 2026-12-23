"""Synthesize a warm, lush, royalty-free dark-ambient stereo music bed using pure Python stdlib."""

from __future__ import annotations

import argparse
import math
import struct
import wave
from pathlib import Path

SR = 48000

# Warm cinematic editorial progression: Am9 -> Fmaj7 -> Cmaj9 -> G6 (16 sec per chord = smooth slow drift)
CHORDS_HZ = [
    [110.00, 164.81, 196.00, 246.94, 261.63],  # Am9
    [87.31, 130.81, 164.81, 220.00, 246.94],   # Fmaj7(#11 feel)
    [65.41, 130.81, 164.81, 196.00, 246.94],   # Cmaj9
    [98.00, 146.83, 196.00, 220.00, 246.94],   # G6
]


def generate_ambient_wav(out_path: Path, duration_sec: float) -> None:
    n_samples = int(round(duration_sec * SR))
    chord_len_sec = 12.0
    fade_in = 2.0
    fade_out = 3.0
    xfade = 2.6

    # One-pole low-pass state for L/R warmth
    lp_l = 0.0
    lp_r = 0.0
    alpha = 0.06  # gentle warm dark tone (~450Hz sheen)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)

        chunk = bytearray()
        for i in range(n_samples):
            t = i / SR
            idx_f = t / chord_len_sec
            c_idx = int(idx_f) % len(CHORDS_HZ)
            next_idx = (c_idx + 1) % len(CHORDS_HZ)
            local_t = t - int(idx_f) * chord_len_sec

            blend = 0.0
            if local_t > chord_len_sec - xfade:
                blend = (local_t - (chord_len_sec - xfade)) / xfade
                blend = 0.5 - 0.5 * math.cos(math.pi * blend)

            l_val = 0.0
            r_val = 0.0
            for ci, weight in ((c_idx, 1.0 - blend), (next_idx, blend)):
                if weight <= 0.0001:
                    continue
                freqs = CHORDS_HZ[ci]
                c_l = 0.0
                c_r = 0.0
                for j, f in enumerate(freqs):
                    # Slow lush chorus detune across stereo field
                    det_l = 0.997 + j * 0.0008
                    det_r = 1.003 - j * 0.0007
                    amp = 0.28 if j == 0 else (0.14 if j == 1 else 0.09)
                    ph_l = 2.0 * math.pi * f * det_l * t + j * 1.1
                    ph_r = 2.0 * math.pi * f * det_r * t + j * 2.3
                    c_l += amp * (math.sin(ph_l) + 0.22 * math.sin(2.0 * ph_l))
                    c_r += amp * (math.sin(ph_r) + 0.22 * math.sin(2.0 * ph_r))
                l_val += c_l * weight
                r_val += c_r * weight

            # Gentle breathing atmospheric swell
            swell = 0.72 + 0.28 * math.sin(2.0 * math.pi * t / 18.0)
            l_val *= swell
            r_val *= swell

            # Warm low-pass smoothing
            lp_l += alpha * (l_val - lp_l)
            lp_r += alpha * (r_val - lp_r)

            env = 1.0
            if t < fade_in:
                env = t / fade_in
            elif t > duration_sec - fade_out:
                env = max(0.0, (duration_sec - t) / fade_out)

            # Soft saturation & comfortable bed headroom (-12 dBFS peak before ducking)
            s_l = math.tanh(lp_l * env * 1.1) * 0.42
            s_r = math.tanh(lp_r * env * 1.1) * 0.42
            chunk += struct.pack("<hh", int(s_l * 32767), int(s_r * 32767))
            if len(chunk) >= 65536:
                wf.writeframes(chunk)
                chunk.clear()
        if chunk:
            wf.writeframes(chunk)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate dark-ambient cinematic music bed WAV.")
    parser.add_argument("--out", required=True, help="Output WAV path.")
    parser.add_argument("--duration", type=float, required=True, help="Duration in seconds.")
    args = parser.parse_args()

    out = Path(args.out)
    generate_ambient_wav(out, max(10.0, args.duration + 2.0))
    print(f"Generated dark-ambient music bed: {out} ({args.duration + 2.0:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
