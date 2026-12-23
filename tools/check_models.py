"""Check the tunnel OBJ modules without Unity. Usage: python tools/check_models.py"""
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "Assets/InfiniteTrain"
MODELS = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / "Models/TrackModules"
TEXTURES = ASSETS / "Textures"
# Space the train sweeps through: |x| < 4 m, from above the rails to below the roof gear.
TRAIN = ((0, -3.98, 3.98), (1, 0.35, 6.75))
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


def enters_train(points):
    """Clip the polygon to the train box; anything left is inside it."""
    for axis, low, high in TRAIN:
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
    if not (-25.25 <= min(zs) <= -24.98 and 24.98 <= max(zs) <= 25.25):
        problems.append(f"Z range {min(zs):.2f}..{max(zs):.2f}, expected -25..25")
    flipped = mirrored = 0
    hits = set()
    for mat, corners in m["f"]:
        pts = [m["v"][c[0]] for c in corners]
        normal = m["vn"][corners[0][2]]
        if sum(a * b for a, b in zip(cross(*pts[:3]), normal)) < -1e-9:
            flipped += 1
        if "Signage" in str(mat):
            a, b, c = (m["vt"][k[1]] for k in corners[:3])
            if (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) < -1e-9:
                mirrored += 1
        if enters_train(pts):
            hits.add(mat)
    if flipped:
        problems.append(f"{flipped} faces wound against their normals")
    if mirrored:
        problems.append(f"{mirrored} mirrored sign faces")
    if hits:
        problems.append(f"enters the train's space: {sorted(hits)}")
    return [f"{name}: {p}" for p in problems]


def seams():
    """(front module, back module) pairs that must join without a gap."""
    st = "st12_50m_"
    for kind in ("standard", "plain", "dark", "oneside_lit", "signal"):
        yield st + kind, st + "standard"
        yield st + "standard", st + kind
    yield st + "standard", st + "rail_descend"
    yield st + "rail_descend", st + "dual_rail"
    yield st + "dual_rail", st + "dual_rail"
    yield st + "dual_rail", st + "rail_ascend"
    yield st + "rail_ascend", st + "standard"
    for area, body in AREAS.items():
        side = st + ("dual_rail" if area in ("oah", "mth") else "standard")
        yield side, f"transition_st12_to_{area}_50m"
        yield f"transition_st12_to_{area}_50m", body
        yield body, f"transition_{area}_to_st12_50m"
        yield f"transition_{area}_to_st12_50m", side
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
    for front, back in seams():
        missing = [n for n in (front, back) if n not in models]
        if missing:
            problems.append(f"seam {front} -> {back}: missing {missing}")
        elif gap := end_profile(models[front], 25) ^ end_profile(models[back], -25):
            problems.append(f"seam {front} -> {back}: {len(gap)} unmatched points, e.g. {sorted(gap)[:3]}")
    print("\n".join(problems) or f"OK: {len(models)} models")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
