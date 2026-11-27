"""
Renders 8 1920x1080 Cycles HIP GPU reality-audit frames into renders_env_audit/
from lakhta_center_construction.blend without modifying the saved .blend file.
"""

import os
import sys
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT_DIR, "renders_env_audit")
os.makedirs(OUT_DIR, exist_ok=True)


def configure_hip_48_samples(scene):
    scene.render.engine = "CYCLES"
    cycles_pref = bpy.context.preferences.addons.get("cycles")
    if cycles_pref:
        cprefs = cycles_pref.preferences
        cprefs.compute_device_type = "HIP"
        cprefs.get_devices()
        for dev in cprefs.devices:
            dev.use = (dev.type == "HIP")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.render.use_persistent_data = True
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"


def main():
    blend_path = os.path.join(PROJECT_DIR, "lakhta_center_construction.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    configure_hip_48_samples(scene)

    # Ensure HUD cards do not block any inspection angle
    for obj in bpy.data.objects:
        if obj.name.startswith("HUD_"):
            obj.hide_render = True

    cam_data = bpy.data.cameras.new("Env_Audit_Cam_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.2
    cam_data.clip_end = 250000.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("Env_Audit_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target_obj = bpy.data.objects.new("Env_Audit_Target", None)
    scene.collection.objects.link(target_obj)

    con = cam_obj.constraints.new(type="TRACK_TO")
    con.target = target_obj
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    shots = [
        ("env_01_daylight_drone_se.png", 1120, (-590.0, 330.0, 255.0), (110.0, -75.0, 195.0), 20.0),
        ("env_02_sunset_cape_roundabout.png", 1225, (550.0, -225.0, 235.0), (-30.0, 15.0, 185.0), 19.5),
        ("env_03_night_aerial_bay_city.png", 1400, (-520.0, 415.0, 270.0), (120.0, -120.0, 185.0), 20.0),
        ("env_04_satellite_topdown_kz2_harbor.png", 1120, (-280.0, -260.0, 1460.0), (-280.0, -35.0, 0.0), 32.0),
        ("env_05_zsd_cables_twilight.png", 1310, (2360.0, -1120.0, 22.0), (-180.0, -240.0, 155.0), 28.0),
        ("env_06_primorskoye_highway_approach.png", 1300, (660.0, 392.0, 11.5), (-10.0, 10.0, 155.0), 21.0),
        ("env_07_razliv_yuntolovo_aerial.png", 1120, (-540.0, -720.0, 260.0), (80.0, 950.0, 20.0), 24.0),
        ("env_08_promenade_amphitheater_closeup.png", 1225, (42.0, -155.0, 23.0), (-14.0, -98.0, 3.5), 25.0),
        ("env_09_kz2_tpk_novaya_lakhta_closeup.png", 1120, (-180.0, 360.0, 88.0), (-425.0, 95.0, 14.0), 24.0),
        ("env_10_lakhta_plaza_tinkoff_closeup.png", 1120, (180.0, -140.0, 72.0), (640.0, 120.0, 18.0), 24.0),
    ]

    only_arg = None
    if "--" in sys.argv:
        uargs = sys.argv[sys.argv.index("--") + 1:]
        if "--only" in uargs:
            idx = uargs.index("--only")
            if idx + 1 < len(uargs):
                only_arg = {s.strip() for s in uargs[idx + 1].split(",") if s.strip()}

    for fname, fnum, loc, tgt, lens_mm in shots:
        if only_arg and not any(fname.startswith(p) for p in only_arg):
            continue
        scene.frame_set(fnum)
        cam_data.lens = lens_mm
        cam_obj.location = loc
        target_obj.location = tgt
        out_path = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_path
        print(f"[env_audit] Rendering {fname} (f={fnum}, lens={lens_mm}mm)...")
        bpy.ops.render.render(write_still=True)
        print(f"[env_audit] Saved: {out_path}")

    print("[env_audit] All 8 reality-audit frames rendered successfully.")


if __name__ == "__main__":
    main()
