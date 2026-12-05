"""Time one frame of an EP01 shot under different render settings."""
import sys, time, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.argv = [sys.argv[0]] + sys.argv[1:]
import shots2 as SH, claylib as C, char2
shot, frame, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
n = SH.RANGES[shot]["frames"]
C.reset(); sc = C.bpy.context.scene; sc.render.fps = SH.FPS
getattr(SH, shot)(n)
for c in char2.ALL: c.idle(n)
for m in C.bpy.data.materials:
    if m.node_tree and "Principled BSDF" in m.node_tree.nodes:
        m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0
sc.frame_set(frame)
variants = {
  "base": {},
  "nofs": {"fs": False},
  "s6": {"samples": 6},
  "s6_lightpath": {"samples": 6, "bounces": 2, "caustics": False},
  "eevee": {"engine": "BLENDER_EEVEE"},
  "hull": {"fs": False, "hull": True},
}
for name in sys.argv[4:]:
    v = variants[name]
    sc.render.engine = 'CYCLES'; sc.render.use_freestyle = True
    sc.cycles.samples = 10; sc.cycles.max_bounces = 3
    if "fs" in v: sc.render.use_freestyle = v["fs"]
    if "samples" in v: sc.cycles.samples = v["samples"]
    if "bounces" in v: sc.cycles.max_bounces = v["bounces"]; sc.cycles.transparent_max_bounces = 2
    if "caustics" in v: sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    if v.get("hull"):
        C.outline_hulls()
    if "engine" in v:
        try: sc.render.engine = v["engine"]
        except Exception as e: print("ENGINE FAIL", e); continue
    sc.render.filepath = os.path.join(out, f"{shot}_{name}.png")
    t = time.time()
    try:
        C.bpy.ops.render.render(write_still=True)
        print(f"TIME {name} {time.time()-t:.1f}s")
    except Exception as e:
        print("FAIL", name, e)
