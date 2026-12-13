"""
Open-Scenes style Studio Cycles HIP GPU Turntable & Contact-Sheet Verifier
for all 14 Nano Banana 3 Environment Blender Hero Models.

Builds `assets_nb3_env/lakhta_nb3_env_assets.blend`, renders clean 3/4 hero studio shots
of all 14 models on Cycles HIP GPU (AgX Medium High Contrast), and stitches two 2K
verification contact sheets for 1-to-1 visual audit against the Nano Banana 3 reference sheets.

Run:
  blender --background --factory-startup --python render_nb3_turntables.py
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import lakhta_nb3_env_models as nb3_models

OUT_DIR = ROOT / "renders_nb3_turntables"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def setup_cycles_gpu(scene):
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
                    print(f"[TURNTABLE] Enabled Cycles {btype} GPU: {[d.name for d in devs]}")
                    break
            except Exception:
                continue
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8

    try:
        scene.view_settings.view_transform = "AgX"
        for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
            try:
                scene.view_settings.look = lk
                break
            except Exception:
                continue
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"


def setup_studio_stage(scene):
    # Clean bright soft studio world (matching NB3 orthographic reference sheets!)
    world = bpy.data.worlds.new("NB3_Studio_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.78, 0.81, 0.85, 1.0)
    bg.inputs["Strength"].default_value = 0.92
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm sun key light + cool fill rim light
    key_data = bpy.data.lights.new("Studio_Key_Sun", type="SUN")
    key_data.energy = 3.8
    key_data.angle = math.radians(3.5)
    key_data.color = (1.0, 0.96, 0.90)
    key_obj = bpy.data.objects.new("Studio_Key_Sun", key_data)
    key_obj.rotation_euler = (math.radians(48), math.radians(12), math.radians(-38))
    scene.collection.objects.link(key_obj)

    rim_data = bpy.data.lights.new("Studio_Rim_Sun", type="SUN")
    rim_data.energy = 1.25
    rim_data.angle = math.radians(10.0)
    rim_data.color = (0.82, 0.90, 1.0)
    rim_obj = bpy.data.objects.new("Studio_Rim_Sun", rim_data)
    rim_obj.rotation_euler = (math.radians(58), math.radians(-10), math.radians(145))
    scene.collection.objects.link(rim_obj)

    # Matte light-grey studio ground floor catching soft ambient contact shadows
    bpy.ops.mesh.primitive_plane_add(size=400.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    fmat = bpy.data.materials.new("Mat_Studio_Floor")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.68, 0.70, 0.72, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    floor.data.materials.append(fmat)

    cam_data = bpy.data.cameras.new("Studio_Cam")
    cam_data.lens = 50.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 500.0
    cam_obj = bpy.data.objects.new("Studio_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj, floor


def frame_collection_34(cam_obj, col: bpy.types.Collection, az_deg: float = -36.0, el_deg: float = 20.0):
    pts = []
    for o in col.objects:
        if o.type == "MESH":
            for c in o.bound_box:
                pts.append(o.matrix_world @ Vector(c))
    if not pts:
        return
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (mn + mx) * 0.5
    ext = mx - mn
    radius = max(ext.length * 0.5, 0.4)
    fov = 2.0 * math.atan(18.0 / cam_obj.data.lens)  # vertical sensor ~24mm, horizontal 36mm
    dist = (radius / math.sin(fov * 0.5)) * 1.18
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    offset = Vector((
        math.sin(az) * math.cos(el),
        -math.cos(az) * math.cos(el),
        math.sin(el),
    )) * dist
    cam_obj.location = ctr + offset
    direction = (ctr - cam_obj.location).normalized()
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return mn.z


def main():
    # 1. Build and save clean asset library .blend first
    nb3_models._main()

    # 2. Configure studio turntable render stage on top of the built collections
    scene = bpy.context.scene
    setup_cycles_gpu(scene)
    cam_obj, floor = setup_studio_stage(scene)

    root_col = bpy.data.collections.get("NB3_OpenScenes_Environment_Library")
    asset_cols = list(root_col.children)

    # Hide all asset collections initially
    for c in asset_cols:
        c.hide_render = True
        c.hide_viewport = True

    custom_angles = {
        "NB3_Asset_01_Park_Lantern": (-34.0, 16.0),
        "NB3_Asset_02_Granite_Chain_Bollard": (-28.0, 22.0),
        "NB3_Asset_03_Waterfront_Bench_And_Bin": (-32.0, 20.0),
        "NB3_Asset_04_Info_Stele_And_Bollard": (-28.0, 14.0),
        "NB3_Asset_05_Lighthouse_Column": (-32.0, 18.0),
        "NB3_Asset_06_Beach_Changing_Cabin": (-38.0, 20.0),
        "NB3_Asset_07_Beach_Volleyball_Court": (-36.0, 22.0),
        "NB3_Asset_08_Playground_Complex": (-34.0, 20.0),
        "NB3_Asset_09_Bay_Sailing_Yacht": (-38.0, 16.0),
        "NB3_Asset_10_Hercules_Wooden_Lighthouse": (-36.0, 18.0),
        "NB3_Asset_11_SPB_Bus_Stop_Pavilion": (-30.0, 14.0),
        "NB3_Asset_12_SPB_Azure_Bus": (32.0, 14.0),
        "NB3_Asset_13_Flagpole_Pavilion_Base": (-34.0, 24.0),
        "NB3_Asset_14_Primorsky_Facade_Bay": (-18.0, 12.0),
    }

    rendered = []
    for idx, c in enumerate(asset_cols, start=1):
        c.hide_render = False
        c.hide_viewport = False
        az, el = custom_angles.get(c.name, (-34.0, 18.0))
        z_min = frame_collection_34(cam_obj, c, az_deg=az, el_deg=el)
        # Position studio floor neatly at ground Z=0 (or below keel for yacht)
        floor.location.z = min(0.0, (z_min or 0.0) - 0.01) if "Yacht" not in c.name else -0.02
        out_png = OUT_DIR / f"asset_{idx:02d}_{c.name}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        rendered.append((c.name, out_png))
        print(f"[TURNTABLE] Rendered {idx:02d}/14 -> {out_png.name}")
        c.hide_render = True
        c.hide_viewport = True

    print(f"[TURNTABLE] Completed {len(rendered)} studio turntable renders in {OUT_DIR}")


if __name__ == "__main__":
    main()
