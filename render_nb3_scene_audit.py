"""
Cycles HIP GPU 6-Shot Visual Audit of the Integrated Nano Banana 3 x Open-Scenes
Lakhta Center Environment (`lakhta_center_construction.blend`).

Renders 4 canonical comparison angles + 2 new street/beach close-up inspection angles
at 1920x1080 Cycles HIP GPU (`f=1120` summer daylight) into `renders_arch_entrance/`:
  1. s55_03_park300_flags_before_after_f1120.png      (Park 300 + 3 Flagpoles + Primorsky skyline)
  2. s55_01_park300_photo2_drone_match_f1120.png      (Drone toward Lakhta Center, Photo #2 match)
  3. s57_01_park300_beach_curb_closeup_f1120.png      (Beachfront curb, 3D chains, lanterns, benches & bay)
  4. s55_02_park300_photo1_lighthouse_match_f1120.png (Lighthouse Plaza street view, Photo #1 match)
  5. s60_nb3_beach_cabins_volley_yachts_f1120.png     (NEW close-up: beach cabins, volleyball court, benches, lanterns & yachts)
  6. s60_nb3_primorsky_stop_bus_facades_f1120.png     (NEW close-up: St. Petersburg glass bus stop, azure bus, stele & RNM facades)
"""

from __future__ import annotations

import os
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "renders_arch_entrance"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def setup_gpu(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        cp = prefs.preferences
        for btype in ("HIP", "OPTIX", "CUDA", "METAL"):
            try:
                cp.compute_device_type = btype
                cp.get_devices()
                devs = [d for d in cp.devices if d.type == btype]
                if devs:
                    for d in cp.devices:
                        d.use = (d.type == btype)
                    scene.cycles.device = "GPU"
                    print(f"[AUDIT_RENDER] Cycles {btype} GPU: {[d.name for d in devs]}")
                    break
            except Exception:
                continue
    scene.cycles.samples = 42
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.render.use_persistent_data = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"


def main():
    scene = bpy.context.scene
    setup_gpu(scene)
    scene.frame_set(1120)

    orig_cam = scene.camera
    cam_data = bpy.data.cameras.new("NB3_Audit_Cam_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 250000.0
    cam_data.dof.use_dof = False
    cam_obj = bpy.data.objects.new("NB3_Audit_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    shots = [
        # 1. Canonical Park 300 + Flagpoles + Primorsky overview
        ("s55_03_park300_flags_before_after_f1120.png", (755.0, -835.0, 92.0), (1185.0, -490.0, 22.0), 28.0),
        # 2. Canonical Drone match to Real Photo #2 (Park 300 -> Lakhta Center)
        ("s55_01_park300_photo2_drone_match_f1120.png", (1665.0, -645.0, 72.0), (185.0, -85.0, 68.0), 24.0),
        # 3. Canonical Beachfront & Promenade Curb Close-up (shows new 3D chains, lanterns, benches, sand RNM!)
        ("s57_01_park300_beach_curb_closeup_f1120.png", (1168.0, -678.0, 14.5), (1252.0, -638.0, 3.2), 34.0),
        # 4. Canonical Street-level Lighthouse Plaza match to Real Photo #1
        ("s55_02_park300_photo1_lighthouse_match_f1120.png", (1302.0, -648.0, 2.3), (1265.5, -613.5, 9.8), 26.0),
        # 5. NEW Hero Close-up: Beach Changing Cabin, Volleyball Court (clean open sand!), Promenade Lanterns/Benches & Sailing Yachts
        ("s60_nb3_beach_cabins_volley_yachts_f1120.png", (1180.0, -700.0, 8.2), (1256.0, -704.0, 1.8), 32.0),
        # 6. NEW Hero Close-up: Primorsky Prospekt Glass Bus Stop, Azure Bus on Asphalt & NB3 RNM Facades
        ("s60_nb3_primorsky_stop_bus_facades_f1120.png", (1522.0, -372.0, 4.2), (1558.0, -356.0, 2.2), 34.0),
    ]

    for fname, loc, tgt, lens in shots:
        cam_data.lens = lens
        cam_obj.location = Vector(loc)
        direction = (Vector(tgt) - Vector(loc)).normalized()
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        out_p = OUT_DIR / fname
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        print(f"[AUDIT_RENDER] Saved -> {out_p.name}")

    scene.camera = orig_cam
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    print("[AUDIT_RENDER] All 6 1920x1080 Cycles HIP GPU verification shots complete!")


if __name__ == "__main__":
    main()
