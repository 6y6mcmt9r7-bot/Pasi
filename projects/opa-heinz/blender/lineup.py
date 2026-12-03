import sys, math
sys.path.insert(0, sys.argv[-2])
import claylib as C
C.reset(); C.world_color((0.85,0.8,0.75),0.35)
C.floor((0.75,0.72,0.7)); C.wall((0.93,0.85,0.7), y=3)
du = C.Char("du", (-1.7,0,0), pupils=0.15, seed=2); du.sweat(2)
op = C.Char("opa", (0,0,0), skin=C.SKIN_OLD, top=(0.45,0.5,0.32), pants=(0.4,0.35,0.3), shoes=(0.3,0.2,0.15),
            hair='old', mustache=(0.93,0.93,0.92), cap=True, belly=1.1, pupils=0.09)
pr = C.Char("pr", (1.7,0,0), skin=C.SKIN_PR, top=(0.45,0.3,0.18), pants=(0.25,0.22,0.2), shoes=(0.15,0.1,0.08),
            hair='neat', mustache=(0.25,0.15,0.08), glasses=True, tie=True, pupils=0.07)
C.three_point((0,0,1.6))
C.camera((0,-9,2.2),(0,0,1.5), lens=40)
sc=C.bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.filepath=sys.argv[-1]; C.bpy.ops.render.render(write_still=True)
