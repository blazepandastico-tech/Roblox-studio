"""The nine biome bosses, built on the kid-style creature kit with extra detail and two attacks each."""
from __future__ import annotations

import attacks as A
from plans import build
from rig import Monster

E = dict(ex=0.46, ey=0.28, ew=0.52, eh=0.7)

BOSSES = [
    dict(
        spec=dict(plan="quad", id="MagmaDragon", name="Magma Dragon", it="Drago di Magma", biome="Vulcano", level=40, rarity="Boss", look="powerful", scale=2.15,
                  pal=dict(main="#E8392B", belly="#FFD97A", accent="#A51E2A", trim="#FFF3D6", eye="#FFC43D", glow="#FFB02E"),
                  L=3.5, W=2.6, H=2.4, leg=1.15, lr=0.56, chest=1.08, feet="claw", claws=True, heavy=0.5, neck=(0.9, 48), neck_r=0.85,
                  head=dict(w=1.3, h=1.1, d=1.2, taper=0.72, snout=(0.62, 0.5, 0.85, -0.22), snout_color="main", jaw=True, jaw_color="belly", teeth=4, fangs=1,
                            horns=("dragon", 1.15), frill=(5, 0.7), mane_color="trim", eyes=dict(E, ey=0.32, brow=0.6), nose=0.0),
                  back=[dict(kind="spikes", n=5, k=1.6, color="trim"), dict(kind="armor", color="accent", n=4, k=1.3), dict(kind="scutes", n=5, k=1.3), dict(kind="cracks", k=1.7)],
                  tail=dict(kind="lizard", size=1.75, tip="flame", spikes=True, under="belly"), wings=dict(kind="bat", span=3.6, color="#FFA23A", bone="main")),
        attacks=[("Attack1", "Fire Breath", 1.7, A.quad_breath), ("Attack2", "Stomp Slam", 1.4, A.quad_stomp)],
        vfx=[dict(anim="Attack1", kind="breath", part="Head", offset=(0, -0.1, -2.4), dir=(0, -0.12, -1), t0=0.62, t1=1.35, colors=["#FFE05A", "#FF9A1F", "#E0331C"], speed=26, spread=16, size=1.6, life=0.6, rate=70, light=True),
             dict(anim="Attack2", kind="burst", part="Body", offset=(0, -2.0, -2.9), dir=(0, 1, 0), t0=0.78, t1=0.84, colors=["#FFE05A", "#FF9A1F", "#5A4034"], speed=16, spread=80, size=1.1, life=0.65, rate=400, gravity=30, shake=0.7)],
    ),
    dict(
        spec=dict(plan="bug", id="CoralCrab", name="Coral Crab", it="Granchio Corallo", biome="Barriera corallina", level=12, rarity="Boss", look="cute but dangerous", scale=2.3,
                  pal=dict(main="#2F9BE8", belly="#FFE2B0", accent="#FF8A3D", trim="#FFF3D6", eye="#FFC43D", glow="#FF6FB5"),
                  abd=(4.4, 2.3, 2.6), thx=(4.2, 2.1, 1.8), legs=3, reach=1.9, lr=0.26, ride=1.3, leg_color="main",
                  claws=dict(k=1.75, tip_color="accent"), head=dict(w=1.45, h=1.1, d=0.9, eyes=dict(ex=0.46, ey=0.5, ew=0.62, eh=1.05, brow=0.4), nose=0, cheeks=True),
                  back=[dict(kind="crystals", n=3, k=2.4), dict(kind="armor", color="#1F6FB8", n=3, k=1.8, a0=100, a1=160), dict(kind="spikes", n=4, k=1.6, color="accent")]),
        attacks=[("Attack1", "Claw Smash", 1.3, A.bug_smash), ("Attack2", "Bubble Blast", 1.5, A.bug_blast)],
        vfx=[dict(anim="Attack1", kind="burst", part="Body", offset=(0, -1.6, -3.2), dir=(0, 1, 0), t0=0.62, t1=0.7, colors=["#FFFFFF", "#8FE9FF", "#2FA8E8"], speed=16, spread=70, size=1.0, life=0.7, rate=350, gravity=28, shake=0.6),
             dict(anim="Attack2", kind="breath", part="ClawR_Lower", offset=(0, 0.3, -2.4), dir=(0, 0.05, -1), t0=0.5, t1=1.1, colors=["#FFFFFF", "#B8FFF8", "#4DF0E4"], speed=18, spread=12, size=0.9, life=0.8, rate=40, gravity=-4)],
    ),
    dict(
        spec=dict(plan="fish", id="AbyssAngler", name="Abyss Angler", it="Pesce Abissale", biome="Abisso", level=16, rarity="Boss", look="scary but funny", scale=3.0, hover=1.8,
                  pal=dict(main="#4A45C0", belly="#B3A5FA", accent="#18B8C9", trim="#FFF3D6", eye="#FFF36B", glow="#5CFFD0"),
                  L=3.4, W=2.6, H=2.9, shape="puffer", mouth="jaw", teeth=5, jaw_color="main", jaw_w=0.46, jaw_l=0.36, lure=True, dorsal="spikes", fin_color="accent", fin_k=1.1,
                  eyes=dict(ew=0.56, eh=0.56, brow=0.5), back=[dict(kind="stars", n=9, k=1.5), dict(kind="armor", color="#2E2A80", n=3, k=1.2, s0=0.25, s1=0.95)]),
        attacks=[("Attack1", "Abyss Chomp", 1.2, A.fish_chomp), ("Attack2", "Lure Flash", 1.4, A.fish_flash)],
        vfx=[dict(anim="Attack1", kind="burst", part="Jaw", offset=(0, 0.3, -1.2), dir=(0, 0, -1), t0=0.58, t1=0.64, colors=["#FFFFFF", "#B3A5FA", "#5CFFD0"], speed=14, spread=60, size=0.9, life=0.5, rate=320, gravity=-6, shake=0.5),
             dict(anim="Attack2", kind="burst", part="Body", offset=(0, 2.4, -1.8), dir=(0, 0, -1), t0=0.62, t1=0.95, colors=["#FFFFFF", "#FFF36B", "#5CFFD0"], speed=22, spread=180, size=0.8, life=0.45, rate=160, gravity=0, light=True, bolts=True)],
    ),
    dict(
        spec=dict(plan="bird", id="VenusSnapper", name="Venus Snapper", it="Pianta Carnivora", biome="Giungla", level=20, rarity="Boss", look="cute but dangerous", scale=2.4,
                  pal=dict(main="#4CBF45", belly="#B8F07A", accent="#FF4FA3", trim="#FFF3D6", eye="#FFE14A", glow="#F6FF5A"),
                  W=2.6, H=2.6, L=2.6, up=86, leg=0.8, lr=0.36, feet="stump", leg_color="#8A5A2B", foot_color="#6B4423", thigh=1.25, neck=(2.3, 78), neck_r=0.52,
                  head=dict(w=1.5, h=1.15, d=1.3, taper=0.85, snout=(0.95, 0.85, 0.8, -0.1), snout_color="main", jaw=True, jaw_color="belly", teeth=5,
                            eyes=dict(ex=0.45, ey=0.56, ew=0.42, eh=0.5, brow=0.5), nose=0, mane=(9, 0.8), mane_color="accent"),
                  wings=dict(kind="leaf", span=2.4, color="#2E9E48", color2="#7BE04F", fold=30, at=0.25), tail=None,
                  back=[dict(kind="stars", n=9, k=1.5), dict(kind="spikes", n=4, k=1.1, color="accent")]),
        attacks=[("Attack1", "Snap Bite", 1.3, A.plant_bite), ("Attack2", "Poison Spit", 1.4, A.plant_spit)],
        vfx=[dict(anim="Attack1", kind="burst", part="Head", offset=(0, 0.2, -2.4), dir=(0, 0, -1), t0=0.6, t1=0.66, colors=["#FFFFFF", "#FF8CC6", "#4CBF45"], speed=14, spread=70, size=0.9, life=0.55, rate=300, gravity=18, shake=0.5),
             dict(anim="Attack2", kind="breath", part="Head", offset=(0, 0.2, -2.4), dir=(0, 0.1, -1), t0=0.62, t1=0.92, colors=["#F6FF5A", "#9BE84A", "#4C9E2E"], speed=22, spread=10, size=1.2, life=0.7, rate=45, gravity=12)],
    ),
    dict(
        spec=dict(plan="biped", id="JungleGorilla", name="Jungle Gorilla", it="Gorilla della Giungla", biome="Giungla", level=24, rarity="Boss", look="powerful", scale=2.6,
                  pal=dict(main="#5A4A42", belly="#B89A7E", accent="#5DBB3F", trim="#FFF3D6", eye="#FFC43D", glow="#7CFF6A"),
                  W=3.0, D=2.1, Ht=2.5, chest=1.3, hips=0.75, leg=0.9, lr=0.52, lean=18, heavy=0.7,
                  head=dict(w=1.1, h=1.0, d=1.0, snout=(0.62, 0.46, 0.34, -0.36), snout_color="belly", jaw=True, jaw_color="belly", fangs=1, teeth=0,
                            eyes=dict(E, ey=0.3, brow=0.6), nose=0.14, ears=("side", 0.7), ear_inner="belly", crest=(3, 0.5), crest_color="accent"),
                  arms=dict(len=2.8, r=0.52, hand_k=1.35, knuckle=True, dir=(-0.3, -1.0, -0.35), shoulder=1.3),
                  back=[dict(kind="wool", n=11, k=1.25, color="accent"), dict(kind="stars", n=8, k=1.5)]),
        attacks=[("Attack1", "Ground Pound", 1.4, A.biped_slam), ("Attack2", "Chest Beat Roar", 1.6, A.biped_beat)],
        vfx=[dict(anim="Attack1", kind="burst", part="Body", offset=(0, -2.0, -2.6), dir=(0, 1, 0), t0=0.7, t1=0.76, colors=["#C9A67A", "#7CFF6A", "#5A4A42"], speed=17, spread=80, size=1.1, life=0.65, rate=380, gravity=32, shake=0.8),
             dict(anim="Attack2", kind="burst", part="Head", offset=(0, 0.2, -1.4), dir=(0, 0.1, -1), t0=0.35, t1=1.2, colors=["#FFFFFF", "#C8FFB8", "#7CFF6A"], speed=20, spread=40, size=0.9, life=0.4, rate=50, gravity=0, shake=0.4)],
    ),
    dict(
        spec=dict(plan="quad", id="FrostWolf", name="Frost Wolf", it="Lupo dei Ghiacci", biome="Ghiacci", level=28, rarity="Boss", look="powerful", scale=2.6,
                  pal=dict(main="#DCEBFA", belly="#FFFFFF", accent="#5B86C9", trim="#BFEFFF", eye="#3FD8FF", glow="#7DE8FF"),
                  L=3.4, W=2.1, H=2.1, leg=1.45, lr=0.46, chest=1.12, rump=0.85, claws=True, wag=False, pattern=dict(kind="back", color="accent", top=0.6),
                  head=dict(w=1.2, h=1.05, d=1.1, snout=(0.44, 0.4, 0.85, -0.3), snout_color="belly", jaw=True, jaw_color="belly", teeth=3, fangs=1,
                            ears=("point", 1.3), ear_inner="accent", cheek_tuft=True, eyes=dict(E, brow=0.6), nose=0.16),
                  back=[dict(kind="crystals", n=4, k=1.6), dict(kind="mane", n=4, k=1.4, color="accent"), dict(kind="cracks", k=1.4)],
                  tail=dict(kind="wolf", size=1.7, tip_color="accent")),
        attacks=[("Attack1", "Frost Bite", 1.2, A.quad_bite), ("Attack2", "Frost Howl", 1.6, A.quad_howl)],
        vfx=[dict(anim="Attack1", kind="burst", part="Head", offset=(0, -0.2, -2.2), dir=(0, 0, -1), t0=0.55, t1=0.61, colors=["#FFFFFF", "#BFEFFF", "#5B86C9"], speed=16, spread=60, size=0.9, life=0.5, rate=320, gravity=14, shake=0.5),
             dict(anim="Attack2", kind="breath", part="Head", offset=(0, 0.6, -1.8), dir=(0, 1, -0.5), t0=0.5, t1=1.2, colors=["#FFFFFF", "#BFEFFF", "#7DE8FF"], speed=18, spread=24, size=1.3, life=0.8, rate=55, gravity=-2)],
    ),
    dict(
        spec=dict(plan="serpent", id="DuneCobra", name="Dune Cobra", it="Cobra delle Dune", biome="Deserto", level=32, rarity="Boss", look="cute but dangerous", scale=2.2,
                  pal=dict(main="#F2C04E", belly="#FFF3C4", accent="#B9682A", trim="#FFD23F", eye="#FF5A3C", glow="#2EF2D0"),
                  r=0.9, seg=1.35, tail_segs=5, amp=0.9, hood=1.25, saddle="accent", tip="rattle", back=dict(kind="stars"), **{"raise": 3},
                  head=dict(w=1.2, h=0.95, d=1.25, snout=(0.75, 0.6, 0.6, -0.15), snout_color="main", jaw=True, jaw_color="belly", fangs=2,
                            eyes=dict(ex=0.46, ey=0.42, ew=0.5, eh=0.66, brow=0.6), nose=0, horns=("devil", 0.8), horn_color="trim")),
        attacks=[("Attack1", "Sand Strike", 1.2, A.serpent_strike), ("Attack2", "Venom Spit", 1.4, A.serpent_spit)],
        vfx=[dict(anim="Attack1", kind="burst", part="Head", offset=(0, -0.2, -2.0), dir=(0, 0, -1), t0=0.55, t1=0.61, colors=["#FFF3C4", "#F2C04E", "#B9682A"], speed=15, spread=70, size=1.0, life=0.6, rate=320, gravity=22, shake=0.5),
             dict(anim="Attack2", kind="breath", part="Head", offset=(0, 0.0, -2.0), dir=(0, -0.05, -1), t0=0.63, t1=0.95, colors=["#E8FFB0", "#7CFFB8", "#2EF2D0"], speed=24, spread=8, size=1.1, life=0.7, rate=45, gravity=10)],
    ),
    dict(
        spec=dict(plan="biped", id="CrystalGolem", name="Crystal Golem", it="Golem di Cristallo", biome="Grotta di cristallo", level=36, rarity="Boss", look="powerful", scale=2.6,
                  pal=dict(main="#6B6F8F", belly="#8F93B5", accent="#4A4D6B", trim="#D9B3FF", eye="#F0A6FF", glow="#C65BFF"),
                  W=3.1, D=2.3, Ht=2.7, chest=1.25, hips=0.8, leg=1.0, lr=0.62, feet="stump", lean=6, heavy=1.0, belly_patch=False, core=1.0,
                  head=dict(w=0.9, h=0.78, d=0.85, eyes=dict(ex=0.46, ey=0.1, ew=0.5, eh=0.52, brow=0.5), nose=0, horns=("devil", 1.0), horn_color="trim"),
                  arms=dict(len=2.7, r=0.58, hand_k=1.4, shoulder=1.4, dir=(-0.3, -1.0, -0.1)),
                  back=[dict(kind="crystals", n=3, k=2.2), dict(kind="studs", n=3, k=1.6, color="accent"), dict(kind="cracks", k=1.6)]),
        attacks=[("Attack1", "Crystal Punch", 1.3, A.biped_punch), ("Attack2", "Core Beam", 1.6, A.biped_beam)],
        vfx=[dict(anim="Attack1", kind="burst", part="ArmR_Lower", offset=(0, -1.6, -0.6), dir=(0, 0, -1), t0=0.58, t1=0.64, colors=["#FFFFFF", "#F0A6FF", "#C65BFF"], speed=18, spread=60, size=1.0, life=0.55, rate=340, gravity=18, shake=0.7),
             dict(anim="Attack2", kind="breath", part="Body", offset=(0, 0.6, -1.5), dir=(0, 0, -1), t0=0.58, t1=1.2, colors=["#FFFFFF", "#F0A6FF", "#C65BFF"], speed=42, spread=3, size=1.5, life=0.5, rate=90, gravity=0, light=True)],
    ),
    dict(
        spec=dict(plan="bird", id="ThunderHawk", name="Thunder Hawk", it="Falco del Tuono", biome="Cielo", level=44, rarity="Boss", look="powerful", scale=2.4,
                  pal=dict(main="#3566E0", belly="#F2F6FF", accent="#1E3FA8", trim="#FFC933", eye="#FFF36B", glow="#FFF36B"),
                  W=2.3, H=2.3, L=3.0, up=55, leg=1.15, lr=0.3, feet="claw", foot_color="trim", thigh=1.6,
                  head=dict(w=1.15, h=1.05, d=1.1, beak="hook", eyes=dict(E, ey=0.25, brow=0.7), nose=0, crest=(4, 1.0), crest_color="glow"),
                  wings=dict(kind="feather", span=4.2, fold=4, sweep=6, color="accent", color2="main"), tail=dict(kind="fan", size=1.35, color="accent"),
                  back=[dict(kind="cracks", k=1.6), dict(kind="stars", n=6, k=1.4)]),
        attacks=[("Attack1", "Wing Gust", 1.4, A.bird_gust), ("Attack2", "Thunder Screech", 1.5, A.bird_screech)],
        vfx=[dict(anim="Attack1", kind="breath", part="Body", offset=(0, 0.6, -2.4), dir=(0, 0, -1), t0=0.44, t1=0.95, colors=["#FFFFFF", "#DCE8FF", "#9DB9FF"], speed=30, spread=26, size=1.4, life=0.5, rate=60, gravity=0),
             dict(anim="Attack2", kind="burst", part="Head", offset=(0, 0.2, -1.6), dir=(0, 0, -1), t0=0.48, t1=1.1, colors=["#FFFFFF", "#FFF36B", "#7DF9FF"], speed=24, spread=120, size=0.9, life=0.35, rate=120, gravity=0, light=True, bolts=True, shake=0.4)],
    ),
]


def build_boss(entry) -> Monster:
    m = build(entry["spec"])
    m.anims = [a for a in m.anims if a.name != "Happy"]
    floating = not m.ground_parts
    for name, title, dur, factory in entry["attacks"]:
        m.anim(name, title, dur, False, factory(m, dur), step=2, note=(factory.__doc__ or "").strip(), ground="none" if floating else "clamp")
    for fx in entry["vfx"]:
        m.fx(**fx)
    m.meta["boss"] = True
    return m
