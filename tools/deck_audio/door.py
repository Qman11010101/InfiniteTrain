"""Make the car 1 crew door sounds. Usage: python tools/deck_audio/door.py <Sonniss GDC 2019 folder>"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io.wavfile import write

ROOT = Path(sys.argv[1])
OUT = Path("Assets/DeckAudioLocal")
OUT.mkdir(parents=True, exist_ok=True)
SR = 48000
LEVER = "Pole Position - Dodge A100 1965/Dodge_A100_t14_Var_SFX_Door_Open_Classic_Interior_Mix.wav"
THUNK = "Pole Position - Mazda RX-7 1990/Mazda_RX7_t12_Var_SFX_Door_Close_Interior_DPA4021.wav"
LATCH = "3maze - Doors/door_lock_007.wav"


def cut(name, start, end, fade):
    x = np.frombuffer(subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(ROOT / name), "-map", "0:a:0", "-ac", "1", "-ar", str(SR),
        "-af", f"atrim={start}:{end}", "-f", "f32le", "-"]), "<f").copy()
    x = signal.sosfilt(signal.butter(2, 45, fs=SR, btype="highpass", output="sos"), x)
    k = int(fade * SR)
    x[-k:] *= np.linspace(1, 0, k) ** 2
    x[:96] *= np.linspace(0, 1, 96)
    return x / abs(x).max()


def peak(x):
    return int(np.argmax(abs(x)))


def bell(x, freq, db, q=.9):
    a, w = 10 ** (db / 40), 2 * np.pi * freq / SR
    s, c = np.sin(w) / 2 / q, np.cos(w)
    return signal.lfilter([1 + s * a, -2 * c, 1 - s * a], [1 + s / a, -2 * c, 1 - s / a], x)


def save(name, x, db):
    """db is the level of the loudest 100 ms."""
    y = x * 10 ** (db / 20) / np.sqrt(np.convolve(x * x, np.ones(4800) / 4800, "same").max())
    assert abs(y).max() < 1, name
    print(name, round(len(y) / SR, 2), round(abs(y).max(), 3))
    write(OUT / (name + ".wav"), SR, np.int16(y * 32767))


# Lever and latch: the second, harder hit is held back so that it does not sound like the door closing.
x = cut(LEVER, .65, 1.35, .06)
second = peak(x) / SR - .03
x *= np.interp(np.arange(len(x)) / SR, [second - .03, second], [1, 10 ** (-2.5 / 20)])
save("DoorOpen", bell(x, 3200, -2), -20.1)

# Leaf against the frame: starts 12 ms before the impact, so the sound lands with the leaf. The latch follows 60 ms later.
x = cut(THUNK, 0, .75, .25)
x = x[max(0, peak(x) - int(.012 * SR)):]
x[:192] *= np.linspace(0, 1, 192)
x = bell(x / abs(x).max(), 2200, -2.5)
click = cut(LATCH, .32, .61, .03) * 10 ** (-10 / 20)
at = peak(x) + int(.06 * SR) - peak(click)
lead = max(0, -at)
y = np.zeros(max(lead + len(x), lead + at + len(click)))
y[lead:lead + len(x)] += x
y[lead + at:lead + at + len(click)] += click
save("DoorClose", y, -18.5)
