"""Body plans for the kid-style creatures: each takes a spec dict and returns a finished Monster.

Plans: quad (four legs), biped (upright / dinosaur), bird, fish, serpent, bug, floater.
Every animal gets Idle (3 s loop), Walk (1.2 s loop), Run (0.6 s loop) and Happy (1 s jump).
"""
from __future__ import annotations

import math

import numpy as np

from animkit import sym as psym
from creature import RARITY, GOLD, Pal, add_head, add_legs, add_tail, add_wings, crown_mesh, paint_faces, rnd, wing_mesh
from geo import Mesh, V, crystal, darken, gem, hull, hull_sym, lighten, norm, plate, ray_hit, spike, surface_plate, tube, wedge_plate
from kit import Spine, both, crystal_cluster, limb
from rig import Monster, key, mir, wave


def _monster(s) -> tuple[Monster, Pal, str]:
    pal = Pal(**s["pal"])
    scale, ol = RARITY[s.get("rarity", "Common")]
    m = Monster(s["id"], s.get("name", s["id"]), s.get("biome", ""), s.get("level", 1), s.get("rarity", "Common"), s.get("look", "cute"),
                palette=pal.hexes(), scale=s.get("scale", scale) * s.get("size", 1.0), outline=s.get("outline", ol), hover=s.get("hover", 0.0))
    m.meta = {"it": s.get("it", s["id"]), "plan": s.get("plan", ""), "note": s.get("note", "")}
    return m, pal, s["id"]


def _pattern(mesh: Mesh, pal: Pal, pat, zs, L, seed) -> Mesh:
    """Recolour body facets: stripes / spots / patches / saddle / back."""
    if pat is None:
        return mesh
    pats = pat if isinstance(pat, list) else [pat]
    for p in pats:
        kind, col = p["kind"], pal.get(p.get("color", "accent"))
        if kind == "stripes":
            every = p.get("every", 2)
            edges = np.array(zs) * L

            def sel(c, n, edges=edges, every=every, lo=p.get("low", -0.25)):
                i = int(np.searchsorted(edges, c[2])) - 1
                return i % every == 1 and n[1] > lo
        elif kind == "spots":
            r = rnd(seed + ".spots")
            pick = r.random(len(mesh)) < p.get("p", 0.22)
            cents = mesh.centroids()
            keys = {tuple(np.round(c, 4)) for c, k in zip(cents, pick) if k}

            def sel(c, n, keys=keys):
                return tuple(np.round(c, 4)) in keys and n[1] > -0.3
        elif kind == "patches":
            f1, f2, ph = p.get("fx", 1.9), p.get("fz", 1.5), p.get("phase", 0.6)

            def sel(c, n, f1=f1, f2=f2, ph=ph):
                return math.sin(c[0] * f1 + ph) * math.sin(c[2] * f2 + ph * 2.3) > 0.18 and n[1] > -0.5
        elif kind == "saddle":
            z0, z1 = p.get("z0", -0.2) * L, p.get("z1", 0.3) * L

            def sel(c, n, z0=z0, z1=z1, top=p.get("top", 0.35)):
                return z0 <= c[2] <= z1 and n[1] > top
        elif kind == "back":

            def sel(c, n, top=p.get("top", 0.3)):
                return n[1] > top
        elif kind == "front":
            zc = p.get("z", -0.1) * L

            def sel(c, n, zc=zc):
                return c[2] < zc
        elif kind == "rear":
            zc = p.get("z", 0.1) * L

            def sel(c, n, zc=zc):
                return c[2] > zc
        else:
            raise ValueError(kind)
        mesh = paint_faces(mesh, col, sel)
    return mesh


def _back(m: Monster, pal: Pal, S: Spine, body: Mesh, back, seed, pivot, W, H, L, yc) -> Mesh:
    """Things growing on the back. Returns extra mesh for the Body; glowing bits become 'BackGlow'."""
    if back is None:
        return Mesh()
    backs = back if isinstance(back, list) else [back]
    out = []
    for b in backs:
        kind, k = b["kind"], b.get("k", 1.0)
        col = b.get("color", "accent")
        if kind == "spikes":
            n = b.get("n", 5)
            ss = np.linspace(0.14, 0.9, n)
            sizes = [0.5 * k * (1.0 - 0.5 * abs(x - 0.45)) for x in ss]
            out.append(pal.paint(S.spikes(ss, sizes, lean=0.45, thin=0.3, long=0.62), col, seed + ".bsp"))
        elif kind == "plates":  # stegosaurus plates
            n = b.get("n", 5)
            ss = np.linspace(0.12, 0.9, n)
            sizes = [0.95 * k * (1.0 - 0.9 * abs(x - 0.5)) for x in ss]
            out.append(pal.paint(S.spikes(ss, sizes, lean=0.15, thin=0.16, long=0.85), col, seed + ".bpl"))
        elif kind == "fin":  # one dorsal sail
            p0, p1 = S.surf(0.3, 90)[0], S.surf(0.75, 90)[0]
            fn = wedge_plate([p0 - V(0, 0.1, 0), (p0 + p1) / 2 + V(0, 1.0 * k, 0.1), p1 + V(0, 0.55 * k, 0.25), p1 - V(0, 0.1, 0)], 0.3, 0.1, root=0)
            out.append(pal.paint(fn, col, seed + ".bfin", jitter=0.6))
        elif kind == "hump":
            for j, zf in enumerate(b.get("at", [0.0])):
                c = V(0, yc + H * 0.42, zf * L)
                hm = hull_sym([c + V(0.42 * W * k, 0, -0.26 * L * k), c + V(0.42 * W * k, 0, 0.26 * L * k), c + V(0, 0, -0.34 * L * k), c + V(0, 0, 0.34 * L * k),
                               c + V(0.26 * W * k, 0.52 * H * k, -0.1 * L * k), c + V(0.26 * W * k, 0.52 * H * k, 0.12 * L * k), c + V(0, 0.68 * H * k, 0.02 * L)])
                out.append(pal.paint(hm, b.get("color", "main"), f"{seed}.hump{j}"))
        elif kind == "shell":
            sx, sy, sz = 0.62 * W * k, 0.62 * H * k, 0.56 * L * k
            c = V(0, yc + 0.05 * H, 0.02 * L)
            sh = hull_sym([c + V(sx, -0.1 * sy, -0.55 * sz), c + V(sx * 1.05, -0.1 * sy, 0.5 * sz), c + V(0, -0.05 * sy, -sz), c + V(0, -0.1 * sy, sz), c + V(sx * 0.55, -0.1 * sy, -0.9 * sz), c + V(sx * 0.6, -0.1 * sy, 0.9 * sz),
                           c + V(sx * 0.62, 0.72 * sy, -0.38 * sz), c + V(sx * 0.66, 0.74 * sy, 0.36 * sz), c + V(0, 0.7 * sy, -0.66 * sz), c + V(0, 0.72 * sy, 0.66 * sz), c + V(0, 1.0 * sy, 0.0),
                           c + V(sx * 0.9, -0.42 * sy, -0.45 * sz), c + V(sx * 0.92, -0.42 * sy, 0.42 * sz), c + V(0, -0.42 * sy, -0.85 * sz), c + V(0, -0.42 * sy, 0.85 * sz)])
            out.append(pal.paint(sh, col, seed + ".shell"))
            pc = b.get("plate_color", darken(pal.get(col), 0.25))
            pls = [surface_plate(sh, [(c[0] + dx * sx, 30, c[2] + dz * sz) for dx, dz in ring], ("ray", (0, -1, 0)), lift=0.07 * W, sink=0.05 * W, bevel=0.78)
                   for ring in ([(-0.3, -0.3), (0.3, -0.3), (0.42, 0), (0.3, 0.3), (-0.3, 0.3), (-0.42, 0)],
                                [(-0.26, -0.78), (0.26, -0.78), (0.3, -0.42), (-0.3, -0.42)], [(-0.26, 0.78), (0.26, 0.78), (0.3, 0.42), (-0.3, 0.42)])]
            side = [surface_plate(sh, [(c[0] - dx * sx, 30, c[2] + dz * sz) for dx, dz in ring], ("ray", (0, -1, 0)), lift=0.06 * W, sink=0.05 * W, bevel=0.78)
                    for ring in ([(0.5, -0.32), (0.84, -0.28), (0.86, 0.28), (0.5, 0.32)], [(0.38, -0.72), (0.7, -0.62), (0.8, -0.4), (0.48, -0.42)], [(0.38, 0.72), (0.7, 0.62), (0.8, 0.4), (0.48, 0.42)])]
            out.append(pal.paint(Mesh.join(pls) + both(Mesh.join(side)), pc, seed + ".shpl").weight(0.4))
        elif kind == "wool":
            r = rnd(seed + ".wool")
            lumps = []
            for j in range(b.get("n", 9)):
                sj, aj = 0.12 + 0.76 * r.random(), 20 + 140 * r.random()
                hit = S.surf(sj, aj)
                if hit is None:
                    continue
                c = hit[0] + hit[1] * 0.02
                rr = (0.3 + 0.16 * r.random()) * k
                lumps.append(hull([c + V(dx, dy, dz) * rr for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -0.6, 0), (0, 0, 1), (0, 0, -1), (0.65, 0.65, 0.6), (-0.65, 0.65, 0.6), (0.65, 0.65, -0.6), (-0.65, 0.65, -0.6))]))
            out.append(pal.paint(Mesh.join(lumps), b.get("color", "main"), seed + ".wool"))
        elif kind == "quills":  # hedgehog / porcupine
            r = rnd(seed + ".quill")
            qs = []
            for j in range(b.get("n", 16)):
                sj, aj = 0.15 + 0.8 * r.random(), 25 + 130 * r.random()
                hit = S.surf(sj, aj)
                if hit is None:
                    continue
                dr = norm(hit[1] + V(0, 0.1, 0.55))
                qs.append(spike(hit[0] - dr * 0.1, hit[0] + dr * (0.55 + 0.25 * r.random()) * k, 0.17 * k, n=4, roll=45))
            out.append(pal.paint(Mesh.join(qs), col, seed + ".quill"))
        elif kind == "crystals":  # glowing crystals on the back
            r = rnd(seed + ".cry")
            cl = []
            for j, sj in enumerate(np.linspace(0.2, 0.82, b.get("n", 3))):
                hit = S.surf(sj, 90 + (r.random() - 0.5) * 50)
                if hit is None:
                    continue
                cl.append(crystal_cluster(hit[0] - hit[1] * 0.1, [((0.1, 1, 0.2), 0.95 * k, 0.2 * k), ((-0.6, 1, 0.5), 0.6 * k, 0.15 * k), ((0.6, 1, -0.3), 0.55 * k, 0.14 * k)]))
            m.part("BackGlow", pal.glowing(Mesh.join(cl), seed + ".cryg", b.get("color", "glow")), pivot, parent=m.root_name, glow=True)
        elif kind == "stars":  # small glowing gems scattered on the body
            r = rnd(seed + ".star")
            gs = []
            for j in range(b.get("n", 7)):
                hit = S.surf(0.12 + 0.76 * r.random(), 10 + 160 * r.random())
                if hit is None:
                    continue
                gs.append(gem(hit[0] + hit[1] * 0.03, (0.24 * k, 0.24 * k, 0.12 * k), n=4, axis=hit[1], table=0.4, roll=45))
            m.part("BackGlow", pal.glowing(Mesh.join(gs), seed + ".starg", b.get("color", "glow")), pivot, parent=m.root_name, glow=True)
        elif kind == "cracks":  # glowing zigzag lines on both flanks
            cr = S.crack([(0.2, 168), (0.34, 196), (0.48, 172), (0.62, 198), (0.78, 176)], width=0.16 * k) + S.crack([(0.34, 196), (0.38, 222)], width=0.13 * k)
            m.part("BodyGlow", pal.glowing(both(cr), seed + ".crk", b.get("color", "glow")), pivot, parent=m.root_name, glow=True)
        elif kind == "armor":  # rows of overlapping armour plates on both flanks
            pl = S.plates(b.get("s0", 0.1), b.get("s1", 0.92), b.get("n", 4), b.get("a0", 104), b.get("a1", 152), tilt=0.35, lift=0.12 * k, gap=0.1)
            out.append(pal.paint(both(pl), col, seed + ".armor"))
        elif kind == "scutes":  # belly plates
            sc = S.plates(b.get("s0", 0.06), b.get("s1", 0.94), b.get("n", 5), b.get("a0", 238), b.get("a1", 302), tilt=0.2, lift=0.09 * k, gap=0.08)
            out.append(pal.paint(sc, b.get("color", "belly"), seed + ".scutes", jitter=0.5))
        elif kind == "studs":  # rows of small pyramid studs on the flanks
            prs = [(sj, aj) for sj in np.linspace(0.2, 0.85, b.get("n", 4)) for aj in (168, 200)]
            out.append(pal.paint(both(S.studs(prs, size=0.3 * k, lift=0.14 * k)), col, seed + ".studs").weight(0.5))
        elif kind == "mane":  # row of mane plates along the top of the back
            ss = np.linspace(0.05, b.get("to", 0.45), b.get("n", 4))
            out.append(pal.paint(S.spikes(ss, [0.5 * k] * len(ss), lean=0.7, thin=0.3, long=0.7), col, seed + ".bmane"))
        else:
            raise ValueError(kind)
    return Mesh.join(out)


# ======================================================================
# QUAD
# ======================================================================
def quad(s) -> Monster:
    m, pal, seed = _monster(s)
    L, W, H = s.get("L", 3.0), s.get("W", 2.0), s.get("H", 1.9)
    leg, lr = s.get("leg", 1.2), s.get("lr", 0.42)
    chest, rump = s.get("chest", 1.0), s.get("rump", 0.94)
    yc = leg + H * 0.36
    zs = [-0.5, -0.36, -0.18, 0.0, 0.18, 0.36, 0.5]
    fr = [0.6, 0.93, 1.0, 1.0, 0.98, 0.9, 0.58]
    shp = [chest, chest, (chest * 2 + 1) / 3, (chest + rump) / 2, (rump * 2 + 1) / 3, rump, rump]
    arch = s.get("arch", 0.0)
    S = Spine([(0, yc + arch * (1 - (2 * z) ** 2), z * L) for z in zs], [(W / 2 * f * c, H / 2 * f * c) for f, c in zip(fr, shp)],
              n=8, roll=90, profile=[1, 1, 1, 0.98, 0.9, 0.98, 1, 1], caps=(0.14 * L, 0.12 * L))
    pivot = V(0, yc, 0)
    m.root_name = "Body"
    body = pal.paint(S.mesh(), s.get("body_color", "main"), seed + ".body", under=s.get("under", "belly"))
    body = _pattern(body, pal, s.get("pattern"), zs, L, seed)
    m.part("Body", body, pivot)
    extra = _back(m, pal, S, S.mesh(), s.get("back"), seed, pivot, W, H, L, yc)
    if len(extra):
        m.parts["Body"].mesh = m.parts["Body"].mesh + extra

    # neck + head
    hd = dict(s.get("head", {}))
    neck = s.get("neck")
    cfg = {"neck": False, "wag": s.get("wag", False), "hop": s.get("hop", False), "heavy": s.get("heavy", 0.0)}
    if neck:
        ln, ang = neck
        nb = V(0, yc + 0.22 * H, -0.36 * L)
        a = math.radians(ang)
        nt = nb + V(0, math.sin(a), -math.cos(a)) * ln
        nr = s.get("neck_r", 0.3 * W)
        N = Spine([nb - V(0, math.sin(a), -math.cos(a)) * 0.2, (nb + nt) / 2, nt], [nr * 1.15, nr, nr * 0.9], n=6, roll=90, caps=(0.2, 0.2))
        nm = pal.paint(N.mesh(), s.get("neck_color", s.get("body_color", "main")), seed + ".neck", under=s.get("under", "belly"))
        if s.get("neck_mane"):
            nm = nm + pal.paint(N.spikes(np.linspace(0.1, 0.95, 4), [0.5 * s.get("neck_mane", 1.0)] * 4, lean=-0.5, thin=0.3, long=0.75), s.get("mane_color", "accent"), seed + ".nmane")
        m.part("Neck", nm, nb, parent="Body")
        cfg["neck"] = True
        hp, hparent = nt, "Neck"
    else:
        hp, hparent = V(0, yc + 0.3 * H + s.get("head_up", 0.0), -0.5 * L + 0.12 * L - s.get("head_fwd", 0.0)), "Body"
    hn = add_head(m, pal, hp, hparent, seed, **hd)
    cfg["jaw"], cfg["trunk"] = "jaw" in hn, hn["trunk"]

    # legs
    feet = s.get("feet", "paw")
    hx = -(W / 2 * min(chest, 1.0) - 0.45 * lr) - s.get("sprawl", 0.0)
    fz, bz = -0.5 * L + 1.05 * lr + 0.1 * L, 0.5 * L - 1.05 * lr - 0.08 * L
    hy = yc - 0.22 * H
    lc = dict(color=s.get("leg_color", "main"), foot_color=s.get("foot_color"), claws=s.get("claws", False))
    g = add_legs(m, pal, "F", (hx, hy, fz), lr * s.get("front_r", 1.0), feet, "Body", seed, bend=0.04, **lc)
    g += add_legs(m, pal, "B", (hx * s.get("hind_x", 1.0), hy, bz), lr * s.get("hind_r", 1.08), feet, "Body", seed, bend=-0.06, **lc)
    m.ground_parts = g

    # tail, wings
    cfg["tail"] = []
    if s.get("tail"):
        t = dict(s["tail"])
        cfg["tail"] = add_tail(m, pal, (0, yc + 0.12 * H + t.pop("dy", 0.0), 0.5 * L - 0.06 * L), t.pop("kind"), "Body", seed, **t)
    cfg["wings"] = []
    if s.get("wings"):
        wsp = dict(s["wings"])
        cfg["wings"] = add_wings(m, pal, (-0.36 * W, yc + 0.36 * H, -0.14 * L + wsp.pop("dz", 0.0)), wsp.pop("kind"), "Body", seed, **wsp)
    _quad_anims(m, cfg)
    return m


def _leg2(t, T, phase, swing, lift):
    s_ = wave(t, T, phase)
    air = max(0.0, wave(t, T, phase + 0.25))
    return (swing * s_, 0, 0), (-lift * air, 0, 0)


def _set_leg(p, tag, side, ul):
    p[f"Leg{tag}{side}_Upper"], p[f"Leg{tag}{side}_Lower"] = ul


def _extras(p, cfg, t, T, amp=1.0, wing=(0, 0, -4), flap=0.0, flap_T=None, tail_pitch=0.0):
    """Tail / wings / trunk / jaw motion shared by every plan."""
    tails = cfg.get("tail", [])
    for i, nm in enumerate(tails):
        if cfg.get("wag"):
            p[nm] = (tail_pitch, 22 * amp * (0.7 + 0.3 * i) * wave(t, min(T, 0.6) if T < 3 else 0.5, -0.12 * i), 0)
        else:
            p[nm] = (tail_pitch + 3 * amp * wave(t, T / 2, -0.1 * i), 9 * amp * (0.7 + 0.3 * i) * wave(t, T, -0.14 * i), 0)
    for nm in cfg.get("wings", []):
        if nm.endswith("L"):
            fT = flap_T or T
            w = (wing[0], wing[1], wing[2] - flap * wave(t, fT, 0.15))
            p[nm], p[nm[:-1] + "R"] = w, mir(w)
    for i, nm in enumerate(cfg.get("trunk", [])):
        p[nm] = (7 * amp * wave(t, T, -0.2 * i), 5 * amp * wave(t, T / 2 if T >= 1 else T, -0.2 * i), 0)


def _quad_anims(m: Monster, cfg):
    hv = 1.0 - 0.45 * cfg.get("heavy", 0.0)
    legs = [("F", "L"), ("F", "R"), ("B", "L"), ("B", "R")]

    def head(p, rx, ry, rz):
        if cfg["neck"]:
            p["Neck"] = (rx * 0.5, ry * 0.5, 0)
            p["Head"] = (rx * 0.6, ry * 0.6, rz)
        else:
            p["Head"] = (rx, ry, rz)

    def idle(t):
        b = wave(t, 3.0)
        p = {"Body": (0.8 * b, 0, 0, 0, 0.03 * b, 0)}
        head(p, 2.0 * wave(t, 3.0, -0.15), 6 * wave(t, 3.0, 0.1), 3 * wave(t, 3.0, 0.35))
        if cfg["jaw"]:
            p["Jaw"] = (-3 - 3 * wave(t, 1.5, 0.1), 0, 0)
        _extras(p, cfg, t, 3.0, wing=(0, 0, -3 - 4 * b))
        return p

    def walk(t):
        T = 1.2
        p = {"Body": (1.2 * wave(t, T / 2, 0.1), 2.2 * wave(t, T), 1.6 * wave(t, T, 0.25), 0, 0, 0)}
        head(p, 2 - 2 * wave(t, T / 2, 0.5), -1.5 * wave(t, T), -1.2 * wave(t, T, 0.25))
        if cfg["jaw"]:
            p["Jaw"] = (-4, 0, 0)
        if cfg["hop"]:
            ph = {("F", "L"): 0.5, ("F", "R"): 0.55, ("B", "L"): 0.0, ("B", "R"): 0.05}
            p["Body"] = (4 * wave(t, T / 2, 0.2), 0, 0, 0, 0.3 * max(0.0, wave(t, T / 2, 0.1)), 0)
            for tag, side in legs:
                _set_leg(p, tag, side, _leg2(t, T / 2, ph[(tag, side)], 20 * hv, 30))
        else:
            ph = {("F", "L"): 0.0, ("F", "R"): 0.5, ("B", "L"): 0.5, ("B", "R"): 0.0}
            for tag, side in legs:
                _set_leg(p, tag, side, _leg2(t, T, ph[(tag, side)], 24 * hv, 28))
        _extras(p, cfg, t, T, wing=(0, 4, 6), flap=3, flap_T=T / 2)
        return p

    def run(t):
        T = 0.6
        p = {"Body": (-3 + 6 * hv * wave(t, T, 0.1), 0, 0, 0, 0.24 * hv * max(0.0, wave(t, T, 0.35)), 0)}
        head(p, 4 + 3 * wave(t, T, 0.45), 0, 0)
        if cfg["jaw"]:
            p["Jaw"] = (-10 - 4 * wave(t, T, 0.2), 0, 0)
        ph = {("F", "L"): 0.0, ("F", "R"): 0.1, ("B", "L"): 0.5, ("B", "R"): 0.6}
        for tag, side in legs:
            _set_leg(p, tag, side, _leg2(t, T, ph[(tag, side)], 36 * hv, 40))
        _extras(p, cfg, t, T, amp=0.6, wing=(0, 14, 0), flap=22, tail_pitch=-6)
        return p

    def happy(t):
        cr = key(t, [(0, 0), (0.18, 1), (0.3, 0), (1.0, 0)])
        jump = key(t, [(0.2, 0), (0.45, 1, "out"), (0.64, 0, "in"), (1.0, 0)])
        land = key(t, [(0.6, 0), (0.7, 1), (0.9, 0)])
        tuck = 22 * cr + 30 * jump + 15 * land
        p = {"Body": (-6 * jump + 3 * cr, 0, 0, 0, -0.14 * (cr + 0.7 * land) + 0.95 * hv * jump, 0)}
        head(p, 10 * jump - 6 * cr - 4 * land, 0, 7 * jump * wave(t, 0.4))
        if cfg["jaw"]:
            p["Jaw"] = (-4 - 16 * jump, 0, 0)
        for tag, side in legs:
            _set_leg(p, tag, side, ((tuck, 0, 0), (-2 * tuck, 0, 0)))
        _extras(p, cfg, t, 0.5, amp=1.3, wing=(0, 0, -6 - 30 * jump), tail_pitch=-18 * jump)
        return p

    m.anim("Idle", "Idle", 3.0, True, idle, step=6, note="Breathing, head tilts, tail sways (or wags).")
    m.anim("Walk", "Walk", 1.2, True, walk, step=3, ground="stick", note="Diagonal leg pairs step together (hoppers jump with both hind legs).")
    m.anim("Run", "Run", 0.6, True, run, step=2, note="Bouncy gallop: front pair, then hind pair, with a small hop.")
    m.anim("Happy", "Happy jump", 1.0, False, happy, step=2, note="Crouch (0-0.18 s), jump with legs tucked (peak 0.45 s), land and settle.")


def _ventral(mesh: Mesh, pal: Pal, dorsal, color="belly", cut=0.42, lo=None, hi=None, axis=None, base=None) -> Mesh:
    """Paint the facets that face away from `dorsal` (belly / chest patch)."""
    dorsal = norm(dorsal)

    def sel(c, n):
        if n @ dorsal > -cut:
            return False
        if axis is not None and (lo is not None or hi is not None):
            f = (c - base) @ axis
            if lo is not None and f < lo:
                return False
            if hi is not None and f > hi:
                return False
        return True

    return paint_faces(mesh, pal.get(color), sel)


# ======================================================================
# BIPED (upright animals, apes, golems, robots, two-legged dinosaurs)
# ======================================================================
def biped(s) -> Monster:
    from creature import hand_mesh

    m, pal, seed = _monster(s)
    W, D, Ht = s.get("W", 2.0), s.get("D", 1.7), s.get("Ht", 2.2)
    leg, lr = s.get("leg", 1.05), s.get("lr", 0.46)
    lean = s.get("lean", 0.0)
    chest, hips = s.get("chest", 1.0), s.get("hips", 0.92)
    a = math.radians(lean)
    t, dorsal = V(0, math.cos(a), -math.sin(a)), V(0, math.sin(a), math.cos(a))
    B0 = V(0, leg * 0.9 + s.get("rise", 0.0), s.get("hip_z", 0.0))
    fr = [0.0, 0.3, 0.62, 0.88, 1.0]
    rf = [hips * 0.85, s.get("belly_r", 1.0), chest, 0.82 * chest, 0.5 * chest]
    S = Spine([B0 + t * (f * Ht) for f in fr], [(W / 2 * r, D / 2 * r) for r in rf], n=8, roll=90, caps=(0.16 * Ht, 0.12 * Ht), up=tuple(dorsal))
    pivot = B0 + t * (0.42 * Ht)
    m.root_name = "Body"
    body = pal.paint(S.mesh(), s.get("body_color", "main"), seed + ".body")
    if s.get("belly_patch", True):
        body = _ventral(body, pal, dorsal, color=s.get("under", "belly"), axis=t, base=B0, lo=0.05 * Ht, hi=s.get("belly_hi", 0.8) * Ht)
    body = _pattern(body, pal, s.get("pattern"), [-9, 9], 1.0, seed)
    m.part("Body", body, pivot)
    extra = _back(m, pal, S, S.mesh(), s.get("back"), seed, pivot, W, D, Ht, pivot[1])
    if len(extra):
        m.parts["Body"].mesh = m.parts["Body"].mesh + extra

    if s.get("core"):  # glowing gem set in the chest
        k = s["core"]
        hit = ray_hit(S.mesh(), B0 + t * (0.62 * Ht) + V(0, 0, -40), V(0, 0, 1))
        if hit is not None:
            ax = norm(hit[1] * 0.5 + V(0, 0, -0.5))
            core = gem(hit[0] + ax * 0.06 * k, (0.95 * k, 0.95 * k, 0.42 * k), n=6, axis=ax, table=0.5, roll=30)
            rim = gem(hit[0] - ax * 0.02 * k, (1.3 * k, 1.3 * k, 0.3 * k), n=6, axis=ax, table=0.8, roll=30)
            m.parts["Body"].mesh = m.parts["Body"].mesh + pal.paint(rim, "accent", seed + ".corerim").weight(0.5)
            m.part("CoreGlow", pal.glowing(core, seed + ".core"), pivot, parent="Body", glow=True)

    hd = dict(s.get("head", {}))
    top = B0 + t * (Ht * 0.97)
    hp = top + V(0, s.get("head_up", 0.0), 0.3 * hd.get("d", 1.0) * math.cos(a) - s.get("head_fwd", 0.0))
    hn = add_head(m, pal, hp, "Body", seed, **hd)
    cfg = {"jaw": "jaw" in hn, "trunk": hn["trunk"], "wag": s.get("wag", False), "heavy": s.get("heavy", 0.0), "knuckle": False, "arms": False, "dino": lean > 35}

    lc = dict(color=s.get("leg_color", "main"), foot_color=s.get("foot_color"), claws=s.get("claws", False))
    m.ground_parts = add_legs(m, pal, "", (-(W * 0.27 * hips), leg, B0[2] + s.get("leg_z", 0.0)), lr, s.get("feet", "paw"), "Body", seed, bend=-0.04, **lc)

    arms = s.get("arms", {})
    if arms is not None:
        ln, ar = arms.get("len", 1.5), arms.get("r", 0.3)
        Sp = B0 + t * (arms.get("at", 0.8) * Ht) + V(-(W / 2 * chest * 0.9), 0, 0) - dorsal * (0.05 * D)
        ad = norm(V(*arms.get("dir", (-0.22, -1.0, -0.1) if lean < 35 else (-0.1, -0.75, -0.65))))
        ad2 = norm(ad + V(*arms.get("bend", (0.0, 0.0, -0.22))))
        E = Sp + ad * (ln * 0.5)
        Wp = E + ad2 * (ln * 0.5)
        col = arms.get("color", s.get("leg_color", "main"))
        up_ = pal.paint(limb(Sp - ad * 0.3 * ar, E, ar * arms.get("shoulder", 1.15), ar, n=6, ext=(0.35 * ar, 0.3 * ar)), col, seed + ".armu")
        lo_ = pal.paint(limb(E, Wp, ar, ar * arms.get("wrist", 1.05), n=6, ext=(0.3 * ar, 0.15 * ar)), col, seed + ".arml")
        lo_ = lo_ + hand_mesh(arms.get("hand", "mitt"), Wp, ad2, ar, pal, seed, color=arms.get("hand_color", col), k=arms.get("hand_k", 1.0))
        m.sym("Arm{}_Upper", up_, Sp, parent="Body")
        m.sym("Arm{}_Lower", lo_, E, parent="Arm{}_Upper")
        cfg["arms"] = True
        cfg["knuckle"] = arms.get("knuckle", False)
        if cfg["knuckle"]:
            m.ground_parts = m.ground_parts + ["ArmL_Lower", "ArmR_Lower"]

    cfg["tail"] = []
    if s.get("tail"):
        tl = dict(s["tail"])
        cfg["tail"] = add_tail(m, pal, B0 + dorsal * (D * 0.3) + t * (0.14 * Ht) + V(0, tl.pop("dy", 0.0), 0), tl.pop("kind"), "Body", seed, **tl)
    cfg["wings"] = []
    if s.get("wings"):
        wsp = dict(s["wings"])
        cfg["wings"] = add_wings(m, pal, B0 + t * (0.72 * Ht) + dorsal * (0.3 * D) + V(-0.3 * W, 0, 0), wsp.pop("kind"), "Body", seed, **wsp)
    _biped_anims(m, cfg)
    return m


def _biped_anims(m: Monster, cfg):
    hv = 1.0 - 0.45 * cfg.get("heavy", 0.0)
    dino = cfg["dino"]

    def arms(p, up_l, lo_l, up_r=None, lo_r=None):
        if cfg["arms"]:
            p["ArmL_Upper"], p["ArmL_Lower"] = up_l, lo_l
            p["ArmR_Upper"] = mir(up_l) if up_r is None else up_r
            p["ArmR_Lower"] = mir(lo_l) if lo_r is None else lo_r

    def idle(t):
        b = wave(t, 3.0)
        p = {"Body": (1.0 * b, 0, 0, 0, 0.03 * b, 0), "Head": (2 * wave(t, 3.0, -0.15), 7 * wave(t, 3.0, 0.1), 3 * wave(t, 3.0, 0.35))}
        if cfg["jaw"]:
            p["Jaw"] = (-3 - 3 * wave(t, 1.5, 0.1), 0, 0)
        arms(p, (3 * b, 0, -2 - 2 * b), (4 + 3 * b, 0, 0))
        _extras(p, cfg, t, 3.0, wing=(0, 0, -3 - 4 * b))
        return p

    def walk(t):
        T = 1.2
        sw = 26 * hv
        p = {"Body": (2 if dino else 0, 3 * wave(t, T, 0.5), 2.5 * wave(t, T, 0.25), 0, 0, 0), "Head": (2 * wave(t, T / 2, 0.4), -2 * wave(t, T, 0.5), -1.5 * wave(t, T, 0.25))}
        if cfg["jaw"]:
            p["Jaw"] = (-4, 0, 0)
        for side, ph in (("L", 0.0), ("R", 0.5)):
            p[f"Leg{side}_Upper"], p[f"Leg{side}_Lower"] = _leg2(t, T, ph, sw, 34)
        if cfg["knuckle"]:
            arms(p, (16 * wave(t, T, 0.5), 0, 0), (-6 - 8 * max(0, wave(t, T, 0.75)), 0, 0), up_r=(16 * wave(t, T, 0.0), 0, 0), lo_r=(-6 - 8 * max(0, wave(t, T, 0.25)), 0, 0))
        else:
            arms(p, (20 * wave(t, T, 0.5), 0, -3), (10 + 6 * wave(t, T, 0.5), 0, 0), up_r=(20 * wave(t, T, 0.0), 0, 3), lo_r=(10 + 6 * wave(t, T, 0.0), 0, 0))
        _extras(p, cfg, t, T, wing=(0, 4, 6), flap=3, flap_T=T / 2)
        return p

    def run(t):
        T = 0.6
        p = {"Body": (-9 + 2 * wave(t, T / 2), 4 * wave(t, T, 0.5), 3 * wave(t, T, 0.25), 0, 0.2 * hv * max(0.0, wave(t, T / 2, 0.3)), 0), "Head": (6, -3 * wave(t, T, 0.5), 0)}
        if cfg["jaw"]:
            p["Jaw"] = (-12 - 4 * wave(t, T, 0.2), 0, 0)
        for side, ph in (("L", 0.0), ("R", 0.5)):
            p[f"Leg{side}_Upper"], p[f"Leg{side}_Lower"] = _leg2(t, T, ph, 40 * hv, 50)
        if cfg["knuckle"]:
            arms(p, (26 * wave(t, T, 0.5), 0, 0), (-8 - 14 * max(0, wave(t, T, 0.75)), 0, 0), up_r=(26 * wave(t, T, 0.0), 0, 0), lo_r=(-8 - 14 * max(0, wave(t, T, 0.25)), 0, 0))
        else:
            arms(p, (34 * wave(t, T, 0.5), 0, -4), (48, 0, 0), up_r=(34 * wave(t, T, 0.0), 0, 4), lo_r=(48, 0, 0))
        _extras(p, cfg, t, T, amp=0.6, wing=(0, 14, 0), flap=22, tail_pitch=-6)
        return p

    def happy(t):
        cr = key(t, [(0, 0), (0.18, 1), (0.3, 0), (1.0, 0)])
        jump = key(t, [(0.2, 0), (0.45, 1, "out"), (0.64, 0, "in"), (1.0, 0)])
        land = key(t, [(0.6, 0), (0.7, 1), (0.9, 0)])
        tuck = 24 * cr + 26 * jump + 16 * land
        p = {"Body": (4 * cr - 4 * jump, 0, 0, 0, -0.14 * (cr + 0.7 * land) + 0.9 * hv * jump, 0), "Head": (10 * jump - 6 * cr, 0, 7 * jump * wave(t, 0.4))}
        if cfg["jaw"]:
            p["Jaw"] = (-4 - 16 * jump, 0, 0)
        for side in "LR":
            p[f"Leg{side}_Upper"], p[f"Leg{side}_Lower"] = (tuck, 0, 0), (-2 * tuck, 0, 0)
        if dino:
            arms(p, (20 * jump, 0, -20 * jump), (30 * jump, 0, 0))
        else:
            arms(p, (10 * cr, 0, -8 * cr - 150 * jump - 20 * land), (12 * cr + 14 * jump, 0, 0))
        _extras(p, cfg, t, 0.5, amp=1.3, wing=(0, 0, -6 - 30 * jump), tail_pitch=-18 * jump)
        return p

    m.anim("Idle", "Idle", 3.0, True, idle, step=6, note="Breathing, arms sway, head turns.")
    m.anim("Walk", "Walk", 1.2, True, walk, step=3, ground="stick", note="Left and right legs alternate; arms swing opposite (apes walk on their knuckles).")
    m.anim("Run", "Run", 0.6, True, run, step=2, note="Leaning forward, big strides, arms pumping.")
    m.anim("Happy", "Happy jump", 1.0, False, happy, step=2, note="Crouch, jump with both arms in the air (peak 0.45 s), land.")


# ======================================================================
# BIRD (and other winged two-legged critters: bats, pterosaurs)
# ======================================================================
def bird(s) -> Monster:
    m, pal, seed = _monster(s)
    w, h, l = s.get("W", 1.8), s.get("H", 1.8), s.get("L", 2.3)
    up = s.get("up", 40.0)
    leg, lr = s.get("leg", 0.9), s.get("lr", 0.2)
    fly = s.get("fly", False)
    a = math.radians(up)
    t, dorsal = V(0, math.sin(a), -math.cos(a)), V(0, math.cos(a), math.sin(a))
    fr = [0.0, 0.2, 0.45, 0.7, 0.9, 1.0]
    rf = s.get("shape", [0.4, 0.9, 1.0, 0.84, 0.62, 0.38])

    def spine(c):
        return Spine([c + t * ((f - 0.5) * l) for f in fr], [(w / 2 * r, h / 2 * r) for r in rf], n=8, roll=90, caps=(0.12 * l, 0.1 * l), up=tuple(dorsal))

    lo = spine(V(0, 0, 0)).mesh().bounds()[0]
    C = V(0, leg * 0.82 - lo[1], 0)
    S = spine(C)
    m.root_name = "Body"
    body = pal.paint(S.mesh(), s.get("body_color", "main"), seed + ".body")
    if s.get("belly_patch", True):
        body = _ventral(body, pal, dorsal, color=s.get("under", "belly"), cut=s.get("belly_cut", 0.3))
    body = _pattern(body, pal, s.get("pattern"), [-9, 9], 1.0, seed)
    m.part("Body", body, C)
    extra = _back(m, pal, S, S.mesh(), s.get("back"), seed, C, w, h, l, C[1])
    if len(extra):
        m.parts["Body"].mesh = m.parts["Body"].mesh + extra

    P0, P1 = C - t * (l / 2), C + t * (l / 2)
    hd = dict(s.get("head", {}))
    cfg = {"neck": False, "fly": fly, "wag": False, "heavy": s.get("heavy", 0.0)}
    neck = s.get("neck")
    if neck:
        ln, ang = neck
        nb = P1 - t * (0.16 * l) + dorsal * (0.1 * h)
        na = math.radians(ang)
        nd = V(0, math.sin(na), -math.cos(na))
        nt = nb + nd * ln
        nr = s.get("neck_r", 0.22 * w)
        N = Spine([nb - nd * 0.25, (nb + nt) / 2, nt], [nr * 1.25, nr, nr * 0.9], n=6, roll=90, caps=(0.15, 0.15))
        m.part("Neck", pal.paint(N.mesh(), s.get("neck_color", s.get("body_color", "main")), seed + ".neck"), nb, parent="Body")
        cfg["neck"] = True
        hp, hparent = nt, "Neck"
    else:
        hp = P1 - t * (0.12 * l) + dorsal * (0.12 * h) + V(0, s.get("head_up", 0.0), 0.28 * hd.get("d", 1.0) * math.sin(a) - s.get("head_fwd", 0.0))
        hparent = "Body"
    hn = add_head(m, pal, hp, hparent, seed, **hd)
    cfg["jaw"] = "jaw" in hn

    feet = s.get("feet", "bird")
    g = add_legs(m, pal, "", (-0.26 * w, leg, s.get("leg_z", 0.0)), lr, feet, "Body", seed, color=s.get("leg_color", "main"), foot_color=s.get("foot_color", "trim"), thigh=s.get("thigh", 1.9), bend=0.02)
    m.ground_parts = [] if fly else g

    cfg["wings"] = []
    if s.get("wings", {}) is not None:
        wsp = dict(s.get("wings", {}))
        kind = wsp.pop("kind", "stub")
        root = C + t * (wsp.pop("at", 0.2) * l) + dorsal * (0.22 * h) + V(-0.44 * w, 0, 0)
        if kind == "stub":
            wsp.setdefault("span", 0.8 * h)
            wsp.setdefault("color", s.get("body_color", "main"))
        cfg["wings"] = add_wings(m, pal, root, kind, "Body", seed, **wsp)

    cfg["tail"] = []
    tl = s.get("tail", {"kind": "fan"})
    if tl:
        tl = dict(tl)
        kind, k = tl.get("kind", "fan"), tl.get("size", 1.0)
        base = P0 + t * (0.1 * l) + dorsal * (0.12 * h)
        tips = {"fan": [(-0.55, 0.9), (-0.25, 1.15), (0.0, 1.25), (0.25, 1.15), (0.55, 0.9)], "long": [(-0.3, 1.5), (-0.12, 2.3), (0.0, 2.6), (0.12, 2.3), (0.3, 1.5)],
                "peacock": [(-1.5, 0.9), (-0.95, 1.7), (-0.35, 2.1), (0.35, 2.1), (0.95, 1.7), (1.5, 0.9)], "short": [(-0.4, 0.55), (0.0, 0.75), (0.4, 0.55)]}[kind]
        poly = [base + V(0.22 * w, 0, 0)]
        pts = [base + V(x * k * w * 0.6, 0, z * k * 0.62 * l * 0.6) for x, z in tips]
        for i, q in enumerate(pts):
            poly.append(q)
            if i < len(pts) - 1:
                mid = (q + pts[i + 1]) / 2
                poly.append(mid + (base - mid) * 0.2)
        poly.append(base + V(-0.22 * w, 0, 0))
        tm = wedge_plate(poly[::-1], 0.26 * h * min(k, 1.2), 0.08 * h, root=len(poly) - 1)
        tm = tm.rot("x", -tl.get("up", 25.0 + up * 0.3), origin=base)
        tmesh = pal.paint(tm, tl.get("color", "accent"), seed + ".tail", jitter=0.6)
        if kind == "peacock":
            eyes_ = Mesh.join([gem(q * 0.86 + base * 0.14 + V(0, 0.14 * h, 0), (0.42 * k, 0.3 * k, 0.14), n=6, axis=(0, 1, 0), table=0.6) for q in pts]).rot("x", -tl.get("up", 25.0 + up * 0.3), origin=base)
            m.part("Tail1", tmesh, base, parent="Body")
            m.part("TailGlow", pal.glowing(eyes_, seed + ".teye"), base, parent="Tail1", glow=True)
        else:
            m.part("Tail1", tmesh, base, parent="Body")
        cfg["tail"] = ["Tail1"]
    _bird_anims(m, cfg)
    return m


def _bird_anims(m: Monster, cfg):
    fly = cfg["fly"]

    def head(p, rx, ry, rz):
        if cfg["neck"]:
            p["Neck"] = (rx * 0.6, ry * 0.4, 0)
            p["Head"] = (rx * 0.5, ry * 0.6, rz)
        else:
            p["Head"] = (rx, ry, rz)

    def wings(p, rx, ry, rz):
        for nm in cfg["wings"]:
            if nm.endswith("L"):
                p[nm], p[nm[:-1] + "R"] = (rx, ry, rz), mir((rx, ry, rz))

    def tail(p, rx, ry=0.0):
        for nm in cfg["tail"]:
            p[nm] = (rx, ry, 0)

    def legs(p, t, T, sw, lift, dangle=None):
        for side, ph in (("L", 0.0), ("R", 0.5)):
            if dangle is not None:
                p[f"Leg{side}_Upper"], p[f"Leg{side}_Lower"] = (dangle + 6 * wave(t, T, ph), 0, 0), (-dangle * 1.4, 0, 0)
            else:
                p[f"Leg{side}_Upper"], p[f"Leg{side}_Lower"] = _leg2(t, T, ph, sw, lift)

    def idle(t):
        b = wave(t, 3.0)
        if fly:
            p = {"Body": (2 * b, 0, 0, 0, 0.16 * wave(t, 1.5), 0)}
            wings(p, 0, 0, 8 - 36 * wave(t, 0.5))
            legs(p, t, 1.5, 0, 0, dangle=22)
        else:
            p = {"Body": (1.0 * b, 0, 0, 0, 0.02 * b, 0)}
            wings(p, 0, 0, 2 * b)
            legs(p, t, 3.0, 0, 0)
        head(p, 3 * wave(t, 1.5, 0.2), 12 * wave(t, 3.0, 0.1), 7 * wave(t, 1.5, 0.4))
        if cfg["jaw"]:
            p["Jaw"] = (-5 - 5 * wave(t, 0.75, 0.1), 0, 0)
        tail(p, 5 * wave(t, 1.5, 0.3), 4 * wave(t, 3.0))
        return p

    def walk(t):
        T = 1.2
        if fly:
            p = {"Body": (-10, 3 * wave(t, T), 4 * wave(t, T, 0.25), 0, 0.12 * wave(t, T / 3), 0)}
            wings(p, 0, 6, 6 - 38 * wave(t, T / 3))
            legs(p, t, T, 0, 0, dangle=30)
            head(p, 8, -3 * wave(t, T), 0)
        else:
            p = {"Body": (0, 2 * wave(t, T, 0.5), 5 * wave(t, T, 0.25), 0, 0, 0)}
            wings(p, 0, 0, 3 * wave(t, T / 2))
            legs(p, t, T, 26, 36)
            head(p, 7 * wave(t, T / 2, 0.1), -2 * wave(t, T, 0.5), -3 * wave(t, T, 0.25))
        if cfg["jaw"]:
            p["Jaw"] = (-4, 0, 0)
        tail(p, 4 * wave(t, T / 2, 0.3), -4 * wave(t, T, 0.5))
        return p

    def run(t):
        T = 0.6
        if fly:
            p = {"Body": (-20, 4 * wave(t, T), 6 * wave(t, T, 0.25), 0, 0.1 * wave(t, T / 2), 0)}
            wings(p, 0, 12, 4 - 42 * wave(t, T / 2))
            legs(p, t, T, 0, 0, dangle=40)
            head(p, 16, 0, 0)
        else:
            p = {"Body": (-10, 3 * wave(t, T, 0.5), 6 * wave(t, T, 0.25), 0, 0.14 * max(0.0, wave(t, T / 2, 0.3)), 0)}
            wings(p, 0, 10, -26 - 20 * wave(t, T / 2, 0.1))
            legs(p, t, T, 40, 50)
            head(p, 10 + 3 * wave(t, T / 2), 0, 0)
        if cfg["jaw"]:
            p["Jaw"] = (-12 - 4 * wave(t, T), 0, 0)
        tail(p, -8 + 4 * wave(t, T / 2), 0)
        return p

    def happy(t):
        cr = key(t, [(0, 0), (0.18, 1), (0.3, 0), (1.0, 0)])
        jump = key(t, [(0.2, 0), (0.45, 1, "out"), (0.64, 0, "in"), (1.0, 0)])
        land = key(t, [(0.6, 0), (0.7, 1), (0.9, 0)])
        flap = wave(t, 0.2) * key(t, [(0.15, 0), (0.25, 1), (0.7, 1), (0.9, 0)])
        if fly:
            spin = key(t, [(0.1, 0), (0.8, 360), (1.0, 360)])
            p = {"Body": (0, spin, 0, 0, 0.5 * jump, 0)}
            wings(p, 0, 0, -10 - 36 * wave(t, 0.25))
            legs(p, t, 0.5, 0, 0, dangle=30)
        else:
            tuck = 24 * cr + 26 * jump + 16 * land
            p = {"Body": (4 * cr - 6 * jump, 0, 0, 0, -0.12 * (cr + 0.7 * land) + 0.8 * jump, 0)}
            wings(p, 0, 0, -30 * key(t, [(0.15, 0), (0.3, 1), (0.7, 1), (0.9, 0)]) - 30 * flap)
            for side in "LR":
                p[f"Leg{side}_Upper"], p[f"Leg{side}_Lower"] = (tuck, 0, 0), (-2 * tuck, 0, 0)
        head(p, 10 * jump - 5 * cr, 0, 8 * jump * wave(t, 0.4))
        if cfg["jaw"]:
            p["Jaw"] = (-5 - 20 * jump, 0, 0)
        tail(p, -16 * jump, 0)
        return p

    g = "none" if fly else "clamp"
    m.anim("Idle", "Idle", 3.0, True, idle, step=6 if not fly else 3, ground=g, note="Head tilts like a bird, beak chirps, tail flicks (flyers hover and flap).")
    m.anim("Walk", "Walk" if not fly else "Fly", 1.2, True, walk, step=3 if not fly else 2, ground="none" if fly else "stick", note="Waddle with alternating legs and a pecking head bob (flyers glide forward).")
    m.anim("Run", "Run" if not fly else "Fast fly", 0.6, True, run, step=2, ground=g, note="Leaning forward with half-open flapping wings.")
    m.anim("Happy", "Happy jump", 1.0, False, happy, step=2, ground=g, note="Hop with flapping wings (flyers spin once in the air).")


# ======================================================================
# FISH (fish, sharks, whales, rays - everything that floats and swims)
# ======================================================================
FISH_SHAPES = {
    "fish": [0.36, 0.82, 1.0, 0.96, 0.72, 0.44, 0.22], "whale": [0.62, 0.96, 1.0, 0.92, 0.68, 0.42, 0.2],
    "shark": [0.26, 0.72, 1.0, 0.94, 0.72, 0.44, 0.2], "puffer": [0.5, 0.92, 1.0, 1.0, 0.86, 0.5, 0.24],
    "long": [0.3, 0.7, 0.9, 1.0, 0.9, 0.62, 0.3],
}


def fish(s) -> Monster:
    from creature import eye_pair

    m, pal, seed = _monster(s)
    if "hover" not in s:
        m.hover = 0.9 * m.scale
    L, W, H = s.get("L", 3.2), s.get("W", 1.5), s.get("H", 2.0)
    rf = FISH_SHAPES[s.get("shape", "fish")]
    yc = H
    zf = [-0.5, -0.38, -0.2, 0.0, 0.2]
    S = Spine([(0, yc, z * L) for z in zf], [(W / 2 * r, H / 2 * r) for r in rf[:5]], n=8, roll=90, caps=(0.1 * L, 0.05 * L))
    m.root_name = "Body"
    pivot = V(0, yc, -0.1 * L)
    body = pal.paint(S.mesh(), s.get("body_color", "main"), seed + ".body", under=s.get("under", "belly"))
    body = _pattern(body, pal, s.get("pattern"), zf, L, seed)
    parts = [body]
    surface = S.mesh()
    horiz = s.get("fluke", "v") == "h"
    cfg = {"horiz": horiz, "jaw": False, "head": False, "tail": [], "wings": [], "trunk": []}

    # mouth
    mouth = s.get("mouth", "lips")
    nose = V(0, yc - 0.06 * H, -0.5 * L - 0.08 * L)
    if mouth == "lips":
        lp = hull_sym([nose + V(0.22 * W, 0.02 * H, 0.1 * L), nose + V(0.2 * W, -0.16 * H, 0.1 * L), nose + V(0.0, 0.1 * H, 0.08 * L), nose + V(0.0, -0.22 * H, 0.1 * L), nose + V(0.14 * W, -0.05 * H, -0.03 * L), nose + V(0, -0.06 * H, -0.05 * L)])
        parts.append(pal.paint(lp, s.get("lip_color", "accent"), seed + ".lips").weight(0.5))
    elif mouth == "jaw":
        jw, jl = s.get("jaw_w", 0.42) * W, s.get("jaw_l", 0.34) * L
        jy = yc - 0.2 * H
        z0 = -0.5 * L - 0.02 * L
        jm = hull_sym([(jw, jy, z0 + jl), (jw * 1.02, jy - 0.24 * H, z0 + jl * 1.02), (jw * 0.7, jy, z0 - 0.02 * L), (jw * 0.62, jy - 0.14 * H, z0), (0, jy - 0.34 * H, z0 + jl * 0.7), (0, jy, z0 - 0.06 * L), (0, jy - 0.16 * H, z0 - 0.04 * L)])
        jmesh = pal.paint(jm, s.get("jaw_color", "belly"), seed + ".jaw")
        nt = s.get("teeth", 0)
        if nt:
            te = Mesh.join([spike((-jw * (0.66 + 0.3 * i / nt), jy - 0.02 * H, z0 + (0.06 + 0.8 * i / nt) * jl), (-jw * (0.66 + 0.3 * i / nt), jy + 0.2 * H, z0 + (0.06 + 0.8 * i / nt) * jl), 0.07 * W, n=4, roll=45) for i in range(nt)])
            jmesh = jmesh + both(te).paint((1, 1, 1)).weight(0.45)
            ut = Mesh.join([spike((-jw * (0.7 + 0.3 * i / nt), jy + 0.06 * H, z0 + (0.1 + 0.8 * i / nt) * jl), (-jw * (0.7 + 0.3 * i / nt), jy - 0.16 * H, z0 + (0.1 + 0.8 * i / nt) * jl), 0.07 * W, n=4, roll=45) for i in range(nt)])
            parts.append(both(ut).paint((1, 1, 1)).weight(0.45))
        cfg["jaw"] = True
    # eyes (unless a separate head is used)
    hd = s.get("head")
    eyes_glow = None
    if hd is None:
        e = dict(s.get("eyes", {}))
        e.setdefault("mode", "side")
        e.setdefault("ez", -0.6)
        e.setdefault("ey", 0.22)
        e.setdefault("ew", 0.5)
        e.setdefault("eh", 0.5)
        c0 = V(0, yc, 0)
        hm, gm = eye_pair(surface.move(-c0), pal, H / 2, H / 2, L / 2, **e)
        parts.append(hm.move(c0))
        eyes_glow = gm.move(c0)
    # dorsal fin and other things on the body
    dk = s.get("dorsal", "tri")
    top = S.surf(0.5, 90)[0]
    if dk == "tri":
        k = s.get("dorsal_k", 1.0)
        dfm = wedge_plate([top + V(0, -0.1 * H, -0.2 * L), top + V(0, 0.55 * H * k, 0.1 * L), top + V(0, 0.2 * H * k, 0.2 * L), top + V(0, -0.1 * H, 0.16 * L)], 0.3 * W, 0.1 * W, root=0)
        parts.append(pal.paint(dfm, s.get("fin_color", "accent"), seed + ".dorsal", jitter=0.6))
    elif dk == "sail":
        k = s.get("dorsal_k", 1.0)
        pts = [top + V(0, -0.1 * H, -0.3 * L)] + [top + V(0, (0.5 - 0.1 * i) * H * k * (1.0 if i % 2 == 0 else 0.72), (-0.24 + 0.1 * i) * L) for i in range(6)] + [top + V(0, -0.1 * H, 0.3 * L)]
        parts.append(pal.paint(wedge_plate(pts, 0.26 * W, 0.1 * W, root=0), s.get("fin_color", "accent"), seed + ".dorsal", jitter=0.6))
    elif dk == "spikes":
        parts.append(pal.paint(S.spikes([0.3, 0.5, 0.7, 0.88], [0.5, 0.6, 0.5, 0.36], lean=0.5, thin=0.3, long=0.6), s.get("fin_color", "accent"), seed + ".dsp"))
    if s.get("spikes"):  # pufferfish
        r = rnd(seed + ".puff")
        sp = []
        for j in range(s["spikes"]):
            hit = S.surf(0.2 + 0.7 * r.random(), 360 * r.random())
            if hit is not None:
                sp.append(spike(hit[0] - hit[1] * 0.08, hit[0] + hit[1] * 0.42, 0.15, n=4, roll=45))
        parts.append(pal.paint(Mesh.join(sp), s.get("spike_color", "trim"), seed + ".puffs").weight(0.6))
    if s.get("sword"):
        k = s["sword"]
        parts.append(pal.paint(tube([(0, yc + 0.02 * H, -0.5 * L + 0.02 * L), (0, yc + 0.03 * H, -0.5 * L - 0.5 * L * k), (0, yc + 0.03 * H, -0.5 * L - 1.0 * L * k)], [0.16 * W, 0.09 * W, 0.02], n=4, roll=45, caps=(0.05, 0.05)), s.get("sword_color", "trim"), seed + ".sword"))
    if s.get("horn"):
        k, glowing = s["horn"]
        hb = S.surf(0.14, 90)[0]
        from kit import horn as horn_tube
        hm_ = horn_tube(hb - V(0, 0.1, 0), hb + V(0, 0.5 * H * k, -0.4 * L * k), hb + V(0, 0.85 * H * k, -0.95 * L * k), 0.16 * W, n=6, k=6)
        if glowing:
            m._late = getattr(m, "_late", []) + [("HornGlow", pal.glowing(hm_, seed + ".horn"), pivot, "Body")]
        else:
            parts.append(pal.paint(hm_, "trim", seed + ".horn"))
    if s.get("whiskers"):
        wk = Mesh.join([tube([nose + V(-0.16 * W, -0.05 * H, 0.08 * L), nose + V(-0.5 * W, -0.25 * H - dy * H, 0.02 * L), nose + V(-0.8 * W, -0.42 * H - dy * H, 0.2 * L)], [0.045 * W, 0.035 * W, 0.015], n=4, caps=(0.02, 0.03)) for dy in (0.0, 0.16)])
        parts.append(both(wk).paint(pal.dark).weight(0.4))
    if s.get("lure"):
        lb = S.surf(0.16, 90)[0]
        st = tube([lb - V(0, 0.1, 0), lb + V(0, 0.55 * H, -0.1 * L), lb + V(0, 0.75 * H, -0.42 * L)], [0.06 * W, 0.045 * W, 0.035 * W], n=4, caps=(0.02, 0.02))
        parts.append(pal.paint(st, "main", seed + ".lure").weight(0.5))
        orb = crystal(lb + V(0, 0.4 * H, -0.5 * L), lb + V(0, 0.82 * H, -0.42 * L), 0.14 * H, n=6, waist=0.5)
        m._late = getattr(m, "_late", []) + [("LureGlow", pal.glowing(orb, seed + ".orb"), pivot, "Body")]
    extra = _back(m, pal, S, S.mesh(), None, seed, pivot, W, H, L, yc)
    m.part("Body", Mesh.join(parts), pivot)
    bk = _back(m, pal, S, S.mesh(), s.get("back"), seed, pivot, W, H, L, yc)
    if len(bk):
        m.parts["Body"].mesh = m.parts["Body"].mesh + bk
    for nm, me, pv, par in getattr(m, "_late", []):
        m.part(nm, me, pv, parent=par, glow=True)
    if eyes_glow is not None and len(eyes_glow):
        m.part("Eyes", eyes_glow, pivot, parent="Body", glow=True)
    if cfg["jaw"]:
        m.part("Jaw", jmesh, V(0, jy, z0 + jl), parent="Body")
    if hd is not None:
        hn = add_head(m, pal, V(0, yc + s.get("head_up", 0.1 * H), -0.5 * L + 0.2 * L - s.get("head_fwd", 0.0)), "Body", seed, **hd)
        cfg["head"] = True
        cfg["jaw"] = cfg["jaw"] or "jaw" in hn

    # tail: one bending segment + fin
    tb = V(0, yc, 0.18 * L)
    te_ = V(0, yc, 0.5 * L)
    T1 = tube([tb, (tb + te_) / 2, te_], [(W / 2 * rf[4], H / 2 * rf[4]), (W / 2 * rf[5], H / 2 * rf[5]), (W / 2 * rf[6], H / 2 * rf[6])], n=8, roll=90, caps=(0.06 * L, 0.05 * L))
    m.part("Tail1", pal.paint(T1, s.get("body_color", "main"), seed + ".t1", under=s.get("under", "belly")), tb, parent="Body")
    k = s.get("tail_k", 1.0)
    if horiz:
        poly = [te_ - V(0, 0, 0.06 * L), te_ + V(0.62 * W * k, 0, 0.3 * L * k), te_ + V(0.5 * W * k, 0, 0.44 * L * k), te_ + V(0, 0, 0.26 * L * k), te_ + V(-0.5 * W * k, 0, 0.44 * L * k), te_ + V(-0.62 * W * k, 0, 0.3 * L * k)]
        tfm = wedge_plate(poly, 0.3 * H * rf[6] * 2.2, 0.08 * H, root=0)
    else:
        poly = [te_ - V(0, 0, 0.06 * L), te_ + V(0, 0.5 * H * k, 0.32 * L * k), te_ + V(0, 0.34 * H * k, 0.42 * L * k), te_ + V(0, 0, 0.24 * L * k), te_ + V(0, -0.34 * H * k, 0.42 * L * k), te_ + V(0, -0.5 * H * k, 0.32 * L * k)]
        tfm = wedge_plate(poly, 0.3 * W * rf[6] * 2.2, 0.08 * W, root=0)
    m.part("TailFin", pal.paint(tfm, s.get("fin_color", "accent"), seed + ".tf", jitter=0.6), te_, parent="Tail1")
    # side fins
    fk = s.get("fin_k", 1.0)
    if fk:
        root = V(-W / 2 * 0.86, yc - 0.18 * H, s.get("fin_z", -0.12) * L)
        fm = wing_mesh("fin", root, 0.5 * W * fk + 0.25, pal, seed, color=s.get("fin_color", "accent")).rot("z", s.get("fin_drop", 30.0), origin=root)
        m.sym("Fin{}", fm, root, parent="Body")
        cfg["fins"] = True
    else:
        cfg["fins"] = False
    _fish_anims(m, cfg)
    return m


def _fish_anims(m: Monster, cfg):
    hz = cfg["horiz"]

    def swim(p, t, T, amp, fin):
        if hz:
            p["Tail1"], p["TailFin"] = (amp * wave(t, T, -0.1), 0, 0), (1.5 * amp * wave(t, T, -0.3), 0, 0)
        else:
            p["Tail1"], p["TailFin"] = (0, amp * wave(t, T, -0.1), 0), (0, 1.5 * amp * wave(t, T, -0.3), 0)
        if cfg["fins"]:
            f = (5 * wave(t, T, 0.2), 0.5 * fin * wave(t, T, 0.3), -fin * wave(t, T))
            p["FinL"], p["FinR"] = f, mir(f)
        if cfg["jaw"] and "Jaw" in m.parts:
            p["Jaw"] = (-6 - 5 * wave(t, T if T > 1 else T * 2, 0.2), 0, 0)
        if cfg["head"]:
            p["Head"] = (2 * wave(t, T, 0.3), 5 * wave(t, T, 0.1), 0)

    def idle(t):
        p = {"Body": (1.5 * wave(t, 3.0), 2 * wave(t, 3.0, 0.3), 2 * wave(t, 3.0, 0.15), 0, 0.14 * wave(t, 3.0), 0)}
        swim(p, t, 1.5, 9, 14)
        return p

    def walk(t):
        T = 1.2
        p = {"Body": ((3 * wave(t, T / 2, 0.15), 0, 2 * wave(t, T, 0.4), 0, 0.1 * wave(t, T / 2), 0) if hz else (-2, 4 * wave(t, T / 2, 0.15), 3 * wave(t, T / 2, 0.4), 0, 0.08 * wave(t, T / 2), 0))}
        swim(p, t, T / 2, 16, 20)
        return p

    def run(t):
        T = 0.6
        p = {"Body": ((-6 + 5 * wave(t, T / 2, 0.15), 0, 0, 0, 0.1 * wave(t, T / 2), 0) if hz else (-7, 6 * wave(t, T / 2, 0.15), 4 * wave(t, T / 2, 0.4), 0, 0.06 * wave(t, T / 2), 0))}
        swim(p, t, T / 2, 24, 12)
        if cfg["fins"]:
            f = (-16, 26, -6 * wave(t, T / 2))
            p["FinL"], p["FinR"] = f, mir(f)
        return p

    def happy(t):
        flip = key(t, [(0.12, 0), (0.78, -360), (1.0, -360)])
        jump = key(t, [(0.05, 0), (0.42, 1, "out"), (0.8, 0, "in"), (1.0, 0)])
        p = {"Body": (flip, 0, 0, 0, 0.9 * jump, 0)}
        swim(p, t, 0.25, 22, 24)
        if cfg["jaw"] and "Jaw" in m.parts:
            p["Jaw"] = (-8 - 18 * jump, 0, 0)
        return p

    m.anim("Idle", "Idle (floating)", 3.0, True, idle, step=6, ground="none", note="Bobs in place, tail and fins sway.")
    m.anim("Walk", "Swim", 1.2, True, walk, step=3, ground="none", note="Tail wave travels from Tail1 to TailFin, side fins paddle.")
    m.anim("Run", "Fast swim", 0.6, True, run, step=2, ground="none", note="Fast tail beat, fins swept back.")
    m.anim("Happy", "Happy flip", 1.0, False, happy, step=2, ground="none", note="Jumps up and does one full forward flip.")


# ======================================================================
# SERPENT (snakes, eels, long dragons, caterpillars, snails, seahorses)
# ======================================================================
def serpent(s) -> Monster:
    m, pal, seed = _monster(s)
    r, seg = s.get("r", 0.55), s.get("seg", 1.0)
    nt, nn = s.get("tail_segs", 4), s.get("raise", 2)
    amp = s.get("amp", 0.55)
    swim = s.get("swim", False)
    if swim and "hover" not in s:
        m.hover = 1.2 * m.scale
    m.root_name = "Body"
    col, under = s.get("body_color", "main"), s.get("under", "belly")
    band = s.get("bands")  # colour of every second segment
    pitches = s.get("neck_pitch", [38, 68, 82, 86][:nn] if not swim else [8, 14, 18, 20][:nn])

    def seg_mesh(a, b, ra, rb, idx, name):
        S = Spine([a, (a + b) / 2, b], [ra, (ra + rb) / 2 * 1.06, rb], n=6, roll=90, caps=(0.4 * ra, 0.4 * rb))
        c = band if (band and idx % 2 == 1) else col
        me = pal.paint(S.mesh(), c, f"{seed}.{name}", under=under)
        sd = s.get("saddle")
        if sd and idx % 2 == 0:
            me = paint_faces(me, pal.get(sd), lambda cc, n: n[1] > 0.55)
        if s.get("fins"):
            me = me + pal.paint(S.spikes([0.5], [s["fins"] * (ra + rb) * 0.8], lean=0.5 if name.startswith("T") else -0.3, thin=0.26, long=0.7), s.get("fin_color", "accent"), f"{seed}.{name}f")
        if s.get("legs_nub"):
            lg = spike(V(-0.8 * ra, (a[1] + b[1]) / 2 - 0.3 * ra, (a[2] + b[2]) / 2), V(-1.5 * ra, (a[1] + b[1]) / 2 - 1.0 * ra, (a[2] + b[2]) / 2), 0.2 * ra, n=4)
            me = me + pal.paint(both(lg), s.get("leg_color", "accent"), f"{seed}.{name}l").weight(0.5)
        return me

    def rad(u):  # u = 0 at the head end ... 1 at the tail tip
        return r * (0.82 + 0.3 * math.sin(math.pi * min(u * 1.6, 1.0))) * (1.0 - 0.72 * max(0.0, (u - 0.45) / 0.55) ** 1.2)

    total = nn + 1 + nt
    y0 = r * 1.05
    # root segment lies on the ground, centred on the origin
    J1, J0 = V(0, y0, -seg / 2), V(0, y0, seg / 2)
    u_body = nn / total
    m.part("Body", seg_mesh(J0, J1, rad(u_body + 0.5 / total), rad(u_body - 0.5 / total), 0, "B"), V(0, y0, 0))
    if s.get("shell"):  # snail shell on the root segment
        k = s["shell"].get("k", 1.0)
        c = V(0, y0 + r * 1.5 * k, 0.15 * seg)
        sh = hull_sym([c + V(0.55 * r * k, sy * r * k * 1.7, sz * r * k * 1.7) for sy, sz in ((1, 0), (0.7, 0.7), (0, 1), (-0.7, 0.7), (-0.9, 0), (-0.6, -0.75), (0, -1), (0.72, -0.7))] + [c + V(0.95 * r * k, 0.1 * r, 0.1 * r), c + V(0.0, 0.2 * r, 0.1 * r)])
        swirl = both(gem(c + V(-0.93 * r * k, 0.1 * r, 0.1 * r), (1.5 * r * k, 1.5 * r * k, 0.3 * r), n=6, axis=(-1, 0, 0), table=0.55, roll=30))
        shm = pal.paint(sh, s["shell"].get("color", "accent"), seed + ".shell") + pal.paint(swirl, s["shell"].get("color2", "trim"), seed + ".swirl").weight(0.4)
        if s["shell"].get("glow"):
            gl = crystal_cluster(c + V(0, 1.2 * r * k, 0.2 * r), [((0, 1, 0.2), 0.9 * r * k, 0.24 * r * k), ((0.5, 1, -0.4), 0.6 * r * k, 0.18 * r * k), ((-0.5, 1, 0.5), 0.6 * r * k, 0.18 * r * k)])
            m.part("BackGlow", pal.glowing(gl, seed + ".shg"), V(0, y0, 0), parent="Body", glow=True)
        m.parts["Body"].mesh = m.parts["Body"].mesh + shm
    # neck: rises (or just reaches forward when swimming)
    p, prev = J1, "Body"
    cfg = {"neck": [], "tail": [], "wings": [], "trunk": [], "swim": swim}
    for i in range(nn):
        a_ = math.radians(pitches[min(i, len(pitches) - 1)])
        q = p + V(0, math.sin(a_), -math.cos(a_)) * seg
        u = (nn - i - 1) / total
        me = seg_mesh(p, q, rad(u + 0.5 / total), rad(max(u - 0.5 / total, 0.0)), i + 1, f"N{i}")
        if s.get("hood") and i >= nn - 2 and nn >= 2:  # cobra hood on the two top neck segments
            k = s["hood"] * (1.0 if i == nn - 1 else 0.75)
            mid = (p + q) / 2
            hdm = hull_sym([mid + V(2.5 * r * k, 0.25 * seg, 0.2 * r), mid + V(2.2 * r * k, -0.5 * seg, 0.25 * r), mid + V(1.3 * r * k, 0.8 * seg, 0.2 * r), mid + V(0.2 * r, 0.95 * seg, 0.2 * r), mid + V(0.2 * r, -0.75 * seg, 0.25 * r),
                            mid + V(2.3 * r * k, 0.2 * seg, 0.55 * r), mid + V(0.0, 0.1 * seg, 0.8 * r), mid + V(1.2 * r * k, -0.55 * seg, 0.6 * r)])
            hm_ = pal.paint(hdm, s.get("hood_color", col), f"{seed}.hood{i}")
            me = me + paint_faces(hm_, pal.get(s.get("hood_front", "belly")), lambda cc, nn_: nn_[2] < -0.35)
            if i == nn - 1:
                mark = both(gem(mid + V(-1.35 * r * k, 0.1 * seg, 0.12 * r), (1.0 * r, 0.9 * r, 0.3 * r), n=6, axis=norm(V(-0.1, 0, -1)), table=0.6))
                m._late = getattr(m, "_late", []) + [("HoodGlow", pal.glowing(mark, seed + ".hoodg"), p, f"Neck{i + 1}")]
        nm = f"Neck{i + 1}"
        m.part(nm, me, p, parent=prev)
        cfg["neck"].append(nm)
        prev, p = nm, q
    for nm_, me_, pv_, par_ in getattr(m, "_late", []):
        m.part(nm_, me_, pv_, parent=par_, glow=True)
    hd = dict(s.get("head", {}))
    hd.setdefault("taper", 0.66)
    hn = add_head(m, pal, p + V(0, s.get("head_up", -0.1 * r), 0.25 * hd.get("d", 1.0)), prev, seed, **hd)
    cfg["jaw"] = "jaw" in hn
    if s.get("wings"):
        wsp = dict(s["wings"])
        par = cfg["neck"][0] if cfg["neck"] else "Body"
        wr = m.parts[par].pivot + V(-0.7 * r, 0.6 * r, -0.2 * seg)
        cfg["wings"] = add_wings(m, pal, wr, wsp.pop("kind"), par, seed, **wsp)
    # tail: S-curve on the ground
    p, prev = J0, "Body"
    for i in range(nt):
        z1 = (i + 1) * seg
        q = V(amp * math.sin(z1 * 1.1 / max(seg, 0.01) * 0.9), y0 if not s.get("tail_up") else y0 + s["tail_up"] * (i + 1) ** 1.5 * 0.12, seg / 2 + z1 * (0.94 if amp else 1.0))
        u = (nn + 1 + i) / total
        ra, rb = rad(u - 0.5 / total), rad(min(u + 0.5 / total, 1.0))
        q[1] = max(rb * 1.05, q[1] if s.get("tail_up") else rb * 1.05) if not swim else y0
        me = seg_mesh(p, q, ra, rb, i + 1, f"T{i}")
        nm = f"Tail{i + 1}"
        dr = norm(q - p)
        if i == nt - 1:
            tip = s.get("tip")
            if tip == "rattle":
                rt = Mesh.join([gem(q + dr * (0.2 + 0.32 * j) * r, (0.62 * r * (1 - 0.18 * j), 0.62 * r * (1 - 0.18 * j), 0.36 * r), n=6, axis=dr, table=0.6) for j in range(3)])
                me = me + pal.paint(rt, "trim", seed + ".rattle")
            elif tip == "fin":
                fn = wedge_plate([q - dr * 0.2 * r, q + V(0, 0.9 * r, 0) + dr * 0.9 * r, q + dr * 0.6 * r, q + V(0, -0.5 * r, 0) + dr * 0.9 * r], 0.3 * r, 0.1 * r, root=0)
                me = me + pal.paint(fn, s.get("fin_color", "accent"), seed + ".tfin", jitter=0.6)
            elif tip == "blade":
                bl = hull_sym([q - dr * 0.3 * r, q + V(0.7 * r, 0, 0) + dr * 0.5 * r, q + dr * 1.6 * r, q + V(0, 0.3 * r, 0) + dr * 0.5 * r, q + V(0, -0.25 * r, 0) + dr * 0.5 * r])
                me = me + pal.paint(bl, "trim", seed + ".tblade")
        m.part(nm, me, p, parent=prev)
        cfg["tail"].append(nm)
        if i == nt - 1 and s.get("tip") in ("flame", "gem"):
            if s["tip"] == "flame":
                fl = Mesh.join([crystal(q - dr * 0.2 * r, q + norm(dr + V(dx, dy, 0)) * ln * r, rr * r, n=5, waist=0.3, roll=20 * j) for j, (dx, dy, ln, rr) in enumerate(((0, 0.6, 1.9, 0.5), (0.5, 0.3, 1.3, 0.36), (-0.5, 0.3, 1.3, 0.36)))])
            else:
                fl = crystal(q - dr * 0.3 * r, q + dr * 1.5 * r, 0.55 * r, n=6, waist=0.45)
            m.part("TailGlow", pal.glowing(fl, seed + ".tipg"), p, parent=nm, glow=True)
        prev, p = nm, q
    if s.get("back"):
        bk = s["back"]
        if bk.get("kind") == "stars":
            rr_ = rnd(seed + ".sstar")
            gs = []
            for nm in ["Body"] + cfg["tail"][:-1]:
                pm = m.parts[nm].mesh
                lo_, hi_ = pm.bounds()
                hit = ray_hit(pm, V((lo_[0] + hi_[0]) / 2 + (rr_.random() - 0.5) * 0.4 * r, 50, (lo_[2] + hi_[2]) / 2), V(0, -1, 0))
                if hit is not None:
                    gs.append((nm, gem(hit[0] + V(0, 0.03, 0), (0.42 * r, 0.42 * r, 0.16 * r), n=4, axis=(0, 1, 0), table=0.4, roll=45)))
            for j, (nm, g_) in enumerate(gs):
                m.part(f"Star{j + 1}", pal.glowing(g_, f"{seed}.st{j}"), m.parts[nm].pivot, parent=nm, glow=True)
    _serpent_anims(m, cfg)
    return m


def _serpent_anims(m: Monster, cfg):
    neck, tail = cfg["neck"], cfg["tail"]
    swim = cfg["swim"]

    def base(p, t, T, amp, neck_amp, lift=0.0):
        for i, nm in enumerate(tail):
            p[nm] = (0, amp * (0.7 + 0.12 * i) * wave(t, T, -0.17 * (i + 1)), 0)
        for i, nm in enumerate(neck):
            p[nm] = (lift, -neck_amp * wave(t, T, 0.12 * i), 0)
        _extras(p, {"wings": cfg["wings"]}, t, T, wing=(0, 0, -4), flap=8 if cfg["wings"] else 0)

    def idle(t):
        p = {"Body": (0, 2 * wave(t, 3.0), 0, 0, 0.1 * wave(t, 3.0) if swim else 0, 0), "Head": (3 * wave(t, 1.5, 0.2), 8 * wave(t, 3.0, 0.2), 4 * wave(t, 3.0, 0.45))}
        base(p, t, 3.0, 5, 4)
        if tail:
            p[tail[-1]] = (0, 14 * wave(t, 0.75), 0)
        if cfg["jaw"]:
            p["Jaw"] = (-3 - 3 * wave(t, 1.5), 0, 0)
        return p

    def walk(t):
        T = 1.2
        p = {"Body": (0, 7 * wave(t, T), 0, 0, 0.08 * wave(t, T / 2) if swim else 0, 0), "Head": (0, -5 * wave(t, T, 0.2), 0)}
        base(p, t, T, 17, 5)
        if cfg["jaw"]:
            p["Jaw"] = (-4, 0, 0)
        return p

    def run(t):
        T = 0.6
        p = {"Body": (0, 10 * wave(t, T), 0, 0, 0.08 * wave(t, T / 2) if swim else 0, 0), "Head": (10 if neck else 0, -7 * wave(t, T, 0.2), 0)}
        base(p, t, T, 25, 7, lift=-7 if not swim else 0)
        if cfg["jaw"]:
            p["Jaw"] = (-14 - 4 * wave(t, T), 0, 0)
        return p

    def happy(t):
        up = key(t, [(0, 0), (0.3, 1, "out"), (0.75, 1), (1.0, 0)])
        wig = up * wave(t, 0.22)
        p = {"Body": (0, 6 * wig, 0, 0, (0.5 * up if swim else 0), 0), "Head": (-10 * up, 0, 12 * wig)}
        for i, nm in enumerate(tail):
            p[nm] = (0, 16 * wig * (0.6 + 0.2 * i) * (-1 if i % 2 else 1), 0)
        for i, nm in enumerate(neck):
            p[nm] = (7 * up, 9 * wig * (1 if i % 2 else -1), 0)
        if cfg["jaw"]:
            p["Jaw"] = (-4 - 20 * up, 0, 0)
        _extras(p, {"wings": cfg["wings"]}, t, 0.25, wing=(0, 0, -20 * up), flap=14 if cfg["wings"] else 0)
        return p

    m.anim("Idle", "Idle", 3.0, True, idle, step=6, ground="none", note="Neck sways, head tilts, tail tip flicks.")
    m.anim("Walk", "Slither", 1.2, True, walk, step=3, ground="none", note="A sideways wave travels from the body to the tail tip.")
    m.anim("Run", "Fast slither", 0.6, True, run, step=2, ground="none", note="Bigger, faster wave with the head pushed forward.")
    m.anim("Happy", "Happy wiggle", 1.0, False, happy, step=2, ground="none", note="Rears up and wiggles from side to side.")


# ======================================================================
# BUG (insects, spiders, crabs, scorpions)
# ======================================================================
def bug(s) -> Monster:
    m, pal, seed = _monster(s)
    aw, ah, al = s.get("abd", (1.7, 1.4, 1.9))
    tw, th, tl = s.get("thx", (1.3, 1.1, 1.0))
    ride = s.get("ride", 1.0)
    pairs = s.get("legs", 3)
    reach, lr = s.get("reach", 1.15), s.get("lr", 0.12)
    fly = s.get("fly", False)
    if fly and "hover" not in s:
        m.hover = 1.6 * m.scale
    yc = ride + th * 0.5
    m.root_name = "Body"
    zt0, zt1 = -tl / 2, tl / 2
    Tm = Spine([(0, yc, zt0 - 0.1 * tl), (0, yc, zt0 + 0.3 * tl), (0, yc, zt1 - 0.2 * tl), (0, yc, zt1 + 0.1 * tl)], [(tw / 2 * 0.6, th / 2 * 0.6), (tw / 2, th / 2), (tw / 2, th / 2), (tw / 2 * 0.6, th / 2 * 0.6)], n=8, roll=90, caps=(0.1 * tl, 0.1 * tl))
    za = [zt1 - 0.05 * al, zt1 + 0.2 * al, zt1 + 0.45 * al, zt1 + 0.7 * al, zt1 + 0.92 * al]
    ya = yc + s.get("abd_up", 0.0)
    Am = Spine([(0, ya, z) for z in za], [(aw / 2 * f, ah / 2 * f) for f in (0.5, 0.92, 1.0, 0.85, 0.42)], n=8, roll=90, caps=(0.08 * al, 0.12 * al))
    abd = pal.paint(Am.mesh(), s.get("abd_color", "main"), seed + ".abd", under=s.get("under", "belly"))
    abd = _pattern(abd, pal, s.get("pattern"), [z / max(al, 1e-6) for z in za], al, seed)
    parts = [pal.paint(Tm.mesh(), s.get("thx_color", "main"), seed + ".thx", under=s.get("under", "belly")), abd]
    pivot = V(0, yc, 0)
    sh = s.get("shell")
    if sh:  # beetle / ladybug wing cases covering the abdomen
        k = sh.get("k", 1.0)
        c = V(0, ya + 0.02 * ah, (za[0] + za[-1]) / 2)
        sx, sy, sz = aw / 2 * 1.12 * k, ah / 2 * 1.15 * k, al / 2 * 1.05 * k
        half = hull([c + V(-0.03, -0.25 * sy, -sz), c + V(-0.03, 0.75 * sy, -0.6 * sz), c + V(-0.03, 1.0 * sy, 0.1 * sz), c + V(-0.03, 0.5 * sy, 0.95 * sz), c + V(-0.03, -0.3 * sy, 1.0 * sz),
                     c + V(-sx, -0.3 * sy, -0.5 * sz), c + V(-sx * 1.02, -0.3 * sy, 0.35 * sz), c + V(-0.6 * sx, -0.3 * sy, 0.9 * sz), c + V(-0.7 * sx, 0.55 * sy, -0.3 * sz), c + V(-0.72 * sx, 0.6 * sy, 0.35 * sz), c + V(-0.5 * sx, -0.3 * sy, -0.9 * sz)])
        parts.append(pal.paint(both(half), sh.get("color", "accent"), seed + ".shell"))
        if sh.get("spots"):
            r = rnd(seed + ".spot")
            sp = []
            for j in range(sh["spots"]):
                hit = ray_hit(half, c + V(-sx * (0.25 + 0.5 * r.random()), 40, sz * (r.random() * 1.5 - 0.75)), V(0, -1, 0))
                if hit is not None:
                    sp.append(gem(hit[0] + hit[1] * 0.02, (0.34 * k, 0.34 * k, 0.1), n=6, axis=hit[1], table=0.7))
            parts.append(both(Mesh.join(sp)).paint(pal.get(sh.get("spot_color", "dark"))).weight(0))
        if sh.get("horn"):
            parts.append(pal.paint(spike(c + V(0, 0.7 * sy, -0.7 * sz), c + V(0, 1.9 * sy * sh["horn"], -1.5 * sz), (0.2 * aw, 0.26 * aw), n=4), "trim", seed + ".shorn"))
    m.part("Body", Mesh.join(parts), pivot)
    bk = _back(m, pal, Am, Am.mesh(), s.get("back"), seed, pivot, aw, ah, al, ya)
    if len(bk):
        m.parts["Body"].mesh = m.parts["Body"].mesh + bk
    hd = dict(s.get("head", {}))
    hd.setdefault("w", 0.8), hd.setdefault("h", 0.72), hd.setdefault("d", 0.72)
    hn = add_head(m, pal, V(0, yc - 0.1 * th + s.get("head_up", 0.0), zt0 + 0.12 * tl), "Body", seed, **hd)
    cfg = {"jaw": "jaw" in hn, "fly": fly, "pairs": pairs, "claws": False, "tail": [], "wings": [], "trunk": []}

    # walking legs
    g = []
    for i in range(pairs):
        f = (i + 0.5) / pairs
        z = zt0 + 0.1 * tl + f * (tl * 0.9 + (0.25 * al if pairs > 3 else 0.0))
        spread = (f - 0.5) * 1.5
        hip = V(-tw / 2 * 0.78, yc - 0.18 * th, z)
        knee = hip + V(-reach * 0.5, ride * 0.55 + 0.12, spread * reach * 0.35)
        tip = V(hip[0] - reach, 0.0, z + spread * reach * 0.75)
        if fly:
            knee = hip + V(-reach * 0.28, -ride * 0.15, spread * 0.1)
            tip = hip + V(-reach * 0.42, -ride * 0.75, spread * 0.25)
        n_ = i + 1
        m.sym(f"Leg{n_}{{}}_Upper", pal.paint(limb(hip, knee, lr * 1.15, lr, n=5, ext=(0.2 * lr, 0.3 * lr)), s.get("leg_color", "accent"), f"{seed}.l{n_}u"), hip, parent="Body")
        m.sym(f"Leg{n_}{{}}_Lower", pal.paint(tube([knee, knee + (tip - knee) * 0.5, tip], [lr, lr * 0.75, 0.03], n=5, caps=(0.3 * lr, 0.02)), s.get("leg_color", "accent"), f"{seed}.l{n_}l"), knee, parent=f"Leg{n_}{{}}_Upper")
        g += [f"Leg{n_}L_Lower", f"Leg{n_}R_Lower"]
    m.ground_parts = [] if fly else g

    cl = s.get("claws")
    if cl:  # crab / scorpion pincers
        k = cl.get("k", 1.0)
        Sp = V(-tw / 2 * 0.7, yc - 0.05 * th, zt0 + 0.05 * tl)
        E = Sp + V(-0.75 * k, 0.25 * k, -0.55 * k)
        Wp = E + V(-0.1 * k, 0.1 * k, -0.85 * k)
        ar = 0.2 * k
        col = cl.get("color", "main")
        m.sym("Claw{}_Upper", pal.paint(limb(Sp, E, ar * 1.1, ar, n=5, ext=(0.2 * ar, 0.3 * ar)), col, seed + ".cu"), Sp, parent="Body")
        hand = hull([Wp + V(dx, dy, dz) * k for dx, dy, dz in ((-0.34, 0.0, 0.1), (0.34, 0.0, 0.1), (0, 0.36, 0.1), (0, -0.3, 0.1), (-0.46, 0.05, -0.55), (0.46, 0.05, -0.55), (0, 0.55, -0.5), (0, -0.3, -0.5), (-0.3, 0.3, -1.0), (0.3, 0.3, -1.0), (0, 0.5, -0.95), (0, 0.22, -1.6))])
        fore = limb(E, Wp, ar, ar * 1.2, n=5, ext=(0.3 * ar, 0.2 * ar))
        m.sym("Claw{}_Lower", pal.paint(fore + hand, col, seed + ".cl"), E, parent="Claw{}_Upper")
        hinge = Wp + V(0, -0.12, -0.55) * k
        pin = hull([hinge + V(dx, dy, dz) * k for dx, dy, dz in ((-0.26, 0.05, 0.05), (0.26, 0.05, 0.05), (0, -0.3, 0.0), (0, 0.12, -0.2), (-0.14, -0.14, -0.7), (0.14, -0.14, -0.7), (0, 0.0, -1.0))])
        m.sym("Claw{}_Pincer", pal.paint(pin, cl.get("tip_color", "accent"), seed + ".cp"), hinge, parent="Claw{}_Lower")
        cfg["claws"] = True

    st = s.get("stinger")
    if st:  # scorpion tail curling over the back
        k = st.get("k", 1.0)
        p_ = V(0, ya + 0.1 * ah, za[-1])
        prev = "Body"
        for i in range(4):
            a_ = math.radians(35 + 38 * i)
            q = p_ + V(0, math.sin(a_), math.cos(a_)) * 0.62 * k
            ra, rb = 0.26 * k * (1 - 0.12 * i), 0.26 * k * (1 - 0.12 * (i + 1))
            me = pal.paint(tube([p_, (p_ + q) / 2, q], [ra, (ra + rb) / 2 * 1.08, rb], n=6, roll=90, caps=(0.4 * ra, 0.4 * rb)), s.get("abd_color", "main"), f"{seed}.st{i}")
            nm = f"Tail{i + 1}"
            if i == 3:
                dr = norm(q - p_)
                bulb = hull([q + V(dx, dy, dz) * 0.32 * k for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (0.6, 0.6, -0.6), (-0.6, 0.6, -0.6))])
                me = me + pal.paint(bulb, st.get("color", "accent"), seed + ".bulb")
                sting = spike(q + V(0, -0.1, -0.2) * k, q + V(0, -0.5, -0.85) * k, 0.13 * k, n=4)
                m.part(nm, me, p_, parent=prev)
                if st.get("glow", True):
                    m.part("TailGlow", pal.glowing(sting, seed + ".sting"), p_, parent=nm, glow=True)
                else:
                    m.parts[nm].mesh = m.parts[nm].mesh + pal.paint(sting, "trim", seed + ".sting")
            else:
                m.part(nm, me, p_, parent=prev)
            cfg["tail"].append(nm)
            prev, p_ = nm, q

    if s.get("wings"):
        wsp = dict(s["wings"])
        cfg["wings"] = add_wings(m, pal, V(-0.22 * tw, yc + 0.42 * th, zt0 + 0.55 * tl), wsp.pop("kind", "bug"), "Body", seed, **wsp)
    _bug_anims(m, cfg)
    return m


def _bug_anims(m: Monster, cfg):
    pairs, fly = cfg["pairs"], cfg["fly"]

    def legs(p, t, T, swing, lift, dangle=False):
        for n in range(1, pairs + 1):
            for side in "LR":
                ph = 0.0 if ((n % 2 == 1) == (side == "L")) else 0.5
                if dangle:
                    up, lo = (0, 0, 6 * wave(t, T, ph + 0.1 * n)), (0, 0, 5 * wave(t, T, ph))
                else:
                    air = max(0.0, wave(t, T, ph + 0.25))
                    up, lo = (0, swing * wave(t, T, ph), -lift * air), (0, 0, lift * 0.6 * air)
                if side == "R":
                    up, lo = mir(up), mir(lo)
                p[f"Leg{n}{side}_Upper"], p[f"Leg{n}{side}_Lower"] = up, lo

    def claws(p, up, lo, pin):
        if cfg["claws"]:
            p["ClawL_Upper"], p["ClawL_Lower"], p["ClawL_Pincer"] = up, lo, pin
            p["ClawR_Upper"], p["ClawR_Lower"], p["ClawR_Pincer"] = mir(up), mir(lo), mir(pin)

    def tail(p, t, T, amp, curl=0.0):
        for i, nm in enumerate(cfg["tail"]):
            p[nm] = (curl + 3 * amp * wave(t, T, -0.1 * i), 4 * amp * wave(t, T, 0.25 - 0.1 * i), 0)

    def wings(p, t, T, base, amp):
        for nm in cfg["wings"]:
            if nm.endswith("L"):
                w = (0, 0, base - amp * wave(t, T))
                p[nm], p[nm[:-1] + "R"] = w, mir(w)

    def idle(t):
        b = wave(t, 3.0)
        p = {"Body": (1.0 * b, 0, 0, 0, (0.16 * wave(t, 1.5) if fly else 0.03 * b), 0), "Head": (2 * wave(t, 1.5, 0.2), 8 * wave(t, 3.0, 0.1), 5 * wave(t, 1.5, 0.4))}
        legs(p, t, 1.5, 0, 0, dangle=True)
        claws(p, (3 * b, 4 * wave(t, 3.0, 0.2), -3 * b), (0, 3 * b, 0), (-8 - 8 * wave(t, 1.5, 0.2), 0, 0))
        tail(p, t, 3.0, 1.0)
        wings(p, t, 0.2 if fly else 1.5, -6 if fly else 0, 26 if fly else 3)
        return p

    def walk(t):
        T = 1.2
        p = {"Body": ((-6 if fly else 0), 2 * wave(t, T), 2.5 * wave(t, T, 0.25), 0, (0.1 * wave(t, T / 2) if fly else 0), 0), "Head": (2 * wave(t, T / 2), -2 * wave(t, T), 0)}
        legs(p, t, T / 2 if not fly else T, 18, 20, dangle=fly)
        claws(p, (4 * wave(t, T), 5 * wave(t, T, 0.1), -5), (0, 4 * wave(t, T, 0.2), 0), (-12, 0, 0))
        tail(p, t, T, 1.2)
        wings(p, t, 0.2 if fly else T / 2, -6 if fly else 0, 28 if fly else 4)
        return p

    def run(t):
        T = 0.6
        p = {"Body": ((-14 if fly else -4), 3 * wave(t, T), 3.5 * wave(t, T, 0.25), 0, 0.08 * wave(t, T / 2), 0), "Head": (6, 0, 0)}
        legs(p, t, T / 2 if not fly else T, 26, 28, dangle=fly)
        claws(p, (12, -5, -22 + 4 * wave(t, T)), (0, -6, 0), (-16 - 14 * wave(t, T / 2), 0, 0))
        tail(p, t, T, 1.5, curl=-6)
        wings(p, t, 0.2 if fly else T / 2, -8 if fly else -20, 30 if fly else 18)
        return p

    def happy(t):
        cr = key(t, [(0, 0), (0.18, 1), (0.3, 0), (1.0, 0)])
        jump = key(t, [(0.2, 0), (0.45, 1, "out"), (0.64, 0, "in"), (1.0, 0)])
        spin = key(t, [(0.2, 0), (0.7, 360), (1.0, 360)]) if fly else 0.0
        p = {"Body": (-5 * jump, spin, 0, 0, -0.1 * cr + 0.75 * jump, 0), "Head": (8 * jump, 0, 8 * jump * wave(t, 0.4))}
        for n in range(1, pairs + 1):
            for side in "LR":
                up, lo = (0, 0, 14 * cr - 20 * jump), (0, 0, -18 * cr + 26 * jump)
                if side == "R":
                    up, lo = mir(up), mir(lo)
                p[f"Leg{n}{side}_Upper"], p[f"Leg{n}{side}_Lower"] = up, lo
        claws(p, (50 * jump, -8 * jump, -20 * jump), (20 * jump, 0, 0), (-10 - 24 * jump * (0.5 + 0.5 * wave(t, 0.2)), 0, 0))
        tail(p, t, 0.3, 2.0 * jump, curl=-10 * jump)
        wings(p, t, 0.2, -10 - 16 * jump, 30 if (fly or jump > 0.05) else 0)
        return p

    g = "none" if fly else "clamp"
    m.anim("Idle", "Idle", 3.0, True, idle, step=6 if not fly else 3, ground=g, note="Head tilts, legs twitch, pincers open and close (flyers hover with buzzing wings).")
    m.anim("Walk", "Walk" if not fly else "Fly", 1.2, True, walk, step=3 if not fly else 2, ground="none" if fly else "stick", note="Legs move in two alternating groups.")
    m.anim("Run", "Run" if not fly else "Fast fly", 0.6, True, run, step=2, ground="none" if fly else "stick", note="Fast scuttle with raised pincers.")
    m.anim("Happy", "Happy jump", 1.0, False, happy, step=2, ground=g, note="Small hop with pincers or wings in the air (flyers spin once).")


# ======================================================================
# FLOATER (jellyfish, octopus, squid)
# ======================================================================
def floater(s) -> Monster:
    from creature import eye_pair

    m, pal, seed = _monster(s)
    kind = s.get("kind", "jelly")
    W, H = s.get("W", 2.4), s.get("H", 2.0)
    n = s.get("n", 6 if kind == "jelly" else 8)
    tl, tr = s.get("tl", 2.2), s.get("tr", 0.2 if kind == "jelly" else 0.3)
    ground = kind == "octopus"
    if not ground and "hover" not in s:
        m.hover = 1.0 * m.scale
    yb = (tl * 0.55 if ground else tl) + 0.2  # underside of the dome
    w, h = W / 2, H
    if kind == "squid":
        pts = [(0.62 * w, 0.0, 0.5 * w), (0.62 * w, 0.0, -0.5 * w), (0.78 * w, 0.35 * h, 0.0), (0.0, 0.3 * h, 0.72 * w), (0.0, 0.3 * h, -0.72 * w),
               (0.5 * w, 0.85 * h, 0.35 * w), (0.5 * w, 0.85 * h, -0.35 * w), (0.0, 1.45 * h, 0.0), (0.0, -0.1 * h, 0.0), (0.3 * w, 1.2 * h, 0.0)]
    elif kind == "octopus":
        pts = [(0.7 * w, 0.0, 0.5 * w), (0.7 * w, 0.0, -0.55 * w), (1.0 * w, 0.5 * h, 0.15 * w), (0.0, 0.45 * h, 1.05 * w), (0.0, 0.3 * h, -0.85 * w),
               (0.72 * w, 1.0 * h, 0.45 * w), (0.62 * w, 0.85 * h, -0.5 * w), (0.0, 1.22 * h, 0.35 * w), (0.0, 0.9 * h, -0.7 * w), (0.0, -0.08 * h, 0.0), (0.0, 1.0 * h, 0.95 * w)]
    else:
        pts = [(1.0 * w, 0.0, 0.0), (0.7 * w, 0.0, 0.7 * w), (0.7 * w, 0.0, -0.7 * w), (0.0, 0.0, 1.0 * w), (0.0, 0.0, -1.0 * w),
               (0.86 * w, 0.45 * h, 0.0), (0.6 * w, 0.48 * h, 0.6 * w), (0.6 * w, 0.48 * h, -0.6 * w), (0.0, 0.5 * h, 0.86 * w), (0.0, 0.5 * h, -0.86 * w),
               (0.42 * w, 0.88 * h, 0.3 * w), (0.42 * w, 0.88 * h, -0.3 * w), (0.0, 1.0 * h, 0.0), (0.0, -0.12 * h, 0.0)]
    dome = hull_sym(pts).move(0, yb, 0)
    m.root_name = "Body"
    pivot = V(0, yb + 0.4 * h, 0)
    parts = [pal.paint(dome, s.get("body_color", "main"), seed + ".dome", under=s.get("under", "belly"))]
    e = dict(s.get("eyes", {}))
    e.setdefault("ey", 0.12 if kind != "squid" else -0.3)
    e.setdefault("ex", 0.42)
    e.setdefault("ew", 0.5)
    e.setdefault("eh", 0.5)
    c0 = V(0, yb + 0.5 * h, 0)
    hm, gm = eye_pair(dome.move(-c0), pal, w, 0.5 * h, w, **e)
    parts.append(hm.move(c0))
    if s.get("spots"):
        r = rnd(seed + ".dspot")
        sp = []
        for j in range(s["spots"]):
            hit = ray_hit(dome, V((r.random() - 0.5) * 1.4 * w, 60, (r.random() - 0.3) * 1.2 * w), V(0, -1, 0))
            if hit is not None:
                sp.append(gem(hit[0] + hit[1] * 0.03, (0.36, 0.36, 0.12), n=6, axis=hit[1], table=0.6))
        if s.get("spots_glow", True):
            m._late = [("DomeGlow", pal.glowing(Mesh.join(sp), seed + ".dsg"), pivot, "Body")]
        else:
            parts.append(pal.paint(Mesh.join(sp), "accent", seed + ".ds").weight(0))
    if kind == "squid":
        fin = wedge_plate([V(-0.45 * w, yb + 0.95 * h, 0), V(-1.25 * w, yb + 1.15 * h, 0.1 * w), V(-1.0 * w, yb + 0.7 * h, 0.1 * w), V(-0.55 * w, yb + 0.55 * h, 0)], 0.26 * w, 0.1 * w, root=0)
        parts.append(pal.paint(both(fin), s.get("fin_color", "accent"), seed + ".sfin", jitter=0.6))
    if kind == "jelly":
        rim = Mesh.join([spike(V(math.cos(a) * w * 0.86, yb + 0.06 * h, math.sin(a) * w * 0.86), V(math.cos(a) * w * 1.02, yb - 0.3 * h, math.sin(a) * w * 1.02), 0.24 * w, n=4, roll=45)
                         for a in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8])
        parts.append(pal.paint(rim, s.get("rim_color", "accent"), seed + ".rim"))
    if s.get("crown"):
        cm, jw = crown_mesh(0.34 * w, yb + (1.42 if kind == "squid" else 0.98) * h, 0.0)
        parts.append(cm.shade(GOLD, lighten(GOLD, 0.35), darken(GOLD, 0.2), seed=seed + ".crown"))
        m._late = getattr(m, "_late", []) + [("CrownGlow", pal.glowing(jw, seed + ".jewel"), pivot, "Body")]
    m.part("Body", Mesh.join(parts), pivot)
    m.part("Eyes", gm.move(c0), pivot, parent="Body", glow=True)
    for nm, me, pv, par in getattr(m, "_late", []):
        m.part(nm, me, pv, parent=par, glow=True)
    # tentacles
    cfg = {"n": n, "ground": ground, "angles": [], "segs": 3}
    g = []
    for i in range(n):
        ang = 2 * math.pi * (i + 0.5) / n
        ca, sa = math.cos(ang), math.sin(ang)
        cfg["angles"].append(ang)
        rr = 0.55 * w if not ground else 0.62 * w
        p = V(ca * rr, yb + 0.05 * h, sa * rr)
        out = V(ca, 0, sa)
        if ground:
            dirs = [norm(out * 0.75 + V(0, -0.8, 0)), norm(out * 1.0 + V(0, -0.08, 0)), norm(out * 0.8 + V(0, 0.55, 0))]
            lens = [(yb - tr * 0.8) / 0.73, tl * 0.42, tl * 0.3]
        else:
            dirs = [norm(out * 0.22 + V(0, -1, 0)), norm(out * 0.05 + V(0, -1, 0)), norm(out * -0.12 + V(0, -1, 0))]
            long_ = 1.5 if (kind == "squid" and i % 4 == 0) else 1.0
            lens = [tl * 0.36 * long_, tl * 0.34 * long_, tl * 0.3 * long_]
        prev = "Body"
        for j in range(3):
            q = p + dirs[j] * lens[j]
            ra, rb = tr * (1 - 0.26 * j), tr * (1 - 0.26 * (j + 1))
            col = s.get("tent_color", "main") if j < 2 else s.get("tip_color", s.get("tent_color", "main"))
            me = pal.paint(tube([p, (p + q) / 2, q], [ra, (ra + rb) / 2 * 1.05, max(rb, 0.04)], n=5, roll=90, caps=(0.4 * ra, 0.3 * rb + 0.03)), col, f"{seed}.t{i}{j}", under=s.get("under", "belly") if ground else None)
            nm = f"Tent{i + 1}_{j + 1}"
            m.part(nm, me, p, parent=prev)
            prev, p = nm, q
        g.append(prev)
    m.ground_parts = g if ground else []
    _floater_anims(m, cfg)
    return m


def _floater_anims(m: Monster, cfg):
    n, ground, angs = cfg["n"], cfg["ground"], cfg["angles"]

    def tent(p, fn):
        """fn(i, j) -> outward swing angle (degrees) of segment j of tentacle i."""
        for i, a in enumerate(angs):
            tx, tz = -math.sin(a), math.cos(a)
            for j in range(3):
                ph = fn(i, j)
                p[f"Tent{i + 1}_{j + 1}"] = (ph * tx, 0, ph * tz)

    def idle(t):
        b = wave(t, 3.0)
        p = {"Body": (2 * b, 3 * wave(t, 3.0, 0.3), 2 * wave(t, 3.0, 0.6), 0, (0.03 if ground else 0.16) * b, 0)}
        tent(p, lambda i, j: (5 + 4 * j) * wave(t, 3.0, i / n - 0.15 * j) * (0.5 if ground else 1.0))
        return p

    def walk(t):
        T = 1.2
        if ground:
            p = {"Body": (0, 3 * wave(t, T), 3 * wave(t, T, 0.25), 0, 0.06 * wave(t, T / 2), 0)}
            tent(p, lambda i, j: (8 + 4 * j) * wave(t, T, (i % 2) * 0.5 - 0.15 * j) * (1.0 if j else 0.6))
        else:
            p = {"Body": (-6, 0, 2 * wave(t, T), 0, 0.2 * wave(t, T / 2, 0.1), 0)}
            tent(p, lambda i, j: -6 + (12 + 5 * j) * wave(t, T / 2, -0.15 * j))
        return p

    def run(t):
        T = 0.6
        if ground:
            p = {"Body": (-4, 4 * wave(t, T), 4 * wave(t, T, 0.25), 0, 0.1 * wave(t, T / 2), 0)}
            tent(p, lambda i, j: (12 + 5 * j) * wave(t, T, (i % 2) * 0.5 - 0.15 * j) * (1.0 if j else 0.6))
        else:
            p = {"Body": (-14, 0, 3 * wave(t, T), 0, 0.2 * wave(t, T / 2, 0.1), 0)}
            tent(p, lambda i, j: -12 + (16 + 6 * j) * wave(t, T / 2, -0.15 * j))
        return p

    def happy(t):
        jump = key(t, [(0.1, 0), (0.45, 1, "out"), (0.7, 0, "in"), (1.0, 0)])
        spin = key(t, [(0.1, 0), (0.75, 360), (1.0, 360)])
        p = {"Body": (0, spin, 0, 0, 0.8 * jump, 0)}
        tent(p, lambda i, j: (26 - 6 * j) * jump + 6 * jump * wave(t, 0.25, i / n))
        return p

    g = "clamp" if ground else "none"
    m.anim("Idle", "Idle", 3.0, True, idle, step=6, ground=g, note="Body bobs, tentacles wave one after the other.")
    m.anim("Walk", "Crawl" if ground else "Swim", 1.2, True, walk, step=3, ground=g, note="Octopus: tentacles step in two groups. Jellyfish / squid: tentacles pulse open and closed.")
    m.anim("Run", "Fast crawl" if ground else "Fast swim", 0.6, True, run, step=2, ground=g, note="Same motion, faster and bigger.")
    m.anim("Happy", "Happy spin", 1.0, False, happy, step=2, ground=g, note="Hops up and spins once with the tentacles flung out.")


PLANS = {"quad": quad, "biped": biped, "bird": bird, "fish": fish, "serpent": serpent, "bug": bug, "floater": floater}


def build(spec) -> Monster:
    return PLANS[spec["plan"]](spec)
