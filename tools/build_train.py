"""Generate the train models. Car 3 is detailed; cars 1 and 2 are still blockouts. Usage: python tools/build_train.py

Coordinates: x across, y up from the rail head, s metres back from the front of the car.
Unity z = 15 - s, and Unity flips x when it imports an OBJ, so x is negated on output.
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "Assets/InfiniteTrain/Models/Train"
# The train is factory new, so it shares no worn material with the tunnel.
PAINT, PANEL, FRAME = "Mat_Train_Body", "Mat_Train_Panel", "Mat_Train_Frame"
METAL, TREAD, VOID = "Mat_Train_Metal", "Mat_Train_Tread", "Mat_VentVoid_Black"
HAZARD, LAMP, GLASS = "Mat_Hazard_Stripes", "Mat_Emissive_MainLight", "Mat_Train_Glass"
TAIL = "Mat_Emissive_Beacon"
CARPET, WHEEL = "Mat_Car2_Carpet", "Mat_Train_Wheel"
TEXTURE = {PAINT: "tex_train_paint_albedo", FRAME: "tex_train_paint_albedo", PANEL: "tex_train_panel_albedo",
           METAL: "tex_train_metal_albedo", TREAD: "tex_train_tread_albedo", HAZARD: "tex_hazard_stripes",
           WHEEL: "tex_train_wheel_albedo"}
# Texture repeats per metre.
UV = {PAINT: .5, PANEL: .5, FRAME: .5, METAL: .5, TREAD: 1.0, HAZARD: .8}
WINDOWS = [(2.4 + 5.2 * i, 6.8 + 5.2 * i) for i in range(5)]
CAR2_WINDOWS = {
    1: (10.4, 5.2, 0, -5.2, -10.4),
    -1: (10.4, 5.2, -10.4),
}
COACH_WINDOWS = WINDOWS[:2] + [(12.8, 14.6)]
W, IN = 4.0, 3.75  # outer and inner half width
DECK = 15.0  # car 3: the coach ends and the open deck starts
FLOOR, WALL_TOP, CEILING = 1.5, 4.6, 5.4
ROOF_AXLE = 7.592  # height of the roof wheels' axis: they stand on the hung rail (Y 7.39), 2 mm clear of it
MACHINE = 25.0  # car 1: the machine room starts; everything ahead of it is one open space
W1, IN1 = 3.1, 2.85  # car 1 is narrower: a catwalk runs along each side, inside the 8 m width of the other cars
TRENCH, ROOF_WALK = 1.1, 5.75  # car 1: half width and floor of the walkway sunk into the roof (hung beams pass at Y 7.8)
STAIR, LANDING, LAND_Y = 24.65, 28.25, 5.1  # car 1: foot and head of the 45 degree stairs, height of the landing


def sub(a, b):
    return tuple(p - q for p, q in zip(a, b))


def dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    length = math.sqrt(dot(a, a))
    return tuple(c / length for c in a)


def bar_axes(p, q):
    """Two unit vectors across the bar from p to q; the first lies in the vertical plane for bars along the car."""
    d = sub(q, p)
    u = cross(d, (1, 0, 0) if abs(d[0]) < .9 * math.sqrt(dot(d, d)) else (0, 1, 0))
    return unit(u), unit(cross(d, u))


class Model:
    def __init__(self):
        self.objects = {}

    def solid(self, faces, obj, hide=()):
        """Add one convex solid: [(material, [(x, y, s), ...]), ...]. Faces are turned outward here.
        hide lists the outward directions (x, y, s) of faces to leave out because another part covers them."""
        faces = [(m, [(-x, y, 15 - s) for x, y, s in pts]) for m, pts in faces]
        every = [p for _, pts in faces for p in pts]
        centre = tuple(sum(c) / len(every) for c in zip(*every))
        for mat, pts in faces:
            if mat is None:  # another part draws this face
                continue
            n = cross(sub(pts[1], pts[0]), sub(pts[2], pts[1]))
            length = math.sqrt(dot(n, n))
            assert length > 1e-7, f"degenerate face {pts}"
            n = tuple(c / length for c in n)
            assert all(abs(dot(n, sub(p, pts[0]))) < 1e-4 for p in pts), f"bent face {pts}"
            if dot(n, sub(pts[0], centre)) < 0:
                pts, n = pts[::-1], tuple(-c for c in n)
            if any(dot(n, (-x, y, -z)) > .999 for x, y, z in hide):
                continue
            self.objects.setdefault(obj, []).append((mat, pts, n))

    def prism(self, poly, s0, s1, mat, inner=None, obj="Body", hide=()):
        """Extrude an (x, y) polygon along s. s0 may be a function of y. inner = {edge index: material}."""
        f0 = s0 if callable(s0) else lambda y: s0
        f1 = s1 if callable(s1) else lambda y: s1
        a = [(x, y, f0(y)) for x, y in poly]
        b = [(x, y, f1(y)) for x, y in poly]
        n = len(poly)
        sides = [((inner or {}).get(i, mat), [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]) for i in range(n)]
        self.solid([(mat, a), (mat, b)] + sides, obj, hide)

    def box(self, x0, x1, y0, y1, s0, s1, mat, inner=None, obj="Body", hide=()):
        self.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], s0, s1, mat, inner, obj, hide)

    def pair(self, poly, s0, s1, mat, inner=None, obj="Body"):
        """The prism and its mirror image."""
        self.prism(poly, s0, s1, mat, inner, obj)
        self.prism([(-x, y) for x, y in poly], s0, s1, mat, inner, obj)

    def boxes(self, x0, x1, *rest, hide=(), **kw):
        self.box(x0, x1, *rest, hide=hide, **kw)
        self.box(-x1, -x0, *rest, hide=[(-x, y, s) for x, y, s in hide], **kw)

    def beam(self, p, q, size, mat, obj="Body", width=None, shift=0):
        """Rectangular bar between two points: size is its depth in the plane that holds the bar and the
        vertical, width is across that plane, and shift moves the bar along its depth."""
        u, v = bar_axes(p, q)
        width = width or size
        ends = [[tuple(e[i] + (shift + a * size / 2) * u[i] + b * width / 2 * v[i] for i in range(3))
                 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e in (p, q)]
        a, b = ends
        self.solid([(mat, a), (mat, b)] + [(mat, [a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]]) for i in range(4)], obj)

    def tube(self, p, q, r, mat, obj="Detail", sides=8):
        """Round bar between two points."""
        u, v = bar_axes(p, q)
        a, b = [[tuple(e[i] + r * (math.cos(k * 2 * math.pi / sides) * u[i] + math.sin(k * 2 * math.pi / sides) * v[i])
                       for i in range(3)) for k in range(sides)] for e in (p, q)]
        self.solid([(mat, a), (mat, b)] + [(mat, [a[k - 1], a[k], b[k], b[k - 1]]) for k in range(sides)], obj)

    def disc(self, x, y, r, s0, s1, mat):
        self.prism([(x + r * math.cos(i * math.pi / 6), y + r * math.sin(i * math.pi / 6)) for i in range(12)],
                   s0, s1, mat)

    def wheel(self, x, s):
        ring = [(.45 + .45 * math.cos(i * math.pi / 8), s + .45 * math.sin(i * math.pi / 8)) for i in range(16)]
        a, b = [(x - .07, y, z) for y, z in ring], [(x + .07, y, z) for y, z in ring]
        self.solid([(METAL, a), (METAL, b)]
                   + [(METAL, [a[i], a[i - 1], b[i - 1], b[i]]) for i in range(16)], "Body")

    def roller(self, x0, x1, y, s, r, sides=10, hide=()):
        ring = [(y + r * math.cos(i * 2 * math.pi / sides), s + r * math.sin(i * 2 * math.pi / sides)) for i in range(sides)]
        a, b = [(x0, *p) for p in ring], [(x1, *p) for p in ring]
        self.solid([(METAL, a), (METAL, b)] + [(METAL, [a[i], a[i - 1], b[i - 1], b[i]]) for i in range(sides)], "Body", hide)

    def side_walls(self, y0, y1, s0, s1, holes=(), nose=None, inside=PANEL, side=None, outer=W, inner=IN):
        """Cut openings (s0, s1, y0, y1) on one side or both."""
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
                    section = [(inner, ya), (outer, ya), (outer, yb), (inner, yb)]
                    for sign in (side,) if side else (1, -1):
                        self.prism([(sign * x, y) for x, y in section], front, sb, PAINT,
                                   {3: inside if yb > FLOOR else PANEL})
                    start = None

    def lining(self, s0, s1, holes=(), splits=(), left_holes=None, inner=IN, corner=3.35):
        """Walls, shoulders and ceiling of cars 1 and 2, as one sheet that shares every edge and shows only what a rider sees.
        Loose or half hidden pieces each get their own lightmap edge, and the tunnel light outside bleeds in along it."""
        all_holes = list(holes) + list(left_holes or ())
        ss = sorted({s1, *splits} | {s for h in all_holes for s in h[:2]})
        ys = sorted({FLOOR, 2.6, WALL_TOP} | {y for h in all_holes for y in h[2:] if y > FLOOR})
        profile = [(inner, y) for y in ys] + [(corner, CEILING), (-corner, CEILING)] + [(-inner, y) for y in ys[::-1]]
        for (xa, ya), (xb, yb) in zip(profile, profile[1:]):
            openings = left_holes if left_holes is not None and xa < 0 else holes
            low, high = sorted((ya, yb))
            for a, b in zip([None] + ss, ss):
                if any(h[0] <= (a or 0) and b <= h[1] and h[2] <= low and high <= h[3] for h in openings):
                    continue
                at = lambda x, y, s: (-x, y, 15 - (s0(y) if s is None else s))
                pts = [at(xa, ya, a), at(xb, yb, a), at(xb, yb, b), at(xa, ya, b)]
                n = unit(cross(sub(pts[1], pts[0]), sub(pts[2], pts[1])))
                if dot(n, sub((0, 3, pts[0][2]), pts[0])) < 0:
                    pts, n = pts[::-1], tuple(-c for c in n)
                self.objects.setdefault("Body", []).append((PANEL, pts, n))

    def write(self, name):
        lines, index = ["mtllib train_shared.mtl"], {}
        vs, ts, ns = {}, {}, {}
        body = []
        for obj, faces in self.objects.items():
            body.append(f"o {obj}")
            last = None
            for mat, pts, n, *smooth in sorted(faces, key=lambda f: f[0]):
                if mat != last:
                    body.append(f"usemtl {mat}")
                    last = mat
                k = UV.get(mat, .3)
                axis = max(range(3), key=lambda i: abs(n[i]))
                corners = []
                for i, p in enumerate(pts):
                    if smooth:  # its own (uv, normal) for each corner, already in texture space
                        uv, normal = smooth[0][i]
                        uv = (uv[0] / k, uv[1] / k)
                    elif mat == HAZARD:  # u - v is x - y + z on every face, so the stripes run on around corners
                        uv = [(p[2], p[1] - p[0]), (p[0], p[1] - p[2]), (p[0], p[1] - p[2])][axis]
                    else:
                        uv = [(p[2], p[1]), (p[0], p[2]), (p[0], p[1])][axis]
                    v = vs.setdefault("%.4f %.4f %.4f" % p, len(vs) + 1)
                    t = ts.setdefault("%.4f %.4f" % (uv[0] * k, uv[1] * k), len(ts) + 1)
                    m = ns.setdefault("%.4f %.4f %.4f" % (normal if smooth else n), len(ns) + 1)
                    corners.append(f"{v}/{t}/{m}")
                body.append("f " + " ".join(corners))
        lines += [f"v {v}" for v in vs] + [f"vt {t}" for t in ts] + [f"vn {n}" for n in ns] + body
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{name}.obj").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        tris = sum(len(p) - 2 for f in self.objects.values() for _, p, *_ in f)
        print(f"{name}: {tris} tris")


def running_gear(m, bogies, grips):
    for s0, s1 in bogies:
        for s in (s0, s1):
            for x in (-1.4, 1.4):
                m.wheel(x, s)
            m.box(-1.33, 1.33, .39, .51, s - .06, s + .06, METAL)
        m.boxes(1.55, 1.8, .4, .75, s0 - .7, s1 + .7, FRAME)
        m.box(-1.8, 1.8, .75, 1.0, (s0 + s1) / 2 - .4, (s0 + s1) / 2 + .4, FRAME)
    for s0, s1 in grips:
        roof_grip(m, s0, s1)


def roof_grip(m, s0, s1):
    """Fixed grip, 2 m long, on both sides of the roof. Its wheels are train_roof_axle, so that they can turn. The lower flange of the hung
    rail (0.80 m wide, Y 7.25..7.39) slides in from the front. Three pairs of wheels come to rest on it from above, and small rollers
    keep it centred from the sides. The frame stands on rubber blocks."""
    mid = (s0 + s1) / 2
    down, up = (0, -1, 0), (0, 1, 0)
    m.boxes(1.81, 2.94, 6.79, 6.84, s0, s1, METAL)
    for rail in (-2.35, 2.35):
        for s in (mid - .34, mid + .34):  # cross members, between the wheels
            m.box(rail - .46, rail + .46, 6.92, 7.09, s - .1, s + .1, FRAME, hide=[(1, 0, 0), (-1, 0, 0)])
        for side in (-1, 1):
            across = lambda a, b: sorted((rail + side * a, rail + side * b))
            inward, outward = (-side, 0, 0), (side, 0, 0)
            m.box(*across(.46, .6), 6.92, 7.14, s0, s1, FRAME)
            m.box(*across(.6, .615), 6.96, 7.1, s0 + .04, s1 - .04, HAZARD, hide=[inward])
            for s in (s0 + .2, mid, s1 - .2):
                m.box(*across(.40, .59), 6.84, 6.92, s - .13, s + .13, VOID, hide=[down, up])
                m.box(*across(.39, .605), 6.87, 6.89, s - .14, s + .14, METAL)
            for i in range(-1, 2):
                s, y = mid + .68 * i, ROOF_AXLE
                # Pedestal: wide at the frame, narrow at the axle so that the wheel shows on both sides of it
                outline = [(-.24, 7.14), (.24, 7.14), (.115, 7.5), (.115, 7.65), (.06, 7.72), (-.06, 7.72), (-.115, 7.65), (-.115, 7.5)]
                x0, x1 = rail + side * .47, rail + side * .59
                front, back = [(x0, q, s + d) for d, q in outline], [(x1, q, s + d) for d, q in outline]
                m.solid([(FRAME, front), (FRAME, back)]
                        + [(FRAME, [front[k - 1], front[k], back[k], back[k - 1]]) for k in range(8)], "Body", hide=[down])
                m.roller(*across(.36, .455), y, s, .045, 12, hide=[inward, outward])  # axle, from the hub of the wheel
                m.roller(*across(.445, .47), y, s, .08, 16, hide=[outward])
                m.roller(*across(.59, .625), y, s, .1, 16, hide=[inward])  # bearing housing and its bolted cap
                m.roller(*across(.625, .645), y, s, .06, 16, hide=[inward])
                for k in range(4):
                    turn = (k + .5) * math.pi / 2
                    m.roller(*across(.625, .637), y + .08 * math.cos(turn), s + .08 * math.sin(turn), .012, 6, hide=[inward])
            for s in (mid - .34, mid + .34):  # guide roller against the edge of the flange, 2 mm clear of it
                x = rail + side * .452
                m.box(*across(.42, .59), 7.14, 7.23, s - .06, s + .06, FRAME, hide=[down])
                m.tube((x, 7.23, s), (x, 7.25, s), .025, METAL, "Body", 8)
                m.tube((x, 7.25, s), (x, 7.38, s), .05, METAL, "Body", 16)
                m.tube((x, 7.38, s), (x, 7.4, s), .022, METAL, "Body", 6)


def roof_axle():
    """The four roof wheels that share one axis, two on each hung rail; the pivot is that axis (ROOF_AXLE). Smooth shaded.
    The texture holds the side of the wheel as a disc above v = .25 and the tread as a strip below it."""
    m = Model()
    sides, r = 32, .2
    faces = m.objects.setdefault("Body", [])
    rim = [(math.cos(i * 2 * math.pi / sides), math.sin(i * 2 * math.pi / sides)) for i in range(sides + 1)]
    disc = lambda q, c: (.375 + .375 * q / r * c[0], .625 + .375 * q / r * c[1])

    def ring(a, b, out, uv):
        """Band between two circles (x, radius); out is the (x, radial) normal at each of them."""
        for i in range(sides):
            corners = [(a, out[0], 0, i), (a, out[0], 0, i + 1), (b, out[1], 1, i + 1), (b, out[1], 1, i)]
            pts = [(x, q * rim[k][0], q * rim[k][1]) for (x, q), _, _, k in corners]
            data = [(uv(end, k), unit((n[0], n[1] * rim[k][0], n[1] * rim[k][1]))) for _, n, end, k in corners]
            add(pts, data)

    def add(pts, data):
        n = unit(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
        if dot(n, data[0][1]) < 0:
            pts, data, n = pts[::-1], data[::-1], tuple(-c for c in n)
        faces.append((WHEEL, pts, n, data))

    for rail in (-2.35, 2.35):
        for side in (-1, 1):
            at = lambda t: rail + side * (.17 + t)  # t runs from the rail's web to the arm
            strip = lambda t0, t1: lambda end, k: (k / sides, .01 + .23 * (t1 if end else t0) / .2)
            ring((at(.012), r), (at(.188), r), ((0, 1), (0, 1)), strip(.012, .188))
            for t, edge, out in ((0, .012, -side), (.2, .188, side)):
                ring((at(edge), r), (at(t), .188), ((0, 1), (out, 0)), strip(edge, t))
            # Towards the arm, where riders see it: rim, sloping web and raised hub, at the radii the texture draws them. Flat towards the web
            profile = [(.2, .188), (.2, .155), (.165, .146), (.145, .07), (.19, .062), (.19, 0)]
            for (t0, q0), (t1, q1) in zip(profile, profile[1:-1]):
                slope = unit((side * (q0 - q1), t1 - t0))
                ring((at(t0), q0), (at(t1), q1), (slope, slope), lambda end, k, q=(q0, q1): disc(q[end], rim[k]))
            for t, q, out in ((0, .188, -side), (.19, .062, side)):
                add([(at(t), q * c[0], q * c[1]) for c in rim[:-1]], [(disc(q, c), (out, 0, 0)) for c in rim[:-1]])
    m.write("train_roof_axle")


def pickup_shoe(m, s):
    """Fixed arm that touches the underside of the power rail in OAH and MTH (x = 1.55, on the right)."""
    x = 1.55
    m.box(x - .13, x + .13, 6.79, 6.9, s - .5, s + .5, FRAME)
    m.beam((x, 6.88, s + .3), (x, 7.54, s - .3), .12, FRAME)
    m.box(x - .07, x + .07, 7.52, 7.6, s - .75, s + .15, METAL)


def end_plate(m, s0, s1):
    """Car end with a 1.6 x 2.4 m passage."""
    m.pair([(.8, .6), (W, .6), (W, 4.6), (2.9, 6.8), (.8, 6.8)], s0, s1, PAINT)
    m.box(-.8, .8, 3.9, 6.8, s0, s1, PAINT)
    m.box(-.8, .8, .6, 1.5, s0, s1, PAINT)


def solid_roof(m, s0, s1):
    """Closed shoulders over a 3.9 m ceiling (car 2); lining() draws the inside."""
    m.pair([(IN, 4.6), (W, 4.6), (2.9, 6.8), (3.35, 5.4)], s0, s1, PAINT, {3: None})
    m.prism([(-3.35, 5.4), (3.35, 5.4), (2.9, 6.8), (-2.9, 6.8)], s0, s1, PAINT, {0: None})


def side_glass(m, windows, y0, y1):
    for a, b in windows:
        m.boxes(3.86, 3.89, y0, y1, a, b, GLASS, obj="Glass")


def railing(m, x, points, posts):
    """Posts at each s in posts, two rails and a kick plate along points [(s, floor height), ...], on both sides of the car."""
    floor = lambda s: next(y0 + (y1 - y0) * (s - s0) / (s1 - s0) for (s0, y0), (s1, y1) in zip(points, points[1:]) if s <= s1)
    for side in (-x, x):
        for (s0, y0), (s1, y1) in zip(points, points[1:]):
            rails = [(1.1, .025, .025, HAZARD), (.55, .0175, .0175, METAL)] + [(.06, .05, .006, FRAME)] * (y0 == y1)
            for up, half, thick, mat in rails:  # upright ends, so that level and sloping rails meet in one face
                a, b = [[(side + i * thick, y + up + j * half, s) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, s in ((y0, s0), (y1, s1))]
                m.solid([(mat, a), (mat, b)] + [(mat, [a[k - 1], a[k], b[k], b[k - 1]]) for k in range(4)], "Detail")
        for s in posts:
            m.box(side - .035, side + .035, floor(s) - (.12 if STAIR < s < LANDING else 0), floor(s) + 1.08, s - .03, s + .03, METAL, obj="Detail")


def catwalk(m):
    """Grating along both sides of car 1, stairs at its rear end and the landing they lead to."""
    d = dict(obj="Detail")
    start, end = 1.3, STAIR + .5
    across, along = ((-1, 0, 0), (1, 0, 0)), ((0, 0, -1), (0, 0, 1))
    m.boxes(W1, W1 + .05, 1.38, FLOOR, start, end, FRAME, hide=across[:1])
    m.boxes(3.94, 3.985, 1.34, FLOOR + .01, start, end, FRAME)
    for i in range(1, 13):  # bearing bars run along the car, on brackets every 2 m
        x = W1 + .05 + i * .06
        m.boxes(x - .004, x + .004, 1.468, FLOOR, start, end, METAL, hide=along, **d)
    for i in range(round((end - start) / .25)):
        s = start + .12 + i * .25
        m.boxes(W1 + .05, 3.94, 1.481, 1.491, s - .004, s + .004, METAL, hide=across, **d)
    for i in range(12):
        s = start + .4 + i * 2.05
        m.boxes(W1, 3.94, 1.36, 1.468, s - .04, s + .04, FRAME, hide=across[:1])
        m.boxes(W1, W1 + .02, .66, 1.36, s - .1, s + .1, FRAME, hide=across[:1])
        for side in (-1, 1):
            m.beam((side * (W1 + .02), .8, s), (side * 3.88, 1.34, s), .07, FRAME)
    # Guard plate at the front end
    m.boxes(W1, 3.99, 1.34, 2.6, start - .06, start, PAINT, hide=across[:1])
    m.boxes(W1 + .04, 3.95, 1.5, 1.75, start - .068, start - .06, HAZARD, hide=((0, 0, 1),), **d)
    railing(m, 3.96, [(start, FLOOR), (STAIR, FLOOR), (LANDING, LAND_Y), (29.885, LAND_Y)],
            [start + .04 + i * 1.55 for i in range(15)] + [STAIR, 25.85, 27.05, LANDING + .04, 29.05, 29.84])
    # Stairs: each tread is centred on the 45 degree slope that carries the feet
    for x in (W1 + .04, 3.935):
        for side in (-x, x):
            m.beam((side, FLOOR - .1, STAIR + .02), (side, LAND_Y - .1, LANDING + .02), .2, FRAME, width=.04)
    for k in range(1, 12):
        y, s = FLOOR + .3 * k, STAIR + .3 * k
        m.boxes(W1 + .06, 3.915, y - .035, y, s - .11, s + .14, TREAD, hide=across, **d)
        m.boxes(W1 + .06, 3.915, y - .035, y, s - .14, s - .11, HAZARD, hide=across, **d)
    # Landing: over the car and out to the railing, on brackets
    m.box(-W1, W1, WALL_TOP, LAND_Y, LANDING, 29.75, PAINT, {0: PANEL, 2: TREAD})
    m.boxes(W1, 3.98, LAND_Y - .1, LAND_Y, LANDING, 29.89, TREAD, hide=across[:1])
    for s in (LANDING + .2, 29.6):
        for side in (-1, 1):
            m.beam((side * W1, 4.2, s), (side * 3.85, LAND_Y - .12, s), .08, FRAME)
    for side in (-1, 1):
        for y, size, mat in ((1.1, .05, HAZARD), (.55, .035, METAL)):
            m.beam((side * W1, LAND_Y + y, 29.84), (side * 3.925, LAND_Y + y, 29.84), size, mat, "Detail")
    # One step from the landing up to the walkway in the roof
    m.box(-TRENCH, TRENCH, LAND_Y, (LAND_Y + ROOF_WALK) / 2, LANDING, LANDING + .35, FRAME, {2: TREAD}, hide=((0, -1, 0),))
    # Foot lights
    for i in range(7):
        s = 5.6 + i * 3
        m.boxes(W1, W1 + .03, 1.6, 1.72, s - .16, s + .16, FRAME, hide=across[:1], **d)
        m.boxes(W1 + .03, W1 + .042, 1.63, 1.69, s - .13, s + .13, LAMP, obj="Lamps")
    for i in range(9):
        s = 2.6 + i * 3
        m.boxes(TRENCH - .03, TRENCH, 5.87, 5.99, s - .16, s + .16, FRAME, hide=((1, 0, 0),), **d)
        m.boxes(TRENCH - .042, TRENCH - .03, 5.9, 5.96, s - .13, s + .13, LAMP, obj="Lamps")


def car1():
    m = Model()
    nose = lambda y: max(0, .7 * (y - 2.6) / 4.2)
    back = lambda y: nose(y) + .25
    door, cab = (1.9, 2.9, 1.38, 3.7), (3.4, 5.0, 2.6, 3.7)
    vents = [(a, a + 3.2, 2.2, 3.7) for a in (9, 13, 17, 21)]
    m.box(-IN1, IN1, 1.2, 1.5, .25, 29.75, PANEL)
    m.side_walls(.6, 4.6, .25, 29.75, [door, cab] + vents, back, None, outer=W1, inner=IN1)
    m.lining(back, MACHINE + .05, [door, cab], inner=IN1, corner=2.5)
    # Roof with a walkway sunk into it: the hung rail and its beams pass too low to stand on top
    top = 2.95
    m.pair([(IN1, 4.6), (W1, 4.6), (top, 6.8), (2.5, 5.4)], back, LANDING, PAINT, {3: None})
    m.pair([(TRENCH, 5.4), (2.5, 5.4), (top, 6.8), (TRENCH, 6.8)], back, LANDING, PAINT, {0: None, 1: None})
    m.prism([(-TRENCH, 5.4), (TRENCH, 5.4), (TRENCH, 6.8), (-TRENCH, 6.8)], back, 1.6, PAINT, {0: None, 1: None, 3: None})
    m.prism([(-TRENCH, 5.4), (TRENCH, 5.4), (TRENCH, ROOF_WALK), (-TRENCH, ROOF_WALK)], 1.6, LANDING, PAINT,
            {0: None, 1: None, 2: TREAD, 3: None})
    # Rear end with a 1.6 x 2.4 m passage; its top is the railing of the landing
    m.pair([(.8, .6), (W1, .6), (W1, 6.2), (.8, 6.2)], 29.75, 30, PAINT)
    m.box(-.8, .8, 3.9, 6.2, 29.75, 30, PAINT)
    m.box(-.8, .8, .6, 1.5, 29.75, 30, PAINT)
    # Nose
    m.box(-W1, W1, .6, 2.6, 0, .25, PAINT)
    m.boxes(2.6, W1, 2.6, 4.6, nose, back, PAINT)
    m.box(-.15, .15, 2.6, 4.6, nose, back, PAINT)
    m.prism([(-W1, 4.6), (W1, 4.6), (top, 6.8), (-top, 6.8)], nose, back, PAINT)
    m.boxes(.15, 2.6, 2.6, 4.6, lambda y: nose(y) + .11, lambda y: nose(y) + .14, GLASS, obj="Glass")
    for x, y in ((-.35, 6.1), (.35, 6.1), (-2.3, 1.95), (2.3, 1.95)):
        m.disc(x, y, .3, nose(y) - .12, nose(y) + .1, METAL)
        m.disc(x, y, .24, nose(y) - .14, nose(y) - .11, LAMP)
    m.box(-3.0, 3.0, .7, 1.3, -.04, .05, HAZARD)
    m.box(-.35, .35, .75, 1.25, -.3, 0, METAL)
    # Crew doors: they open onto the catwalk
    m.boxes(IN1, W1, 1.38, 1.5, 1.9, 2.9, METAL)  # sill: carries the floor out under the door
    # Stops that the closed doors rest against; they cover the gap around the leaf
    m.boxes(3.002, 3.013, 1.5, 3.7, 1.9, 1.94, METAL)
    m.boxes(3.002, 3.013, 1.5, 3.7, 2.86, 2.9, METAL)
    m.boxes(3.002, 3.013, 1.5, 1.54, 1.94, 2.86, METAL)
    m.boxes(3.002, 3.013, 3.66, 3.7, 1.94, 2.86, METAL)
    m.boxes(2.96, 2.99, *cab[2:], *cab[:2], GLASS, obj="Glass")
    for s in (1.78, 3.02):
        for x in (-W1 - .06, W1 + .06):
            m.beam((x, 1.9, s), (x, 3.1, s), .04, HAZARD)
            for y in (1.95, 3.05):
                m.box(*sorted((x, math.copysign(W1, x))), y - .01, y + .01, s - .01, s + .01, METAL)
    for a, b, y0, y1 in vents:
        m.pair([(IN1, y0), (2.9, y0), (2.9, y1), (IN1, y1)], a, b, VOID, {3: None})
        for i in range(6):
            m.boxes(2.92, 3.08, y0 + .08 + i * .25, y0 + .16 + i * .25, a, b, METAL)
    # Driving desk, then a small machine room with a corridor through it, under the landing
    m.box(-1.7, 1.7, 1.5, 2.4, 1.2, 2.0, METAL)
    m.pair([(.8, 1.5), (IN1, 1.5), (IN1, 4.6), (2.5, 5.4), (.8, 5.4)], MACHINE, MACHINE + .1, PAINT)
    m.box(-.8, .8, 3.9, 5.4, MACHINE, MACHINE + .1, PAINT)
    m.boxes(.8, .9, 1.5, WALL_TOP, MACHINE + .1, 29.75, PAINT)
    m.box(-.9, .9, WALL_TOP, WALL_TOP + .1, MACHINE + .1, LANDING, PANEL)
    catwalk(m)
    running_gear(m, [(3.8, 6.2), (13.8, 16.2), (23.8, 26.2)], [(2, 4), (26, 28)])
    pickup_shoe(m, 7)
    m.write("train_car1")


def car1_door():
    """Right crew door; its pivot is the hinge at x = 2.88, s = 1.91 of car 1. The scene mirrors it for the left side."""
    m = Model()
    m.box(0, .12, 1.51, 2.6, 15, 15.98, METAL)
    m.box(0, .12, 3.5, 3.69, 15, 15.98, METAL)
    m.box(0, .12, 2.6, 3.5, 15, 15.19, METAL)
    m.box(0, .12, 2.6, 3.5, 15.79, 15.98, METAL)
    m.box(.08, .11, 2.6, 3.5, 15.19, 15.79, GLASS, obj="Glass")
    m.box(-.05, 0, 2.44, 2.49, 15.77, 15.92, FRAME)  # handle
    m.write("train_car1_door")


def car2_window(m, side, z):
    # The square outer edge fits the wall grid. Only the reveal curves inward.
    def contour(x, radius, square=False):
        points = []
        for corner in range(4):
            for step in range(7):
                angle = (corner + step / 6) * math.pi / 2
                u, v = math.cos(angle), math.sin(angle)
                r = radius / max(abs(u), abs(v)) if square else radius
                dz = (.72 if corner in (0, 3) else -.72) + r * u
                dy = (.42 if corner < 2 else -.42) + r * v
                points.append((-side * x, 2.85 + dy, z + dz))
        return points

    def strip(a, b, mat):
        for i in range(len(a)):
            pts = [a[i - 1], a[i], b[i], b[i - 1]]
            if side > 0:
                pts.reverse()
            n = unit(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
            m.objects["Body"].append((mat, pts, n))

    outer = contour(IN, .26, True)
    lip = contour(3.70, .22)
    opening = contour(3.75, .18)
    seal = contour(3.90, .18)
    strip(outer, lip, PANEL)
    strip(lip, opening, PANEL)
    strip(opening, seal, PANEL)
    strip(seal, contour(W, .26, True), PAINT)
    m.box(*sorted((side * 3.90, side * 3.92)), 2.24, 3.46, 14.09 - z, 15.91 - z, GLASS, obj="Glass")
    m.box(*sorted((side * 3.54, side * IN)), 2.10, 2.17, 13.98 - z, 16.02 - z, PANEL)


def car2():
    m = Model()
    m.box(-IN, IN, 1.2, 1.5, .25, 29.75, PANEL, {2: CARPET})
    holes = {}
    for side, centres in CAR2_WINDOWS.items():
        holes[side] = [(round(14.02 - z, 3), round(15.98 - z, 3), 2.17, 3.53) for z in centres]
        m.side_walls(.6, 4.6, .25, 29.75, holes[side], inside=None, side=side)
    m.lining(lambda y: .25, 29.75, holes[1], left_holes=holes[-1])
    solid_roof(m, .25, 29.75)
    for a, b, inward in [(0, .25, -1), (29.75, 30, 1)]:
        faces = m.objects["Body"]
        start = len(faces)
        end_plate(m, a, b)
        for i in range(start, len(faces)):
            mat, pts, n = faces[i]
            if n[2] == inward:
                faces[i] = (PANEL, pts, n)
    for side, centres in CAR2_WINDOWS.items():
        for z in centres:
            car2_window(m, side, z)
    running_gear(m, [(4, 6.5), (23.5, 26)], [(2, 4), (26, 28)])
    m.write("train_car2")


def car3():
    m = Model()
    end = DECK - .25
    m.box(-IN, IN, 1.2, 1.5, .25, end, PANEL)
    m.side_walls(.6, 4.6, .25, end, [(a, b, 1.95, 4.5) for a, b in COACH_WINDOWS])
    side_glass(m, COACH_WINDOWS, 1.95, 4.5)
    end_plate(m, 0, .25)
    # Glazed shoulders and skylight; the roof strips at x = 1.8..2.9 carry the grips.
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
    m.boxes(3.6, W, .9, 1.5, DECK, 30, FRAME)
    m.box(-3.6, 3.6, .9, 1.5, 29.7, 30, FRAME)
    for s in (15.1, 16.85, 22, 24.75, 27.5):
        m.box(-3.6, 3.6, 1.1, 1.44, s, s + .15, FRAME)
    m.boxes(1.5, 1.65, 1.15, 1.42, DECK, 29.7, FRAME)
    m.box(-3.6, 3.6, 1.44, 1.5, DECK, 17, TREAD)
    m.box(-3.6, 3.6, 1.44, 1.5, 22, 29.7, TREAD)
    m.boxes(1.5, 3.6, 1.44, 1.5, 17, 22, TREAD)
    deck_grating(m)
    # Railings. Posts stop under the top rail and the thinner rails run inside them, so no two faces share a plane.
    m.boxes(3.9, 3.96, 2.57, 2.63, DECK, 29.98, METAL)
    m.box(-3.9, 3.9, 2.57, 2.63, 29.92, 29.98, METAL)
    for y in (1.79, 2.05, 2.31):
        m.boxes(3.92, 3.94, y - .01, y + .01, DECK, 29.94, METAL)
        m.box(-3.915, 3.915, y - .009, y + .009, 29.941, 29.959, METAL)
    for i in range(1, 11):
        m.boxes(3.9, 3.96, 1.5, 2.57, 14.95 + i * 1.497, 15.01 + i * 1.497, METAL)
    for x in (-2, 0, 2):
        m.box(x - .03, x + .03, 1.5, 2.57, 29.92, 29.98, METAL)
    m.boxes(3.74, 3.99, 1.68, 2.72, DECK - .001, DECK + .05, FRAME,
            obj="Detail", hide=[(0, 0, -1)])
    for x in (-3.80, 3.80):
        for y in (1.75, 2.65):
            m.tube((x, y, DECK + .046), (x, y, DECK + .07), .024, METAL, sides=6)
    coach_fittings(m)
    deck_steel(m)
    deck_fittings(m)
    underfloor(m)
    running_gear(m, [(4, 6.5), (23.5, 26)], [(2, 4), (12, 14)])
    m.write("train_car3")


def coach_fittings(m):
    """Window frames, light lines, rails and doors. Nothing here narrows the walkable space, so the box colliders
    in the scene still fit. Furniture is left out on purpose."""
    d = dict(obj="Detail")
    for a, b in COACH_WINDOWS:
        middle = [(a + b) / 2] if b - a > 3 else []
        # Dark gaskets around the side glass, the shoulder glass and the skylight. Their ends sink into the walls
        # by different amounts, so they share no plane with the glass or with each other.
        m.boxes(3.83, 3.95, 1.938, 1.99, a - .012, b + .012, FRAME, **d)
        m.boxes(3.83, 3.95, 4.46, 4.512, a - .012, b + .012, FRAME, **d)
        m.boxes(3.76, 3.9, 4.69, 4.74, a - .012, b + .012, FRAME, **d)
        m.boxes(1.75, 1.812, 6.34, 6.49, a - .012, b + .012, FRAME, **d)
        for s0, s1 in ((a - .024, a + .04), (b - .04, b + .024)):
            m.boxes(3.842, 3.938, 1.98, 4.47, s0, s1, FRAME, **d)
            m.box(-1.76, 1.76, 6.352, 6.478, s0, s1, FRAME, **d)
        # A slim arch at the middle of the long windows, and gaskets of the same shape at both ends
        for s0, s1 in [(a - .024, a + .04), (b - .04, b + .024)] + [(s - .035, s + .035) for s in middle]:
            m.pair([(3.73, 4.712), (3.92, 4.712), (3.088, 6.34), (3.088, 5.95)], s0, s1, FRAME, **d)
        for s in middle:
            m.boxes(3.79, 3.96, 1.926, 4.524, s - .035, s + .035, FRAME, **d)
            m.box(-1.824, 1.824, 6.2, 6.6, s - .035, s + .035, FRAME, **d)
        m.boxes(3.64, 3.8, 1.915, 1.97, a - .06, b + .06, METAL, **d)  # sill
    m.boxes(3.72, IN, 1.5, 1.62, .25, 14.75, METAL, **d)  # skirting
    # Leaning rail in front of the windows
    for x in (-3.66, 3.66):
        m.tube((x, 2.55, 2.2), (x, 2.55, 14.6), .022, METAL)
        for s in (2.3, 4.6, 7.2, 9.8, 12.4, 14.5):
            m.tube((x, 2.55, s), (math.copysign(3.8, x), 2.55, s), .014, METAL, sides=6)
    # Two light lines along the ceiling and one on each pillar; kept thin because the car should stay dim
    m.boxes(2.26, 2.44, 6.05, 6.1, .6, 14.4, FRAME, **d)
    m.boxes(2.31, 2.39, 6.035, 6.06, .65, 14.35, LAMP, obj="Lamps")
    for s in (1.3, 7.2, 12.4):
        m.boxes(3.71, IN, 2.85, 4.35, s - .06, s + .06, FRAME, **d)
        m.boxes(3.698, 3.72, 2.9, 4.3, s - .02, s + .02, LAMP, obj="Lamps")
    # Non-slip aisle from door to door
    m.box(-.76, .76, 1.49, 1.512, .42, 14.55, TREAD, **d)
    m.boxes(.76, .8, 1.49, 1.516, .42, 14.55, METAL, **d)
    # Sliding doors, parked open beside each doorway
    for name, s0, inner, width in (("Front", .29, .84, .82), ("Rear", 14.64, 1.04, 1.02)):
        s1, mid = s0 + .04, s0 + .02
        m.box(-inner - width - .05, inner + width + .05, 3.92, 4.06, s0 - .04, s1 + .04, METAL, **d)
        m.box(-inner - width - .05, inner + width + .05, 1.49, 1.511, s0 - .01, s1 + .01, METAL, **d)
        for side, tag in ((1, "R"), (-1, "L")):
            leaf = dict(obj=f"Door_{name}_{tag}")
            across = lambda a, b: sorted((side * (inner + a), side * (inner + b)))
            m.box(*across(0, .07), 1.52, 3.92, s0, s1, METAL, **leaf)
            m.box(*across(width - .07, width), 1.52, 3.92, s0, s1, METAL, **leaf)
            m.box(*across(.07, width - .07), 3.84, 3.92, s0, s1, METAL, **leaf)
            m.box(*across(.07, width - .07), 1.52, 2.2, s0 + .002, s1 - .002, PANEL, **leaf)
            m.box(*across(.07, width - .07), 2.2, 3.84, mid - .005, mid + .005, GLASS, **leaf)
            for face, out in ((s0, -1), (s1, 1)):
                m.box(*across(.02, .05), 2.35, 2.75, *sorted((face, face + out * .012)), FRAME, **leaf)
    # Bars of the glazed end wall
    m.boxes(2.32, 2.38, 1.938, 6.212, 14.81, 14.94, METAL, **d)
    m.boxes(1.012, 1.112, 3.988, 6.212, 14.81, 14.94, METAL, **d)
    m.boxes(1.088, 3.612, 3.97, 4.03, 14.825, 14.925, METAL, **d)
    m.boxes(1.1, 3.6, 1.93, 1.97, 14.71, 14.8, METAL, **d)


def hull(points):
    """Convex outline around 2D points."""
    points = sorted(set(points))
    half = []
    for run in (points, points[::-1]):
        line = []
        for p in run:
            while len(line) > 1 and ((line[-1][0] - line[-2][0]) * (p[1] - line[-2][1])
                                     - (line[-1][1] - line[-2][1]) * (p[0] - line[-2][0])) < 1e-6:
                line.pop()
            line.append(p)
        half += line[:-1]
    return half


def deck_steel(m):
    """The trusses that hang the deck from the coach roof. Each one lies in a single leaning plane, so points are
    (s, b): b runs up the plane from the deck edge. Every bar is equally wide, stops short of its neighbours, and is
    held between two bolted plates; at the deck those plates stand on a base plate."""
    lean = math.hypot(1, 5.1)
    cx, cy = 1 / lean, 5.1 / lean
    height = lambda y: (y - FLOOR) / cy
    half, plate, base = .12, .016, 1.54  # half width of the bars, joint plate, top of the base plates
    root, heel = (DECK, height(6.6)), (29.2, 0)
    on_chord = lambda s: (s, root[1] * (heel[0] - s) / (heel[0] - root[0]))
    feet = [(18.7, 0), (22.4, 0)]
    heads = [on_chord(s) for s, _ in feet]
    CHORD, POST, TIE = .16, .11, .08  # half depths

    def toward(p, q):
        d = math.dist(p, q)
        return (q[0] - p[0]) / d, (q[1] - p[1]) / d

    def strip(p, d, t0, t1, h):
        """Rectangle along direction d from p, t0..t1 long and 2h deep."""
        return [(p[0] + t * d[0] - k * d[1], p[1] + t * d[1] + k * d[0]) for t, k in ((t0, -h), (t1, -h), (t1, h), (t0, h))]

    for sign in (1, -1):
        at = lambda p, n: (sign * (3.7 - p[1] * cx + n * cy), FLOOR + p[1] * cy + n * cx, p[0])

        def slab(outline, n0, n1, obj="Body"):
            a, b = [at(p, n0) for p in outline], [at(p, n1) for p in outline]
            m.solid([(FRAME, a), (FRAME, b)] + [(FRAME, [a[i - 1], a[i], b[i], b[i - 1]]) for i in range(len(a))], obj)

        def bar(p, q, h, t0, t1):
            """H section from t0 past p to t1 before q, with its flanges on the two faces of the truss."""
            d, end = toward(p, q), math.dist(p, q) - t1
            for n in (-half, half - .025):
                slab(strip(p, d, t0, end, h), n, n + .025)
            slab(strip(p, d, t0 + .004, end - .004, .012), -half + .025, half - .025)

        def joint(members, extra=()):
            """Plates on both faces around the ends of the members (point, direction, t0, t1, half depth)."""
            outline = hull([p for k in members for p in strip(*k)] + list(extra))
            for face in (-1, 1):
                slab(outline, *sorted((face * half, face * (half + plate))), "Detail")
                for p, d, t0, t1, h in members:
                    for t in ([t1 - .07, t1 - .21] if t0 >= 0 else [t0 + .07, t0 + .23, t1 - .23, t1 - .07]):
                        for k in (-h + .045, h - .045):
                            c = (p[0] + t * d[0] - k * d[1], p[1] + t * d[1] + k * d[0])
                            m.tube(at(c, face * (half + plate - .002)), at(c, face * (half + plate + .018)), .02, METAL, sides=6)

        def base_plate(s0, s1, bolts):
            m.box(*sorted((sign * 3.45, sign * 3.855)), 1.495, base, s0, s1, FRAME, obj="Detail")
            for s in bolts:  # clear of the joint plates, whose inner face leans over from x = 3.56
                m.tube((sign * 3.49, base - .002, s), (sign * 3.49, base + .022, s), .016, METAL, sides=6)

        down = toward(root, heel)
        up = (0, 1)
        ties = [(root, feet[0]), (heads[0], feet[1])]
        bar(root, heel, CHORD, .06, .72)
        for foot, head in zip(feet, heads):
            bar(foot, head, POST, .02, .25)
        bar(*ties[0], TIE, .5, .36)
        bar(*ties[1], TIE, .62, .36)
        stand = height(base) - .02  # the plates sink a little into the base plate
        joint([(root, down, .06, .85, CHORD), (root, toward(*ties[0]), .5, .8, TIE)], [(DECK + .03, root[1] - .3)])
        joint([(heads[0], down, -.42, .5, CHORD), (heads[0], (0, -1), .25, .55, POST), (heads[0], toward(*ties[1]), .62, .92, TIE)])
        joint([(heads[1], down, -.42, .42, CHORD), (heads[1], (0, -1), .25, .55, POST)])
        for foot, tie in zip(feet, ties):
            s = foot[0]
            joint([(foot, up, .1, .5, POST), (foot, toward(*tie[::-1]), .36, .68, TIE)], [(s - .42, stand), (s + .2, stand)])
            base_plate(s - .5, s + .28, (s - .43, s - .15, s + .21))
        # The main bar stops above the deck; the plates carry on to a long base plate, closed by a stiffener at the end
        back = tuple(-c for c in down)
        joint([(heel, back, .72, 1.4, CHORD)], [(28.1, stand), (29.42, stand), (29.42, .16)])
        slab([(29.36, stand), (29.385, stand), (29.385, .15), (29.36, .15)], -half, half, "Detail")
        slab([(28.72, stand), (28.745, stand), (28.745, .1), (28.72, .1)], -half, half, "Detail")
        base_plate(28.0, 29.54, (28.07, 28.42, 28.77, 29.12, 29.47))
        # Plate on the coach end wall, behind the first joint
        m.box(*sorted((sign * 2.44, sign * 2.98)), 6.24, 6.79, DECK - .01, DECK + .035, FRAME, obj="Detail")
        for x in (2.49, 2.93):
            for y in (6.29, 6.51, 6.74):
                m.tube((sign * x, y, DECK + .03), (sign * x, y, DECK + .055), .022, METAL, sides=6)


def deck_grating(m):
    """Five one-metre bays in the 3 x 5 m floor opening. Keep the view down clear."""
    # The three stringers carry the bearing bars at 750 mm intervals.
    for x in (-.75, 0, .75):
        m.box(x - .02, x + .02, 1.38, 1.468, 17, 22, FRAME)
    across = ((-1, 0, 0), (1, 0, 0))
    along = ((0, 0, -1), (0, 0, 1))
    for start in range(17, 22):
        # Side bands and paired end bands leave a narrow joint between bays.
        m.boxes(1.46, 1.5, 1.45, FLOOR, start + .002, start + .998, FRAME)
        for offset in (.002, .986):
            m.box(-1.46, 1.46, 1.468, FLOOR, start + offset, start + offset + .012, METAL, hide=across)
        for x in (-1.48, 1.48):
            for offset in (.065, .935):
                s = start + offset
                m.tube((x, FLOOR, s), (x, FLOOR + .009, s), .012, METAL, sides=6)
        # 8 x 32 mm flats on 50 mm centres. Recess the ties to avoid coincident tops.
        for i in range(1, 20):
            s = start + i * .05
            m.box(-1.46, 1.46, 1.468, FLOOR, s - .004, s + .004, METAL, hide=across)
        for i in range(-14, 15):
            x = i * .1
            m.box(x - .004, x + .004, 1.481, 1.491, start + .014, start + .986, METAL, hide=along)


def deck_fittings(m):
    d = dict(obj="Detail")
    # Foot and bolts of every railing post, and a kick plate along the edge
    for i in range(1, 10):
        s = 14.98 + i * 1.497
        m.boxes(3.86, 3.99, 1.49, 1.515, s - .08, s + .08, METAL, **d)
        for x in (-3.88, 3.88):
            for ds in (-.055, .055):
                m.tube((x, 1.51, s + ds), (x, 1.53, s + ds), .011, METAL, sides=6)
    m.boxes(3.925, 3.94, 1.478, 1.63, DECK - .02, 29.94, FRAME, **d)
    m.box(-3.92, 3.92, 1.478, 1.63, 29.945, 29.96, FRAME, **d)
    # Marked edge around the grating, joints between the tread plates, threshold
    m.boxes(1.512, 1.6, 1.49, 1.51, 16.9, 22.1, HAZARD, **d)
    m.box(-1.512, 1.512, 1.49, 1.51, 16.9, 16.988, HAZARD, **d)
    m.box(-1.512, 1.512, 1.49, 1.51, 22.012, 22.1, HAZARD, **d)
    for s in (24.8, 27.55):
        m.box(-3.4, 3.4, 1.49, 1.509, s - .03, s + .03, METAL, **d)
    m.box(-.988, .988, 1.49, 1.513, 14.73, 15.12, METAL, **d)
    # Foot lights on the kick plate, a light over the door, tail lamps
    for i in (1, 3, 5, 7, 9):
        s = 14.98 + (i + .5) * 1.497
        m.boxes(3.87, 3.93, 1.53, 1.61, s - .14, s + .14, FRAME, **d)
        m.boxes(3.862, 3.88, 1.55, 1.59, s - .12, s + .12, LAMP, obj="Lamps")
    m.box(-1.3, 1.3, 6.3, 6.42, 14.99, 15.09, FRAME, **d)
    m.box(-1.25, 1.25, 6.285, 6.31, 15.02, 15.07, LAMP, obj="Lamps")
    for x in (-3.2, 3.2):
        m.box(x - .3, x + .3, 1.08, 1.32, 29.99, 30.02, FRAME, **d)
        for dx, mat in ((-.15, TAIL), (.15, TAIL)):
            m.box(x + dx - .11, x + dx + .11, 1.13, 1.27, 30.01, 30.03, mat, obj="Lamps")


def underfloor(m):
    """Equipment boxes and air tanks between the bogies; clear of the view down through the grating."""
    d = dict(obj="Detail")
    for s0, s1 in ((8.0, 10.2), (10.5, 13.6), (17.6, 21.4)):
        m.boxes(2.1, 3.5, .5, 1.12, s0, s1, FRAME, **d)
        for i in range(4):
            m.boxes(3.49, 3.53, .6 + i * .11, .65 + i * .11, s0 + .15, s1 - .15, METAL, **d)
    for x in (-1.2, 1.2):
        m.tube((x, .85, 8.2), (x, .85, 10.4), .22, METAL, sides=12)
    for s in (8.1, 10.0, 10.6, 13.4):
        m.boxes(2.3, 2.4, 1.1, 1.2, s, s + .08, FRAME, **d)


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
    for name in (PAINT, PANEL, FRAME, METAL, TREAD, VOID, HAZARD, LAMP, TAIL, GLASS, WHEEL):
        lines += ["", f"newmtl {name}", "Kd 0.6 0.8 0.9" if name == GLASS else "Kd 0.8 0.8 0.8"]
        if name in TEXTURE:
            lines.append(f"map_Kd {TEXTURE[name]}.png")
        lines.append("d 0.15" if name == GLASS else "d 1.0")
    lines += ["", f"newmtl {CARPET}", "Kd 0.76 0.66 0.54", "d 1.0"]
    (OUT / "train_shared.mtl").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    for build in (car1, car1_door, car2, car3, roof_axle, gangway, mtl):
        build()
