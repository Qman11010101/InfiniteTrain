"""Draw the roof wheel texture (albedo and normal map). Needs numpy and Pillow. Usage: python tools/build_wheel_texture.py

Top left, 3/4 of the width: the side of the wheel. Bottom quarter: the tread, once around the wheel from left to right.
Everything repeats 5 times around, because RoofWheels turns the wheels up to about 20 degrees between frames.
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "Assets/InfiniteTrain/Textures"
SIZE, OVER = 1024, 2
N = SIZE * OVER
R = .2  # wheel radius in metres
STEEL, PAINT, DARK = np.array([196, 200, 204.]), np.array([74, 80, 86.]), np.array([20, 21, 23.])

u, v = np.meshgrid((np.arange(N) + .5) / N, 1 - (np.arange(N) + .5) / N)
rng = np.random.default_rng(1)


def edge(d, soft=.0012):
    """1 inside (d < 0), 0 outside, with a bevel of soft metres."""
    return np.clip(.5 - d / soft, 0, 1)


def mix(colour, other, mask):
    return colour + (other - colour) * mask[..., None]


# Side of the wheel: machined rim, painted web with five holes, machined hub with five bolts
x, y = (u - .375) / .375 * R, (v - .625) / .375 * R
r, angle = np.hypot(x, y), np.arctan2(y, x)
fifth = 2 * np.pi / 5


def spots(radius, size, shift=0):
    a = (angle + shift + fifth / 2) % fifth - fifth / 2
    return np.hypot(r * np.cos(a) - radius, r * np.sin(a)) - size


web = edge(.066 - r) * edge(r - .150)
holes, bolts = spots(.107, .023), spots(.044, .0065, fifth / 2)
grooves = rng.normal(0, 1, 400)[np.clip((r / R * 300).astype(int), 0, 399)]
colour = mix(STEEL + (grooves * 5)[..., None], PAINT, web)
colour = mix(colour, STEEL, edge(np.abs(holes - .003) - .002))  # bare chamfer around each hole
colour = mix(colour, DARK, edge(holes))
colour = mix(colour, PAINT * .8, edge(np.abs(bolts - .0015) - .0015))
colour = mix(colour, DARK, edge(np.abs(r - .168) - .0012))
height = -.006 * web - .010 * edge(holes, .004) + .003 * edge(bolts) - .002 * edge(np.abs(r - .168) - .0012)

# Tread: a polished running band, with five slots cut into each shoulder so that the turning shows from the front and behind
round_ = u * 2 * np.pi * R
across = np.clip((v - .01) / .23, 0, 1) * R
off = (round_ + np.pi * R / 5) % (2 * np.pi * R / 5) - np.pi * R / 5
slot = np.minimum(across, R - across)
slot = np.hypot(np.maximum(np.abs(off) - .022, 0), np.maximum(slot - .030, 0)) - .010
lines = rng.normal(0, 1, 400)[(across / R * 300).astype(int)]
shoulder = edge(np.minimum(across, R - across) - .052, .004)
strip = mix(STEEL + 14 + (lines * 4)[..., None], STEEL * .72, shoulder)
strip = mix(strip, PAINT, edge(np.abs(slot) - .002))
strip = mix(strip, DARK, edge(slot))
tread = v < .25
colour = np.where(tread[..., None], strip, colour)
height = np.where(tread, -.006 * edge(slot, .004), height)

# Metres covered by one texel: the disc and the tread differ slightly, and the tread also differs along and across.
per_u = np.where(tread, 2 * np.pi * R, R / .375) / N
per_v = np.where(tread, R / .23, R / .375) / N
dy, dx = np.gradient(height)
normal = np.dstack([-dx / per_u, dy / per_v, np.ones_like(u)])
seam = np.abs(v - .25) < 3 / N  # the jump from one part to the other is not a real slope
normal[seam] = (0, 0, 1)
normal /= np.linalg.norm(normal, axis=2, keepdims=True)


def save(name, pixels):
    Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BOX).save(OUT / name)


save("tex_train_wheel_albedo.png", colour)
save("tex_train_wheel_normal.png", normal * 127.5 + 127.5)
