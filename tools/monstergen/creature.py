"""Kid-style creature kit: big heads, big eyes, short chunky limbs.

Every builder works in "design units" (the Monster is scaled to studs in finalize()).
The creature faces -Z, left side = -X, feet on Y = 0.
"""
from __future__ import annotations

import math
import zlib

import numpy as np

from geo import Mesh, V, _frame, crystal, darken, gem, hexc, hull, hull_sym, lighten, norm, plate, ray_hit, rotm, spike, surface_plate, tube, wedge_plate
from kit import Spine, bez, both, horn as horn_tube, limb
from rig import Monster

# rarity -> (scale in studs per design unit, outline thickness in studs)
RARITY = {
    "Common": (1.0, 0.12), "Uncommon": (1.12, 0.12), "Rare": (1.3, 0.14), "Epic": (1.55, 0.14),
    "Legendary": (1.85, 0.16), "Mythic": (2.15, 0.16), "Secret": (2.55, 0.18), "Boss": (3.6, 0.18),
}
WHITE = np.array([1.0, 1.0, 1.0])
GOLD = hexc("#FFC93C")
PINK = hexc("#FF9EB8")


def _c(x):
    return hexc(x) if isinstance(x, str) else np.asarray(x, float)


class Pal:
    """Colour set of one creature. Missing colours are derived from `main`."""

    def __init__(self, main, belly=None, accent=None, trim=None, eye=None, glow=None, dark=None, second=None):
        self.main = _c(main)
        self.belly = _c(belly) if belly is not None else lighten(self.main, 0.5)
        self.accent = _c(accent) if accent is not None else darken(self.main, 0.32)
        self.trim = _c(trim) if trim is not None else hexc("#FFF2D6")
        self.eye = _c(eye) if eye is not None else hexc("#49B6FF")
        self.glow = _c(glow) if glow is not None else lighten(self.accent, 0.3)
        self.dark = _c(dark) if dark is not None else hexc("#231B2B")
        self.second = _c(second) if second is not None else self.accent

    def get(self, key):
        if key is None:
            return None
        if isinstance(key, str) and not key.startswith("#"):
            return getattr(self, key)
        return _c(key)

    def paint(self, mesh: Mesh, key, seed, jitter=0.34, under=None) -> Mesh:
        c = self.get(key)
        return mesh.shade(c, lighten(c, 0.2), darken(c, 0.17), seed=seed, jitter=jitter, under=self.get(under))

    def glowing(self, mesh: Mesh, seed, key="glow") -> Mesh:
        c = self.get(key)
        return mesh.shade(c, lighten(c, 0.45), c, seed=seed, jitter=0.9)

    def hexes(self):
        def h(c):
            return "#%02X%02X%02X" % tuple(int(round(float(x) * 255)) for x in c)
        return {k: h(getattr(self, k)) for k in ("main", "belly", "accent", "trim", "eye", "glow")}


def rnd(seed: str):
    return np.random.default_rng(zlib.crc32(seed.encode()) & 0xFFFFFFFF)


def paint_faces(mesh: Mesh, color, select) -> Mesh:
    """Recolour the facets for which select(centroid, normal) is true (stripes, spots, masks)."""
    out = mesh.copy()
    c, n = out.centroids(), out.normals()
    sel = np.array([bool(select(ci, ni)) for ci, ni in zip(c, n)])
    col = _c(color)
    r = rnd("pf%d" % len(c)).random(len(c))
    out.cols[sel] = (darken(col, 0.1) + (lighten(col, 0.12) - darken(col, 0.1)) * r[sel][:, None])
    return out


def spine_coords(S: Spine, p):
    """(s, angle) of a point relative to a Spine: s = 0..1 along the path, angle in degrees."""
    best, bd, bs = None, 1e18, 0.0
    for i in range(len(S.path) - 1):
        a, b = S.path[i], S.path[i + 1]
        d = b - a
        f = float(np.clip(((p - a) @ d) / max(d @ d, 1e-12), 0, 1))
        q = a + d * f
        dist = float(np.linalg.norm(p - q))
        if dist < bd:
            bd, best, bs = dist, q, (S.cum[i] + f * (S.cum[i + 1] - S.cum[i])) / S.cum[-1]
    _, t, u, v, _, _ = S.frame(bs)
    r = p - best
    return bs, math.degrees(math.atan2(float(r @ v), float(r @ u))) % 360.0


# ----------------------------------------------------------------------
# eyes
# ----------------------------------------------------------------------
def eye_pair(surface: Mesh, pal: Pal, w, h, d, style="cute", ex=0.46, ey=0.26, ew=0.56, eh=0.74, mode="front", ez=0.0, brow=None, cheeks=False, lid=None):
    """Two big cartoon eyes on a head mesh (head-local space, facing -Z).
    Returns (mesh for the Head, glowing mesh for 'Eyes')."""
    ray = {"front": V(0, 0, 1), "side": V(1, 0, 0), "mid": norm(V(0.72, 0, 0.7))}[mode]
    if mode == "front":
        target = V(-ex * w, ey * h, 0)
    elif mode == "side":
        target = V(0, ey * h, ez * d)
    else:
        target = V(-ex * w * 0.55, ey * h, ez * d)
    hit = ray_hit(surface, target - ray * 30, ray)
    assert hit is not None, "eye ray misses the head"
    p, nrm = hit
    a = norm(nrm * 0.45 - ray * 0.55)
    _, u, v = _frame(a, (0, 1, 0))
    if u[0] > 0:  # u must point to the creature's left (outwards for the left eye)
        u = -u
    EW, EH = ew * w, eh * h
    dep = 0.3 * min(EW, EH)
    c = p + a * dep * 0.3
    inward = -u * EW * (0.03 if mode == "front" else 0.0)
    head, glow = [], []
    if style == "bead":
        bead = gem(c, (EW, EH, dep), n=8, axis=a, table=0.8, roll=22.5)
        hl = gem(c + a * dep * 0.55 + v * EH * 0.2 + u * EW * 0.16, (EW * 0.3, EH * 0.3, dep * 0.3), n=4, axis=a, table=0.6, roll=45)
        hl2 = gem(c + a * dep * 0.5 - v * EH * 0.22 - u * EW * 0.2, (EW * 0.15, EH * 0.15, dep * 0.25), n=4, axis=a, table=0.6, roll=45)
        head.append(both(bead).paint(pal.dark).weight(0.6))
        glow.append(both(hl + hl2).paint(WHITE))
    else:
        white = gem(c, (EW, EH, dep), n=8, axis=a, table=0.86, roll=22.5)
        ci = c + a * dep * 0.42 + inward
        iris = gem(ci, (EW * 0.78, EH * 0.78, dep * 0.5), n=8, axis=a, table=0.8, roll=22.5)
        cp = ci + a * dep * 0.3
        pupil = gem(cp, (EW * 0.56, EH * 0.6, dep * 0.34), n=8, axis=a, table=0.78, roll=22.5)
        hl = gem(cp + a * dep * 0.2 + v * EH * 0.17 + u * EW * 0.13, (EW * 0.27, EH * 0.27, dep * 0.24), n=4, axis=a, table=0.6, roll=45)
        hl2 = gem(cp + a * dep * 0.2 - v * EH * 0.17 - u * EW * 0.14, (EW * 0.12, EH * 0.12, dep * 0.2), n=4, axis=a, table=0.6, roll=45)
        head.append(both(white).shade(WHITE, WHITE, np.array([0.9, 0.94, 1.0]), seed="eye.w", jitter=0.3).weight(0.5))
        head.append(both(pupil).paint(pal.dark).weight(0))
        head.append(both(hl + hl2).paint(WHITE).weight(0))
        glow.append(pal.glowing(both(iris), "eye.i", "eye"))
    if lid is not None:  # half-closed sleepy / tough eyelid over the top of the eye
        lc = c + a * dep * 0.25 + v * EH * (0.5 - lid * 0.5)
        lm = hull([lc - u * EW * 0.56 + v * EH * 0.02, lc + u * EW * 0.56 + v * EH * 0.02, lc - u * EW * 0.5 + v * EH * lid * 0.5, lc + u * EW * 0.5 + v * EH * lid * 0.5,
                   lc - u * EW * 0.5 - v * EH * lid * 0.45 + a * dep * 0.75, lc + u * EW * 0.5 - v * EH * lid * 0.45 + a * dep * 0.75, lc + a * dep * 0.9 + v * EH * 0.1])
        head.append(pal.paint(both(lm), "main", "eye.lid").weight(0.5))
    if brow is not None:  # brow > 0 = angry (inner end lower), brow < 0 = worried
        bi = c - u * EW * 0.5 + v * EH * (0.56 - 0.12 * brow) + a * dep * 0.4
        bo = c + u * EW * 0.56 + v * EH * (0.6 + 0.16 * brow) + a * dep * 0.4
        th, dp = EH * 0.2, dep * 0.9
        bm = hull([bi, bo, bi + v * th * 0.8, bo + v * th, bi + a * dp, bo + a * dp, bi + v * th * 0.8 + a * dp, bo + v * th + a * dp])
        head.append(pal.paint(both(bm), "accent", "eye.brow").weight(0.6))
    if cheeks:
        hc = ray_hit(surface, p + u * EW * 0.42 - v * EH * 0.72 - ray * 30, ray)
        if hc is not None:
            ck = gem(hc[0] + a * 0.02, (EW * 0.5, EH * 0.24, dep * 0.3), n=6, axis=norm(hc[1] * 0.5 - ray * 0.5), table=0.7)
            head.append(both(ck).paint(PINK).weight(0))
    return Mesh.join(head), Mesh.join(glow)


# ----------------------------------------------------------------------
# ears, horns, crowns
# ----------------------------------------------------------------------
def ear_mesh(kind, w, h, d, k=1.0):
    """Left ear in head-local space -> (outer mesh, inner mesh or None)."""
    inner = None
    if kind in ("point", "big", "horse"):
        bw = {"point": 0.62, "big": 0.8, "horse": 0.4}[kind]
        tall = {"point": 0.85, "big": 1.5, "horse": 0.95}[kind] * k
        cx = -0.6 * w
        base = [(cx - bw * w * 0.5, 0.55 * h, 0.3 * d), (cx + bw * w * 0.5, 0.82 * h, 0.3 * d), (cx, 0.72 * h, -0.2 * d), (cx, 0.6 * h, 0.62 * d)]
        tip = (cx - 0.28 * w * (1.2 if kind == "big" else 1.0), h * (0.95 + tall), 0.22 * d)
        outer = hull(base + [tip])
        hints = [(cx - bw * w * 0.3, 0.86 * h, -9), (cx + bw * w * 0.24, 0.98 * h, -9), (tip[0] * 0.93 + cx * 0.07, tip[1] - 0.2 * tall * h, -9)]
        inner = surface_plate(outer, hints, ("ray", (0, 0, 1)), lift=0.05 * w, sink=0.04 * w, bevel=0.7)
    elif kind == "round":
        s = 0.62 * w * k
        c = V(-0.74 * w, 0.92 * h, 0.15 * d)
        outer = gem(c, (s, s, 0.36 * s), n=6, axis=(0, 0, -1), table=0.72, roll=30)
        inner = gem(c + V(0, -0.04 * s, -0.14 * s), (s * 0.56, s * 0.56, 0.22 * s), n=6, axis=(0, 0, -1), table=0.7, roll=30)
    elif kind == "side":  # monkey ears on the sides of the head
        s = 0.6 * w * k
        c = V(-1.02 * w, 0.12 * h, 0.1 * d)
        ax = norm(V(-0.5, 0, -1))
        outer = gem(c, (s, s * 1.1, 0.34 * s), n=6, axis=ax, table=0.72, roll=30)
        inner = gem(c + ax * 0.13 * s, (s * 0.55, s * 0.62, 0.2 * s), n=6, axis=ax, table=0.7, roll=30)
    elif kind == "flop":
        ln = 1.25 * k
        outer = hull([(-0.8 * w, 0.8 * h, 0.35 * d), (-0.92 * w, 0.78 * h, -0.2 * d), (-1.02 * w, 0.3 * h, 0.5 * d), (-1.3 * w, 0.35 * h, 0.05 * d),
                      (-1.18 * w, h * (0.6 - ln), 0.32 * d), (-1.3 * w, h * (0.68 - ln), -0.12 * d), (-1.0 * w, h * (0.9 - ln), 0.12 * d)])
    elif kind == "long":
        tall = 1.7 * k
        cx = -0.5 * w
        outer = hull([(cx - 0.26 * w, 0.78 * h, 0.35 * d), (cx + 0.24 * w, 0.9 * h, 0.35 * d), (cx, 0.84 * h, 0.02 * d), (cx, 0.75 * h, 0.6 * d),
                      (cx - 0.42 * w, h * (0.9 + tall * 0.7), 0.42 * d), (cx + 0.12 * w, h * (0.95 + tall * 0.72), 0.44 * d), (cx - 0.16 * w, h * (0.92 + tall * 0.66), 0.16 * d),
                      (cx - 0.2 * w, h * (1.0 + tall), 0.36 * d)])
        hints = [(cx - 0.14 * w, 1.05 * h, -9), (cx + 0.1 * w, 1.1 * h, -9), (cx - 0.02 * w, h * (0.92 + tall * 0.62), -9), (cx - 0.3 * w, h * (0.9 + tall * 0.62), -9)]
        inner = surface_plate(outer, hints, ("ray", (0, 0, 1)), lift=0.05 * w, sink=0.04 * w, bevel=0.7)
    elif kind == "fan":  # elephant ears
        s = k
        pts = [V(-0.88 * w, 0.55 * h, 0.2 * d), V(-1.5 * w * s, 1.05 * h * s, 0.55 * d), V(-2.1 * w * s, 0.55 * h, 0.7 * d), V(-2.0 * w * s, -0.35 * h, 0.65 * d),
               V(-1.45 * w * s, -0.75 * h, 0.5 * d), V(-0.92 * w, -0.3 * h, 0.25 * d)]
        outer = wedge_plate(pts, 0.34 * w, 0.14 * w, root=0)
        ipts = [V(-1.05 * w, 0.42 * h, 0.2 * d), V(-1.48 * w * s, 0.8 * h * s, 0.45 * d), V(-1.85 * w * s, 0.45 * h, 0.55 * d), V(-1.76 * w * s, -0.22 * h, 0.5 * d), V(-1.4 * w * s, -0.5 * h, 0.4 * d), V(-1.08 * w, -0.18 * h, 0.22 * d)]
        inner = plate([q + V(0, 0, -0.12 * w) for q in ipts], 0.1 * w)
    elif kind == "tuft":  # owl "horns"
        outer = spike((-0.62 * w, 0.82 * h, 0.1 * d), (-0.95 * w, h * (1.0 + 0.75 * k), 0.3 * d), (0.2 * w, 0.3 * w), n=4)
    elif kind == "cow":
        outer = hull([(-0.85 * w, 0.62 * h, 0.3 * d), (-0.9 * w, 0.42 * h, 0.05 * d), (-0.9 * w, 0.42 * h, 0.5 * d), (-1.5 * w * k, 0.72 * h, 0.2 * d), (-1.75 * w * k, 0.48 * h, 0.3 * d), (-1.45 * w * k, 0.3 * h, 0.32 * d)])
        hints = [(-1.0 * w, 0.52 * h, -9), (-1.45 * w * k, 0.62 * h, -9), (-1.6 * w * k, 0.48 * h, -9), (-1.4 * w * k, 0.38 * h, -9)]
        inner = surface_plate(outer, hints, ("ray", (0, 0, 1)), lift=0.04 * w, sink=0.04 * w, bevel=0.75)
    else:
        raise ValueError(kind)
    return outer, inner


def horn_mesh(kind, w, h, d, k=1.0) -> Mesh:
    """Left horn (or the single centre horn) in head-local space."""
    if kind == "bull":
        return horn_tube((-0.72 * w, 0.72 * h, 0.15 * d), (-1.55 * w * k, 0.85 * h, 0.1 * d), (-1.6 * w * k, h * (0.9 + 0.95 * k), -0.25 * d), 0.27 * w * k, n=6, k=6)
    if kind == "dragon":
        return horn_tube((-0.5 * w, 0.85 * h, 0.2 * d), (-0.85 * w, h * (1.0 + 0.7 * k), 0.55 * d), (-0.8 * w, h * (1.0 + 1.25 * k), 1.35 * d * k), 0.26 * w * k, n=6, k=6)
    if kind == "goat":
        return horn_tube((-0.42 * w, 0.9 * h, 0.15 * d), (-0.6 * w, h * (1.0 + 0.8 * k), 0.4 * d), (-0.75 * w, h * (1.0 + 0.8 * k), 1.1 * d * k), 0.2 * w * k, n=5, k=5)
    if kind == "devil":
        return horn_tube((-0.55 * w, 0.85 * h, 0.1 * d), (-0.8 * w, h * (1.0 + 0.4 * k), 0.1 * d), (-0.62 * w, h * (1.0 + 0.8 * k), 0.0), 0.2 * w * k, n=5, k=4, ridges=False)
    if kind == "nub":
        return tube([(-0.38 * w, 0.85 * h, 0.2 * d), (-0.42 * w, h * (1.0 + 0.45 * k), 0.25 * d)], [0.1 * w, 0.15 * w], n=5, caps=(0.05, 0.1 * w))
    if kind == "ram":  # curled horn: up, back, down and forward again
        pts = [V(-0.62 * w, 0.78 * h, 0.2 * d), V(-1.05 * w, 1.15 * h, 0.45 * d), V(-1.4 * w, 0.85 * h, 0.95 * d), V(-1.5 * w, 0.15 * h, 0.9 * d), V(-1.45 * w, -0.2 * h, 0.3 * d), V(-1.5 * w, 0.05 * h, -0.15 * d)]
        pts = [V(*(pts[0] + (q - pts[0]) * k)) for q in pts]
        rad = [0.3 * w * k * f for f in (1.0, 1.05, 0.95, 0.78, 0.55, 0.08)]
        return tube(pts, rad, n=6, roll=90, caps=(0.1, 0.1))
    if kind == "uni":  # single spiral horn on the forehead
        p0, p2 = V(0, 0.82 * h, -0.62 * d), V(0, h * (0.95 + 1.5 * k), -d * (0.75 + 0.75 * k))
        return horn_tube(p0, (p0 + p2) / 2, p2, 0.2 * w * k, n=6, k=6)
    if kind == "rhino":
        return horn_tube((0, 0.0, 0), (0, 0.55 * h * k, -0.1 * d), (0, 1.15 * h * k, 0.15 * d), 0.24 * w * k, n=6, k=4, ridges=False)
    if kind == "antler":
        main = tube(bez((-0.5 * w, 0.88 * h, 0.2 * d), (-0.95 * w, h * (1.0 + 0.85 * k), 0.45 * d), (-1.55 * w * k, h * (1.0 + 1.7 * k), 0.15 * d), 5), [0.15 * w * f for f in (1.0, 0.95, 0.85, 0.72, 0.55, 0.12)], n=5, roll=90, caps=(0.05, 0.08))
        t1 = tube([(-0.82 * w, h * (1.0 + 0.55 * k), 0.36 * d), (-0.7 * w, h * (1.0 + 1.1 * k), -0.2 * d)], [0.11 * w, 0.03 * w], n=4, caps=(0.02, 0.05))
        t2 = tube([(-1.12 * w * k, h * (1.0 + 1.05 * k), 0.38 * d), (-1.75 * w * k, h * (1.0 + 1.15 * k), 0.6 * d)], [0.1 * w, 0.03 * w], n=4, caps=(0.02, 0.05))
        t3 = tube([(-1.3 * w * k, h * (1.0 + 1.35 * k), 0.28 * d), (-1.2 * w * k, h * (1.0 + 2.0 * k), -0.1 * d)], [0.1 * w, 0.03 * w], n=4, caps=(0.02, 0.05))
        return main + t1 + t2 + t3
    raise ValueError(kind)


def crown_mesh(r, y, z=0.0):
    """Small faceted crown -> (gold mesh, glowing gem mesh)."""
    band = tube([(0, y - 0.08 * r, z), (0, y + 0.62 * r, z)], [r, r * 1.18], n=6, roll=30, caps=(0.0, 0.0))
    pts = []
    for j in range(6):
        a = math.radians(30 + 60 * j)
        b = V(math.cos(a) * r * 1.16, y + 0.55 * r, z + math.sin(a) * r * 1.16)
        pts.append(spike(b - V(0, 0.2 * r, 0), b + V(math.cos(a) * 0.12 * r, 0.75 * r, math.sin(a) * 0.12 * r), 0.26 * r, n=4, roll=45))
    jewel = gem((0, y + 0.3 * r, z - r * 1.12), (0.5 * r, 0.5 * r, 0.3 * r), n=6, axis=(0, 0, -1), table=0.5)
    return band + Mesh.join(pts), jewel


# ----------------------------------------------------------------------
# head
# ----------------------------------------------------------------------
BEAKS = {  # half-width, height, length (fractions of head w / h / d), tip drop, vertical centre
    "chick": (0.3, 0.26, 0.5, 0.05, -0.12), "duck": (0.5, 0.2, 0.95, 0.0, -0.18), "hook": (0.3, 0.42, 0.8, 0.5, -0.08),
    "toucan": (0.34, 0.55, 1.9, 0.3, -0.05), "needle": (0.12, 0.14, 1.7, 0.0, -0.1), "owl": (0.2, 0.3, 0.3, 0.35, -0.16),
    "penguin": (0.26, 0.24, 0.8, 0.1, -0.12), "parrot": (0.34, 0.55, 0.7, 0.75, -0.02), "wide": (0.62, 0.3, 0.7, 0.05, -0.2),
}


def make_head(pal: Pal, seed, w=1.05, h=0.95, d=1.0, taper=0.8, topw=0.7, color="main",
              snout=None, snout_color="belly", jaw=False, jaw_color=None, beak=None, beak_color="trim",
              eyes=None, nose=0.2, nose_color="dark", ears=None, ear_color="main", ear_inner="accent", horns=None, horn_color="trim",
              fangs=0, teeth=0, tusks=None, mane=None, mane_color="accent", crown=False, whiskers=False, mask=None,
              trunk=None, crest=None, crest_color="accent", frill=None, cheek_tuft=False, antenna=None, extra=None, cheeks=False):
    """Head in head-local space (origin = centre of the skull). Returns a dict of meshes."""
    pts = [(0.0, 0.70, 1.00), (0.72, 0.50, 0.95), (0.78, -0.55, 0.90), (0.0, -0.72, 0.92),
           (1.00, 0.20, 0.10), (0.90, -0.62, 0.00), (topw, 0.96, 0.05), (0.0, 1.00, 0.10),
           (taper, 0.42, -0.80), (taper * 0.9, -0.58, -0.78), (0.0, 0.72, -1.00), (0.0, -0.62, -0.90), (taper * 0.62, 0.82, -0.55)]
    cran = hull_sym([(x * w, y * h, z * d) for x, y, z in pts])
    head = [pal.paint(cran, color, seed + ".cr")]
    surface = cran
    out = {"jaw": None, "jaw_pivot": V(0, 0, 0), "trunk": [], "glow": []}
    z1 = -d
    yc = 0.0
    if snout is not None:
        sw, sh, sl, sy = snout
        z0, z1, yc = -0.7 * d, -d - sl * d, sy * h
        SW, SH = sw * w, sh * h
        lowf = 0.15 if jaw else 1.0
        sn = hull_sym([(SW, yc + SH * 0.8, z0), (SW * 1.05, yc - SH * lowf, z0), (0, yc + SH, z0), (0, yc - SH * lowf * 1.05, z0),
                       (SW * 0.8, yc + SH * 0.6, z1), (SW * 0.85, yc - SH * lowf * 0.8, z1), (0, yc + SH * 0.75, z1 - 0.06 * sl * d), (0, yc - SH * lowf * 0.85, z1)])
        head.append(pal.paint(sn, snout_color, seed + ".sn"))
        surface = surface + sn
        if jaw:
            JW = SW * 0.92
            jm = hull_sym([(JW * 1.05, yc - SH * 0.18, -0.3 * d), (JW * 1.05, yc - SH * 1.15, -0.35 * d), (JW * 0.85, yc - SH * 0.18, z1 + 0.07 * sl * d), (JW * 0.8, yc - SH * 0.95, z1 + 0.1 * sl * d),
                           (0, yc - SH * 1.3, -0.55 * d), (0, yc - SH * 0.18, z1 + 0.02 * sl * d), (0, yc - SH * 1.0, z1 + 0.05 * sl * d)])
            out["jaw"] = pal.paint(jm, jaw_color or snout_color, seed + ".jaw")
            out["jaw_pivot"] = V(0, yc - SH * 0.2, -0.25 * d)
            if teeth:
                lo = Mesh.join([spike((-JW * (0.82 - 0.05 * i), yc - SH * 0.22, z1 + (0.14 + i * 0.8 / teeth) * sl * d), (-JW * (0.82 - 0.05 * i), yc + SH * 0.2, z1 + (0.14 + i * 0.8 / teeth) * sl * d), 0.07 * w, n=4, roll=45) for i in range(teeth)])
                out["jaw"] = out["jaw"] + both(lo).paint(WHITE).weight(0.45)
        if teeth:
            up = Mesh.join([spike((-SW * (0.84 - 0.04 * i), yc - SH * lowf * 0.7, z1 + (0.08 + i * 0.85 / teeth) * sl * d), (-SW * (0.86 - 0.04 * i), yc - SH * lowf - 0.24 * h, z1 + (0.08 + i * 0.85 / teeth) * sl * d), 0.08 * w, n=4, roll=45) for i in range(teeth)])
            head.append(both(up).paint(WHITE).weight(0.45))
        if fangs:
            fz = z1 + 0.12 * sl * d + 0.04 * d
            fg = spike((-SW * 0.55, yc - SH * lowf * 0.75, fz), (-SW * 0.58, yc - SH * lowf - 0.34 * h * fangs, fz - 0.02 * d), 0.1 * w * (0.7 + 0.3 * fangs), n=4, roll=45)
            head.append(both(fg).paint(WHITE).weight(0.5))
        if nose:
            nz = gem((0, yc + SH * 0.52, z1 - 0.03 * d), (nose * w * 1.5, nose * w, nose * w * 0.9), n=6, axis=(0, 0.35, -1), table=0.6)
            head.append(nz.paint(pal.get(nose_color)).weight(0.5))
        if whiskers:
            wk = Mesh.join([spike((-SW * 0.8, yc - SH * 0.1 + dy, z1 + 0.3 * sl * d), (-SW * 0.8 - 0.75 * w, yc + dy * 2.2, z1 + 0.45 * sl * d), 0.035 * w, n=4) for dy in (-0.08 * h, 0.1 * h)])
            head.append(both(wk).paint(pal.dark).weight(0.3))
        if tusks:
            tk, kk = tusks
            if tk == "boar":
                tm = horn_tube((-SW * 0.9, yc - SH * 0.5, z1 + 0.5 * sl * d), (-SW * 1.5, yc - SH * 0.3, z1 + 0.3 * sl * d), (-SW * 1.45, yc + SH * 1.4 * kk, z1 + 0.35 * sl * d), 0.12 * w * kk, n=5, k=4, ridges=False)
            elif tk == "walrus":
                tm = horn_tube((-SW * 0.5, yc - SH * 0.7, z1 + 0.2 * sl * d), (-SW * 0.55, yc - SH - 0.5 * h * kk, z1 + 0.1 * sl * d), (-SW * 0.5, yc - SH - 1.1 * h * kk, z1 + 0.35 * sl * d), 0.13 * w, n=5, k=4, ridges=False)
            else:  # mammoth
                tm = horn_tube((-SW * 0.85, yc - SH * 0.6, z1 + 0.55 * sl * d), (-SW * 1.9 * kk, yc - SH * 1.6, z1 - 0.5 * d * kk), (-SW * 1.3 * kk, yc + SH * 0.6 * kk, z1 - 1.3 * d * kk), 0.17 * w * kk, n=6, k=6, ridges=False)
            head.append(pal.paint(both(tm), "trim", seed + ".tusk"))
    if beak is not None:
        bw, bh, bl, drop, by = BEAKS[beak]
        BW, BH, BL = bw * w, bh * h, bl * d
        yb = by * h
        zb = -0.86 * d
        up = hull_sym([(BW, yb + BH * 0.25, zb), (BW * 0.9, yb - BH * 0.12, zb), (0, yb + BH, zb + 0.05 * d), (0, yb - BH * 0.1, zb),
                       (BW * 0.45, yb + BH * 0.3 - drop * BH * 0.3, zb - BL * 0.62), (0, yb + BH * 0.72 - drop * BH * 0.25, zb - BL * 0.6), (0, yb - drop * BH, zb - BL)])
        head.append(pal.paint(up, beak_color, seed + ".bk"))
        lw = BW * 0.8
        lo = hull_sym([(lw, yb - BH * 0.14, zb + 0.02 * d), (lw * 0.9, yb - BH * 0.62, zb + 0.05 * d), (0, yb - BH * 0.78, zb + 0.03 * d), (0, yb - BH * 0.14, zb),
                       (lw * 0.4, yb - BH * 0.2 - drop * BH * 0.2, zb - BL * 0.56), (0, yb - BH * 0.42 - drop * BH * 0.3, zb - BL * 0.6), (0, yb - BH * 0.16 - drop * BH * 0.55, zb - BL * 0.74)])
        out["jaw"] = pal.paint(lo, darken(pal.get(beak_color), 0.12), seed + ".bk2")
        out["jaw_pivot"] = V(0, yb - BH * 0.15, zb + 0.1 * d)
        if beak == "toucan":
            tipm = hull_sym([(BW * 0.5, yb + BH * 0.32 - drop * BH * 0.3, zb - BL * 0.6), (0, yb + BH * 0.78 - drop * BH * 0.25, zb - BL * 0.58), (0, yb - drop * BH * 1.05, zb - BL * 1.03), (BW * 0.3, yb - 0.1 * BH - drop * BH * 0.5, zb - BL * 0.7), (0, yb - drop * BH * 0.5 - 0.1 * BH, zb - BL * 0.62)])
            head.append(pal.paint(tipm, "accent", seed + ".bkt"))
        z1 = zb - BL
    if mask is not None:  # coloured patch around each eye (raccoon, panda)
        mc, mk = mask
        e = eyes or {}
        ex, ey, ew, eh = e.get("ex", 0.46), e.get("ey", 0.26), e.get("ew", 0.56), e.get("eh", 0.74)
        hx, hy, sx, sy = -ex * w, ey * h, ew * w * 0.66 * mk, eh * h * 0.66 * mk
        hints = [(hx + sx * math.cos(a), hy + sy * math.sin(a), -9) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
        mp = surface_plate(surface, hints, ("ray", (0, 0, 1)), lift=0.04 * w, sink=0.05 * w, bevel=0.85)
        head.append(pal.paint(both(mp), mc, seed + ".mask").weight(0.3))
        surface = surface + both(mp)
    if eyes is not False:
        e = dict(eyes or {})
        if cheeks:
            e.setdefault("cheeks", True)
        hm, gm = eye_pair(surface, pal, w, h, d, **e)
        head.append(hm)
        out["glow"].append(gm)
    if snout is None and beak is None and nose:
        hit = ray_hit(surface, V(0, -0.12 * h, -30), V(0, 0, 1))
        if hit is not None:
            head.append(gem(hit[0] + V(0, 0, -0.02), (nose * w * 1.4, nose * w * 0.9, nose * w * 0.7), n=6, axis=(0, 0, -1), table=0.6).paint(pal.get(nose_color)).weight(0.5))
    if ears is not None:
        kind, k = ears if isinstance(ears, tuple) else (ears, 1.0)
        eo, ei = ear_mesh(kind, w, h, d, k)
        head.append(pal.paint(both(eo), ear_color, seed + ".ear"))
        if ei is not None:
            head.append(pal.paint(both(ei), ear_inner, seed + ".eari").weight(0.3))
    if horns is not None:
        kind, k = horns if isinstance(horns, tuple) else (horns, 1.0)
        hm_ = horn_mesh(kind, w, h, d, k)
        if kind == "rhino":
            hm_ = hm_.move(0, yc + (snout[1] * h * 0.6 if snout else 0), z1 + 0.25 * d)
        if kind in ("uni", "rhino"):
            head.append(pal.paint(hm_, horn_color, seed + ".horn"))
        else:
            head.append(pal.paint(both(hm_), horn_color, seed + ".horn"))
    if mane is not None:  # sun-ray lion mane: ring of chunky spikes behind the face
        cnt, k = mane
        ms = []
        for j in range(cnt):
            a = math.radians(-70 + 320 * j / (cnt - 1)) if cnt > 1 else 0
            dx, dy = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
            b = V(dx * w * 0.8, dy * h * 0.8 + 0.05 * h, 0.35 * d)
            ms.append(spike(b, b + V(dx * w * 0.95 * k, dy * h * 0.95 * k, 0.35 * d), (0.42 * w, 0.36 * w), n=4, roll=45))
        head.append(pal.paint(Mesh.join(ms), mane_color, seed + ".mane"))
    if crest is not None:  # row of feathers / fins along the top of the head
        cnt, k = crest
        cs = Mesh.join([spike((0, 0.9 * h, d * (-0.5 + 1.1 * i / max(cnt - 1, 1))), (0, h * (1.05 + 0.7 * k * (1 - 0.18 * i)), d * (-0.2 + 1.2 * i / max(cnt - 1, 1) + 0.3 * k)), (0.12 * w, 0.3 * w), n=4) for i in range(cnt)])
        head.append(pal.paint(cs, crest_color, seed + ".crest"))
    if frill is not None:  # spikes around the back of the skull (triceratops / lizard frill)
        cnt, k = frill
        fs = []
        for j in range(cnt):
            a = math.radians(20 + 140 * j / max(cnt - 1, 1))
            b = V(-math.cos(a) * w * 0.85, math.sin(a) * h * 0.75, 0.75 * d)
            fs.append(spike(b, b + V(-math.cos(a) * w * 0.7 * k, math.sin(a) * h * 0.9 * k, 0.55 * d * k), (0.4 * w, 0.3 * w), n=4, roll=45))
        head.append(pal.paint(Mesh.join(fs), mane_color, seed + ".frill"))
    if cheek_tuft:
        ct = spike((-0.85 * w, -0.3 * h, 0.05 * d), (-1.5 * w, -0.62 * h, 0.2 * d), (0.3 * w, 0.26 * w), n=4, roll=45) + spike((-0.9 * w, 0.0, 0.1 * d), (-1.42 * w, 0.02 * h, 0.3 * d), (0.26 * w, 0.22 * w), n=4, roll=45)
        head.append(pal.paint(both(ct), snout_color if snout is not None else color, seed + ".tuft"))
    if antenna is not None:
        k, tipc = antenna
        st = tube([(-0.32 * w, 0.9 * h, -0.2 * d), (-0.5 * w, h * (1.0 + 0.6 * k), -0.5 * d), (-0.6 * w, h * (1.0 + 0.95 * k), -0.95 * d)], [0.06 * w, 0.05 * w, 0.04 * w], n=4, caps=(0.02, 0.02))
        head.append(both(st).paint(pal.dark).weight(0.4))
        tipg = gem((-0.6 * w, h * (1.0 + 0.98 * k), -1.0 * d), (0.24 * w, 0.24 * w, 0.24 * w), n=6, axis=(0, 1, 0), table=0.5)
        if tipc == "glow":
            out["glow"].append(pal.glowing(both(tipg), seed + ".ant"))
        else:
            head.append(pal.paint(both(tipg), tipc, seed + ".ant"))
    if crown:
        cm, jw = crown_mesh(0.42 * w, 0.92 * h, 0.05 * d)
        head.append(cm.shade(GOLD, lighten(GOLD, 0.35), darken(GOLD, 0.2), seed=seed + ".crown"))
        out["glow"].append(pal.glowing(jw, seed + ".jewel"))
    if trunk is not None:  # elephant trunk: chain of joints hanging from the snout
        segs, k = trunk
        p = V(0, yc - 0.1 * h, z1 + 0.08 * d)
        r0 = (snout[0] * w * 0.72) if snout else 0.3 * w
        dirs = [norm(V(0, -1.0, -0.42)), norm(V(0, -1.0, -0.05)), norm(V(0, -0.8, -0.6))]
        for i in range(segs):
            ln = 0.72 * h * k
            q = p + dirs[min(i, 2)] * ln
            ra, rb = r0 * (1 - 0.22 * i), r0 * (1 - 0.22 * (i + 1))
            out["trunk"].append((pal.paint(tube([p, (p + q) / 2, q], [ra, (ra + rb) / 2 * 1.04, rb], n=6, roll=90, caps=(0.16 * w, 0.14 * w)), color, f"{seed}.tr{i}"), p))
            p = q
    if extra is not None:
        head.append(extra)
    out["head"] = Mesh.join(head)
    out["eyes"] = Mesh.join(out["glow"])
    out["tip"] = V(0, yc, z1)
    return out


def add_head(m: Monster, pal: Pal, pivot, parent, seed, **hd):
    """Add Head (+ Jaw, Eyes, Trunk) to the monster. `pivot` = neck joint (world)."""
    w, h, d = hd.get("w", 1.05), hd.get("h", 0.95), hd.get("d", 1.0)
    center = V(*pivot) + V(0, 0.42 * h, -0.5 * d)
    o = make_head(pal, seed, **hd)
    m.part("Head", o["head"].move(center), pivot, parent=parent)
    names = {"head": "Head", "center": center, "tip": o["tip"] + center}
    if o["jaw"] is not None:
        m.part("Jaw", o["jaw"].move(center), o["jaw_pivot"] + center, parent="Head")
        names["jaw"] = "Jaw"
    if len(o["eyes"]):
        m.part("Eyes", o["eyes"].move(center), pivot, parent="Head", glow=True)
    prev = "Head"
    names["trunk"] = []
    for i, (tm, tp) in enumerate(o["trunk"]):
        nm = f"Trunk{i + 1}"
        m.part(nm, tm.move(center), tp + center, parent=prev)
        names["trunk"].append(nm)
        prev = nm
    return names


# ----------------------------------------------------------------------
# legs
# ----------------------------------------------------------------------
def foot_mesh(style, a, r, pal: Pal, seed, claws=False, color="main", foot_color=None):
    """Foot under ankle point `a` (left side), toes to -Z."""
    x, y, z = a
    fc = foot_color or color
    if style == "paw":
        f = hull([(x - 1.0 * r, 0, z + 0.8 * r), (x + 1.0 * r, 0, z + 0.8 * r), (x - 1.15 * r, 0, z - 1.15 * r), (x + 1.15 * r, 0, z - 1.15 * r),
                  (x - 0.85 * r, 0.68 * r, z - 0.95 * r), (x + 0.85 * r, 0.68 * r, z - 0.95 * r), (x - 0.78 * r, 1.0 * r, z + 0.58 * r), (x + 0.78 * r, 1.0 * r, z + 0.58 * r), (x, 1.15 * r, z - 0.25 * r)])
        toes = Mesh.join([hull([(cx - 0.33 * r, 0, z - 1.0 * r), (cx + 0.33 * r, 0, z - 1.0 * r), (cx - 0.27 * r, 0, z - 1.5 * r), (cx + 0.27 * r, 0, z - 1.5 * r), (cx - 0.29 * r, 0.52 * r, z - 1.05 * r), (cx + 0.29 * r, 0.52 * r, z - 1.05 * r), (cx, 0.36 * r, z - 1.48 * r)])
                          for cx in (x - 0.72 * r, x, x + 0.72 * r)])
        out = pal.paint(f + toes, fc, seed + ".paw")
        if claws:
            cl = Mesh.join([spike((cx, 0.28 * r, z - 1.38 * r), (cx, 0.02, z - 1.95 * r), 0.14 * r, n=4, roll=45) for cx in (x - 0.72 * r, x, x + 0.72 * r)])
            out = out + pal.paint(cl, "trim", seed + ".claw").weight(0.5)
        return out
    if style == "hoof":
        hf = tube([(x, 0.62 * r, z), (x, 0.0, z - 0.12 * r)], [r * 0.92, r * 1.18], n=6, roll=30, caps=(0.05, 0.0))
        return pal.paint(hf, foot_color or "dark", seed + ".hoof")
    if style == "stump":
        st = tube([(x, 0.7 * r, z), (x, 0.0, z)], [r * 1.05, r * 1.22], n=6, roll=30, caps=(0.05, 0.0))
        nails = Mesh.join([hull([(cx - 0.24 * r, 0, z - 1.0 * r), (cx + 0.24 * r, 0, z - 1.0 * r), (cx - 0.2 * r, 0, z - 1.38 * r), (cx + 0.2 * r, 0, z - 1.38 * r), (cx, 0.42 * r, z - 1.02 * r), (cx, 0.26 * r, z - 1.34 * r)])
                           for cx in (x - 0.6 * r, x, x + 0.6 * r)])
        return pal.paint(st, fc, seed + ".st") + pal.paint(nails, "trim", seed + ".nail").weight(0.5)
    if style == "web":
        wf = hull([(x - 0.45 * r, 0, z + 0.4 * r), (x + 0.45 * r, 0, z + 0.4 * r), (x - 1.5 * r, 0, z - 1.9 * r), (x + 1.5 * r, 0, z - 1.9 * r), (x, 0, z - 2.25 * r),
                   (x - 0.35 * r, 0.5 * r, z), (x + 0.35 * r, 0.5 * r, z), (x, 0.3 * r, z - 1.2 * r)])
        return pal.paint(wf, foot_color or "trim", seed + ".web")
    if style == "bird":
        toes = [spike((x, 0.2 * r, z + 0.1 * r), (x + dx * r, 0.0, z + dz * r), (0.2 * r, 0.16 * r), n=4) for dx, dz in ((-0.95, -1.9), (0, -2.25), (0.95, -1.9), (0, 1.1))]
        base = hull([(x - 0.4 * r, 0, z + 0.3 * r), (x + 0.4 * r, 0, z + 0.3 * r), (x - 0.4 * r, 0, z - 0.5 * r), (x + 0.4 * r, 0, z - 0.5 * r), (x, 0.42 * r, z)])
        return pal.paint(Mesh.join(toes) + base, foot_color or "trim", seed + ".bf")
    if style == "claw":
        f = hull([(x - 1.0 * r, 0, z + 0.8 * r), (x + 1.0 * r, 0, z + 0.8 * r), (x - 1.2 * r, 0, z - 1.3 * r), (x + 1.2 * r, 0, z - 1.3 * r),
                  (x - 0.8 * r, 0.7 * r, z - 1.0 * r), (x + 0.8 * r, 0.7 * r, z - 1.0 * r), (x - 0.75 * r, 0.95 * r, z + 0.55 * r), (x + 0.75 * r, 0.95 * r, z + 0.55 * r), (x, 1.1 * r, z - 0.3 * r)])
        cl = Mesh.join([spike((cx, 0.45 * r, z - 1.1 * r), (cx * 1.0 + (cx - x) * 0.25, 0.02, z - 2.35 * r), (0.26 * r, 0.3 * r), n=4, roll=45) for cx in (x - 0.72 * r, x, x + 0.72 * r)])
        return pal.paint(f, fc, seed + ".cf") + pal.paint(cl, "trim", seed + ".cc").weight(0.6)
    raise ValueError(style)


def add_legs(m: Monster, pal: Pal, tag, hip, r, style, parent, seed, color="main", foot_color=None, claws=False, bend=0.0, taper=0.86, thigh=1.08):
    """Pair of two-segment legs. `hip` = left hip joint (x < 0). Returns the names of the lower parts."""
    H = V(*hip)
    fh = {"paw": 0.55, "hoof": 0.5, "stump": 0.55, "web": 0.35, "bird": 0.3, "claw": 0.6}[style] * r
    K = V(H[0], max(H[1] * 0.5, fh + 0.15 * r), H[2] + bend * H[1])
    A = V(H[0], fh, H[2] - bend * 0.3 * H[1])
    up = limb(H + V(0, 0.45 * r, 0), K, r * thigh, r * 0.92, n=6, ext=(0.35 * r, 0.3 * r))
    shaft_r = (0.34 if style == "bird" else taper) * r
    lo = limb(K, A, r * (0.5 if style == "bird" else 0.9), shaft_r, n=6, ext=(0.3 * r, 0.05 * r))
    lo_col = (foot_color or "trim") if style == "bird" else color
    lower = pal.paint(lo, lo_col, f"{seed}.lo{tag}") + foot_mesh(style, A, r, pal, f"{seed}.ft{tag}", claws=claws, color=color, foot_color=foot_color)
    m.sym(f"Leg{tag}{{}}_Upper", pal.paint(up, color, f"{seed}.up{tag}"), H, parent=parent)
    m.sym(f"Leg{tag}{{}}_Lower", lower, K, parent=f"Leg{tag}{{}}_Upper")
    return [f"Leg{tag}L_Lower", f"Leg{tag}R_Lower"]


# ----------------------------------------------------------------------
# tails
# ----------------------------------------------------------------------
def add_tail(m: Monster, pal: Pal, base, kind, parent, seed, size=1.0, color="main", tip_color=None, up=None, tip=None, spikes=False, under=None):
    """Chain of tail joints starting at `base`, pointing backwards (+Z). Returns the joint names."""
    spec = {  # segments, length each, radii along the chain, start pitch (deg up), pitch change per segment
        "thin": (3, 0.62, [0.13, 0.11, 0.09, 0.05], 25, -14), "tuft": (3, 0.62, [0.12, 0.1, 0.09, 0.08], 10, -22),
        "bushy": (2, 0.95, [0.24, 0.5, 0.06], 28, 16), "squirrel": (3, 0.85, [0.26, 0.52, 0.56, 0.1], 62, 34),
        "lizard": (3, 0.95, [0.56, 0.4, 0.25, 0.08], -8, 6), "nub": (1, 0.5, [0.3, 0.05], 30, 0),
        "curl": (2, 0.34, [0.1, 0.09, 0.05], 50, 75), "horse": (2, 0.95, [0.2, 0.34, 0.05], -35, -22),
        "beaver": (1, 1.25, [0.3, 0.3], -12, 0), "wolf": (2, 0.95, [0.26, 0.42, 0.06], -8, -14),
        "rat": (3, 0.75, [0.1, 0.08, 0.06, 0.03], 8, 6), "stub": (1, 0.55, [0.26, 0.06], 15, 0),
    }[kind]
    nseg, ln, rad, pitch, dpitch = spec
    if up is not None:
        pitch = up
    p = V(*base)
    names, prev = [], parent
    for i in range(nseg):
        a = math.radians(pitch + dpitch * i)
        dr = V(0, math.sin(a), math.cos(a))
        q = p + dr * ln * size
        ra, rb = rad[i] * size, rad[i + 1] * size
        rm = max(ra, rb) * 1.02 if kind in ("bushy", "squirrel", "horse", "wolf") else (ra + rb) / 2 * 1.04
        if kind == "beaver":
            seg = hull([(-0.2 * size, p[1] + 0.1 * size, p[2]), (0.2 * size, p[1] + 0.1 * size, p[2]), (-0.2 * size, p[1] - 0.12 * size, p[2]), (0.2 * size, p[1] - 0.12 * size, p[2]),
                        (-0.52 * size, q[1] + 0.3 * size, (p[2] + q[2]) / 2), (0.52 * size, q[1] + 0.3 * size, (p[2] + q[2]) / 2), (-0.34 * size, q[1], q[2]), (0.34 * size, q[1], q[2]), (0, q[1] + 0.02, q[2] + 0.2 * size),
                        (-0.5 * size, q[1] + 0.12 * size, (p[2] + q[2]) / 2), (0.5 * size, q[1] + 0.12 * size, (p[2] + q[2]) / 2)])
        elif kind == "nub":
            c = p + dr * 0.22 * size
            seg = hull([c + V(sx * 0.3, sy * 0.3, sz * 0.3) * size for sx, sy, sz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0.2), (0, -0.9, 0.1), (0, 0.2, 1.1), (0, 0, -0.9), (0.6, 0.6, 0.6), (-0.6, 0.6, 0.6), (0.6, -0.55, 0.5), (-0.6, -0.55, 0.5))])
        else:
            seg = tube([p, (p + q) / 2, q], [ra, rm, rb], n=6, roll=90, caps=(0.5 * ra, 0.6 * max(rb, 0.05)))
        c_here = color if not (tip_color and i == nseg - 1) else tip_color
        mesh = pal.paint(seg, c_here, f"{seed}.t{i}", under=under)
        if spikes:
            S = Spine([p, (p + q) / 2, q], [ra, rm, rb], n=6, roll=90, caps=(0.5 * ra, 0.3))
            mesh = mesh + pal.paint(S.spikes([0.5], [0.55 * size * (1 - 0.2 * i)], lean=0.5, thin=0.3, long=0.55), "trim", f"{seed}.ts{i}")
        if i == nseg - 1 and kind == "tuft":
            tf = tube([q - dr * 0.1 * size, q + dr * 0.28 * size, q + dr * 0.62 * size], [0.1 * size, 0.26 * size, 0.03 * size], n=6, roll=90, caps=(0.05, 0.1))
            mesh = mesh + pal.paint(tf, tip_color or "accent", f"{seed}.tuft")
        if i == nseg - 1 and tip == "club":
            cb = hull([q + V(sx, sy, sz) * 0.5 * size for sx, sy, sz in ((1, 0, 0.3), (-1, 0, 0.3), (0, 0.8, 0.3), (0, -0.7, 0.3), (0, 0, 1.2), (0, 0, -0.6), (0.7, 0.55, 0.9), (-0.7, 0.55, 0.9))])
            sp = both(spike(q + V(-0.4, 0, 0.3) * size, q + V(-1.0, 0.15, 0.45) * size, 0.2 * size, n=4))
            mesh = mesh + pal.paint(cb + sp, "trim", f"{seed}.club")
        if i == nseg - 1 and tip == "blade":
            bl = hull_sym([q + V(0, 0, -0.25) * size, q + V(0.55, 0, 0.45) * size, q + V(0, 0, 1.3) * size, q + V(0, 0.24, 0.45) * size, q + V(0, -0.24, 0.45) * size])
            mesh = mesh + pal.paint(bl, "trim", f"{seed}.blade")
        if i == nseg - 1 and tip == "spikes":
            sp = both(spike(q + V(-0.05, 0.05, -0.3) * size, q + V(-0.85, 0.5, 0.1) * size, 0.16 * size, n=4) + spike(q + V(-0.05, 0.05, 0.0) * size, q + V(-0.7, 0.45, 0.55) * size, 0.14 * size, n=4))
            mesh = mesh + pal.paint(sp, "trim", f"{seed}.thag")
        nm = f"Tail{i + 1}"
        m.part(nm, mesh, p, parent=prev)
        names.append(nm)
        if i == nseg - 1 and tip == "flame":
            fl = Mesh.join([crystal(q - dr * 0.15 * size, q + norm(dr + V(dx, dy, 0)) * ln2 * size, r2 * size, n=5, waist=0.3, roll=20 * j)
                            for j, (dx, dy, ln2, r2) in enumerate(((0, 0.5, 1.0, 0.3), (0.5, 0.2, 0.7, 0.22), (-0.5, 0.2, 0.7, 0.22), (0, -0.3, 0.55, 0.2)))])
            m.part("TailGlow", pal.glowing(fl, f"{seed}.flame"), p, parent=nm, glow=True)
        if i == nseg - 1 and tip == "gem":
            gm = crystal(q - dr * 0.2 * size, q + dr * 0.9 * size, 0.34 * size, n=6, waist=0.45)
            m.part("TailGlow", pal.glowing(gm, f"{seed}.tgem"), p, parent=nm, glow=True)
        prev, p = nm, q
    return names


# ----------------------------------------------------------------------
# wings
# ----------------------------------------------------------------------
def wing_mesh(kind, R, s, pal: Pal, seed, color="accent", color2=None, bone="main"):
    """Left wing with its root (shoulder) at R, span s."""
    R = V(*R)

    def P(dx, dy, dz):
        return R + V(-dx * s, dy * s, dz * s)

    if kind == "leaf":  # one broad blade with a scalloped edge (plant arms, simple wings)
        tips = [P(1.0, 0.36, 0.2), P(0.95, 0.08, 0.5), P(0.76, -0.08, 0.68), P(0.54, -0.16, 0.76), P(0.3, -0.18, 0.72)]
        poly = [R, P(0.5, 0.3, -0.04)]
        for a, b in zip(tips[:-1], tips[1:]):
            poly += [a, (a + b) / 2 + (R - (a + b) / 2) * 0.16]
        poly += [tips[-1], P(0.05, -0.12, 0.5)]
        main = wedge_plate(poly, 0.3 * s, 0.09 * s, root=0)
        cov = plate([P(0.04, 0.02, 0.0), P(0.5, 0.31, -0.03), P(0.86, 0.33, 0.14), P(0.62, 0.12, 0.34), P(0.24, 0.0, 0.34)], 0.1 * s).move(0, 0.12 * s, 0)
        return pal.paint(main, color, seed + ".wf", jitter=0.6) + pal.paint(cov, color2 or lighten(pal.get(color), 0.35), seed + ".wc", jitter=0.5)
    if kind == "feather":  # separate feather blades: primaries fan out from the wrist, secondaries along the arm
        out, back = norm(V(-1, 0.28, 0.1)), norm(V(0, -0.12, 1))
        nrm = norm(np.cross(out, back))
        Wp = R + out * (0.55 * s)

        def feather(b, d, ln, wd, drop):
            d = norm(d)
            sd = norm(np.cross(nrm, d))
            b = b - nrm * drop
            return plate([b - sd * wd * 0.36, b + d * ln * 0.68 - sd * wd * 0.52, b + d * ln, b + d * ln * 0.68 + sd * wd * 0.52, b + sd * wd * 0.36], 0.065 * s)

        prim, sec = [], []
        for j, (ang, ln) in enumerate(zip((4, 22, 40, 58, 76), (0.5, 0.53, 0.5, 0.46, 0.42))):
            a = math.radians(ang)
            prim.append(feather(Wp - out * 0.04 * s, out * math.cos(a) + back * math.sin(a), ln * s, 0.19 * s, 0.022 * s * j))
        for j, (fr, ln) in enumerate(zip((0.82, 0.6, 0.38, 0.16), (0.44, 0.42, 0.4, 0.36))):
            sec.append(feather(R + (Wp - R) * fr, back + out * 0.22 * fr, ln * s, 0.23 * s, 0.022 * s * (5 + j)))
        cov = plate([R + back * 0.02 * s, Wp + out * 0.07 * s, Wp + back * 0.21 * s + out * 0.03 * s, R + (Wp - R) * 0.5 + back * 0.27 * s, R + back * 0.22 * s], 0.11 * s).move(nrm * 0.07 * s)
        arm = limb(R, Wp, 0.085 * s, 0.06 * s, n=5, ext=(0.05 * s, 0.04 * s))
        c2 = color2 or lighten(pal.get(color), 0.35)
        return (pal.paint(Mesh.join(prim), color, seed + ".wp", jitter=0.7) + pal.paint(Mesh.join(sec), color, seed + ".wsec", jitter=0.7)
                + pal.paint(cov, c2, seed + ".wc", jitter=0.5) + pal.paint(arm, bone, seed + ".wa"))
    if kind == "bat":
        Wp = P(0.55, 0.46, 0.0)
        t1, t2, t3, B = P(1.0, 0.26, 0.22), P(0.82, -0.14, 0.56), P(0.46, -0.3, 0.66), P(0.08, -0.2, 0.46)

        def sc(a, b, k=0.2):
            return (a + b) / 2 + (Wp - (a + b) / 2) * k

        mem = plate([Wp, t1, sc(t1, t2), t2, sc(t2, t3), t3, sc(t3, B, 0.1), B, R + V(0, -0.02 * s, 0.05 * s)], 0.09 * s, fan=0)
        arm = limb(R, Wp, 0.11 * s, 0.085 * s, n=5, ext=(0.08 * s, 0.05 * s))
        fingers = Mesh.join([limb(Wp, t, 0.055 * s, 0.02 * s, n=4, ext=(0.02, 0.03 * s)) for t in (t1, t2, t3)])
        claw = spike(Wp, Wp + V(-0.05 * s, 0.24 * s, -0.16 * s), 0.05 * s, n=4)
        return pal.paint(mem, color, seed + ".wm", jitter=0.7) + pal.paint(arm + fingers, bone, seed + ".wb") + pal.paint(claw, "trim", seed + ".wk")
    if kind == "bug":
        fore = wedge_plate([R, P(0.45, 0.42, -0.05), P(1.0, 0.55, 0.25), P(1.05, 0.38, 0.55), P(0.6, 0.12, 0.6), P(0.15, 0.0, 0.25)], 0.12 * s, 0.05 * s, root=0)
        hind = wedge_plate([R + V(0, -0.02 * s, 0.1 * s), P(0.5, 0.1, 0.45), P(0.82, 0.02, 0.85), P(0.5, -0.12, 1.0), P(0.12, -0.08, 0.6)], 0.1 * s, 0.05 * s, root=0)
        return pal.paint(fore, color, seed + ".wf", jitter=0.7) + pal.paint(hind, color2 or lighten(pal.get(color), 0.25), seed + ".wh", jitter=0.7)
    if kind == "butterfly":
        fore = wedge_plate([R, P(0.3, 0.75, -0.1), P(1.0, 1.05, 0.0), P(1.2, 0.6, 0.2), P(0.8, 0.12, 0.25), P(0.2, 0.02, 0.1)], 0.12 * s, 0.05 * s, root=0)
        hind = wedge_plate([R + V(0, 0, 0.12 * s), P(0.7, 0.06, 0.38), P(1.0, -0.3, 0.6), P(0.72, -0.72, 0.62), P(0.3, -0.55, 0.42), P(0.08, -0.12, 0.25)], 0.12 * s, 0.05 * s, root=0)
        sp1 = gem(P(0.8, 0.68, 0.02), (0.3 * s, 0.3 * s, 0.14 * s), n=6, axis=norm(V(0.15, 0.1, -1)), table=0.6)
        sp2 = gem(P(0.66, -0.34, 0.47), (0.24 * s, 0.24 * s, 0.14 * s), n=6, axis=norm(V(0.3, 0.1, -1)), table=0.6)
        return (pal.paint(fore, color, seed + ".wf", jitter=0.6) + pal.paint(hind, color2 or lighten(pal.get(color), 0.25), seed + ".wh", jitter=0.6)
                + pal.paint(sp1 + sp2, "trim", seed + ".wsp").weight(0))
    if kind == "stub":  # small wing / flipper lying against the body
        st = wedge_plate([R, R + V(-0.2 * s, 0.12 * s, 0.3 * s), R + V(-0.3 * s, -0.42 * s, 0.72 * s), R + V(-0.18 * s, -0.86 * s, 0.56 * s), R + V(-0.04 * s, -0.5 * s, 0.08 * s)], 0.42 * s, 0.2 * s, root=0)
        return pal.paint(st, color, seed + ".ws", jitter=0.5)
    if kind == "fin":  # side fin / flipper pointing out and back
        fn = wedge_plate([R, P(0.55, 0.1, 0.1), P(1.0, -0.12, 0.62), P(0.6, -0.2, 0.75), P(0.1, -0.08, 0.4)], 0.26 * s, 0.1 * s, root=0)
        return pal.paint(fn, color, seed + ".fin", jitter=0.6)
    raise ValueError(kind)


def add_wings(m: Monster, pal: Pal, root, kind, parent, seed, span=2.0, name="Wing{}", fold=0.0, sweep=0.0, **kw):
    """Pair of wings. `fold` droops the tips (degrees), `sweep` turns them backwards."""
    wm = wing_mesh(kind, root, span, pal, seed, **kw)
    if sweep:
        wm = wm.rot("y", -sweep, origin=root)
    if fold:
        wm = wm.rot("z", fold, origin=root)
    m.sym(name, wm, root, parent=parent)
    return [name.format("L"), name.format("R")]


def align(mesh: Mesh, src, dst, origin=(0, 0, 0)) -> Mesh:
    """Rotate `mesh` about `origin` so that direction `src` points along `dst`."""
    a, b = norm(src), norm(dst)
    ax = np.cross(a, b)
    sn, cs = float(np.linalg.norm(ax)), float(a @ b)
    if sn < 1e-8:
        return mesh if cs > 0 else mesh.rot("x", 180, origin)
    return mesh.rot(ax, math.degrees(math.atan2(sn, cs)), origin)


def hand_mesh(style, wrist, direction, r, pal: Pal, seed, color="main", k=1.0):
    """Chunky hand at the end of an arm pointing along `direction`."""
    if style == "mitt":
        pts = [(sx * 0.78 * r, 0.15 * r, sz * 0.66 * r) for sx in (-1, 1) for sz in (-1, 1)]
        pts += [(sx * 1.05 * r, -0.95 * r, sz * 0.88 * r) for sx in (-1, 1) for sz in (-1, 1)]
        pts += [(sx * 0.66 * r, -1.85 * r, sz * 0.55 * r) for sx in (-1, 1) for sz in (-1, 1)]
        pts += [(0.25 * r, -0.85 * r, -1.3 * r), (0, -2.0 * r, 0)]
        hm = pal.paint(hull(pts).scale(k), color, seed + ".hand")
    elif style == "claw":
        palm = hull([(sx * 0.7 * r, 0.1 * r, sz * 0.6 * r) for sx in (-1, 1) for sz in (-1, 1)] + [(sx * 0.85 * r, -0.9 * r, sz * 0.7 * r) for sx in (-1, 1) for sz in (-1, 1)] + [(0, -1.2 * r, 0)])
        cl = Mesh.join([spike((dx * r, -0.75 * r, -0.2 * r), (dx * 1.4 * r, -1.95 * r, -0.55 * r), 0.24 * r, n=4, roll=45) for dx in (-0.55, 0.0, 0.55)])
        hm = pal.paint(palm.scale(k), color, seed + ".hand") + pal.paint(cl.scale(k), "trim", seed + ".hclaw").weight(0.6)
    else:
        raise ValueError(style)
    return align(hm, (0, -1, 0), direction).move(V(*wrist))
