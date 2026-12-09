"""TikTok profile banner: Opa Heinz (rollator, horn, wink, thumbs up) and du (cheering), transparent background.
Usage: blender -b --factory-startup --python banner.py -- <out.png>
The sunburst background + title are added by post/banner_bg.py."""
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
import sets2 as S  # noqa: E402
from shots_ep04 import opa, du, wink, cam, mouth_open, plain_lids, setup_render  # noqa: E402
from shots_ep07 import opa_tie  # noqa: E402

R = math.radians
C.reset()
sc = C.bpy.context.scene

o = opa((-0.75, 0, 0), rot_z=R(-12))
opa_tie(o)
o.arm(0, [(1, (R(-150), 0, R(-28)))])         # arm up, waving
o.lids_to([(1, 0.12)])
o.lids = []
mouth_open(o, [(1, (1.6, 0.8))])

d = du((0.85, 0.15, 0), rot_z=R(14))
d.arm(0, [(1, (R(-165), 0, R(-35)))])          # both arms up, cheering
d.arm(1, [(1, (R(-165), 0, R(35)))])
mouth_open(d, [(1, (1.8, 1.3))])
d.lids_to([(1, 0.02)])
d.lids = []
d.pupil_size([(1, 1.3)])

for c in char2.ALL:
    c.idle(30)
plain_lids()
cam((0.05, -7.2, 1.65), (0.05, 0, 1.45), 42, fstop=16)
S.area_light((-3, -6, 4), (0, 0, 1.5), 420, (1.0, 0.95, 0.88), 4)
S.area_light((4.5, -3, 2.0), (0, 0, 1.5), 240, (1.0, 0.55, 0.8), 3)
S.area_light((-4.5, 1.5, 2.5), (0, 0, 1.5), 260, (0.4, 0.85, 1.0), 3)
C.world_color((1.0, 0.9, 0.75), 0.3)
for m in C.bpy.data.materials:
    if m.node_tree and "Principled BSDF" in m.node_tree.nodes:
        m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0
setup_render()
sc.cycles.samples = 64
sc.render.resolution_x, sc.render.resolution_y = 1800, 1200
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.frame_set(12)
sc.render.filepath = OUT
C.bpy.ops.render.render(write_still=True)
