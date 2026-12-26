"""Check the tunnel OBJ modules without Unity. Usage: python tools/check_models.py"""
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "Assets/InfiniteTrain"
MODELS = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / "Models/TrackModules"
TEXTURES = ASSETS / "Textures"
# Space the train sweeps through: |x| < 4 m, from above the rails to below the roof gear.
TRAIN = ((0, -3.98, 3.98), (1, 0.35, 6.75))
# Space the fixed grips on the roof sweep through, on both sides: the wheels run between the web and the arms, and the
# base passes under the lower flange. Only the hung rail itself (Y 7.25..9.50, web X 2.25..2.45) stands in the middle.
GRIPS = [((0, *sorted((side * x0, side * x1))), (1, y0, y1)) for side in (-1, 1)
         for x0, x1, y0, y1 in ((1.70, 3.05, 6.75, 7.22), (1.70, 1.92, 7.22, 7.87), (2.78, 3.05, 7.22, 7.87),
                                (1.92, 2.22, 7.41, 7.87), (2.48, 2.78, 7.41, 7.87))]
# The pickup shoe on car 1 passes under the power rail (Unity x = +1.55, so -1.55 in the files).
SHOE = ((0, -1.70, -1.40), (1, 6.75, 7.55))
# The hung rail laid over the last three ST modules, so it is 150 m long.
HUNG_RAIL = "st_hung_rail_150m"
# Signs hung over a module; they do not fill its length.
SIGN = "st_floor_ends_"
# The hazard stripe on the ST kerb ends on purpose where MT begins.
STRIPE_END = {(-6.58, 0.6), (-6.58, 0.74)}
AREAS = {"oa": "oa_50m_standard", "oah": "oah_50m_standard", "mt": "mt_50m_standard", "mth": "mth_50m_standard"}


def load(path):
    model = {"v": [], "vt": [], "vn": [], "f": [], "mtl": None}
    material = None
    for line in path.read_text(encoding="utf-8").splitlines():
        t = line.split()
        if not t:
            continue
        if t[0] in ("v", "vt", "vn"):
            model[t[0]].append(tuple(map(float, t[1:4])))
        elif t[0] == "mtllib":
            model["mtl"] = t[1]
        elif t[0] == "usemtl":
            material = t[1]
        elif t[0] == "f":
            corners = [tuple(int(i) - 1 for i in c.split("/")) for c in t[1:]]
            model["f"].append((material, corners))
    return model


def cross(a, b, c):
    u, w = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    return (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])


def enters(points, box):
    """Clip the polygon to the box; anything left is inside it."""
    for axis, low, high in box:
        for sign, limit in ((1, low), (-1, -high)):
            kept = []
            for a, b in zip(points, points[1:] + points[:1]):
                da, db = sign * a[axis] - limit, sign * b[axis] - limit
                if da > 0:
                    kept.append(a)
                if (da > 0) != (db > 0):
                    kept.append(tuple(p + (q - p) * da / (da - db) for p, q in zip(a, b)))
            points = kept
            if not points:
                return False
    return True


def end_profile(model, z):
    return {(round(x, 2), round(y, 2)) for x, y, vz in model["v"] if abs(vz - z) < 0.02}


def off_outline(points, model, z):
    """Points that do not lie on any edge the model has at z. An extra point along a shared edge leaves no gap."""
    edges = set()
    for _, corners in model["f"]:
        pts = [model["v"][c[0]] for c in corners]
        edges |= {(a[:2], b[:2]) for a, b in zip(pts, pts[1:] + pts[:1]) if abs(a[2] - z) < 0.02 and abs(b[2] - z) < 0.02}

    def on(p, a, b):
        d = (b[0] - a[0], b[1] - a[1])
        size = d[0] ** 2 + d[1] ** 2
        t = max(0, min(1, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / size)) if size else 0
        # end_profile rounds to 1 cm, so a point can sit up to 7 mm off its own edge.
        return (a[0] + t * d[0] - p[0]) ** 2 + (a[1] + t * d[1] - p[1]) ** 2 < 0.0075 ** 2
    return {p for p in points if not any(on(p, a, b) for a, b in edges)}


def check_mtl(path):
    names, problems = set(), []
    for line in path.read_text(encoding="utf-8").splitlines():
        t = line.split()
        if t and t[0] == "newmtl":
            names.add(t[1])
        elif t and t[0].lower() in ("map_kd", "map_bump", "bump") and not (TEXTURES / t[-1]).exists():
            problems.append(f"{path.name}: missing texture {t[-1]}")
    return names, problems


def check_model(name, m, materials):
    problems = []
    undefined = {mat for mat, _ in m["f"]} - materials
    if undefined:
        problems.append(f"undefined materials {sorted(map(str, undefined))}")
    zs = [p[2] for p in m["v"]]
    # OA pylons overlap the neighbouring module by about 0.2 m on purpose.
    half = 75 if name == HUNG_RAIL else 25
    if not name.startswith(SIGN) and not (-half - .25 <= min(zs) <= -half + .02 and half - .02 <= max(zs) <= half + .25):
        problems.append(f"Z range {min(zs):.2f}..{max(zs):.2f}, expected -{half}..{half}")
    flipped = mirrored = 0
    hits, grip_hits = set(), set()
    for mat, corners in m["f"]:
        pts = [m["v"][c[0]] for c in corners]
        # Files without normals are fine (Unity computes them), but their winding can't be checked here.
        normal = m["vn"][corners[0][2]] if len(corners[0]) > 2 else (0, 0, 0)
        if sum(a * b for a, b in zip(cross(*pts[:3]), normal)) < -1e-9:
            flipped += 1
        if "Signage" in str(mat):
            a, b, c = (m["vt"][k[1]] for k in corners[:3])
            if (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) < -1e-9:
                mirrored += 1
        if enters(pts, TRAIN):
            hits.add(mat)
        if any(enters(pts, box) for box in [*GRIPS, SHOE]):
            grip_hits.add(mat)
    if flipped:
        problems.append(f"{flipped} faces wound against their normals")
    if mirrored:
        problems.append(f"{mirrored} mirrored sign faces")
    if hits:
        problems.append(f"enters the train's space: {sorted(hits)}")
    if grip_hits:
        problems.append(f"enters the space of the roof grips or the pickup shoe: {sorted(grip_hits)}")
    return [f"{name}: {p}" for p in problems]


def clip(points, a, b):
    """Part of a 2D convex polygon on the left of the line a -> b."""
    kept = []
    side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    for p, q in zip(points, points[1:] + points[:1]):
        dp, dq = side(p), side(q)
        if dp >= 0:
            kept.append(p)
        if (dp >= 0) != (dq >= 0):
            kept.append(tuple(i + (j - i) * dp / (dp - dq) for i, j in zip(p, q)))
    return kept


def area(points):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(points, points[1:] + points[:1])) / 2


def flickering(m, gap=0.008):
    """Faces that look the same way, overlap, and lie closer than gap: [(cm2, material, material, centre)]."""
    groups = {}
    for mat, corners in m["f"]:
        n = m["vn"][corners[0][2]]
        groups.setdefault(tuple(round(c, 3) for c in n), []).append((mat, [m["v"][c[0]] for c in corners]))
    found = []
    for n, faces in groups.items():
        axis = max(range(3), key=lambda i: abs(n[i]))
        i, j = [k for k in range(3) if k != axis]
        flat = []
        for mat, pts in faces:
            poly = [(p[i], p[j]) for p in pts]
            poly = poly if area(poly) > 0 else poly[::-1]
            xs, ys = zip(*poly)
            flat.append((sum(a * b for a, b in zip(n, pts[0])), mat, poly, min(xs), max(xs), min(ys), max(ys), pts[0][axis]))
        flat.sort(key=lambda f: f[0])
        for k, f in enumerate(flat):
            for g in flat[k + 1:]:
                if g[0] - f[0] >= gap:
                    break
                if f[3] >= g[4] or g[3] >= f[4] or f[5] >= g[6] or g[5] >= f[6]:
                    continue
                both = f[2]
                for a, b in zip(g[2], g[2][1:] + g[2][:1]):
                    both = clip(both, a, b) if both else both
                size = area(both) if len(both) > 2 else 0
                if size > 1e-4:
                    centre = [0, 0, 0]
                    centre[axis] = f[7]
                    centre[i], centre[j] = (sum(p[k] for p in both) / len(both) for k in (0, 1))
                    found.append((round(size * 1e4), f[1], g[1], tuple(round(c, 2) for c in centre)))
    return sorted(found, reverse=True)


def check_train(name, m, materials):
    """The cars must stay inside the space that TRAIN keeps clear, apart from wheels, roof grips and the pickup shoe."""
    problems = []
    undefined = {mat for mat, _ in m["f"]} - materials
    if undefined:
        problems.append(f"undefined materials {sorted(map(str, undefined))}")
    if any(abs(x) > 4.001 or not -0.001 <= y <= 7.85 for x, y, _ in m["v"]):
        problems.append("leaves the 8 m x 7.85 m envelope")
    if any((y < 0.35 and abs(x) > 1.5) or (y > 6.81 and not (1.67 <= abs(x) <= 3.03 or -1.69 <= x <= -1.41)) for x, y, _ in m["v"]):
        problems.append("parts other than wheels, roof grips or the pickup shoe reach the track")
    if any(sum(a * b for a, b in zip(cross(*[m["v"][c[0]] for c in f[:3]]), m["vn"][f[0][2]])) < 0 for _, f in m["f"]):
        problems.append("faces wound against their normals")
    if overlaps := flickering(m):
        problems.append(f"{len(overlaps)} overlapping faces will flicker, e.g. {overlaps[:3]}")
    return [f"{name}: {p}" for p in problems]


def seams():
    """(front module, back module) pairs that must join without a gap."""
    st = "st_50m_standard"
    for kind in ("standard", "plain", "signal"):
        yield f"st_50m_{kind}", st
        yield st, f"st_50m_{kind}"
    for kind in ("signal", "substation", "pier"):
        yield f"oa_50m_{kind}", AREAS["oa"]
        yield AREAS["oa"], f"oa_50m_{kind}"
    for area, body in AREAS.items():
        yield st, f"transition_st_to_{area}_50m"
        yield f"transition_st_to_{area}_50m", body
        yield body, f"transition_{area}_to_st_50m"
        yield f"transition_{area}_to_st_50m", st
    for a, b in (("oa", "mt"), ("mt", "oa"), ("oah", "mth"), ("mth", "oah")):
        yield AREAS[a], f"transition_{a}_to_{b}_50m"
        yield f"transition_{a}_to_{b}_50m", AREAS[b]


def main():
    models = {p.stem: load(p) for p in sorted(MODELS.glob("*.obj"))}
    if not models:
        sys.exit(f"no OBJ files in {MODELS}")
    materials, problems = {}, []
    for mtl in sorted({m["mtl"] for m in models.values()}):
        materials[mtl], found = check_mtl(MODELS / mtl)
        problems += found
    for name, m in models.items():
        problems += check_model(name, m, materials[m["mtl"]])
    hung_end = {p for p in end_profile(models[HUNG_RAIL], 75) if abs(p[0]) < 4} if HUNG_RAIL in models else set()
    for front, back in seams():
        missing = [n for n in (front, back) if n not in models]
        if missing:
            problems.append(f"seam {front} -> {back}: missing {missing}")
            continue
        ends = [end_profile(models[front], 25), end_profile(models[back], -25)]
        for i, other in ((0, back), (1, front)):  # ST carries the hung rail where it meets OAH or MTH
            if other in {f"transition_{t}_50m" for t in ("st_to_oah", "st_to_mth", "oah_to_st", "mth_to_st")} and (front, back)[i].startswith("st_"):
                ends[i] |= hung_end
        gap = off_outline(ends[0] - ends[1], models[back], -25) | off_outline(ends[1] - ends[0], models[front], 25)
        if {front, back} in ({"transition_st_to_mt_50m", AREAS["mt"]}, {"transition_mt_to_st_50m", AREAS["mt"]}):
            gap -= STRIPE_END
        if gap:
            problems.append(f"seam {front} -> {back}: {len(gap)} unmatched points, e.g. {sorted(gap)[:3]}")
    train = {p.stem: load(p) for p in sorted((ASSETS / "Models/Train").glob("*.obj"))}
    if train:
        names, found = check_mtl(ASSETS / "Models/Train/train_shared.mtl")
        problems += found
        for name, m in train.items():
            if name == "train_roof_axle":  # its pivot is the axis of the wheels
                m["v"] = [(x, y + 7.592, z) for x, y, z in m["v"]]
            problems += check_train(name, m, names)
    print("\n".join(problems) or f"OK: {len(models)} modules, {len(train)} train models")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
