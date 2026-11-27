"""
Renders 10 1920x1080 Cycles HIP GPU reality-comparison & programmable illumination
frames into renders_100pct_comparison/ from lakhta_center_construction.blend
without modifying the saved .blend file.
"""

import os
import sys
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT_DIR, "renders_100pct_comparison")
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


def _clear_lighting_nodegroup_fcurves():
    """Remove animated showcase F-curves in memory so per-shot mode overrides stick during render."""
    ng = bpy.data.node_groups.get("NG_Lakhta_Dynamic_Color_Shimmer")
    if ng and ng.animation_data:
        ng.animation_data_clear()
    for mat in bpy.data.materials:
        if mat.node_tree and mat.node_tree.animation_data:
            if any(k in mat.name for k in ("MediaFacade", "Warm_Office", "LED_Rib", "MFB_Cornice", "Arch_LED", "Spire")):
                mat.node_tree.animation_data_clear()


def _configure_shot_world_atmosphere(scene, world_kind: str):
    """Calibrate world HDRI sky & sun per shot in memory without modifying the saved .blend."""
    world = scene.world
    if not world or not world.use_nodes or not world.node_tree:
        return
    nodes = world.node_tree.nodes
    bg_day = nodes.get("BG_Day")
    bg_sun = nodes.get("BG_Sunset")
    bg_ngt = nodes.get("BG_BlueHour")
    mix_night = nodes.get("Mix_Dusk_Night")
    sun_obj = bpy.data.objects.get("Sun_Lakhta")

    if world_kind == "deep_night":
        if bg_day and "Strength" in bg_day.inputs:
            bg_day.inputs["Strength"].default_value = 0.12
        if bg_sun and "Strength" in bg_sun.inputs:
            bg_sun.inputs["Strength"].default_value = 0.08
        if bg_ngt and "Strength" in bg_ngt.inputs:
            bg_ngt.inputs["Strength"].default_value = 0.035  # 0.14 * 0.25 deep midnight navy
        if mix_night and "Factor" in mix_night.inputs:
            mix_night.inputs["Factor"].default_value = 0.98
        if sun_obj and sun_obj.data:
            sun_obj.data.energy = 0.045
    elif world_kind == "sunset_coral":
        if bg_day and "Strength" in bg_day.inputs:
            bg_day.inputs["Strength"].default_value = 0.52
        if bg_sun and "Strength" in bg_sun.inputs:
            bg_sun.inputs["Strength"].default_value = 0.62
        if bg_ngt and "Strength" in bg_ngt.inputs:
            bg_ngt.inputs["Strength"].default_value = 0.14
        if mix_night and "Factor" in mix_night.inputs:
            mix_night.inputs["Factor"].default_value = 0.66
    else:
        if bg_day and "Strength" in bg_day.inputs:
            bg_day.inputs["Strength"].default_value = 0.52
        if bg_sun and "Strength" in bg_sun.inputs:
            bg_sun.inputs["Strength"].default_value = 0.48
        if bg_ngt and "Strength" in bg_ngt.inputs:
            bg_ngt.inputs["Strength"].default_value = 0.14


def main():
    if PROJECT_DIR not in sys.path:
        sys.path.insert(0, PROJECT_DIR)

    blend_path = os.path.join(PROJECT_DIR, "lakhta_center_construction.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    configure_hip_56_samples(scene)

    orig_cam = scene.camera

    cam_data = bpy.data.cameras.new("Cmp_Audit_Cam_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.2
    cam_data.clip_end = 250000.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("Cmp_Audit_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target_obj = bpy.data.objects.new("Cmp_Audit_Target", None)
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
    for obj in hud_objs:
        if obj.animation_data:
            obj.animation_data_clear()
        obj.hide_render = True

    try:
        import lakhta_facade_lighting as lfl
    except ImportError:
        lfl = None

    _clear_lighting_nodegroup_fcurves()

    # (filename, frame, mode, shimmer_phase, master_int, office_int, cam_loc, target_loc, lens_mm, world_kind)
    shots = [
        (
            "cmp_01_daylight_aerial_match_de9812b6.png",
            1120,
            "classic_white_nights",
            0.0,
            0.0,
            0.0,
            (-530.0, 295.0, 228.0),
            (85.0, -58.0, 212.0),
            19.5,
            "default",
        ),
        (
            "cmp_02_sunset_aerial_match_33c89f14.png",
            1358,
            "classic_white_nights",
            0.4,
            0.95,
            1.0,
            (455.0, -330.0, 205.0),
            (-20.0, 10.0, 224.0),
            20.5,
            "sunset_coral",
        ),
        (
            "cmp_03_highway_low_angle_match_70d1defd.png",
            1320,
            "classic_white_nights",
            0.6,
            0.90,
            1.0,
            (265.0, 309.0, 6.2),
            (8.0, 5.0, 205.0),
            17.5,
            "default",
        ),
        (
            "cmp_04_zsd_twilight_match_8215d5d6.png",
            1358,
            "classic_white_nights",
            0.5,
            0.95,
            1.0,
            (2340.0, -1980.0, 24.0),
            (0.0, 0.0, 175.0),
            42.0,
            "default",
        ),
        (
            "cmp_05_night_emerald_aurora_match_2a026bcf.png",
            1415,
            "aurora_emerald",
            1.2,
            1.05,
            0.65,
            (-540.0, 325.0, 245.0),
            (90.0, -70.0, 205.0),
            19.5,
            "deep_night",
        ),
        (
            "cmp_06_night_russia_day_tricolor_hero.png",
            1415,
            "russia_tricolor",
            0.8,
            1.08,
            0.35,
            (435.0, -235.0, 95.0),
            (-10.0, 5.0, 222.0),
            18.5,
            "deep_night",
        ),
        (
            "cmp_07_night_russia_day_with_3_flags.png",
            1415,
            "russia_tricolor",
            1.35,
            1.08,
            0.35,
            (620.0, -920.0, 125.0),
            (590.0, -421.0, 195.0),
            18.5,
            "deep_night",
        ),
        (
            "cmp_08_night_gold_festive_shimmer.png",
            1415,
            "gold_victory",
            1.6,
            1.05,
            0.40,
            (395.0, -255.0, 115.0),
            (-10.0, 5.0, 225.0),
            18.5,
            "deep_night",
        ),
        (
            "cmp_09_night_new_year_emerald_tree.png",
            1415,
            "new_year_emerald_tree",
            1.6,
            1.08,
            0.30,
            (415.0, -265.0, 145.0),
            (-5.0, 5.0, 225.0),
            18.5,
            "deep_night",
        ),
        (
            "cmp_10_night_victory_red_gold.png",
            1415,
            "victory_red_gold",
            1.9,
            1.08,
            0.35,
            (395.0, -285.0, 125.0),
            (-10.0, 0.0, 222.0),
            18.5,
            "deep_night",
        ),
    ]

    only_arg = None
    if "--" in sys.argv:
        uargs = sys.argv[sys.argv.index("--") + 1:]
        if "--only" in uargs:
            idx = uargs.index("--only")
            if idx + 1 < len(uargs):
                only_arg = {s.strip() for s in uargs[idx + 1].split(",") if s.strip()}

    for fname, fnum, mode, shimmer, master_int, office_int, loc, tgt, lens_mm, world_kind in shots:
        if only_arg and not any(fname.startswith(p) for p in only_arg):
            continue
        scene.frame_set(fnum)
        _configure_shot_world_atmosphere(scene, world_kind)
        if lfl is not None and mode is not None:
            lfl.set_lakhta_lighting_mode(
                scene,
                mode,
                shimmer_phase=shimmer,
                master_intensity=master_int,
                warm_office_intensity=office_int,
                clear_animation=True,
            )
        cam_data.lens = lens_mm
        cam_obj.location = loc
        target_obj.location = tgt
        out_path = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_path
        print(f"[cmp_audit] Rendering {fname} (f={fnum}, mode={mode}, lens={lens_mm}mm)...")
        bpy.ops.render.render(write_still=True)
        print(f"[cmp_audit] Saved: {out_path}")

    print("[cmp_audit] All comparison audit frames rendered successfully.")


if __name__ == "__main__":
    main()
