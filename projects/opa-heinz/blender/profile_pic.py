"""TikTok profile picture: Opa Heinz portrait (wink, thumbs up, golden tie, horn), transparent background.
Usage: blender -b --factory-startup --python profile_pic.py -- <out.png> [--variant shades]
The colourful sunburst background + banner are added by post/profile_pic_bg.py."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0]
sys.argv = [sys.argv[0], "s01_disco", os.path.dirname(OUT)]   # shots modules parse argv at import time

import claylib as C  # noqa: E402
import char2  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import opa, wink, cam, head_world, mouth_open, plain_lids, setup_render  # noqa: E402
from shots_ep07 import opa_tie  # noqa: E402

R = math.radians
C.reset()
sc = C.bpy.context.scene
o = opa((0, 0, 0), rollator=False)
opa_tie(o)


def drugged(o, seed=3):
    """Bloodshot red eyes (pink whites, red veins, dark red bags) and white powder around the nose."""
    import random
    rnd = random.Random(seed)
    for m in C.bpy.data.materials:
        if m.name.startswith("eyewhite"):
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1.0, 0.42, 0.42, 1)
    vein = C.clay("vein", (0.6, 0.02, 0.06), bump=0)
    fy, hz = -0.62, o.bz + 1.62
    er = 0.2
    for sx in (-0.24, 0.24):
        c = Vector((sx, fy + 0.15, hz + 0.08))
        for k in range(7):
            side = -1 if k % 2 else 1
            a0 = Vector((side * rnd.uniform(0.75, 0.95), -rnd.uniform(0.3, 0.55), rnd.uniform(-0.45, 0.35))).normalized()
            a1 = (a0 + Vector((-side * 0.35, -0.25, rnd.uniform(-0.15, 0.15)))).normalized()
            C.capsule(tuple(c + a0 * er * 1.01), tuple(c + a1 * er * 1.01), 0.011, vein, o.head, "vein")
        C.sphere((sx * 1.05, fy + 0.11, hz - 0.1), 0.13, (1.0, 0.3, 0.3), C.clay("redbag", (0.75, 0.25, 0.3), bump=0),
                 o.head, name="bag")
    powder = C.clay("powder", (1.0, 1.0, 1.0), rough=0.9, bump=0.3)
    nose = Vector((0, fy - 0.04, hz - 0.08))
    for i in range(46):
        if i < 26:      # under the nostrils / on the upper lip
            p = nose + Vector((rnd.uniform(-0.13, 0.13), rnd.uniform(-0.1, -0.02), rnd.uniform(-0.15, -0.1)))
        elif i < 38:    # dusted on the nose tip
            d = Vector((rnd.uniform(-0.6, 0.6), -1.0, rnd.uniform(-0.7, 0.3))).normalized()
            p = nose + Vector((d.x * 0.15, d.y * 0.135, d.z * 0.128))
        else:           # in the moustache
            p = Vector((rnd.uniform(-0.3, 0.3), fy - 0.12, hz - 0.27 + rnd.uniform(-0.03, 0.04)))
        C.sphere(tuple(p), rnd.uniform(0.008, 0.02), (1, 1, 1), powder, o.head, seg=8, name="powder")
    # a little line of powder trickling from the left nostril
    C.capsule(tuple(nose + Vector((-0.05, -0.08, -0.13))), tuple(nose + Vector((-0.07, -0.1, -0.2))), 0.014, powder,
              o.head, "trickle")


drugged(o)
o.arm(0, [(1, (R(-118), 0, R(-12)))])         # hand raised to the side (greeting)
o.arm(1, [(1, (R(-30), 0, R(-8)))])
mouth_open(o, [(1, (1.7, 0.7))])
o.pupil_size([(1, 0.75)])
o.lids_to([(1, 0.12)])
o.lids = []
C.key_idx(o.head, "rotation_euler", 1, [(1, R(-6))])
for c in char2.ALL:
    c.idle(30)
plain_lids()
hw = head_world(o)
cam((hw.x + 0.45, hw.y - 4.0, hw.z + 0.1), (hw.x - 0.1, hw.y, hw.z - 0.5), 50, fstop=16)
import sets2 as S
S.area_light((hw.x - 2.5, hw.y - 5, hw.z + 2.5), tuple(hw), 170, (1.0, 0.95, 0.88), 3)
S.area_light((hw.x + 3.5, hw.y - 2, hw.z + 1.0), tuple(hw), 110, (1.0, 0.55, 0.8), 2)
S.area_light((hw.x - 3.5, hw.y + 1.5, hw.z + 1.5), tuple(hw), 130, (0.4, 0.85, 1.0), 2)
C.world_color((1.0, 0.9, 0.75), 0.3)
for m in C.bpy.data.materials:
    if m.node_tree and "Principled BSDF" in m.node_tree.nodes:
        m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0
setup_render()
for ob in C.bpy.data.objects:   # no toon outline around the tiny powder specks and veins
    if ob.name.startswith(("powder", "vein", "trickle")) and "hull" in ob.modifiers:
        ob.modifiers.remove(ob.modifiers["hull"])
sc.cycles.samples = 64
sc.render.resolution_x = sc.render.resolution_y = 1600
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.frame_set(8)
sc.render.filepath = OUT
C.bpy.ops.render.render(write_still=True)
