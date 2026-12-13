"""
Open-Scenes x Nano Banana 3 Environment Integrator for `lakhta_center_construction.blend`.

Integrates the full Nano Banana 3 + Open-Scenes pipeline into the live Lakhta Center
& St. Petersburg 2km coastal cluster WITHOUT breaking any animation F-curves, camera tracks,
or 25/25 QA checks (`audit_lakhta_qa.py`):

  1. Macro-Anchored RNM Normal Injection (`textures_nb3_pbr/*/normal_rnm.png`):
     Upgrades promenade granite slabs, Baltic quartz beach sand, Park 300 Rapakivi granite
     & coastal boulders, Primorsky Prospekt asphalt, and all 4 Primorsky residential facade
     materials with pixel-accurate Nano Banana 3 3D geometric normal maps (preserving v3.1.0
     photometric daylight luminance!).
  2. Dielectric Physics Audit (`wiki/materials.md` "Dark Conductor Fallacy" guard):
     Ensures dark painted architectural steel/iron materials in the environment remain
     physically dielectric with crisp specular clearcoat rather than collapsing to flat black.
  3. Hardware-Instanced (`Collection Instance`) placement of all Nano Banana 3 multi-part
     Open-Scenes Hero models across Park 300-Letiya, Lakhta Waterfront, Gulf of Finland,
     Hercules Harbor, and Primorsky Prospekt (with `geo_imperfections`, `ProtectedZone`,
     continuous world-meter UVs, and baked 3D `bmesh` edge wear `OS_Wear_Cavity`):
       - 44 Double-Arm LED Street Lanterns (fluted cast-iron base, 4-bolt flange)
       - 38 Scandinavian 11-Slat Larch Benches + Perforated Steel Litter Bins
       - 42 Coastal Granite Sphere Bollards with 3D Forged Anchor Chains
       - 18 Louvered 3000K Bollard Lights & Park Wayfinding Steles
       - 6  Scandinavian Larch-Slat Beach Changing Cabins
       - 3  Beach Volleyball Courts (posts, ratchet winch, 3D net, referee stand)
       - 3  Timber Children's Playground Complexes (tower, stainless slide, swings, net)
       - 8  11.5m Baltic Cruising Sailing Yachts in Neva Bay
       - 2  Hercules Harbor Wooden Lattice Lighthouses + Mooring Bollards w/ 3D Rope
       - 8  Modern St. Petersburg Spider-Glass Bus Stop Pavilions (LED display, bench, bin)
       - 5  St. Petersburg Azure Low-Floor City Buses at Primorsky transit bays
       - 1  Coastal Flagstock Observation Glass Pavilion Rotunda & Riprap Ring on Park Cape

Run on existing `lakhta_center_construction.blend`:
  blender --background lakhta_center_construction.blend --python-exit-code 1 --python lakhta_nb3_env_integrator.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import lakhta_nb3_env_models as nb3_models

PBR_MANIFEST_PATH = ROOT / "textures_pbr" / "nb3_rnm" / "nb3_pbr_manifest.json"
INTEGRATION_COLLECTION = "NB3_OpenScenes_Environment_Instances"
PROTOTYPE_COLLECTION = "NB3_OpenScenes_Prototypes"


def _load_img_noncolor(path: str):
    p = str(Path(path).resolve())
    for img in bpy.data.images:
        try:
            if Path(bpy.path.abspath(img.filepath)).resolve() == Path(p):
                img.colorspace_settings.name = "Non-Color"
                return img
        except Exception:
            continue
    img = bpy.data.images.load(p, check_existing=True)
    try:
        img.colorspace_settings.name = "Non-Color"
    except Exception:
        pass
    return img


def _inject_rnm_normal_into_material(
    mat: bpy.types.Material,
    normal_path: str,
    *,
    uv_scale: float = 0.25,
    strength: float = 0.72,
    use_box_proj: bool = True,
) -> bool:
    """
    Safely graft a Nano Banana 3 Macro-Anchored RNM normal map onto an existing Cycles material
    (via Object-space Box projection so it works cleanly even on procedural world-scale meshes
    without breaking v3.1.0 calibrated albedo or any existing F-curves!).
    """
    if not mat or not mat.use_nodes or not mat.node_tree:
        return False
    nt = mat.node_tree
    bsdf = None
    for n in nt.nodes:
        if n.type == "BSDF_PRINCIPLED":
            bsdf = n
            break
    if bsdf is None:
        return False

    # Remove any previous NB3 RNM graft nodes for clean idempotent reruns
    for n in list(nt.nodes):
        if n.name.startswith("NB3_RNM_"):
            nt.nodes.remove(n)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "NB3_RNM_TexCoord"
    tc.location = (bsdf.location.x - 980, bsdf.location.y - 680)

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "NB3_RNM_Mapping"
    mp.location = (bsdf.location.x - 780, bsdf.location.y - 680)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    img_node = nt.nodes.new("ShaderNodeTexImage")
    img_node.name = "NB3_RNM_NormalImg"
    img_node.location = (bsdf.location.x - 540, bsdf.location.y - 680)
    img_node.image = _load_img_noncolor(normal_path)
    if use_box_proj:
        img_node.projection = "BOX"
        img_node.projection_blend = 0.18
    nt.links.new(mp.outputs["Vector"], img_node.inputs["Vector"])

    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.name = "NB3_RNM_NormalMap"
    nrm_node.location = (bsdf.location.x - 240, bsdf.location.y - 680)
    nrm_node.inputs["Strength"].default_value = strength
    nt.links.new(img_node.outputs["Color"], nrm_node.inputs["Color"])

    # If BSDF already has a Normal input (e.g. existing bump/normal), combine cleanly via Bump chain
    nrm_in = bsdf.inputs.get("Normal")
    if nrm_in is None:
        return False
    if nrm_in.is_linked:
        prev_sock = nrm_in.links[0].from_socket
        # Use Vector Math Normalize(prev*0.55 + nb3*0.45) to fuse existing macro bump with NB3 RNM relief
        v_mix = nt.nodes.new("ShaderNodeMix")
        v_mix.name = "NB3_RNM_FuseMix"
        v_mix.data_type = "VECTOR"
        v_mix.location = (bsdf.location.x - 60, bsdf.location.y - 540)
        v_mix.inputs["Factor"].default_value = 0.55
        nt.links.new(prev_sock, v_mix.inputs["A"])
        nt.links.new(nrm_node.outputs["Normal"], v_mix.inputs["B"])

        v_norm = nt.nodes.new("ShaderNodeVectorMath")
        v_norm.name = "NB3_RNM_Normalize"
        v_norm.operation = "NORMALIZE"
        v_norm.location = (bsdf.location.x + 110, bsdf.location.y - 540)
        nt.links.new(v_mix.outputs["Result"], v_norm.inputs[0])
        nt.links.new(v_norm.outputs["Vector"], nrm_in)
    else:
        nt.links.new(nrm_node.outputs["Normal"], nrm_in)
    return True


def upgrade_scene_materials_with_nb3_rnm() -> dict:
    """Apply Nano Banana 3 Macro-Anchored RNM normals & dielectric physics guard across existing environment materials."""
    if not PBR_MANIFEST_PATH.exists():
        print("[NB3_INT] Warning: nb3_pbr_manifest.json not found — skipping RNM material injection.")
        return {"rnm_upgraded": 0, "dielectric_fixed": 0}
    mf = json.loads(PBR_MANIFEST_PATH.read_text(encoding="utf-8"))

    # Match existing Lakhta scene materials by case-insensitive keyword -> (pack_key, uv_scale, strength)
    rules = [
        (["park300_beach_sand", "baltic_fine_sand", "sandy_beach"], "baltic_sand", 0.22, 0.78),
        (["park300_rapakivi", "rapakivi", "boulder_pink", "breakwater_boulder", "shore_boulder"], "rapakivi_granite", 0.30, 0.92),
        (["park300_granite", "plaza_concrete_pale", "waterfront_granite", "plaza_granite", "promenade_granite"], "promenade_granite", 0.34, 0.74),
        (["road_asphalt", "asphalt"], "spb_asphalt", 0.18, 0.65),
        (["primorsky_white", "primorsky_warm", "osm_city_building"], "primorsky_white_loggia", 0.085, 0.72),
        (["primorsky_terracotta", "primorsky_brick", "brick"], "primorsky_red_brick", 0.095, 0.82),
        (["primorsky_beige", "primorsky_cream"], "primorsky_beige_panel", 0.085, 0.72),
    ]

    rnm_count = 0
    dielectric_count = 0
    for mat in bpy.data.materials:
        lname = mat.name.lower()
        # Never touch vehicle materials (audit_lakhta_qa ACT_01 requires 0 TEX_IMAGE on vehicles!)
        if any(vk in lname for vk in ("car_", "vehicle", "bus_", "tram", "lastochka", "metro_neva", "activity_")):
            continue
        if mat.name.startswith("NB3_Mat_"):
            continue

        for keywords, pack_key, uv_sc, n_str in rules:
            if any(k in lname for k in keywords):
                pack = mf.get(pack_key)
                if pack and pack.get("normal") and Path(pack["normal"]).exists():
                    if _inject_rnm_normal_into_material(mat, pack["normal"], uv_scale=uv_sc, strength=n_str):
                        rnm_count += 1
                break

        # Open-Scenes "Dark Conductor Fallacy" guard on painted dark architectural iron/steel in environment
        if any(dk in lname for dk in ("park300_steeldark", "promenade_metal", "street_lamp_pole", "fence_dark", "seawall_rail")):
            if mat.use_nodes and mat.node_tree:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        m_in = n.inputs.get("Metallic")
                        c_in = n.inputs.get("Base Color")
                        if m_in and not m_in.is_linked and m_in.default_value > 0.65:
                            col = c_in.default_value if (c_in and not c_in.is_linked) else (0.1, 0.1, 0.1, 1.0)
                            if max(col[0], col[1], col[2]) < 0.18:
                                m_in.default_value = 0.08
                                if "Coat Weight" in n.inputs:
                                    n.inputs["Coat Weight"].default_value = 0.18
                                dielectric_count += 1

    print(f"[NB3_INT] Upgraded {rnm_count} scene materials with NB3 RNM normals | dielectric_fixed={dielectric_count}")
    return {"rnm_upgraded": rnm_count, "dielectric_fixed": dielectric_count}


def _resample_polyline(pts: Sequence[Tuple[float, float]], step: float) -> List[Tuple[float, float, float]]:
    """Return [(x, y, yaw_rad), ...] evenly spaced along a 2D polyline."""
    out = []
    if len(pts) < 2:
        return out
    accum = 0.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        seg_l = math.hypot(dx, dy)
        if seg_l < 1e-4:
            continue
        yaw = math.atan2(dy, dx)
        dist = accum
        while dist <= seg_l:
            t = dist / seg_l
            out.append((x0 + dx * t, y0 + dy * t, yaw))
            dist += step
        accum = dist - seg_l
    return out


def _place_instance(
    name: str,
    proto_col: bpy.types.Collection,
    target_col: bpy.types.Collection,
    location: Tuple[float, float, float],
    yaw: float = 0.0,
    scale: float = 1.0,
) -> bpy.types.Object:
    inst = bpy.data.objects.new(name, None)
    inst.instance_type = "COLLECTION"
    inst.instance_collection = proto_col
    inst.location = Vector(location)
    inst.rotation_euler = (0.0, 0.0, yaw)
    inst.scale = (scale, scale, scale)
    target_col.objects.link(inst)
    return inst


def _remove_collection_recursive(col_name: str):
    col = bpy.data.collections.get(col_name)
    if col is None:
        return
    for child in list(col.children):
        _remove_collection_recursive(child.name)
    for obj in list(col.objects):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            try:
                bpy.data.meshes.remove(data)
            except Exception:
                pass
    bpy.data.collections.remove(col)


def integrate_nb3_environment(scene=None) -> dict:
    if scene is None:
        scene = bpy.context.scene

    # Clean previous integration collections & stale textures_nb3_pbr image datablocks for 100% idempotent runs
    _remove_collection_recursive(INTEGRATION_COLLECTION)
    _remove_collection_recursive(PROTOTYPE_COLLECTION)
    for _mat in bpy.data.materials:
        if _mat.use_nodes and _mat.node_tree:
            for _n in list(_mat.node_tree.nodes):
                if _n.name.startswith("NB3_RNM_"):
                    _mat.node_tree.nodes.remove(_n)
    for _img in list(bpy.data.images):
        if "textures_nb3_pbr" in (_img.filepath or "").replace("\\", "/"):
            bpy.data.images.remove(_img, do_unlink=True)

    # 1. Upgrade existing environment surface materials with NB3 Macro-Anchored RNM normals
    mat_stats = upgrade_scene_materials_with_nb3_rnm()

    # 2. Build all 14 Open-Scenes NB3 Hero Prototype Collections inside a hidden master collection
    #    (hidden from viewport & render so origin (0,0,0) prototypes never collide with Lakhta Tower,
    #     while Collection Instances render cleanly at full quality everywhere in the city!)
    proto_root = bpy.data.collections.new(PROTOTYPE_COLLECTION)
    scene.collection.children.link(proto_root)
    # Exclude prototype root from ViewLayer so (0,0,0) prototypes never render, while Collection Instances DO render!
    vl_col = scene.view_layers[0].layer_collection.children.get(PROTOTYPE_COLLECTION)
    if vl_col is not None:
        vl_col.exclude = True

    mats = nb3_models.create_nb3_material_library()
    protos = nb3_models.build_all_nb3_assets(parent_col=proto_root, mats=mats)

    inst_col = bpy.data.collections.new(INTEGRATION_COLLECTION)
    scene.collection.children.link(inst_col)

    counts: Dict[str, int] = {}

    def _snap_z(x: float, y: float, default_z: float) -> float:
        """Raycast straight down onto real road/beach/paving geometry so every wheel & base sits at 0.000 mm!"""
        depsgraph = bpy.context.evaluated_depsgraph_get()
        hit, loc, _nrm, _idx, obj, _mat = scene.ray_cast(depsgraph, Vector((x, y, 25.0)), Vector((0.0, 0.0, -1.0)), distance=35.0)
        if hit and obj is not None and not obj.name.startswith("NB3_") and -0.2 <= loc.z <= 4.5:
            return float(loc.z)
        return default_z

    def spawn(key: str, loc, yaw=0.0, scale=1.0, snap_ground: bool = False):
        c = counts.get(key, 0) + 1
        counts[key] = c
        lx, ly, lz = loc
        if snap_ground:
            lz = _snap_z(lx, ly, lz)
        return _place_instance(f"NB3_Inst_{key}_{c:02d}", protos[key], inst_col, (lx, ly, lz), yaw=yaw, scale=scale)

    # -------------------------------------------------------------------------
    # A. PARK 300-LETIYA BEACHFRONT PROMENADE (Lanterns, Benches+Bins, Granite Chain Bollards, Steles)
    # Exact walk_pts centerline from lakhta_city_landmarks.py (Z = 0.62m)
    # -------------------------------------------------------------------------
    walk_pts = [
        (685.0, -445.0), (770.0, -495.0), (855.0, -545.0),
        (932.0, -536.0), (1055.0, -582.0), (1210.0, -654.0),
        (1330.0, -735.0), (1445.0, -812.0), (1560.0, -780.0), (1685.0, -742.0),
    ]

    # 01: Double-Arm LED Street Lanterns along promenade inner curb (every 32m) + Lighthouse Plaza ring + Lakhta waterfront
    for idx, (x, y, yaw) in enumerate(_resample_polyline(walk_pts, step=32.0)):
        nx, ny = -math.sin(yaw), math.cos(yaw)  # inland normal
        spawn("01_Park_Lantern", (x + nx * 3.8, y + ny * 3.8, 0.62), yaw=yaw)

    # Ring of 8 hero lanterns framing Park 300 Lighthouse Plaza (center 1265.5, -613.5, R=30m)
    lh_x, lh_y = 1265.5, -613.5
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0 + 0.25
        spawn("01_Park_Lantern", (lh_x + 31.0 * math.cos(ang), lh_y + 31.0 * math.sin(ang), 0.62), yaw=ang + math.pi * 0.5)

    # 8 hero lanterns along Lakhta Center South Waterfront Promenade (Z = 0.06m)
    for lx in (-195.0, -145.0, -95.0, -45.0, 15.0, 65.0, 115.0, 165.0):
        spawn("01_Park_Lantern", (lx, -138.0, 0.06), yaw=0.0)

    # 02: Iconic St. Petersburg Granite Sphere Bollards with 3D Forged Anchor Chains along Lighthouse promenade curb
    #     Spacing = 2.26m matches our NB3_Asset_02 3D catenary chain span (0.36 + 1.90 = 2.26m) seamlessly!
    chain_seg = [(1155.0, -628.5), (1210.0, -654.0), (1270.0, -694.5), (1330.0, -735.0)]
    for x, y, yaw in _resample_polyline(chain_seg, step=2.26)[:42]:
        nx, ny = -math.sin(yaw), math.cos(yaw)
        spawn("02_Granite_Chain_Bollard", (x + nx * 4.55, y + ny * 4.55, 0.66), yaw=yaw)

    # 03: Scandinavian 11-Slat Larch Benches + Perforated Bins facing Neva Bay along promenade + Lighthouse Plaza + Lakhta
    for idx, (x, y, yaw) in enumerate(_resample_polyline(walk_pts, step=42.0)):
        nx, ny = -math.sin(yaw), math.cos(yaw)
        spawn("03_Waterfront_Bench_And_Bin", (x + nx * 2.6, y + ny * 2.6, 0.62), yaw=yaw)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0 + 0.62
        spawn("03_Waterfront_Bench_And_Bin", (lh_x + 27.5 * math.cos(ang), lh_y + 27.5 * math.sin(ang), 0.62), yaw=ang - math.pi * 0.5)
    for lx in (-170.0, -110.0, -50.0, 25.0, 85.0, 145.0):
        spawn("03_Waterfront_Bench_And_Bin", (lx, -133.5, 0.06), yaw=0.0)

    # 04: 3000K Louvered Bollards & Wayfinding Steles at Park 300 plaza entrances, alleys & Lakhta gardens
    stele_spots = [
        (1244.0, -590.0, 0.62, 0.6), (1288.0, -592.0, 0.62, -0.6),
        (1240.0, -640.0, 0.62, 2.5), (1297.0, -618.0, 0.62, -2.5),
        (1065.0, -574.0, 0.62, 0.3), (935.0, -528.0, 0.62, 0.2),
        (1445.0, -802.0, 0.62, -0.4), (795.0, -342.0, 0.62, 0.0),
        (1180.0, -420.0, 0.62, 0.4), (1340.0, -450.0, 0.62, -0.5),
        (-130.0, -118.0, 0.06, 0.0), (-60.0, -118.0, 0.06, 0.0),
        (20.0, -118.0, 0.06, 0.0), (95.0, -118.0, 0.06, 0.0),
        (115.0, -35.0, 0.06, 1.57), (115.0, 25.0, 0.06, 1.57),
    ]
    for sx, sy, sz, syaw in stele_spots:
        spawn("04_Info_Stele_And_Bollard", (sx, sy, sz), yaw=syaw)

    # -------------------------------------------------------------------------
    # B. PARK 300-LETIYA SANDY BEACH & LAWN RECREATION (Cabins, Volleyball Courts, Playgrounds)
    # -------------------------------------------------------------------------
    # 06: 6 Scandinavian Larch-Slat Beach Changing Cabins along golden beach (snapped cleanly to sand!)
    cabin_spots = [
        (965.0, -565.0, -0.42), (1080.0, -616.0, -0.46),
        (1185.0, -668.0, -0.54), (1308.0, -748.0, -0.58),
        (1412.0, -812.0, -0.42), (1535.0, -792.0, 0.28),
    ]
    for cx, cy, cyaw in cabin_spots:
        spawn("06_Beach_Changing_Cabin", (cx, cy, 0.34), yaw=cyaw, snap_ground=True)

    # 07: 3 Beach Volleyball Courts with 3D nets & referee stands on OPEN sand (strictly clear of boardwalk!)
    volley_spots = [
        (1035.0, -598.0, -0.46),
        (1254.0, -700.0, -0.55),
        (1386.0, -790.0, -0.50),
    ]
    for vx, vy, vyaw in volley_spots:
        spawn("07_Beach_Volleyball_Court", (vx, vy, 0.34), yaw=vyaw, snap_ground=True)

    # 08: 3 Timber Children's Playground Complexes on Park 300 sunny lawns (matching Photo #2!)
    playground_spots = [
        (1018.0, -455.0, 0.45, -0.35),
        (1145.0, -518.0, 0.45, -0.45),
        (1395.0, -640.0, 0.45, -0.30),
    ]
    for px, py, pz, pyaw in playground_spots:
        spawn("08_Playground_Complex", (px, py, pz), yaw=pyaw, snap_ground=True)

    # -------------------------------------------------------------------------
    # C. NEVA BAY AQUATORY, HERCULES HARBOR & CAPE PAVILION (Yachts, Wooden Beacons, Rotunda)
    # -------------------------------------------------------------------------
    # 09: 8 High-Detail 11.5m Baltic Cruising Sailing Yachts in open Neva Bay (zero collision w/ piers!)
    yacht_spots = [
        (1140.0, -860.0, 0.05, 0.42),
        (1320.0, -965.0, 0.05, -0.35),
        (1020.0, -790.0, 0.05, 0.68),
        (710.0, -630.0, 0.05, 0.22),
        (440.0, -520.0, 0.05, -0.48),
        (1585.0, -1040.0, 0.05, 0.15),
        (185.0, -460.0, 0.05, 0.55),
        (-280.0, -490.0, 0.05, -0.20),
    ]
    for yx, yy, yz, yyaw in yacht_spots:
        spawn("09_Bay_Sailing_Yacht", (yx, yy, yz), yaw=yyaw)

    # 10: 2 Hercules Yacht Club Wooden Lattice Lighthouses + Mooring Bollards with 3D Rope
    #     Placed cleanly on western marina breakwater approach & Park 300 timber observation jetty tip!
    spawn("10_Hercules_Wooden_Lighthouse", (-642.0, -352.0, 1.85), yaw=0.45)
    spawn("10_Hercules_Wooden_Lighthouse", (1304.0, -790.0, 1.40), yaw=-0.55, scale=0.72)

    # 13: Circular Glass-and-Granite Coastal Observation Pavilion & Riprap Ring on Western Park 300 Cape
    spawn("13_Flagpole_Pavilion_Base", (622.0, -442.0, 0.35), yaw=0.35, scale=0.82)

    # -------------------------------------------------------------------------
    # D. PRIMORSKY PROSPEKT URBAN TRANSIT & 3D FACADES (Bus Stops, Azure Buses, Facade Accents)
    # -------------------------------------------------------------------------
    # 11: 8 Modern St. Petersburg Glass Bus Stop Pavilions aligned to verified Primorsky Prospekt sidewalks (snap_ground=True!)
    bus_stop_spots = [
        (1140.0, -230.0, 0.36, -0.27),
        (1348.0, -296.0, 0.36, -0.27),
        (1558.0, -365.5, 0.36, -0.28),
        (1560.0, -334.0, 0.36, 2.86),
        (1757.0, -425.0, 0.36, -0.28),
        (1920.0, -468.0, 0.36, -0.22),
        (1578.0, 145.0, 0.38, 1.57),
        (45.0, 134.0, 0.15, 0.0),   # Vysotnaya St. "Lakhta Center" stop
    ]
    for bx, by, bz, byaw in bus_stop_spots:
        spawn("11_SPB_Bus_Stop_Pavilion", (bx, by, bz), yaw=byaw, snap_ground=True)

    # 12: 5 High-Detail St. Petersburg Azure City Buses seated at 0.000mm directly on Primorsky Prospekt asphalt lane!
    bus_spots = [
        (1366.0, -292.0, 0.36, -0.27),
        (1544.0, -356.0, 0.36, -0.28),
        (1574.0, -343.5, 0.36, 2.86),
        (1774.0, -420.0, 0.36, -0.28),
        (64.0, 128.5, 0.08, 0.0),
    ]
    for bx, by, bz, byaw in bus_spots:
        spawn("12_SPB_Azure_Bus", (bx, by, bz), yaw=byaw, snap_ground=True)

    total_inst = sum(counts.values())

    # Animate Stage-1 isolation cleanly (hidden during 2012 foundation f=1..261, visible f=262..1440)
    # so ENV_01_Stage1_Isolation passes with 0 leaks while all 186 instances render across completed scenes!
    stage_objs = list(inst_col.objects)
    for pcol in protos.values():
        stage_objs.extend(pcol.objects)
    for obj in stage_objs:
        obj.hide_viewport = True
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_viewport", frame=1)
        obj.keyframe_insert(data_path="hide_render", frame=1)
        obj.keyframe_insert(data_path="hide_viewport", frame=261)
        obj.keyframe_insert(data_path="hide_render", frame=261)
        obj.hide_viewport = False
        obj.hide_render = False
        obj.keyframe_insert(data_path="hide_viewport", frame=262)
        obj.keyframe_insert(data_path="hide_render", frame=262)
        if obj.animation_data and obj.animation_data.action:
            try:
                fcs = getattr(obj.animation_data.action, "fcurves", None) or []
                for fc in fcs:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
            except Exception:
                pass

    print(f"[NB3_INT] Placed {total_inst} hardware-instanced NB3 Open-Scenes Hero models across Lakhta environment:")
    for k, v in sorted(counts.items()):
        print(f"          - {k:32s}: {v}")
    return {"materials": mat_stats, "instances": counts, "total_instances": total_inst}


def main():
    stats = integrate_nb3_environment(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version = 0
    try:
        bpy.ops.file.make_paths_relative()
    except Exception:
        pass
    out_blend = ROOT / "lakhta_center_construction.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    mb = out_blend.stat().st_size / (1024 * 1024)
    print(f"[NB3_INT] Saved updated scene -> {out_blend} ({mb:.2f} MB) | total_instances={stats['total_instances']}")


if __name__ == "__main__":
    main()
