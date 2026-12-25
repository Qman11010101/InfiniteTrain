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
FILES = {
    "039": "Sound Spark LLC – Industrial Drones and Ambiences/Industrial_Ambient_Spaces_04.wav",
    "043": "Sound Spark LLC – Industrial Drones and Ambiences/Industrial_Drones_15.wav",
    "004": "344 Audio - Low Frequency Elements/Alien Spaceship Filtered, Rumble.wav",
    "023": "Airborne Sound - Vehicles Passenger Trains 1/Train,Diesel,Passenger,Ride POV,First Class,Decelerate,Stop,Distant Brake Squeals.wav",
    "029": "Articulated Sounds - 100 Fans, HVAC, & Mechanical Drones/FAN Outdoor AC Unit, Constant Blow Drone Noise, LOOP.wav",
    "010": "BlueZone - Dark Mesa Industrial Ambiences and SFX/Bluezone_BC0239_background_industrial_ambience_027.wav",
    "062": "The Sound Pack Tree - Trains/232300 - Fast Freightliner Wagon Clanks.wav",
    "016": "BlueZone - Dark Mesa Industrial Ambiences and SFX/Bluezone_BC0239_background_underground_lab_ambience_003.wav",
    "028": "344 Audio - Alien Atmospheres/Huge Planet, Rumble, Empty, Large, Space, Sci-Fi, Planet, Ambience, Exterior.wav",
    "019": "3maze - DRONEA/dark_space_017.wav",
    "015": "BlueZone - Heavy Metal Impact Sound Effects/Bluezone_BC0251_heavy_metal_impact_factory_door_vibrating_02_03.wav",
}

def read(key, start, duration):
    data = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", str(start), "-i", str(ROOT / FILES[key]),
        "-t", str(duration), "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"
    ])
    samples = np.frombuffer(data, "<f").reshape(-1, 2)
    assert len(samples) == duration * SR
    return samples


def band(x, low, high):
    sos = signal.butter(2, [low, high], fs=SR, btype="bandpass", output="sos")
    return signal.sosfilt(sos, x, axis=0)


def loop(key, start, seconds, fade, low, high):
    n, k = seconds * SR, fade * SR
    x = band(read(key, start, seconds + fade), low, high)
    phase = np.linspace(0, np.pi/2, k)[:, None]
    x[:k] = x[n:] * np.cos(phase) + x[:k] * np.sin(phase)
    return x[:n]


def level(x, db):
    return x * (10**(db/20) / np.sqrt(np.mean(x*x)))


def save(name, x, db):
    y = level(x, db - 20)
    peak = abs(y).max()
    assert peak < 1, (name, peak)
    if name != "Latch":
        assert np.max(abs(y[0]-y[-1])) < np.quantile(abs(np.diff(y, axis=0)), .999)
    print(name, len(y)/SR, round(peak, 3))
    write(OUT / (name + ".wav"), SR, np.int16(y * 32767))


def reflection(src, taps, decay, seed):
    t = np.arange(SR * 4) / SR
    h = np.zeros_like(t)
    for ms, gain in taps:
        h[ms * 48] = gain
    tail = np.random.default_rng(seed).normal(size=len(t))
    tail *= np.exp(-6.908*np.maximum(t-.052, 0)/decay)*np.clip((t-.045)/.02, 0, 1)
    h += tail / np.linalg.norm(tail) * 1.15
    # Circular convolution preserves the reverb across the loop boundary.
    return np.fft.irfft(np.fft.rfft(src)*np.fft.rfft(band(h, 170, 2100), len(src)))


def render_abyss():
    room = loop("016", 2, 31, 5, 80, 650)
    hall = loop("039", 3, 31, 7, 140, 1800)
    ceiling = loop("043", 3, 31, 7, 140, 1150)
    depth = loop("004", 30, 31, 7, 42, 150)
    # Keep the bass centred so the distant machinery survives a mono downmix.
    low = level(depth.mean(axis=1, keepdims=True), -9)
    wide = level(hall + .65 * (hall - hall.mean(axis=1, keepdims=True)), 0)
    save("Open", wide + level(room, -6) + low, -7)
    save("OpenHanging", level(ceiling, -3) + level(room, -2)
         + np.roll(wide, 9 * SR, axis=0) * .5 + low * 1.5, -7)


render_abyss()
if "--abyss-only" in sys.argv[2:]:
    sys.exit(0)

save("Body", loop("023", 2, 29, 3, 35, 2400), 0)
save("Hum", loop("029", 4, 37, 3, 95, 850), -19)
rail = loop("062", 30, 20, 1, 105, 1800)
t = np.arange(len(rail))[:, None] / SR
# Replace the passing wagon at 41.7s that otherwise recurs every circuit.
phase = np.clip(np.minimum(t-8.5, 13.6-t)*2, 0, 1)*np.pi/2
rail = (rail*np.cos(phase) + np.roll(rail, 7*SR, axis=0)*np.sin(phase)).mean(axis=1)
save("Floor", rail, -12)
save("Roof", band(np.tile(rail, 2), 230, 1750)[len(rail):], -13)
air = loop("010", 4, 20, 4, 90, 1000)
save("Pressure", air, -3)
src = level(rail, -12) + level(air.mean(axis=1), -10)*.35
save("Walls", np.column_stack([
    reflection(src, [(23,1),(42,.54),(71,.32)], 1.15, 12),
    reflection(src, [(28,1),(48,.54),(78,.32)], 1.15, 13)]), -5)
save("Distant", np.column_stack([
    reflection(rail, [(160,.4)], 3, 14), reflection(rail, [(192,.4)], 3, 15)]), -15)
save("Lower", loop("028", 35, 33, 4, 60, 850), -14)
save("Upper", loop("019", 45, 35, 4, 65, 950), -14)
hit = band(read("015", 0, 1), 80, 2100).mean(axis=1)
hit *= np.clip((.65-np.arange(SR)/SR)/.4, 0, 1)
save("Latch", hit, -11)
