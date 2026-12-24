"""Generate the blockout train models. Usage: python tools/build_train.py

Coordinates: x across, y up from the rail head, s metres back from the front of the car.
Unity z = 15 - s, and Unity flips x when it imports an OBJ, so x is negated on output.
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "Assets/InfiniteTrain/Models/Train"
PAINT, PANEL, RUST = "Mat_Painted_Metal", "Mat_Panel_Smooth", "Mat_Rusted_Iron"
METAL, TREAD, VOID = "Mat_Smooth_Metal", "Mat_Tread_Plate", "Mat_VentVoid_Black"
HAZARD, LAMP, GLASS = "Mat_Hazard_Stripes", "Mat_Emissive_MainLight", "Mat_Train_Glass"
# Texture repeats per metre, matching the tunnel modules.
UV = {PAINT: .5, PANEL: .5, RUST: .286, METAL: .385, TREAD: 1.0, HAZARD: .8}
TEXTURES = {PAINT: "painted_metal", PANEL: "panel_smooth", RUST: "rusted_iron", TREAD: "tread_plate"}
WINDOWS = [(2.4 + 5.2 * i, 6.8 + 5.2 * i) for i in range(5)]
COACH_WINDOWS = WINDOWS[:2] + [(12.8, 14.6)]
W, IN = 4.0, 3.75  # outer and inner half width
DECK = 15.0  # car 3: the coach ends and the open deck starts
MACHINE = 25.0  # car 1: the machine room starts; everything ahead of it is one open space


def sub(a, b):
    return tuple(p - q for p, q in zip(a, b))


def dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class Model:
    def __init__(self):
        self.objects = {}

    def solid(self, faces, obj):
        """Add one convex solid: [(material, [(x, y, s), ...]), ...]. Faces are turned outward here."""
        faces = [(m, [(-x, y, 15 - s) for x, y, s in pts]) for m, pts in faces]
        every = [p for _, pts in faces for p in pts]
        centre = tuple(sum(c) / len(every) for c in zip(*every))
        for mat, pts in faces:
            n = cross(sub(pts[1], pts[0]), sub(pts[2], pts[1]))
            length = math.sqrt(dot(n, n))
            assert length > 1e-7, f"degenerate face {pts}"
            n = tuple(c / length for c in n)
            assert all(abs(dot(n, sub(p, pts[0]))) < 1e-4 for p in pts), f"bent face {pts}"
            if dot(n, sub(pts[0], centre)) < 0:
                pts, n = pts[::-1], tuple(-c for c in n)
            self.objects.setdefault(obj, []).append((mat, pts, n))

    def prism(self, poly, s0, s1, mat, inner=None, obj="Body"):
        """Extrude an (x, y) polygon along s. s0 may be a function of y. inner = {edge index: material}."""
        f0 = s0 if callable(s0) else lambda y: s0
        f1 = s1 if callable(s1) else lambda y: s1
        a = [(x, y, f0(y)) for x, y in poly]
        b = [(x, y, f1(y)) for x, y in poly]
        n = len(poly)
        sides = [((inner or {}).get(i, mat), [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]) for i in range(n)]
        self.solid([(mat, a), (mat, b)] + sides, obj)

    def box(self, x0, x1, y0, y1, s0, s1, mat, inner=None, obj="Body"):
        self.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], s0, s1, mat, inner, obj)

    def pair(self, poly, s0, s1, mat, inner=None, obj="Body"):
        """The prism and its mirror image."""
        self.prism(poly, s0, s1, mat, inner, obj)
        self.prism([(-x, y) for x, y in poly], s0, s1, mat, inner, obj)

    def boxes(self, x0, x1, *rest, **kw):
        self.box(x0, x1, *rest, **kw)
        self.box(-x1, -x0, *rest, **kw)

    def beam(self, p, q, size, mat, obj="Body"):
        """Square bar between two points."""
        d = sub(q, p)
        u = cross(d, (1, 0, 0) if abs(d[0]) < .9 * math.sqrt(dot(d, d)) else (0, 1, 0))
        v = cross(d, u)
        u, v = (tuple(c * size / 2 / math.sqrt(dot(w, w)) for c in w) for w in (u, v))
        ends = [[tuple(e[i] + a * u[i] + b * v[i] for i in range(3))
                 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e in (p, q)]
        a, b = ends
        self.solid([(mat, a), (mat, b)] + [(mat, [a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]]) for i in range(4)], obj)

    def disc(self, x, y, r, s0, s1, mat):
        self.prism([(x + r * math.cos(i * math.pi / 6), y + r * math.sin(i * math.pi / 6)) for i in range(12)],
                   s0, s1, mat)

    def wheel(self, x, s):
        ring = [(.45 + .45 * math.cos(i * math.pi / 8), s + .45 * math.sin(i * math.pi / 8)) for i in range(16)]
        a, b = [(x - .07, y, z) for y, z in ring], [(x + .07, y, z) for y, z in ring]
        self.solid([(METAL, a), (METAL, b)]
                   + [(METAL, [a[i], a[i - 1], b[i - 1], b[i]]) for i in range(16)], "Body")

    def side_walls(self, y0, y1, s0, s1, holes=(), nose=None):
        """Both side walls, cut into a grid around the holes (s0, s1, y0, y1)."""
        ss = sorted({s0, s1} | {s for h in holes for s in h[:2]})
        ys = sorted({y0, y1} | {y for h in holes for y in h[2:]} | ({2.6} if nose else set()))
        for ya, yb in zip(ys, ys[1:]):
            start = None
            for sa, sb in zip(ss, ss[1:]):
                cut = any(h[0] <= sa and sb <= h[1] and h[2] <= ya and yb <= h[3] for h in holes)
                if not cut and start is None:
                    start = sa
                following = any(h[0] <= sb < h[1] and h[2] <= ya and yb <= h[3] for h in holes)
                if start is not None and not cut and (following or sb == s1):
                    front = nose if nose and start == s0 else start
                    self.pair([(IN, ya), (W, ya), (W, yb), (IN, yb)], front, sb, PAINT, {3: PANEL})
                    start = None

    def write(self, name):
        lines, index = ["mtllib train_shared.mtl"], {}
        vs, ts, ns = {}, {}, {}
        body = []
        for obj, faces in self.objects.items():
            body.append(f"o {obj}")
            last = None
            for mat, pts, n in sorted(faces, key=lambda f: f[0]):
                if mat != last:
                    body.append(f"usemtl {mat}")
                    last = mat
                k = UV.get(mat, .3)
                axis = max(range(3), key=lambda i: abs(n[i]))
                corners = []
                for p in pts:
                    uv = [(p[2], p[1]), (p[0], p[2]), (p[0], p[1])][axis]
                    v = vs.setdefault("%.4f %.4f %.4f" % p, len(vs) + 1)
                    t = ts.setdefault("%.4f %.4f" % (uv[0] * k, uv[1] * k), len(ts) + 1)
                    m = ns.setdefault("%.4f %.4f %.4f" % n, len(ns) + 1)
                    corners.append(f"{v}/{t}/{m}")
                body.append("f " + " ".join(corners))
        lines += [f"v {v}" for v in vs] + [f"vt {t}" for t in ts] + [f"vn {n}" for n in ns] + body
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{name}.obj").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        tris = sum(len(p) - 2 for f in self.objects.values() for _, p, _ in f)
        print(f"{name}: {tris} tris")


def running_gear(m, bogies, clamps):
    for s0, s1 in bogies:
        for s in (s0, s1):
            for x in (-1.4, 1.4):
                m.wheel(x, s)
            m.box(-1.33, 1.33, .39, .51, s - .06, s + .06, METAL)
        m.boxes(1.55, 1.8, .4, .75, s0 - .7, s1 + .7, RUST)
        m.box(-1.8, 1.8, .75, 1.0, (s0 + s1) / 2 - .4, (s0 + s1) / 2 + .4, RUST)
    for s0, s1 in clamps:
        m.boxes(2.15, 2.55, 6.8, 7.24, s0, s1, HAZARD)


def end_plate(m, s0, s1):
    """Car end with a 1.6 x 2.4 m passage."""
    m.pair([(.8, .6), (W, .6), (W, 4.6), (2.9, 6.8), (.8, 6.8)], s0, s1, PAINT)
    m.box(-.8, .8, 3.9, 6.8, s0, s1, PAINT)
    m.box(-.8, .8, .6, 1.5, s0, s1, PAINT)


def solid_roof(m, s0, s1):
    """Closed shoulders and a 3.9 m ceiling (cars 1 and 2)."""
    m.pair([(IN, 4.6), (W, 4.6), (2.9, 6.8), (3.35, 5.4)], s0, s1, PAINT, {3: PANEL})
    m.prism([(-3.35, 5.4), (3.35, 5.4), (2.9, 6.8), (-2.9, 6.8)], s0, s1, PAINT, {0: PANEL})


def side_glass(m, windows, y0, y1):
    for a, b in windows:
        m.boxes(3.86, 3.89, y0, y1, a, b, GLASS, obj="Glass")


def car1():
    m = Model()
    nose = lambda y: max(0, .7 * (y - 2.6) / 4.2)
    back = lambda y: nose(y) + .25
    door, cab = (1.9, 2.9, .6, 3.7), (3.4, 5.0, 2.6, 3.7)
    vents = [(a, a + 3.2, 2.2, 3.7) for a in (9, 13, 17, 21)]
    m.box(-IN, IN, 1.2, 1.5, .25, 29.75, PANEL)
    m.side_walls(.6, 4.6, .25, 29.75, [door, cab] + vents, back)
    solid_roof(m, back, 29.75)
    end_plate(m, 29.75, 30)
    # Nose
    m.box(-W, W, .6, 2.6, 0, .25, PAINT)
    m.boxes(3.4, W, 2.6, 4.6, nose, back, PAINT)
    m.box(-.15, .15, 2.6, 4.6, nose, back, PAINT)
    m.prism([(-W, 4.6), (W, 4.6), (2.9, 6.8), (-2.9, 6.8)], nose, back, PAINT)
    m.boxes(.15, 3.4, 2.6, 4.6, lambda y: nose(y) + .11, lambda y: nose(y) + .14, GLASS, obj="Glass")
    for x, y in ((-.35, 6.1), (.35, 6.1), (-2.9, 1.95), (2.9, 1.95)):
        m.disc(x, y, .3, nose(y) - .12, nose(y) + .1, METAL)
        m.disc(x, y, .24, nose(y) - .14, nose(y) - .11, LAMP)
    m.box(-3.9, 3.9, .7, 1.3, -.04, .05, HAZARD)
    m.box(-.35, .35, .75, 1.25, -.3, 0, METAL)
    # Crew door, ladder and grab rails, all inside the 8 m body width
    m.boxes(3.78, 3.9, 1.5, 2.6, 1.9, 2.9, METAL)
    m.boxes(3.78, 3.9, 3.5, 3.7, 1.9, 2.9, METAL)
    m.boxes(3.78, 3.9, 2.6, 3.5, 1.9, 2.1, METAL)
    m.boxes(3.78, 3.9, 2.6, 3.5, 2.7, 2.9, METAL)
    side_glass(m, [(2.1, 2.7)], 2.6, 3.5)
    side_glass(m, [cab[:2]], *cab[2:])
    m.boxes(3.5, 3.55, .6, 1.2, 1.9, 2.9, VOID)
    for s in (2.0, 2.8):
        for x in (-3.94, 3.94):
            m.beam((x, .45, s), (x, 1.5, s), .06, HAZARD)
            m.beam((x, 1.6, s + (.13 if s > 2.4 else -.13) * .5), (x, 3.1, s + (.13 if s > 2.4 else -.13) * .5), .05, HAZARD)
    for y in (.5, .8, 1.1, 1.4):
        m.boxes(3.92, 3.96, y - .02, y + .02, 2.0, 2.8, METAL)
    for a, b, y0, y1 in vents:
        m.pair([(3.75, y0), (3.8, y0), (3.8, y1), (3.75, y1)], a, b, VOID, {3: PANEL})
        for i in range(6):
            m.boxes(3.82, 3.98, y0 + .08 + i * .25, y0 + .16 + i * .25, a, b, METAL)
    # Driving desk, then a small machine room with a corridor through it
    m.box(-2.5, 2.5, 1.5, 2.4, 1.2, 2.0, METAL)
    m.pair([(.8, 1.5), (IN, 1.5), (IN, 4.6), (3.35, 5.4), (.8, 5.4)], MACHINE, MACHINE + .1, PAINT)
    m.box(-.8, .8, 3.9, 5.4, MACHINE, MACHINE + .1, PAINT)
    m.boxes(.8, .9, 1.5, 5.4, MACHINE + .1, 29.75, PAINT)
    running_gear(m, [(3.8, 6.2), (13.8, 16.2), (23.8, 26.2)], [(2, 4), (26, 28)])
    m.write("train_car1")


def car2():
    m = Model()
    m.box(-IN, IN, 1.2, 1.5, .25, 29.75, PANEL)
    m.side_walls(.6, 4.6, .25, 29.75, [(a, b, 1.95, 4.5) for a, b in WINDOWS])
    solid_roof(m, .25, 29.75)
    end_plate(m, 0, .25)
    end_plate(m, 29.75, 30)
    side_glass(m, WINDOWS, 1.95, 4.5)
    running_gear(m, [(4, 6.5), (23.5, 26)], [(2, 4), (26, 28)])
    m.write("train_car2")


def car3():
    m = Model()
    end = DECK - .25
    m.box(-IN, IN, 1.2, 1.5, .25, end, PANEL)
    m.side_walls(.6, 4.6, .25, end, [(a, b, 1.95, 4.5) for a, b in COACH_WINDOWS])
    side_glass(m, COACH_WINDOWS, 1.95, 4.5)
    end_plate(m, 0, .25)
    # Glazed shoulders and skylight; the roof strips at x = 1.8..2.9 carry the clamps.
    m.pair([(IN, 4.6), (W, 4.6), (3.95, 4.7), (3.7, 4.7)], .25, end, PAINT, {3: PANEL})
    m.pair([(3.1, 5.9), (3.1, 6.4), (2.9, 6.8), (3.0, 6.1)], .25, end, PAINT, {3: PANEL})
    m.pair([(1.8, 6.1), (3.0, 6.1), (2.9, 6.8), (1.8, 6.8)], .25, end, PAINT, {0: PANEL})
    edges = [.25] + [s for w in COACH_WINDOWS for s in w] + [end]
    for a, b in zip(edges[::2], edges[1::2]):
        m.pair([(3.7, 4.7), (3.95, 4.7), (3.1, 6.4), (3.1, 5.9)], a, b, PAINT, {3: PANEL})
        m.box(-1.8, 1.8, 6.1, 6.8, a, b, PAINT, {0: PANEL})
    for a, b in COACH_WINDOWS:
        m.pair([(3.82, 4.68), (3.85, 4.68), (3.115, 6.15), (3.085, 6.15)], a, b, GLASS, obj="Glass")
        m.box(-1.8, 1.8, 6.4, 6.43, a, b, GLASS, obj="Glass")
    # Glazed end wall with a 2.0 x 2.4 m doorway
    m.pair([(1, .6), (W, .6), (W, 1.95), (1, 1.95)], end, DECK, PAINT)
    m.box(-1, 1, .6, 1.5, end, DECK, PAINT)
    m.pair([(3.6, 1.95), (W, 1.95), (W, 4.6), (3.6, 4.5)], end, DECK, PAINT)
    m.pair([(3.6, 4.5), (W, 4.6), (2.9, 6.8), (2.8, 6.2)], end, DECK, PAINT)
    m.prism([(-2.8, 6.2), (2.8, 6.2), (2.9, 6.8), (-2.9, 6.8)], end, DECK, PAINT)
    m.boxes(1, 1.1, 1.95, 4.0, end, DECK, METAL)
    m.box(-1, 1, 3.9, 4.0, end, DECK, METAL)
    m.pair([(1.1, 1.95), (3.6, 1.95), (3.6, 4.5), (2.8, 6.2), (1.1, 6.2)], 14.86, 14.89, GLASS, obj="Glass")
    m.box(-1.1, 1.1, 4.0, 6.2, 14.86, 14.89, GLASS, obj="Glass")
    # Open deck: frame, tread plate and a 5 x 3 m grating
    m.boxes(3.6, W, .9, 1.5, DECK, 30, RUST)
    m.box(-3.6, 3.6, .9, 1.5, 29.7, 30, RUST)
    for s in (15.1, 16.85, 22, 24.75, 27.5):
        m.box(-3.6, 3.6, 1.1, 1.44, s, s + .15, RUST)
    m.boxes(1.5, 1.65, 1.15, 1.42, DECK, 29.7, RUST)
    m.box(-3.6, 3.6, 1.44, 1.5, DECK, 17, TREAD)
    m.box(-3.6, 3.6, 1.44, 1.5, 22, 29.7, TREAD)
    m.boxes(1.5, 3.6, 1.44, 1.5, 17, 22, TREAD)
    for i in range(39):
        m.box(-1.5, 1.5, 1.43, 1.5, 17.1 + i * .125, 17.15 + i * .125, METAL)
    for x in (-.75, 0, .75):
        m.box(x - .02, x + .02, 1.38, 1.46, 17, 22, METAL)
    # Railings and the diagonal steel that hangs the deck from the coach roof
    # Posts stop under the top rail and the thinner lower rail runs inside them, so no two faces share a plane.
    m.boxes(3.9, 3.96, 2.57, 2.63, DECK, 29.98, METAL)
    m.box(-3.9, 3.9, 2.57, 2.63, 29.92, 29.98, METAL)
    m.boxes(3.91, 3.95, 2.03, 2.07, DECK, 29.95, METAL)
    m.box(-3.905, 3.905, 2.035, 2.065, 29.935, 29.965, METAL)
    for i in range(1, 11):
        m.boxes(3.9, 3.96, 1.5, 2.57, 14.95 + i * 1.497, 15.01 + i * 1.497, METAL)
    for x in (-2, 0, 2):
        m.box(x - .03, x + .03, 1.5, 2.57, 29.92, 29.98, METAL)
    chord = lambda s: (2.7 + 1.0 * (s - DECK) / 14.7, 6.6 - 5.1 * (s - DECK) / 14.7, s)
    mirror = lambda p: (-p[0], p[1], p[2])
    foot = lambda s: (3.7, 1.5, s)
    for side in (lambda p: p, mirror):
        m.beam(side(chord(DECK)), side(chord(29.7)), .3, RUST)
        for s in (18.7, 22.4):
            m.beam(side(foot(s)), side(chord(s)), .2, RUST)
        m.beam(side(chord(DECK)), side(foot(18.7)), .14, RUST)
        m.beam(side(chord(18.7)), side(foot(22.4)), .14, RUST)
    running_gear(m, [(4, 6.5), (23.5, 26)], [(2, 4), (12, 14)])
    m.write("train_car3")


def gangway():
    """2 m bellows between cars; its pivot is the middle, so s runs 14..16."""
    m = Model()
    m.box(-.8, .8, 1.3, 1.5, 14, 16, TREAD)
    m.boxes(.8, 1.3, 1.3, 3.9, 14, 16, PAINT)
    m.box(-1.3, 1.3, 3.9, 4.2, 14, 16, PAINT)
    for i in range(6):
        m.boxes(1.3, 1.45, 1.3, 4.2, 14.1 + i * .32, 14.26 + i * .32, VOID)
    m.write("train_gangway")


def mtl():
    lines = ["# InfiniteTrain train materials"]
    for name in (PAINT, PANEL, RUST, METAL, TREAD, VOID, HAZARD, LAMP, GLASS):
        lines += ["", f"newmtl {name}", "Kd 0.6 0.8 0.9" if name == GLASS else "Kd 0.8 0.8 0.8"]
        if name in TEXTURES:
            lines += [f"map_Kd tex_{TEXTURES[name]}_albedo.png", f"map_Bump tex_{TEXTURES[name]}_normal.png"]
        elif name == HAZARD:
            lines.append("map_Kd tex_hazard_stripes.png")
        lines.append("d 0.15" if name == GLASS else "d 1.0")
    (OUT / "train_shared.mtl").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    for build in (car1, car2, car3, gangway, mtl):
        build()
