"""Set look-dev stills: python3 dev/setdev.py <set> <out.png>"""
import math, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import claylib as C
import sets2 as S
from char2 import Char
R = math.radians
which, out = sys.argv[1], sys.argv[2]
C.reset()
def du(loc, **k): return Char("du", loc, pants=(0.5, 0.5, 0.52), seed=2, tired=True, pupils=0.12, piercing=True, lids=0.12, **k)
def opa(loc, **k): return Char("opa", loc, skin=(0.88, 0.62, 0.48), top=(0.45, 0.5, 0.32), pants=(0.4, 0.35, 0.3), shoes=(0.3, 0.2, 0.15),
         hair='old', mustache=(0.93, 0.93, 0.92), cap=True, belly=1.1, pupils=0.08, hearing_aid=True, outfit='cardigan', lids=0.25, **k)
def pr(loc, **k): return Char("pr", loc, skin=(0.84, 0.58, 0.40), top=(0.92, 0.92, 0.9), pants=(0.25, 0.22, 0.2), shoes=(0.15, 0.1, 0.08),
         hair='neat', mustache=(0.25, 0.15, 0.08), glasses=True, tie=True, pupils=0.08, stubble=True, iris=(0.3, 0.45, 0.25), **k)
if which == "living":
    S.living_room()
    du((-0.75, 0.85, 0.3), seated=True, rot_z=R(-10))
    opa((0.85, 0.85, 0.3), seated=True, rot_z=R(12))
    C.camera((0, -5.8, 2.1), (0, 0.6, 1.6), lens=34)
elif which == "street":
    S.street_set()
    S.car2((3.2, -4.8, 0), rot_z=R(90))
    du((-0.8, -1.2, 0.16))
    C.camera((0.5, -10.5, 2.2), (0.8, 0.5, 2.2), lens=30)
elif which == "interior":
    grp = S.autobahn(10, 1, sun_e=0.8)
    C.world_color((0.6, 0.77, 1.0), 0.5)
    grp.parent = None
    d = du((-0.75, 0.45, 0.45), seated=True)
    p = pr((0.75, 0.45, 0.45), seated=True)
    S.car_interior2()
    C.camera((0, -3.4, 2.35), (0, 0.4, 2.0), lens=24)
elif which == "autobahn":
    S.autobahn(10, 1)
    S.car2((3.6, 0, 0))
    C.camera((7.5, -6.5, 3.0), (3.4, 2, 1.0), lens=32)
elif which == "bowling":
    S.bowling2()
    opa((-0.9, -2.0, 0), rot_z=R(10))
    pr((0.9, -2.0, 0), rot_z=R(-10))
    C.camera((0.0, -8.5, 2.6), (0.0, 0.5, 1.6), lens=32)
sc = C.bpy.context.scene
sc.frame_set(1)
sc.render.filepath = out
t = time.time()
C.bpy.ops.render.render(write_still=True)
print("render", which, round(time.time() - t, 1), "s")
