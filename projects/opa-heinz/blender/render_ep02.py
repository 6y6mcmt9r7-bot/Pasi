"""Cross-platform (Windows) version of render_ep02.sh: render every EP02 shot into
renders/ep02/<shot>/NNNN.png, every frame (STEP unset = 1). Resumable: finished shots are skipped,
and Blender keeps frames already on disk.

Usage (from projects/opa-heinz/blender):  python render_ep02.py [shot ...]
Env: SAMPLES (default 8), GPU_BACKEND (OPTIX/CUDA/HIP/CPU, default: auto-detect)
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timeline_ep02 as T  # noqa: E402

OUT = os.path.join(HERE, "..", "renders", "ep02")
os.makedirs(OUT, exist_ok=True)
ranges = {x["shot"]: x["frames"] for x in T.shot_ranges()[0]}
shots = sys.argv[1:] or [x[0] for x in T.SHOTS]
step = int(os.environ.get("STEP", "1"))
t_all = time.time()
for s in shots:
    n = ranges[s]
    need = n if step == 1 else (n + 1) // 2
    d = os.path.join(OUT, s)
    have = len([f for f in os.listdir(d) if f.endswith(".png")]) if os.path.isdir(d) else 0
    if have >= need:
        print(f"skip {s}", flush=True)
        continue
    t0 = time.time()
    with open(os.path.join(OUT, f"{s}.log"), "a") as log:
        r = subprocess.run([sys.executable, "shots_ep02.py", s, OUT], cwd=HERE, stdout=log, stderr=subprocess.STDOUT)
    dt = time.time() - t0
    print(f"{'done' if r.returncode == 0 else 'FAIL'} {s} ({n} fr, {dt:.0f}s, {dt / max(n - have, 1):.1f}s/fr)", flush=True)
print(f"total {time.time() - t_all:.0f}s", flush=True)
