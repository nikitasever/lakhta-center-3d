import bpy
import os
import time

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(PROJECT_DIR, "lakhta_center_construction.blend")

print(f"Loading blend file: {BLEND_PATH}")
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

scene = bpy.context.scene

# Ensure GPU is active
cycles_pref = bpy.context.preferences.addons.get('cycles')
if cycles_pref:
    cprefs = cycles_pref.preferences
    cprefs.compute_device_type = 'HIP'
    cprefs.get_devices()
    active_gpus = []
    for dev in cprefs.devices:
        if dev.type == 'HIP':
            dev.use = True
            active_gpus.append(dev.name)
        elif dev.type == 'CPU':
            dev.use = False
    scene.cycles.device = 'GPU'
    print(f"[VERIFY QA] Cycles device: {scene.cycles.device}, Active HIP GPU: {active_gpus}")

stages = [
    (1, 30, "render_stage1_foundation.png"),
    (2, 90, "render_stage2_core_rise.png"),
    (3, 150, "render_stage3_glazing.png"),
    (4, 210, "render_stage4_spire.png"),
    (5, 270, "render_stage5_final.png")
]

for st, f_num, fname in stages:
    t0 = time.time()
    scene.frame_set(f_num)
    out_path = os.path.join(PROJECT_DIR, fname)
    scene.render.filepath = out_path
    print(f"[RENDER] Starting Stage {st} (Frame {f_num}) -> {fname} ...")
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    fsize = os.path.getsize(out_path)
    print(f"[RENDER DONE] Stage {st} (Frame {f_num}) rendered in {dt:.2f}s | Size: {fsize:,} bytes")

print("[VERIFY QA] All 5 frames successfully rendered.")
