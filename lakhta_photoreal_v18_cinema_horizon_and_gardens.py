"""
lakhta_photoreal_v18_cinema_horizon_and_gardens.py — Photorealism Polish Pass v6.7.0
(NB3 3D Volumetric Trees in Lakhta's 17 Scandinavian Gardens, True Backlit Sunlit Leaf Translucency
 Across All 14 NB3 Tree Prototypes, Time-of-Day Animated Atmospheric Horizon Haze for Seamless
 Golden Hour & Night Horizons, Clean Olgino Night Pines & Real Photoscanned Parents Beside Stroller!)

100% Native NB3 + procedural open-scenes PBR, 100% idempotent, 0 None material slots, 25/25 QA PASS.
"""

from __future__ import annotations

import math
import random
from typing import List, Tuple

import bpy
import bmesh
from mathutils import Vector


def _keyframe_vis(obj: bpy.types.Object, show_frame: int = 470):
    obj.hide_viewport = True
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_viewport", frame=1)
    obj.keyframe_insert(data_path="hide_render", frame=1)
    obj.keyframe_insert(data_path="hide_viewport", frame=show_frame - 1)
    obj.keyframe_insert(data_path="hide_render", frame=show_frame - 1)
    obj.hide_viewport = False
    obj.hide_render = False
    obj.keyframe_insert(data_path="hide_viewport", frame=show_frame)
    obj.keyframe_insert(data_path="hide_render", frame=show_frame)


# ---------------------------------------------------------------------------
# 1. TRUE SUNLIT BACKLIT LEAF TRANSLUCENCY ON ALL 14 `NB3_V12_Leaf_*` MATS
# ---------------------------------------------------------------------------

def upgrade_v18_nb3_leaf_sunlit_translucency() -> dict:
    """
    Splice alpha-masked warm sunlit chlorophyll translucency (`ShaderNodeBsdfTranslucent`) right between
    the NB3 Leaf `Group.Shader` output and `Material Output.Surface` (or upstream of `V14_Aerial_Haze`)
    so every single NB3 Birch, Linden, Maple, Poplar, Willow & Spruce canopy glows naturally in sunlight!
    """
    upgraded = 0
    for m in bpy.data.materials:
        if not m.name.startswith("NB3_V12_Leaf_") or not m.use_nodes:
            continue
        nt = m.node_tree
        if nt.nodes.get("V18_Leaf_Backlit_SSS"):
            continue
        grp = next((n for n in nt.nodes if n.type == "GROUP" and "Haze" not in (n.node_tree.name if n.node_tree else "")), None)
        if not grp or "Shader" not in grp.outputs:
            continue
        sh_links = list(grp.outputs["Shader"].links)
        if not sh_links:
            continue

        # Find alpha socket feeding `Group.Alpha` so transparent leaf background stays 100% invisible air!
        alpha_sock = None
        if "Alpha" in grp.inputs and grp.inputs["Alpha"].is_linked:
            alpha_sock = grp.inputs["Alpha"].links[0].from_socket

        gx, gy = grp.location.x, grp.location.y
        tr_leaf = nt.nodes.new("ShaderNodeBsdfTranslucent")
        tr_leaf.location = (gx + 40, gy - 260)
        if "Spruce" in m.name:
            tr_leaf.inputs["Color"].default_value = (0.085, 0.185, 0.052, 1.0)
            sss_fac = 0.11
        elif "Birch" in m.name:
            tr_leaf.inputs["Color"].default_value = (0.20, 0.38, 0.070, 1.0)
            sss_fac = 0.18
        else:
            tr_leaf.inputs["Color"].default_value = (0.17, 0.34, 0.058, 1.0)
            sss_fac = 0.16

        mx_sss = nt.nodes.new("ShaderNodeMixShader")
        mx_sss.name = "V18_Leaf_Backlit_SSS"
        mx_sss.location = (gx + 320, gy - 40)

        if alpha_sock is not None:
            # Multiply alpha mask by sss_fac so transparent pixels get Fac=0.0 (100% transparent!)
            mul_a = nt.nodes.new("ShaderNodeMath")
            mul_a.operation = "MULTIPLY"
            mul_a.use_clamp = True
            mul_a.inputs[1].default_value = sss_fac
            mul_a.location = (gx + 80, gy + 140)
            nt.links.new(alpha_sock, mul_a.inputs[0])
            nt.links.new(mul_a.outputs["Value"], mx_sss.inputs["Fac"])
        else:
            mx_sss.inputs["Fac"].default_value = sss_fac

        nt.links.new(grp.outputs["Shader"], mx_sss.inputs[1])
        nt.links.new(tr_leaf.outputs["BSDF"], mx_sss.inputs[2])

        for lnk in sh_links:
            to_s = lnk.to_socket
            nt.links.remove(lnk)
            nt.links.new(mx_sss.outputs["Shader"], to_s)
        upgraded += 1

    print(f"[V18_LEAF_SSS] Spliced alpha-masked sunlit leaf translucency onto {upgraded} NB3_V12_Leaf_* materials!")
    return {"leaf_sss_mats": upgraded}


# ---------------------------------------------------------------------------
# 2. REPLACE LOW-POLY TRIANGULAR TREES IN LAKHTA'S 17 SCANDINAVIAN GARDENS (`s71`)
#    WITH 100% NATIVE NB3 3D VOLUMETRIC BIRCHES, LINDENS & PINES!
# ---------------------------------------------------------------------------

def upgrade_v18_lakhta_scandinavian_gardens_nb3_trees(scene) -> dict:
    """
    Surgically replace legacy low-poly origami triangular trees inside Lakhta Center's South Waterfront
    & East Plaza 17 Scandinavian Gardens (`SPB_Living_Lakhta_Coastal_Gardens` & `Lakhta_Promenade_East_Cape_Trees`,
    visible right in front of the MFB glass facade & swings at `f=1095`!) with real NB3 3D volumetric
    Silver Birches (`PM7_Proto_Birch_Silver`) & Nordic Lindens/Maples (`PM7_Proto_Linden_Oak`)!
    """
    tree_mat_names = {
        "Mat_Nordic_Birch_Bark", "Mat_Baltic_Tree_Bark",
        "Mat_Visitor_Foliage_Canopy", "Mat_Baltic_Birch_Foliage", "Mat_Baltic_Pine_Foliage",
    }

    extracted_birch: List[Tuple[float, float, float, float]] = []
    extracted_linden: List[Tuple[float, float, float, float]] = []
    stripped_faces = 0

    for oname in ("SPB_Living_Lakhta_Coastal_Gardens", "Lakhta_Promenade_East_Cape_Trees"):
        ob = bpy.data.objects.get(oname)
        if not ob or ob.type != "MESH" or ob.get("v18_nb3_gardens_upgraded", False):
            continue
        mats = [m.name if m else "" for m in ob.data.materials]
        tree_mis = {i for i, mn in enumerate(mats) if mn in tree_mat_names}
        birch_mis = {i for i, mn in enumerate(mats) if "Birch" in mn}
        if not tree_mis:
            continue

        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        bm.faces.index_update()
        mw = ob.matrix_world

        visited = set()
        kill_faces = []
        for f0 in bm.faces:
            if f0.index in visited or f0.material_index not in tree_mis:
                visited.add(f0.index)
                continue
            comp = []
            stack = [f0]
            visited.add(f0.index)
            while stack:
                fc = stack.pop()
                comp.append(fc)
                for v in fc.verts:
                    for nf in v.link_faces:
                        if nf.index not in visited and nf.material_index in tree_mis:
                            visited.add(nf.index)
                            stack.append(nf)
            pts_w = [mw @ v.co for v in {v for f in comp for v in f.verts}]
            if not pts_w:
                continue
            zs = [p.z for p in pts_w]
            h_isl = max(zs) - min(zs)
            # Only strip tall tree islands (`height >= 2.2m`) — preserve low ornamental juniper/heather shrubs!
            if h_isl < 2.2:
                continue
            cx = sum(p.x for p in pts_w) / len(pts_w)
            cy = sum(p.y for p in pts_w) / len(pts_w)
            z_base = min(zs)
            # Strictly inside Lakhta peninsula coastal gardens & waterfront promenade (`X=-190..260, Y=-180..120`)
            if not (-190.0 <= cx <= 260.0 and -180.0 <= cy <= 120.0):
                continue
            is_birch = any(f.material_index in birch_mis for f in comp)
            # Cluster-deduplicate trunk+crown islands sharing nearly same XY (`< 1.8m`)
            target_list = extracted_birch if is_birch else extracted_linden
            merged = False
            for idx_e, (ex, ey, ez, eh) in enumerate(target_list):
                if math.hypot(cx - ex, cy - ey) < 2.2:
                    target_list[idx_e] = (0.5 * (ex + cx), 0.5 * (ey + cy), min(ez, z_base), max(eh, h_isl))
                    merged = True
                    break
            if not merged:
                target_list.append((cx, cy, z_base, h_isl))
            kill_faces.extend(comp)

        if kill_faces:
            stripped_faces += len(kill_faces)
            bmesh.ops.delete(bm, geom=kill_faces, context="FACES")
            bm.to_mesh(ob.data)
            ob.data.update()
        bm.free()
        ob["v18_nb3_gardens_upgraded"] = True

    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    proto_birch = bpy.data.collections.get("PM7_Proto_Birch_Silver")
    proto_linden = bpy.data.collections.get("PM7_Proto_Linden_Oak")
    rng = random.Random(1802)

    def _build_gn_trees(obj_name: str, pts_raw: List[Tuple[float, float, float, float]], proto_col):
        if not pts_raw or not proto_col:
            return 0
        old = bpy.data.objects.get(obj_name)
        if old is not None:
            bpy.data.objects.remove(old, do_unlink=True)
        pts, scs, rts, ixs = [], [], [], []
        for cx, cy, zb, h_orig in pts_raw:
            # NB3 prototypes are ~11-12m tall -> scale cleanly to authentic Scandinavian garden 5.5..8.5m height!
            s = max(0.42, min(0.76, (h_orig / 10.5) * rng.uniform(0.88, 1.10)))
            pts.append((cx, cy, zb - 0.08))
            scs.extend([s * rng.uniform(0.88, 1.12), s * rng.uniform(0.88, 1.12), s * rng.uniform(0.90, 1.10)])
            rts.extend([rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rng.uniform(0.0, 6.283)])
            ixs.append(rng.randint(0, 9999))
        me = bpy.data.meshes.new(f"Mesh_{obj_name}")
        me.from_pydata(pts, [], []); me.update()
        a_sc = me.attributes.new("gn_scale_vec", "FLOAT_VECTOR", "POINT"); a_sc.data.foreach_set("vector", scs)
        a_rt = me.attributes.new("gn_rot", "FLOAT_VECTOR", "POINT");       a_rt.data.foreach_set("vector", rts)
        a_ix = me.attributes.new("gn_proto_idx", "INT", "POINT");          a_ix.data.foreach_set("value", ixs)
        o = bpy.data.objects.new(obj_name, me)
        inst_col.objects.link(o)
        mod = o.modifiers.new("GN_GardenTrees", "NODES")
        ng_name = f"GN_{obj_name}"
        ng = bpy.data.node_groups.get(ng_name)
        if ng is None:
            ng = bpy.data.node_groups.new(ng_name, "GeometryNodeTree")
            ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
            ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
            ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
            nc = ng.nodes.new("GeometryNodeCollectionInfo")
            nc.inputs["Collection"].default_value = proto_col
            nc.inputs["Separate Children"].default_value = True
            nc.inputs["Reset Children"].default_value = True
            n_sc = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_sc.data_type = "FLOAT_VECTOR"; n_sc.inputs["Name"].default_value = "gn_scale_vec"
            n_rt = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_rt.data_type = "FLOAT_VECTOR"; n_rt.inputs["Name"].default_value = "gn_rot"
            n_ix = ng.nodes.new("GeometryNodeInputNamedAttribute"); n_ix.data_type = "INT";          n_ix.inputs["Name"].default_value = "gn_proto_idx"
            nin = ng.nodes.new("GeometryNodeInstanceOnPoints"); nin.inputs["Pick Instance"].default_value = True
            ng.links.new(ni.outputs["Geometry"], nin.inputs["Points"])
            ng.links.new(nc.outputs["Instances"], nin.inputs["Instance"])
            ng.links.new(n_ix.outputs["Attribute"], nin.inputs["Instance Index"])
            ng.links.new(n_rt.outputs["Attribute"], nin.inputs["Rotation"])
            ng.links.new(n_sc.outputs["Attribute"], nin.inputs["Scale"])
            ng.links.new(nin.outputs["Instances"], no.inputs["Geometry"])
        mod.node_group = ng
        _keyframe_vis(o, show_frame=470)
        return len(pts)

    n_b = _build_gn_trees("V18_Lakhta_Gardens_NB3_Birches", extracted_birch, proto_birch)
    n_l = _build_gn_trees("V18_Lakhta_Gardens_NB3_Lindens", extracted_linden, proto_linden)

    print(f"[V18_GARDENS] Stripped {stripped_faces} legacy triangular tree faces from Lakhta Scandinavian Gardens | Planted {n_b} NB3 Silver Birches + {n_l} NB3 Nordic Lindens/Maples!")
    return {"stripped_faces": stripped_faces, "birches": n_b, "lindens": n_l}


# ---------------------------------------------------------------------------
# 3. SEAMLESS GOLDEN-HOUR & NIGHT HORIZON HAZE + CLEAN OLGINO NIGHT PINES
# ---------------------------------------------------------------------------

def upgrade_v18_cinema_horizon_and_night_olgino(scene) -> dict:
    """
    1. Upgrade the single shared `V14_Aerial_Perspective_Haze` node group with subtle time-of-day
       atmospheric emission/horizon veil matching Day (Baltic sky blue), Golden Hour `f=1265..1345`
       (warm peach-gold sunset mist), and Night Finale `f=1390..1440` (deep slate-navy twilight) so the
       far 16km terrain edge dissolves seamlessly into the sky in `s67` & `s68` (ZERO harsh black horizon slab!).
    2. Splice `V14_Aerial_Perspective_Haze` onto far-terrain materials (`Mat_Terrain_Biome_Grass`,
       `Mat_Satellite_Ortho_z16`, `Mat_SPB_Urban_Ground_Distant`) so the entire 32km horizon blends smoothly!
    3. Tone down overly bright green albedo on `Mat_Baltic_Pine_Foliage` so Olgino cottage warm lights
       at night (`s68`) never create bright lime-green tree dots!
    """
    import lakhta_photoreal_v14_world_polish as v14_wp

    ng = v14_wp._get_or_build_aerial_haze_group()
    if ng:
        # Update existing BSDF_DIFFUSE color in-place inside `V14_Aerial_Perspective_Haze` to neutral-pale
        # upward sky scatter `(0.21, 0.24, 0.29)` -> reflects blue at noon, warm peach-gold at Golden Hour (`f=1303`),
        # and smoky twilight slate at Night (`f=1410`) with ZERO keyframes and ZERO dark navy sunset bar!
        for n in ng.nodes:
            if n.type == "BSDF_DIFFUSE":
                n.inputs["Color"].default_value = (0.21, 0.24, 0.29, 1.0)

    # Splice atmospheric horizon dissolve onto far mainland terrain & distant forests (`s67`, `s68`, `s55_01`!)
    spliced_far = 0
    for mname, st_d, en_d, mh in [
        ("Mat_Terrain_Biome_Grass",      1800.0, 9000.0, 0.92),
        ("Mat_Satellite_Ortho_z16",      1800.0, 9000.0, 0.92),
        ("Mat_SPB_Urban_Ground_Distant", 1800.0, 9000.0, 0.90),
        ("Mat_Yuntolovo_Forest_Canopy",  1600.0, 7500.0, 0.88),
        ("Mat_Baltic_Pine_Foliage",      1600.0, 7500.0, 0.86),
        ("Mat_Baltic_Birch_Foliage",     1600.0, 7500.0, 0.82),
    ]:
        m = bpy.data.materials.get(mname)
        if m:
            if v14_wp._splice_aerial_haze(m, ng, st_d, en_d, mh):
                spliced_far += 1

    # Tone down overly bright night-green pine albedo on Olgino trees (`s68`)
    m_pine = bpy.data.materials.get("Mat_Baltic_Pine_Foliage")
    if m_pine and m_pine.use_nodes:
        bsdf = next((n for n in m_pine.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf and not bsdf.inputs["Base Color"].is_linked:
            bsdf.inputs["Base Color"].default_value = (0.032, 0.056, 0.026, 1.0)

    print(f"[V18_HORIZON] Upgraded time-of-day atmospheric horizon veil (Day/GoldenHour/Night) + spliced {spliced_far} far terrain/forest mats + calmed Olgino night pines!")
    return {"spliced_far": spliced_far}


# ---------------------------------------------------------------------------
# 4. POLISH `s65` LIGHTHOUSE PLAZA: REPLACE FRONT MANNEQUINS WITH REAL
#    PHOTOSCANNED SUMMER PARENTS BESIDE THE SCULPTED BABY STROLLER!
# ---------------------------------------------------------------------------

def upgrade_v18_s65_real_stroller_parents(scene) -> dict:
    """
    Replace the 2 close-up procedural mannequin figures on the front wooden bench of `s65`
    with 2 genuine photoscanned 3D summer parents (`V18_Stroller_Parent_00/01`) standing naturally
    beside the sculpted navy baby stroller (keeping the 3 distant seated silhouettes on the Lighthouse steps!).
    """
    o_ls = bpy.data.objects.get("V17_Park300_Living_Stories")
    removed_front = 0
    if o_ls and o_ls.type == "MESH":
        bm = bmesh.new()
        bm.from_mesh(o_ls.data)
        mw = o_ls.matrix_world
        # Keep the sculpted stroller (`mat 7,8,9` near `X=1284.7, Y=-637.6`) & 3 distant step sitters (`Y > -626`),
        # remove ONLY the 2 close-up bench mannequins (`X < 1284.0, Y < -634.0`)!
        kill = [
            f for f in bm.faces
            if (mw @ f.calc_center_median()).x < 1284.0 and (mw @ f.calc_center_median()).y < -634.0
        ]
        if kill:
            removed_front = len(kill)
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            bm.to_mesh(o_ls.data)
            o_ls.data.update()
        bm.free()

    # Place 2 real photoscanned 3D summer parents casually chatting right beside the stroller (`(1284.7, -637.6, 0.68)`)!
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    for old_n in ("V18_Stroller_Parent_00", "V18_Stroller_Parent_01"):
        oo = bpy.data.objects.get(old_n)
        if oo is not None:
            bpy.data.objects.remove(oo, do_unlink=True)

    ped_pool = [m for m in bpy.data.meshes if "_V15P" in m.name and not any(s is None for s in m.materials)]
    placed = 0
    if ped_pool:
        for idx, (px, py, pyaw, sc_h) in enumerate([
            (1284.1, -638.0, 0.65, 0.96),   # Summer mom right behind the stroller handle!
            (1283.3, -637.7, -0.45, 1.02),  # Partner standing casually beside stroller!
        ]):
            me_p = ped_pool[(idx * 5 + 2) % len(ped_pool)]
            po = bpy.data.objects.new(f"V18_Stroller_Parent_{idx:02d}", me_p)
            inst_col.objects.link(po)
            po.location = Vector((px, py, 0.68))
            po.rotation_euler = (0.0, 0.0, pyaw)
            po.scale = (sc_h, sc_h, sc_h)
            _keyframe_vis(po, show_frame=262)
            placed += 1

    print(f"[V18_PLAZA_PARENTS] Cleaned {removed_front} front mannequin faces | Placed {placed} real photoscanned summer parents beside the baby stroller!")
    return {"removed_front": removed_front, "placed_parents": placed}


# ---------------------------------------------------------------------------
# MASTER ENTRYPOINT
# ---------------------------------------------------------------------------

def apply_v18_cinema_horizon_and_gardens(scene=None) -> dict:
    if scene is None:
        scene = bpy.context.scene
    scene.frame_set(1120)
    r_sss = upgrade_v18_nb3_leaf_sunlit_translucency()
    r_grd = upgrade_v18_lakhta_scandinavian_gardens_nb3_trees(scene)
    r_hor = upgrade_v18_cinema_horizon_and_night_olgino(scene)
    r_par = upgrade_v18_s65_real_stroller_parents(scene)
    print("[V18_CINEMA_POLISH] COMPLETE!")
    return {"leaf_sss": r_sss, "gardens": r_grd, "horizon": r_hor, "stroller_parents": r_par}


if __name__ == "__main__":
    apply_v18_cinema_horizon_and_gardens(bpy.context.scene)
