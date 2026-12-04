import sys, math; sys.path.insert(0, '.')
import shots2 as SH, claylib as C
from mathutils import Vector
R = math.radians
C.reset(); SH.S.living_room()
d = SH.du((-0.78, 0.85, 0.3), seated=True, rot_z=R(-10))
nose = [o for o in C.bpy.data.objects if o.name.startswith('nose') and o.parent == d.head][0]
for ry, z, bx, hx in [(0.05,-0.35,35,25),(0.0,-0.6,40,30),(-0.1,-0.7,45,30)]:
    d.root.location = (-0.6, ry, z); d.body.rotation_euler[0] = R(bx); d.head.rotation_euler[0] = R(hx)
    C.bpy.context.view_layer.update()
    print(ry, z, bx, hx, 'nose', tuple(round(v,2) for v in nose.matrix_world.translation))
