"""
Renders 5 1920x1080 Cycles HIP GPU Sprint-6 Hero Landmarks audit frames into
renders_sprint6_landmarks/ from lakhta_center_construction.blend without
modifying the saved .blend file.
"""

import os
import sys
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT_DIR, "renders_sprint6_landmarks")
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

    cam_data = bpy.data.cameras.new("S6_Land_Cam_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.2
    cam_data.clip_end = 250000.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("S6_Land_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target_obj = bpy.data.objects.new("S6_Land_Target", None)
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
        ("land_01_metro_begovaya_day.png", 620, (1435.0, 118.0, 22.0), (1376.0, 190.0, 3.5), 22.0),
        ("land_02_metro_begovaya_twilight.png", 1330, (1378.0, 128.0, 4.2), (1358.0, 168.0, 3.8), 22.0),
        ("land_03_park300_lighthouse_trident.png", 1120, (1085.0, -785.0, 62.0), (1255.0, -490.0, 10.0), 22.0),
        ("land_04_zsd_yakhtenny_bridges_twilight.png", 1330, (1685.0, -1115.0, 38.0), (2035.0, -1145.0, 48.0), 24.0),
        ("land_05_gazprom_arena_closeup.png", 1295, (2090.0, -1775.0, 152.0), (2359.3, -1559.6, 26.0), 24.0),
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
        print(f"[s6_land_audit] Rendering {fname} (f={fnum}, lens={lens_mm}mm)...")
        bpy.ops.render.render(write_still=True)
        print(f"[s6_land_audit] Saved: {out_path}")

    print("[s6_land_audit] All Sprint-6 hero landmark frames rendered successfully.")


if __name__ == "__main__":
    main()
