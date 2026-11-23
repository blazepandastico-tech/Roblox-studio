"""Attack animations for the bosses. Each function returns a pose function f(t).

Positions are in design units (scaled to studs by the Monster).
"""
from __future__ import annotations

from rig import key, mir, wave


def _has(m, n):
    return n in m.parts


def _sym(p, m, name, v):
    if _has(m, name.format("L")):
        p[name.format("L")] = v
        p[name.format("R")] = mir(v)


def _tails(m):
    return [n for n in m.parts if n.startswith("Tail") and n[4:].isdigit()]


def _head(p, m, rx, ry=0.0, rz=0.0):
    """Split a head rotation over Neck / Neck1..n and Head."""
    necks = [n for n in m.parts if n == "Neck" or (n.startswith("Neck") and n[4:].isdigit())]
    if necks:
        for n in necks:
            p[n] = (rx * 0.5 / len(necks), ry * 0.5 / len(necks), 0)
        p["Head"] = (rx * 0.55, ry * 0.5, rz)
    else:
        p["Head"] = (rx, ry, rz)


def _quad_legs(p, m, front, hind):
    for tag, (u, l) in (("F", front), ("B", hind)):
        for side in "LR":
            if _has(m, f"Leg{tag}{side}_Upper"):
                p[f"Leg{tag}{side}_Upper"], p[f"Leg{tag}{side}_Lower"] = (u, 0, 0), (l, 0, 0)


# ---------------------------------------------------------------- quadrupeds
def quad_breath(m, dur=1.7):
    """Rear back (0-0.55 s), lunge and breathe with the jaw wide open (0.62-1.35 s), recover."""
    tails = _tails(m)

    def f(t):
        rear = key(t, [(0, 0), (0.5, 1), (0.6, 1), (0.72, -1, "out"), (1.3, -1), (dur, 0)])
        fire = key(t, [(0.58, 0), (0.72, 1, "out"), (1.3, 1), (1.5, 0)])
        shake = fire * wave(t, 0.12)
        up, dn = max(rear, 0), min(rear, 0)
        p = {"Body": (5 * up + 4 * dn, 0, 0, 0, 0.05 * up - 0.08 * fire, 0.12 * up - 0.18 * fire)}
        _head(p, m, 18 * up - 8 * fire, 3 * shake)
        if _has(m, "Jaw"):
            p["Jaw"] = (-4 - 40 * fire - 6 * up, 0, 0)
        _sym(p, m, "Wing{}", (0, -8 * fire, -20 * up - 28 * fire + 3 * shake))
        _quad_legs(p, m, (-5 * up - 4 * dn, 0), (-5 * up - 4 * dn, 0))
        for i, n in enumerate(tails):
            p[n] = (-8 * fire - 5 * up, (4 + 2 * i) * shake, 0)
        return p

    return f


def quad_stomp(m, dur=1.4):
    """Rear up on the hind legs (0-0.66 s), slam both front paws down (hit at 0.78 s), recover."""
    tails = _tails(m)

    def f(t):
        up = key(t, [(0, 0), (0.48, 1, "out"), (0.66, 1.05), (0.78, -0.15, "in"), (0.95, 0.05), (dur, 0)])
        hit = key(t, [(0.74, 0), (0.8, 1, "out"), (1.0, 0.3), (dur, 0)])
        u = max(up, 0)
        p = {"Body": (27 * up, 0, 0, 0, 0.5 * u - 0.1 * hit, 0.3 * u)}
        _head(p, m, -16 * u - 8 * hit)
        if _has(m, "Jaw"):
            p["Jaw"] = (-5 - 26 * u - 8 * hit, 0, 0)
        _sym(p, m, "Wing{}", (0, -10 * u, -30 * u + 26 * hit))
        _quad_legs(p, m, (34 * u - 10 * hit, -46 * u + 8 * hit), (-27 * up, 6 * u))
        for i, n in enumerate(tails):
            p[n] = (-(22 - 3 * i) * u + 8 * hit, 0, 0)
        return p

    return f


def quad_bite(m, dur=1.2):
    """Crouch back (0-0.35 s), leap forward with the jaw open and snap it shut (hit at 0.55 s), recover."""
    tails = _tails(m)

    def f(t):
        back = key(t, [(0, 0), (0.33, 1, "out"), (0.52, -1, "in"), (0.75, -0.5), (dur, 0)])
        opn = key(t, [(0.1, 0), (0.36, 1, "out"), (0.5, 1), (0.56, -0.05, "in"), (0.7, 0.1), (dur, 0)])
        bk, fw = max(back, 0), max(-back, 0)
        p = {"Body": (6 * bk - 6 * fw, 0, 0, 0, -0.1 * bk + 0.25 * fw, 0.35 * bk - 1.1 * fw)}
        _head(p, m, 10 * bk - 4 * fw)
        if _has(m, "Jaw"):
            p["Jaw"] = (-4 - 44 * opn, 0, 0)
        _quad_legs(p, m, (16 * bk + 26 * fw, -30 * bk - 20 * fw), (14 * bk - 30 * fw, -28 * bk))
        _sym(p, m, "Wing{}", (0, 10 * fw, -10 * bk - 16 * fw))
        for i, n in enumerate(tails):
            p[n] = (-10 * fw + 4 * bk, 8 * fw * wave(t, 0.3, 0.1 * i), 0)
        return p

    return f


def quad_howl(m, dur=1.6):
    """Sit back and lift the head (0-0.4 s), howl with a trembling jaw (0.45-1.2 s), recover."""
    tails = _tails(m)

    def f(t):
        up = key(t, [(0, 0), (0.4, 1, "out"), (1.2, 1), (dur, 0)])
        howl = key(t, [(0.35, 0), (0.5, 1, "out"), (1.2, 1), (1.35, 0)])
        tr = howl * wave(t, 0.14)
        p = {"Body": (11 * up, 0, 0, 0, -0.05 * up, 0.15 * up)}
        _head(p, m, 44 * up + 2 * tr, 0, 2 * tr)
        if _has(m, "Jaw"):
            p["Jaw"] = (-4 - 28 * howl - 3 * tr, 0, 0)
        _quad_legs(p, m, (-8 * up, 0), (-12 * up, 14 * up))
        for i, n in enumerate(tails):
            p[n] = (-14 * up, (5 + 2 * i) * tr, 0)
        return p

    return f


# ---------------------------------------------------------------- bipeds
def _biped_legs(p, m, u, l):
    for side in "LR":
        if _has(m, f"Leg{side}_Upper"):
            p[f"Leg{side}_Upper"], p[f"Leg{side}_Lower"] = (u, 0, 0), (l, 0, 0)


def biped_slam(m, dur=1.4):
    """Raise both fists overhead (0-0.5 s), smash them into the ground in front (hit at 0.7 s), recover."""

    def f(t):
        up = key(t, [(0, 0), (0.46, 1, "out"), (0.58, 1.04), (0.7, 0, "in"), (dur, 0)])
        hit = key(t, [(0.62, 0), (0.71, 1, "in"), (0.95, 0.8), (dur, 0)])
        p = {"Body": (9 * up - 22 * hit, 0, 0, 0, 0.1 * up - 0.3 * hit, -0.15 * hit), "Head": (-10 * up + 14 * hit, 0, 0)}
        if _has(m, "Jaw"):
            p["Jaw"] = (-5 - 24 * up - 10 * hit, 0, 0)
        _sym(p, m, "Arm{}_Upper", (150 * up + 62 * hit, 0, -6 * up + 4 * hit))
        _sym(p, m, "Arm{}_Lower", (14 * up + 8 * hit, 0, 0))
        _biped_legs(p, m, 18 * hit - 5 * up, -34 * hit)
        for i, n in enumerate(_tails(m)):
            p[n] = (-10 * up + 6 * hit, 0, 0)
        return p

    return f


def biped_punch(m, dur=1.3):
    """Pull the right arm back (0-0.42 s), swing a big hook forward (hit at 0.58 s), recover."""

    def f(t):
        back = key(t, [(0, 0), (0.4, 1, "out"), (0.58, -1, "in"), (0.8, -0.8), (dur, 0)])
        bk, fw = max(back, 0), max(-back, 0)
        p = {"Body": (4 * bk - 8 * fw, -24 * bk + 30 * fw, 0, 0, -0.06 * fw, 0.1 * bk - 0.45 * fw), "Head": (0, 14 * bk - 16 * fw, 0)}
        if _has(m, "Jaw"):
            p["Jaw"] = (-5 - 18 * fw, 0, 0)
        if _has(m, "ArmR_Upper"):
            p["ArmR_Upper"], p["ArmR_Lower"] = (-36 * bk + 86 * fw, 0, 10 * bk - 18 * fw), (58 * bk + 6 * fw, 0, 0)
            p["ArmL_Upper"], p["ArmL_Lower"] = (18 * bk - 24 * fw, 0, -8), (26 + 10 * bk, 0, 0)
        if _has(m, "LegL_Upper"):
            p["LegL_Upper"], p["LegL_Lower"] = (26 * fw - 6 * bk, 0, 0), (-18 * fw, 0, 0)
            p["LegR_Upper"], p["LegR_Lower"] = (-18 * fw + 6 * bk, 0, 0), (-10 * bk, 0, 0)
        return p

    return f


def biped_beat(m, dur=1.6):
    """Lean back and drum the chest with alternating fists while roaring (0.3-1.2 s)."""

    def f(t):
        up = key(t, [(0, 0), (0.3, 1, "out"), (1.2, 1), (dur, 0)])
        d = up * wave(t, 0.2)
        p = {"Body": (11 * up, 0, 2.5 * d, 0, 0.08 * up, 0.1 * up), "Head": (16 * up, 0, 4 * d)}
        if _has(m, "Jaw"):
            p["Jaw"] = (-5 - 30 * up, 0, 0)
        if _has(m, "ArmL_Upper"):
            p["ArmL_Upper"], p["ArmL_Lower"] = (42 * up + 14 * d, 0, 22 * up), (88 * up + 20 * d, 0, 0)
            p["ArmR_Upper"], p["ArmR_Lower"] = (42 * up - 14 * d, 0, -22 * up), (88 * up - 20 * d, 0, 0)
        _biped_legs(p, m, -8 * up, 12 * up)
        return p

    return f


def biped_beam(m, dur=1.6):
    """Lean back with both arms thrown wide (0-0.45 s), fire a beam from the chest (0.55-1.2 s), recover."""

    def f(t):
        op = key(t, [(0, 0), (0.42, 1, "out"), (1.2, 1), (dur, 0)])
        fire = key(t, [(0.5, 0), (0.58, 1, "out"), (1.2, 1), (1.35, 0)])
        sh = fire * wave(t, 0.1)
        p = {"Body": (13 * op - 5 * fire + sh, 0, 1.5 * sh, 0, 0.08 * op, 0.12 * op), "Head": (12 * op, 0, 3 * sh)}
        if _has(m, "Jaw"):
            p["Jaw"] = (-5 - 24 * fire, 0, 0)
        _sym(p, m, "Arm{}_Upper", (-24 * op, 0, -72 * op + 3 * sh))
        _sym(p, m, "Arm{}_Lower", (20 * op, 0, 0))
        _biped_legs(p, m, -8 * op, 10 * op)
        return p

    return f


# ---------------------------------------------------------------- birds (and the plant)
def bird_gust(m, dur=1.4):
    """Raise the wings high (0-0.35 s) and beat them forward twice (0.45 s and 0.8 s), recover."""

    def f(t):
        rz = key(t, [(0, 0), (0.34, -58, "out"), (0.46, 34, "in"), (0.68, -52, "out"), (0.8, 34, "in"), (1.05, -10), (dur, 0)])
        fwd = key(t, [(0.34, 0), (0.46, 1, "in"), (0.68, 0.1), (0.8, 1, "in"), (1.05, 0.2), (dur, 0)])
        p = {"Body": (9 - 20 * fwd, 0, 0, 0, 0.12 * (1 - fwd) * key(t, [(0, 0), (0.3, 1), (1.1, 1), (dur, 0)]), -0.2 * fwd)}
        _head(p, m, -8 + 16 * fwd)
        if _has(m, "Jaw"):
            p["Jaw"] = (-6 - 20 * fwd, 0, 0)
        _sym(p, m, "Wing{}", (0, 26 * fwd, rz))
        _biped_legs(p, m, 6 * fwd, -12 * fwd)
        if _has(m, "Tail1"):
            p["Tail1"] = (-18 * fwd, 0, 0)
        return p

    return f


def bird_screech(m, dur=1.5):
    """Crouch with spread wings (0-0.35 s), thrust the head forward and screech (0.45-1.1 s), recover."""

    def f(t):
        up = key(t, [(0, 0), (0.35, 1, "out"), (1.1, 1), (dur, 0)])
        scr = key(t, [(0.38, 0), (0.48, 1, "out"), (1.1, 1), (1.25, 0)])
        sh = scr * wave(t, 0.1)
        p = {"Body": (-14 * scr + 6 * up + sh, 0, 2 * sh, 0, -0.1 * up, -0.2 * scr)}
        _head(p, m, 12 * up - 20 * scr, 3 * sh, 3 * sh)
        if _has(m, "Jaw"):
            p["Jaw"] = (-6 - 34 * scr, 0, 0)
        _sym(p, m, "Wing{}", (0, 8 * scr, -46 * up + 4 * sh))
        _biped_legs(p, m, 16 * up, -32 * up)
        if _has(m, "Tail1"):
            p["Tail1"] = (-24 * up + 4 * sh, 0, 0)
        return p

    return f


def plant_bite(m, dur=1.3):
    """Stalk rears back with the mouth opening wide (0-0.42 s), lunges down and snaps (hit at 0.6 s), recover."""

    def f(t):
        back = key(t, [(0, 0), (0.4, 1, "out"), (0.6, -1, "in"), (0.82, -0.75), (dur, 0)])
        opn = key(t, [(0.05, 0), (0.4, 1, "out"), (0.55, 1), (0.61, -0.05, "in"), (0.75, 0.12), (dur, 0)])
        bk, fw = max(back, 0), max(-back, 0)
        p = {"Body": (6 * bk - 12 * fw, 0, 0, 0, -0.08 * fw, 0.1 * bk - 0.3 * fw)}
        if _has(m, "Neck"):
            p["Neck"] = (22 * bk - 50 * fw, 0, 0)
        p["Head"] = (14 * bk - 22 * fw, 0, 0)
        if _has(m, "Jaw"):
            p["Jaw"] = (-5 - 52 * opn, 0, 0)
        _sym(p, m, "Wing{}", (0, 14 * fw, -30 * bk + 18 * fw))
        _biped_legs(p, m, 14 * fw, -26 * fw)
        return p

    return f


def plant_spit(m, dur=1.4):
    """Head tips back and swells (0-0.5 s), whips forward and spits (0.6-0.9 s), recover."""

    def f(t):
        back = key(t, [(0, 0), (0.46, 1, "out"), (0.62, -1, "in"), (0.9, -0.8), (dur, 0)])
        spit = key(t, [(0.56, 0), (0.64, 1, "out"), (0.9, 1), (1.05, 0)])
        bk, fw = max(back, 0), max(-back, 0)
        p = {"Body": (8 * bk - 6 * fw, 0, 0, 0, 0.06 * bk, 0.08 * bk - 0.12 * fw)}
        if _has(m, "Neck"):
            p["Neck"] = (18 * bk - 26 * fw, 0, 0)
        p["Head"] = (24 * bk - 6 * fw, 0, 3 * spit * wave(t, 0.1))
        if _has(m, "Jaw"):
            p["Jaw"] = (-5 - 10 * bk - 34 * spit, 0, 0)
        _sym(p, m, "Wing{}", (0, 0, -18 * bk + 10 * fw))
        return p

    return f


# ---------------------------------------------------------------- serpents
def serpent_strike(m, dur=1.2):
    """Neck coils back (0-0.4 s), strikes forward with the jaw open (hit at 0.55 s), recover."""
    necks = [n for n in m.parts if n.startswith("Neck") and n[4:].isdigit()]
    tails = _tails(m)

    def f(t):
        back = key(t, [(0, 0), (0.38, 1, "out"), (0.55, -1, "in"), (0.78, -0.7), (dur, 0)])
        opn = key(t, [(0.1, 0), (0.38, 1, "out"), (0.5, 1), (0.56, -0.05, "in"), (0.7, 0.1), (dur, 0)])
        bk, fw = max(back, 0), max(-back, 0)
        p = {"Body": (0, 0, 0, 0, 0, 0.25 * bk - 0.9 * fw), "Head": (-10 * bk + 30 * fw, 0, 0)}
        for i, n in enumerate(necks):
            p[n] = (15 * bk - 26 * fw, 0, 0)
        if _has(m, "Jaw"):
            p["Jaw"] = (-4 - 46 * opn, 0, 0)
        for i, n in enumerate(tails):
            p[n] = (0, (10 * fw + 4 * bk) * wave(t, 0.3, -0.15 * i), 0)
        return p

    return f


def serpent_spit(m, dur=1.4):
    """Rears up tall (0-0.5 s), whips the head forward and spits (0.62-0.95 s), recover."""
    necks = [n for n in m.parts if n.startswith("Neck") and n[4:].isdigit()]
    tails = _tails(m)

    def f(t):
        back = key(t, [(0, 0), (0.48, 1, "out"), (0.63, -1, "in"), (0.95, -0.8), (dur, 0)])
        spit = key(t, [(0.58, 0), (0.65, 1, "out"), (0.95, 1), (1.1, 0)])
        bk, fw = max(back, 0), max(-back, 0)
        p = {"Body": (0, 0, 0, 0, 0, 0.1 * bk - 0.15 * fw), "Head": (22 * bk + 4 * fw, 0, 3 * spit * wave(t, 0.1))}
        for i, n in enumerate(necks):
            p[n] = (9 * bk - 9 * fw, 0, 0)
        if _has(m, "Jaw"):
            p["Jaw"] = (-4 - 10 * bk - 36 * spit, 0, 0)
        if tails:
            p[tails[-1]] = (0, 26 * key(t, [(0, 0), (0.2, 1), (1.1, 1), (dur, 0)]) * wave(t, 0.1), 0)
        return p

    return f


# ---------------------------------------------------------------- crab
def _claws(p, up_l, lo_l, pin_l, up_r=None, lo_r=None, pin_r=None):
    p["ClawL_Upper"], p["ClawL_Lower"], p["ClawL_Pincer"] = up_l, lo_l, pin_l
    p["ClawR_Upper"] = mir(up_l) if up_r is None else up_r
    p["ClawR_Lower"] = mir(lo_l) if lo_r is None else lo_r
    p["ClawR_Pincer"] = mir(pin_l) if pin_r is None else pin_r


def _bug_legs(p, m, up_l, lo_l):
    n = 1
    while _has(m, f"Leg{n}L_Upper"):
        p[f"Leg{n}L_Upper"], p[f"Leg{n}L_Lower"] = up_l, lo_l
        p[f"Leg{n}R_Upper"], p[f"Leg{n}R_Lower"] = mir(up_l), mir(lo_l)
        n += 1


def bug_smash(m, dur=1.3):
    """Raise both claws (0-0.5 s) and slam them down in front (hit at 0.62 s), recover."""

    def f(t):
        up = key(t, [(0, 0), (0.42, 1, "out"), (0.52, 1.05), (0.62, -0.25, "in"), (0.8, -0.15), (dur, 0)])
        hit = key(t, [(0.58, 0), (0.64, 1, "out"), (0.9, 0.3), (dur, 0)])
        u = max(up, 0)
        p = {"Body": (10 * up - 3 * hit, 0, 0, 0, 0.14 * u - 0.1 * hit, 0.1 * u - 0.14 * hit), "Head": (-10 * u + 10 * hit, 0, 0)}
        _claws(p, (54 * u + 14 * min(up, 0), -10 * u, -20 * u), (24 * u - 6 * hit, 0, 0), (-10 - 30 * u + 30 * hit, 0, 0))
        _bug_legs(p, m, (0, 0, 7 * u - 6 * hit), (0, 0, -6 * u + 7 * hit))
        return p

    return f


def bug_blast(m, dur=1.5):
    """Right claw pulls back (0-0.4 s), thrusts forward open and fires (0.5-1.1 s), snaps shut, recovers."""

    def f(t):
        back = key(t, [(0, 0), (0.38, 1, "out"), (0.5, -1, "out"), (1.1, -1), (dur, 0)])
        fire = key(t, [(0.44, 0), (0.52, 1, "out"), (1.1, 1), (1.22, 0)])
        snap = key(t, [(1.1, 0), (1.2, 1, "in"), (dur, 0)])
        bk, fw = max(back, 0), max(-back, 0)
        sh = fire * wave(t, 0.1)
        p = {"Body": (-3 * fw, -10 * bk + 12 * fw, -3 * fw, 0, -0.03 * fw, -0.15 * fw + 0.1 * bk), "Head": (-6 * fw, 6 * bk - 8 * fw, 0)}
        _claws(p, (4 * bk, 4 * bk, -8 * bk), (0, 0, 0), (-12, 0, 0),
               up_r=(12 * fw - 6 * bk + sh, 30 * bk - 26 * fw, 10 * bk + 8 * fw), lo_r=(6 * fw + 1.5 * sh, 26 * bk - 24 * fw, 0), pin_r=(-12 - 30 * fire + 26 * snap, 0, 0))
        _bug_legs(p, m, (0, 0, 3 * fw), (0, 0, 0))
        return p

    return f


# ---------------------------------------------------------------- fish
def fish_chomp(m, dur=1.2):
    """Pull back and open wide (0-0.42 s), lunge forward and snap shut (hit at 0.6 s), recover."""

    def f(t):
        back = key(t, [(0, 0), (0.4, 1, "out"), (0.58, -1, "in"), (0.75, -0.7), (dur, 0)])
        opn = key(t, [(0, 0), (0.38, 1, "out"), (0.54, 1), (0.6, -0.08, "in"), (0.7, 0.1), (dur, 0)])
        bk, fw = max(back, 0), max(-back, 0)
        p = {"Body": (9 * bk - 7 * fw, 0, 0, 0, 0.1 * bk - 0.06 * fw, 0.3 * bk - 1.0 * fw),
             "Tail1": (0, 14 * wave(t, 0.3) * fw, 0), "TailFin": (0, 24 * wave(t, 0.3, -0.3) * fw, 0)}
        if _has(m, "Jaw"):
            p["Jaw"] = (-8 - 50 * opn, 0, 0)
        _sym(p, m, "Fin{}", (0, -18 * bk + 34 * fw, 20 * bk - 14 * fw))
        return p

    return f


def fish_flash(m, dur=1.4):
    """Tips back (0-0.5 s), jolts forward and releases a blinding flash with a shudder (0.62-0.95 s), recover."""

    def f(t):
        w = key(t, [(0, 0), (0.48, 1, "out"), (0.62, -1, "in"), (0.95, -1), (dur, 0)])
        fl = key(t, [(0.58, 0), (0.64, 1, "out"), (0.95, 1), (1.1, 0)])
        bk, fw = max(w, 0), max(-w, 0)
        sh = fl * wave(t, 0.09)
        p = {"Body": (14 * bk - 16 * fw + sh, 2 * sh, 2.5 * sh, 0, 0.05 * bk, 0.12 * bk - 0.1 * fw),
             "Tail1": (0, 6 * sh, 0), "TailFin": (0, 12 * sh, 0)}
        if _has(m, "Jaw"):
            p["Jaw"] = (-8 - 12 * bk - 30 * fl, 0, 0)
        _sym(p, m, "Fin{}", (0, 20 * fl, -24 * fl + 10 * bk))
        return p

    return f
