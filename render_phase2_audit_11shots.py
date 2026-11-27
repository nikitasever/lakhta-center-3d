"""
Renders 11 1920x1080 Cycles HIP GPU Phase-2 Realism Audit frames into renders_phase2_audit/
from lakhta_center_construction.blend without modifying the saved .blend file.
"""

import os
import sys
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT_DIR, "renders_phase2_audit")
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

    cam_data = bpy.data.cameras.new("P2_Audit_Cam_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 250000.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("P2_Audit_Cam", cam_data)
    scene.collection.objects.link(cam_obj)

    target_obj = bpy.data.objects.new("P2_Audit_Target", None)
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
    orig_hud_hide = {o.name: o.hide_render for o in hud_objs}

    # Compute exact interior coordinates for L83 Observation Deck Bay k=1 (outside r_core)
    import math
    if PROJECT_DIR not in sys.path:
        sys.path.insert(0, PROJECT_DIR)
    import lakhta_geometry as lg
    z_l83 = 82 * lg.FLOOR_HEIGHT  # 344.40m
    th_l83 = lg.get_twist_angle(z_l83 + 0.5)
    ang_b1 = th_l83 + 1 * (2.0 * math.pi / 5.0)
    r_core_l83 = lg.get_core_radius(z_l83)
    r_cam_obs = r_core_l83 + 0.72
    ang_cam_obs = ang_b1 - 0.12
    ang_tgt_obs = ang_b1 + 0.16
    r_tgt_obs = r_core_l83 + 5.20
    obs_cam_loc = (r_cam_obs * math.cos(ang_cam_obs), r_cam_obs * math.sin(ang_cam_obs), z_l83 + 1.65)
    obs_tgt_loc = (r_tgt_obs * math.cos(ang_tgt_obs), r_tgt_obs * math.sin(ang_tgt_obs), z_l83 + 1.25)

    # (filename, frame, use_scene_cam, cam_loc, target_loc, lens_mm)
    # Render scene_cam shots first before touching HUD_* hide_render flags
    shots = [
        ("p2_02_ref_t1031_golden_backlit_flyby.png", 1312, True, None, None, None),
        ("p2_05_lakhta_night_sapphire_illumination.png", 1415, True, None, None, None),
        ("p2_01_flags_closeup_daylight.png", 1120, False, (975.0, -715.0, 105.0), (835.0, -515.0, 100.0), 22.0),
        ("p2_03_tower_outriggers_spire_closeup.png", 1120, False, (-360.0, -380.0, 230.0), (0.0, 0.0, 245.0), 24.0),
        ("p2_04_mfb_atrium_bowstring_trusses_ext.png", 1295, False, (-60.0, -95.0, 22.0), (-95.0, 10.0, 18.0), 24.0),
        ("p2_06_int_entrance13_phytowall_spiral.png", 520, False, (65.0, -23.5, 2.5), (64.0, -9.5, 2.7), 18.0),
        ("p2_07_int_mfb_atrium_blue_fins_trees_planetarium.png", 676, False, (-111.5, 8.0, 4.2), (-93.0, 18.5, 16.5), 17.0),
        ("p2_08_int_excursion_3f_wave_bench_map.png", 600, False, (10.1, -22.6, 10.8), (5.2, -16.5, 10.2), 20.0),
        ("p2_09_int_planetarium_auditorium.png", 750, False, (-84.5, 7.2, 22.0), (-91.0, 12.2, 20.5), 18.0),
        ("p2_10_int_transformer_hall_and_tunnel.png", 825, False, (-172.0, -33.0, 12.0), (-153.0, -22.0, 12.3), 15.0),
        ("p2_11_int_obs_deck_l83_panoramic.png", 1030, False, obs_cam_loc, obs_tgt_loc, 19.0),
        ("p2_12_int_logistics_tunnel_minus1.png", 895, False, (-94.65, 16.23, -6.40), (-108.44, 10.70, -7.20), 16.0),
    ]

    only_arg = None
    if "--" in sys.argv:
        uargs = sys.argv[sys.argv.index("--") + 1:]
        if "--only" in uargs:
            idx = uargs.index("--only")
            if idx + 1 < len(uargs):
                only_arg = {s.strip() for s in uargs[idx + 1].split(",") if s.strip()}

    for fname, fnum, use_scene_cam, loc, tgt, lens_mm in shots:
        if only_arg and not any(fname.startswith(p) for p in only_arg):
            continue
        if use_scene_cam:
            scene.frame_set(fnum)
            scene.camera = orig_cam
            if hud_col:
                hud_col.hide_render = False
        else:
            if hud_col:
                hud_col.hide_render = True
            for o in hud_objs:
                if o.animation_data:
                    o.animation_data_clear()
                o.hide_render = True
            scene.frame_set(fnum)
            scene.camera = cam_obj
            cam_data.lens = lens_mm
            cam_obj.location = loc
            target_obj.location = tgt

        out_path = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_path
        print(f"[p2_audit] Rendering {fname} (f={fnum}, scene_cam={use_scene_cam})...")
        bpy.ops.render.render(write_still=True)
        print(f"[p2_audit] Saved: {out_path}")

    print("[p2_audit] All 11 Phase-2 realism audit frames rendered successfully.")


if __name__ == "__main__":
    main()
