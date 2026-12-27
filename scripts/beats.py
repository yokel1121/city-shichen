"""Suggest, but never silently force, musical cut positions."""

import subprocess as sp
import numpy as np
import json

raw = sp.check_output(
    [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        "master.wav",
        "-t",
        "24",
        "-ac",
        "1",
        "-ar",
        "12000",
        "-f",
        "f32le",
        "-",
    ]
)
x = np.frombuffer(raw, dtype="<f4")
if len(x) < 23.8 * 12000:
    raise ValueError("配乐过短")
s = np.abs(
    np.fft.rfft(
        np.lib.stride_tricks.sliding_window_view(x, 600)[::60] * np.hanning(600)
    )
)
flux = np.maximum(0, np.diff(np.log1p(s), axis=0))


def strength(a):
    v = a.mean(1)
    return v / max(1.0e-6, np.percentile(v, 99))


v = strength(flux[:, 1:9]) + strength(flux[:, 9:240])
cuts = [0]
for k in range(1, 12):
    center = 400 * k - 5
    w = v[center - 25 : center + 26]
    peak = np.argmax(w * (1 - 0.38 * np.abs(np.linspace(-1, 1, 51))))
    delta = (peak - 25) * 0.005
    strong = w[peak] > 0.35 and w[peak] > np.median(w) * 1.5
    cuts.append(60 * k + (round(delta * 30) if strong and abs(delta) > 0.032 else 0))
    print(
        f"{k*2:02}s   {delta:+.3f} s   ", "已找到重音" if strong else "重音较弱，请试听"
    )
print(json.dumps({"cuts": cuts + [720]}))
