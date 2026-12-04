"""Look-dev still: python3 dev/lookdev.py <out.png> [cast|du]"""
import math, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import claylib as C
from char2 import Char
R = math.radians
which = sys.argv[2] if len(sys.argv) > 2 else "du"
C.reset()
C.world_color((0.85, 0.88, 0.95), 0.8)
C.floor((0.72, 0.72, 0.74))
C.wall((0.86, 0.86, 0.84), y=2.0)
if which == "du":
    d = Char("du", (0, -0.4, 0), pants=(0.5, 0.5, 0.52), seed=2, tired=True, pupils=0.12, piercing=True, stubble=False, lids=0.12)
    d.sweat(1)
    d.arm(1, [(1, (R(-60), 0, R(-25)))])
    C.three_point((0, -0.4, 2.0), key_e=300)
    cam, tgt = C.camera((0, -5.4, 2.1), (0, -0.4, 1.75), lens=42)
else:
    Char("du", (-1.9, 0, 0), pants=(0.5, 0.5, 0.52), seed=2, tired=True, pupils=0.12, piercing=True, lids=0.12)
    Char("pr", (0, 0, 0), skin=(0.84, 0.58, 0.40), top=(0.92, 0.92, 0.9), pants=(0.25, 0.22, 0.2), shoes=(0.15, 0.1, 0.08),
         hair='neat', mustache=(0.25, 0.15, 0.08), glasses=True, tie=True, pupils=0.08, stubble=True, iris=(0.3, 0.45, 0.25))
    Char("opa", (1.9, 0, 0), skin=(0.88, 0.62, 0.48), top=(0.45, 0.5, 0.32), pants=(0.4, 0.35, 0.3), shoes=(0.3, 0.2, 0.15),
         hair='old', mustache=(0.93, 0.93, 0.92), cap=True, belly=1.1, pupils=0.08, hearing_aid=True, outfit='cardigan', lids=0.25)
    C.three_point((0, 0, 2.0), key_e=320)
    cam, tgt = C.camera((0, -8.5, 2.2), (0, 0, 1.6), lens=40)
sc = C.bpy.context.scene
sc.frame_set(1)
sc.render.filepath = sys.argv[1]
t = time.time()
C.bpy.ops.render.render(write_still=True)
print("render", round(time.time() - t, 1), "s")
