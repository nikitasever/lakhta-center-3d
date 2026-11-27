"""
Renders 6 1920x1080 Cycles HIP GPU Sprint-8 (2km Radius Realism) audit frames
into renders_sprint8_2km/ from lakhta_center_construction.blend without
modifying the saved .blend file.
"""

import os
import sys
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT_DIR, "renders_sprint8_2km")
os.makedirs(OUT_DIR, exist_ok=True)


def configure_hip_56_samples(scene):
    scene.render.engine = "CYCLES"
    cycles_pref = bpy.context.preferences.addons.get("cycles")
    if cycles_pref:
        cprefs = cycles_pref.preferences
        cprefs.compute_device_type = "HIP"
        cprefs.get_devices()
        for dev in cprefs.devices:
            dev.use = (dev.type == "HIP")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 56
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.render.use_persistent_data = True
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"


def main():
    blend_path = os.path.join(PROJECT_DIR, "lakhta_center_construction.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    configure_hip_56_samples(scene)

    orig_cam = scene.camera

    cam_data = bpy.data.cameras.new("S8_2km_Cam_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.2
    cam_data.clip_end = 250000.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("S8_2km_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target_obj = bpy.data.objects.new("S8_2km_Target", None)
    scene.collection.objects.link(target_obj)

    con = cam_obj.constraints.new(type="TRACK_TO")
    con.target = target_obj
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    hud_col = bpy.data.collections.get("Lakhta_HUD")
    hud_objs = list(
        {o for o in bpy.data.objects if o.name.startswith("HUD_")}
        | (set(hud_col.all_objects) if hud_col else set())
        | (set(orig_cam.children_recursive) if orig_cam else set())
    )
    if hud_col:
        hud_col.hide_render = True
    for o in hud_objs:
        if o.animation_data:
            o.animation_data_clear()
        o.hide_render = True

    shots = [
        ("r2km_01_lakhta_station_lastochka.png", 580, (145.0, 145.0, 26.0), (45.0, 218.0, 4.5), 24.0),
        ("r2km_02_atlantic_city_trivetra_park300.png", 1120, (1140.0, -390.0, 78.0), (1450.0, -60.0, 38.0), 20.0),
        ("r2km_03_piterland_dome_yakhtenny.png", 1295, (1605.0, -920.0, 68.0), (1808.4, -660.0, 18.0), 24.0),
        ("r2km_04_primorsky_courtyards_rooftops.png", 1120, (1260.0, 190.0, 135.0), (1480.0, 390.0, 15.0), 22.0),
        ("r2km_05_kz2_substation_hercules_yachts.png", 1120, (-890.0, -455.0, 58.0), (-660.0, -140.0, 6.0), 20.0),
        ("r2km_06_olgino_lakhta_village_closeup.png", 1120, (-890.0, 420.0, 32.0), (-720.0, 580.0, 4.0), 24.0),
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
        print(f"[s8_2km_audit] Rendering {fname} (f={fnum}, lens={lens_mm}mm)...")
        bpy.ops.render.render(write_still=True)
        print(f"[s8_2km_audit] Saved: {out_path}")

    print("[s8_2km_audit] All Sprint-8 2km radius frames rendered successfully.")


if __name__ == "__main__":
    main()
