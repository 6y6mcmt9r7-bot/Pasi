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
o.arm(0, [(1, (R(-118), 0, R(-12)))])         # hand raised to the side (greeting)
o.arm(1, [(1, (R(-30), 0, R(-8)))])
mouth_open(o, [(1, (1.6, 0.8))])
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
sc.cycles.samples = 64
sc.render.resolution_x = sc.render.resolution_y = 1600
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.frame_set(8)
sc.render.filepath = OUT
C.bpy.ops.render.render(write_still=True)
