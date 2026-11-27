"""
Renders 6 1920x1080 Cycles HIP GPU macro engineering audit shots into renders_eng_audit/
from lakhta_center_construction.blend without modifying the saved .blend file.
"""

import os
import sys
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT_DIR, "renders_eng_audit")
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

    orig_cam = scene.camera
    hud_col = bpy.data.collections.get("Lakhta_HUD")
    if hud_col:
        hud_col.hide_render = True
    hud_objs = list(
        {o for o in bpy.data.objects if o.name.startswith("HUD_")}
        | (set(hud_col.all_objects) if hud_col else set())
        | (set(orig_cam.children_recursive) if orig_cam else set())
    )
    for o in hud_objs:
        if o.animation_data:
            o.animation_data_clear()
        o.hide_render = True

    cam_data = bpy.data.cameras.new("Eng_Audit_Cam_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 250000.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("Eng_Audit_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target_obj = bpy.data.objects.new("Eng_Audit_Target", None)
    scene.collection.objects.link(target_obj)

    con = cam_obj.constraints.new(type="TRACK_TO")
    con.target = target_obj
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    shots = [
        ("eng_01_liebherr_cranes_and_tie_brackets.png", 240, (28.0, -56.0, 224.0), (2.0, -14.0, 222.0), 22.0),
        ("eng_02_peri_acs_and_histar_mounts.png", 190, (34.0, -34.0, 152.0), (0.0, 0.0, 154.0), 24.0),
        ("eng_03_shafts_rails_brackets_double_deck.png", 285, (-16.5, -9.5, 132.2), (0.0, 0.0, 131.8), 22.0),
        ("eng_04_gartner_facade_brackets_and_outrigger_mep.png", 285, (-22.0, -24.0, 141.5), (-7.0, -7.0, 139.5), 26.0),
        ("eng_05_crown_l88_300t_tmd_and_bmu_cranes.png", 372, (-12.5, -11.5, 378.8), (0.0, 0.0, 372.5), 20.0),
        ("eng_06_floors_l57_transfer_and_l83_wind_ties.png", 325, (-22.0, -14.0, 238.5), (0.0, 0.0, 236.5), 26.0),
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
        print(f"[eng_audit] Rendering {fname} (f={fnum}, lens={lens_mm}mm)...")
        bpy.ops.render.render(write_still=True)
        print(f"[eng_audit] Saved: {out_path}")

    print("[eng_audit] All 6 engineering macro audit frames rendered successfully.")


if __name__ == "__main__":
    main()
