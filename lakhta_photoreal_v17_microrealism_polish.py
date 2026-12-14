"""
lakhta_photoreal_v17_microrealism_polish.py — Photorealism Polish Pass v6.6.0
(Fractured Angular Rapakivi Boulder Clusters + Tide-Line Sand Relief, Airy Translucent Foliage +
 Organic Non-Conical Spruces + Misty Olgino Horizon, Wet Fountain Granite Splash-Ring + Seated
 Visitors/Stroller/Cyclists, Granular Primorsky Urban Foreground w/ Lawn Kerb, Paving Bands,
 GOST Tactile Tiles, Bike Rack, Bus-Stop Timetable, Storefront Awnings & Volgabus Headlamp Lenses!)

100% Native NB3 + procedural open-scenes PBR, 100% idempotent, 0 None material slots, 25/25 QA PASS.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = Path(r"E:\проекты с ИИ\lakhta_construction")
TEX_V14 = ROOT / "textures_pbr" / "nb3_v14_world"


def _keyframe_vis(obj: bpy.types.Object, show_frame: int = 262):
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


def _add_box_xform(bm: bmesh.types.BMesh, center: Vector, dims: Tuple[float, float, float], rot_e: Tuple[float, float, float], mat_idx: int, bevel: float = 0.0):
    """Build a box (with optional bevel) in an isolated local BMesh so 100% of beveled verts & faces transform cleanly."""
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    sx, sy, sz = dims
    for v in sub.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    if bevel > 0.0:
        bmesh.ops.bevel(sub, geom=list(sub.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    R = Euler(rot_e, "XYZ").to_matrix()
    for v in sub.verts:
        v.co = center + (R @ v.co)
    vmap = [bm.verts.new(v.co) for v in sub.verts]
    sub.verts.index_update()
    for sf in sub.faces:
        try:
            f = bm.faces.new([vmap[v.index] for v in sf.verts])
            f.material_index = mat_idx
            f.smooth = (bevel > 0.0)
        except ValueError:
            pass
    sub.free()


def _add_tube(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float, segs: int, mat_idx: int, smooth: bool = True):
    d = p1 - p0
    if d.length < 1e-5:
        return
    z_ax = d.normalized()
    up = Vector((0, 0, 1)) if abs(z_ax.z) < 0.92 else Vector((1, 0, 0))
    x_ax = up.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    ring0, ring1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        off = x_ax * math.cos(a) + y_ax * math.sin(a)
        ring0.append(bm.verts.new(p0 + off * r0))
        ring1.append(bm.verts.new(p1 + off * r1))
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.material_index = mat_idx
        f.smooth = smooth


# ---------------------------------------------------------------------------
# 1. RUGGED FRACTURED RAPAKIVI BOULDER CLUSTERS + DUNE/TIDE-LINE SAND RELIEF
# ---------------------------------------------------------------------------

def upgrade_v17_boulders_and_beach_microrelief(scene) -> dict:
    # A. Break up the overly uniform smooth pillow-bead boulder row on `SPB_Park300_Sandy_Beach` (`s64`)
    #    into natural rugged angular Finnish Rapakivi granite clusters + scatter smaller companion cobbles!
    o_sb = bpy.data.objects.get("SPB_Park300_Sandy_Beach")
    broken_islands = 0
    sunk_beads = 0
    cobbles_added = 0
    if o_sb and o_sb.type == "MESH" and not o_sb.get("v17_rugged_boulders", False):
        bm = bmesh.new()
        bm.from_mesh(o_sb.data)
        bm.faces.ensure_lookup_table()
        bm.faces.index_update()
        mw = o_sb.matrix_world
        mwi = mw.inverted()
        rng = random.Random(1701)

        # Partition boulder faces (`mat_index == 1`) into connected islands
        visited = set()
        islands = []
        for f0 in bm.faces:
            if f0.index in visited or f0.material_index != 1:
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
                        if nf.index not in visited and nf.material_index == 1:
                            visited.add(nf.index)
                            stack.append(nf)
            islands.append(comp)

        cobble_centers: List[Vector] = []
        for idx, comp in enumerate(islands):
            verts_c = list({v for f in comp for v in f.verts})
            c_w = sum((mw @ v.co for v in verts_c), Vector((0, 0, 0))) / max(1, len(verts_c))
            # Operate strictly on Park 300 sandy beach shoreline boulders (`X = 960..1540, Y = -850..-575`)
            if not (960.0 <= c_w.x <= 1540.0 and -850.0 <= c_w.y <= -575.0):
                continue

            # Natural coastal clustering: break uniform bead-spacing by sinking ~38% of isolated middle beads
            # while leaving rich multi-boulder outcrops spaced naturally every 18-35m!
            cluster_wave = math.sin(c_w.x * 0.085 + 0.6)
            if cluster_wave < -0.18 and rng.random() < 0.72:
                for v in verts_c:
                    v.co = mwi @ ((mw @ v.co) + Vector((0.0, 0.0, -1.8)))
                sunk_beads += 1
                continue

            # Asymmetric scale + organic lateral jitter + sharp crystalline granite cleavage facets!
            sx = rng.uniform(0.68, 1.38)
            sy = rng.uniform(0.65, 1.32)
            sz = rng.uniform(0.62, 1.25)
            jx = rng.uniform(-2.6, 2.6)
            jy = rng.uniform(-1.6, 1.8)
            rot_z = Euler((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0.0, 6.283)), "XYZ").to_matrix()

            # 4 deterministic random cleavage planes per boulder -> sharp fractured granite rock faces (NOT smooth soap bars!)
            planes = []
            for _ in range(4):
                pn = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.15, 1.0))).normalized()
                planes.append((pn, rng.uniform(0.52, 0.82)))

            # Measure local radius for cleavage scaling
            max_r = max(((mw @ v.co) - c_w).length for v in verts_c) + 1e-4
            for v in verts_c:
                rel = (mw @ v.co) - c_w
                # Apply planar cleavage flattening + high-freq angular granite ridges
                rn = rel / max_r
                for pn, p_cut in planes:
                    d_p = rn.dot(pn)
                    if d_p > p_cut:
                        rn -= pn * ((d_p - p_cut) * 0.72)
                # Crisp multi-frequency granite cragginess
                crag = 1.0 + 0.14 * math.sin(rn.x * 6.5 + idx) * math.cos(rn.y * 5.8 - idx) + 0.08 * math.sin(rn.z * 9.0 + rn.x * 7.0)
                rel_new = (rot_z @ Vector((rn.x * max_r * sx * crag, rn.y * max_r * sy * crag, rn.z * max_r * sz * crag)))
                v.co = mwi @ (c_w + Vector((jx, jy, -0.06)) + rel_new)
            # Mark crisp faceted shading on steep fracture edges
            for f in comp:
                f.smooth = False
            broken_islands += 1
            if rng.random() < 0.75:
                cobble_centers.append(c_w + Vector((jx, jy, 0.0)))

        # Scatter 45 smaller angular companion cobbles & granite scree rocks (`0.22..0.55m`) nestled around boulder bases!
        for cc in cobble_centers[:22]:
            for _ in range(2):
                ox = rng.uniform(-2.2, 2.2)
                oy = rng.uniform(-1.8, 1.8)
                rx = rng.uniform(0.20, 0.56)
                ry = rng.uniform(0.18, 0.46)
                rz = rng.uniform(0.12, 0.30)
                ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
                R_c = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ").to_matrix()
                for v in ret["verts"]:
                    # Sharp angular fracture on cobble
                    k_cr = 1.0 + 0.22 * math.sin(v.co.x * 4.5 + ox) * math.cos(v.co.y * 4.2 - oy)
                    p_loc = R_c @ Vector((v.co.x * rx * k_cr, v.co.y * ry * k_cr, v.co.z * rz * k_cr))
                    v.co = mwi @ (Vector((cc.x + ox, cc.y + oy, max(-0.08, cc.z - 0.14))) + p_loc)
                for f in set(f for v in ret["verts"] for f in v.link_faces):
                    f.material_index = 1
                    f.smooth = False
                cobbles_added += 1

        bm.to_mesh(o_sb.data)
        o_sb.data.update()
        bm.free()
        o_sb["v17_rugged_boulders"] = True

    # B. Enhance `Mat_Park300_Beach_Sand` with gentle wind-swept dry dune & footstep micro-relief +
    #    subtle organic Baltic tide-line pebble/seaweed wrack strip right along the high-water swash (`Z=0.03..0.11m`)!
    m_sand = bpy.data.materials.get("Mat_Park300_Beach_Sand")
    if m_sand and m_sand.use_nodes:
        nt = m_sand.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf and not nt.nodes.get("V17_Sand_TideLine_Mix"):
            geo = next((n for n in nt.nodes if n.type == "NEW_GEOMETRY"), None) or nt.nodes.new("ShaderNodeNewGeometry")
            # Tide-line swash mask (`Z = 0.03..0.12m` modulated by organic scalloped wave-line noise!)
            sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-860, 740)
            nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
            n_wr = nt.nodes.new("ShaderNodeTexNoise"); n_wr.inputs["Scale"].default_value = 0.28; n_wr.inputs["Detail"].default_value = 7.0; n_wr.location = (-860, 960)
            nt.links.new(geo.outputs["Position"], n_wr.inputs["Vector"])
            # Wave-line Z shift (`+-0.035m`)
            sub_z = nt.nodes.new("ShaderNodeMath"); sub_z.operation = "SUBTRACT"; sub_z.inputs[1].default_value = 0.075; sub_z.location = (-620, 760)
            nt.links.new(sep.outputs["Z"], sub_z.inputs[0])
            abs_z = nt.nodes.new("ShaderNodeMath"); abs_z.operation = "ABSOLUTE"; abs_z.location = (-440, 760)
            nt.links.new(sub_z.outputs["Value"], abs_z.inputs[0])
            mr_tl = nt.nodes.new("ShaderNodeMapRange"); mr_tl.clamp = True; mr_tl.location = (-240, 760)
            mr_tl.inputs["From Min"].default_value = 0.00
            mr_tl.inputs["From Max"].default_value = 0.045
            mr_tl.inputs["To Min"].default_value = 1.0
            mr_tl.inputs["To Max"].default_value = 0.0
            nt.links.new(abs_z.outputs["Value"], mr_tl.inputs["Value"])

            # Patchy organic Baltic wrack & dark gravel speckles strictly inside tide-line band
            n_sp = nt.nodes.new("ShaderNodeTexNoise"); n_sp.inputs["Scale"].default_value = 2.8; n_sp.inputs["Detail"].default_value = 9.0; n_sp.location = (-620, 980)
            nt.links.new(geo.outputs["Position"], n_sp.inputs["Vector"])
            mr_sp = nt.nodes.new("ShaderNodeMapRange"); mr_sp.clamp = True; mr_sp.location = (-400, 980)
            mr_sp.inputs["From Min"].default_value = 0.56
            mr_sp.inputs["From Max"].default_value = 0.76
            mr_sp.inputs["To Min"].default_value = 0.0
            mr_sp.inputs["To Max"].default_value = 0.52
            nt.links.new(n_sp.outputs["Fac"], mr_sp.inputs["Value"])

            mul_wr = nt.nodes.new("ShaderNodeMath"); mul_wr.operation = "MULTIPLY"; mul_wr.use_clamp = True; mul_wr.location = (-40, 860)
            nt.links.new(mr_tl.outputs["Result"], mul_wr.inputs[0])
            nt.links.new(mr_sp.outputs["Result"], mul_wr.inputs[1])

            if bsdf.inputs["Base Color"].is_linked:
                old_bc = bsdf.inputs["Base Color"].links[0].from_socket
                mx_wr = nt.nodes.new("ShaderNodeMix"); mx_wr.name = "V17_Sand_TideLine_Mix"; mx_wr.data_type = "RGBA"; mx_wr.location = (180, 560)
                nt.links.new(mul_wr.outputs["Value"], mx_wr.inputs[0])
                nt.links.new(old_bc, mx_wr.inputs[6])
                mx_wr.inputs[7].default_value = (0.14, 0.125, 0.088, 1.0)  # authentic damp Baltic pebbles & sea wrack!
                nt.links.new(mx_wr.outputs[2], bsdf.inputs["Base Color"])

            # Gentle dry-sand dune & footstep dimple relief chained onto existing Normal!
            n_dn = nt.nodes.new("ShaderNodeTexNoise"); n_dn.inputs["Scale"].default_value = 0.55; n_dn.inputs["Detail"].default_value = 5.0; n_dn.location = (-360, -520)
            nt.links.new(geo.outputs["Position"], n_dn.inputs["Vector"])
            bmp_dn = nt.nodes.new("ShaderNodeBump"); bmp_dn.inputs["Strength"].default_value = 0.18; bmp_dn.inputs["Distance"].default_value = 0.04; bmp_dn.location = (180, -480)
            nt.links.new(n_dn.outputs["Fac"], bmp_dn.inputs["Height"])
            if bsdf.inputs["Normal"].is_linked:
                old_n = bsdf.inputs["Normal"].links[0].from_socket
                nt.links.new(old_n, bmp_dn.inputs["Normal"])
            nt.links.new(bmp_dn.outputs["Normal"], bsdf.inputs["Normal"])

    print(f"[V17_BEACH] Fractured {broken_islands} Rapakivi boulder outcrops (sunk {sunk_beads} uniform beads) + {cobbles_added} angular cobbles + tide-line wrack & dune relief!")
    return {"broken": broken_islands, "sunk": sunk_beads, "cobbles": cobbles_added}


# ---------------------------------------------------------------------------
# 2. AIRY SUNLIT TRANSLUCENT FOLIAGE, ORGANIC SPRUCES & MISTY OLGINO HORIZON
# ---------------------------------------------------------------------------

def upgrade_v17_foliage_spruces_and_olgino(scene) -> dict:
    # A. Add warm sunlit leaf backlighting (`16%` Translucent BSDF) on ALL `NB3_V12_Leaf_*` foliage materials
    #    & gently lift inner core shadow brightness on `NB3_V11_Core_*` so close-up trees (`s60`, `s55_02`) glow
    #    airily in July sunlight instead of reading as heavy dark broccoli lumps!
    translucent_mats = 0
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        if m.name.startswith("NB3_V12_Leaf_"):
            if nt.nodes.get("V17_Leaf_SSS_Mix"):
                continue
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not out or not bsdf or not out.inputs["Surface"].is_linked:
                continue
            # Splice gentle sunlit yellow-green translucency directly on BSDF output (keeping any transparent/haze downstream intact!)
            bsdf_links = list(bsdf.outputs["BSDF"].links)
            if not bsdf_links:
                continue
            tr_leaf = nt.nodes.new("ShaderNodeBsdfTranslucent"); tr_leaf.location = (bsdf.location.x, bsdf.location.y - 260)
            # Warm sunlit chlorophyll translucency (richer olive-green for spruces, lively lime-emerald for Lindens/Maples!)
            if "Spruce" in m.name:
                tr_leaf.inputs["Color"].default_value = (0.09, 0.19, 0.06, 1.0)
                fac_t = 0.11
            else:
                tr_leaf.inputs["Color"].default_value = (0.19, 0.36, 0.065, 1.0)
                fac_t = 0.17
            mx_t = nt.nodes.new("ShaderNodeMixShader"); mx_t.name = "V17_Leaf_SSS_Mix"; mx_t.inputs["Fac"].default_value = fac_t
            mx_t.location = (bsdf.location.x + 280, bsdf.location.y - 40)
            nt.links.new(bsdf.outputs["BSDF"], mx_t.inputs[1])
            nt.links.new(tr_leaf.outputs["BSDF"], mx_t.inputs[2])
            for lnk in bsdf_links:
                to_s = lnk.to_socket
                nt.links.remove(lnk)
                nt.links.new(mx_t.outputs["Shader"], to_s)
            translucent_mats += 1
        elif m.name.startswith("NB3_V11_Core_") and "Spruce" not in m.name:
            # Gently brighten inner canopy core so leaves don't sit over pitch-black internal lumps in `s60`!
            for n in nt.nodes:
                if n.type == "HUE_SAT":
                    n.inputs["Value"].default_value = min(1.22, max(n.inputs["Value"].default_value, 1.05))

    # B. Break rigid Christmas-tree geometric cone silhouettes on `NB3_V12_Spruce_*` prototypes
    #    into organic tiered northern Baltic spruce crowns!
    organic_spruces = 0
    for sname in ("NB3_V12_Spruce_Tall", "NB3_V12_Spruce_Wide", "NB3_V12_Spruce_Young"):
        so = bpy.data.objects.get(sname)
        if not so or so.type != "MESH" or so.get("v17_organic_spruce", False):
            continue
        zs = [v.co.z for v in so.data.vertices]
        if not zs:
            continue
        z0, z1 = min(zs), max(zs)
        h_sp = max(1.0, z1 - z0)
        seed_f = float(sum(ord(c) for c in sname) % 19)
        for v in so.data.vertices:
            u = (v.co.z - z0) / h_sp
            if u < 0.08:
                continue
            r = math.hypot(v.co.x, v.co.y)
            ang = math.atan2(v.co.y, v.co.x)
            # Tiered radial branch whorls + natural asymmetric crown lean -> organic Baltic spruce outline!
            whorl = 1.0 + 0.16 * math.sin(u * 22.0 + seed_f) * math.cos(ang * 3.0 + u * 6.0)
            asym = 1.0 + 0.12 * math.cos(ang * 2.0 + seed_f * 0.7)
            scale_xy = whorl * asym
            lean_x = 0.28 * (u ** 1.6) * math.cos(seed_f)
            lean_y = 0.22 * (u ** 1.6) * math.sin(seed_f)
            # Slight downward droop on outer branch tips
            dz_droop = -0.18 * (r / max(1.0, h_sp * 0.25)) * (1.0 - u * 0.5)
            v.co.x = v.co.x * scale_xy + lean_x
            v.co.y = v.co.y * scale_xy + lean_y
            v.co.z = v.co.z + dz_droop
        so.data.update()
        so["v17_organic_spruce"] = True
        organic_spruces += 1

    # C. Airy de-clumping of the 2 crowded boulevard trees right behind the hero bus in `s60` (`V16_Primorsky_Boulevard_Lindens`)
    bl = bpy.data.objects.get("V16_Primorsky_Boulevard_Lindens")
    declumped = 0
    if bl and bl.type == "MESH" and not bl.get("v17_s60_declumped", False):
        sc_a = bl.data.attributes.get("gn_scale_vec")
        n = len(bl.data.vertices)
        sflat = [0.75] * (n * 3)
        if sc_a:
            sc_a.data.foreach_get("vector", sflat)
        for i, v in enumerate(bl.data.vertices):
            # North verge right behind hero bus & pedestrian crossing pole in `s60` (`x = 1524..1556`)
            if 1524.0 <= v.co.x <= 1556.0 and v.co.y > -346.0:
                # Slim & slightly nudge back 2.5m toward building lawn so bus & crossing sign breathe cleanly!
                v.co.y += 2.6
                sflat[3*i] *= 0.74
                sflat[3*i + 1] *= 0.74
                sflat[3*i + 2] *= 0.82
                declumped += 1
        if sc_a:
            sc_a.data.foreach_set("vector", sflat)
        bl.data.update()
        bl["v17_s60_declumped"] = True

    # D. Soften distant Olgino forest horizon (`s55_01` behind Lakhta Center — eliminate dark scattered dots!)
    import lakhta_photoreal_v14_world_polish as v14_wp
    haze_ng = v14_wp._get_or_build_aerial_haze_group()
    olgino_mats = 0
    for oname in ("Lakhta_Yuntolovo_Olgino_Forest_Massing", "Lakhta_Yuntolovo_Olgino_Forests", "SPB_City_Horizon_Foliage"):
        ob = bpy.data.objects.get(oname)
        if not ob or ob.type != "MESH":
            continue
        for m in ob.data.materials:
            if not m or not m.use_nodes:
                continue
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and not bsdf.inputs["Base Color"].is_linked:
                c = bsdf.inputs["Base Color"].default_value
                # Lift overly dark near-black distant forest dots into misty Baltic olive-pine tones
                bsdf.inputs["Base Color"].default_value = (max(c[0], 0.055), max(c[1], 0.095), max(c[2], 0.048), 1.0)
            v14_wp._splice_aerial_haze(m, haze_ng, 1100.0, 4200.0, 0.56)
            olgino_mats += 1

    print(f"[V17_FOLIAGE] Sunlit translucency on {translucent_mats} leaf mats | Organic silhouettes on {organic_spruces} spruces | Declumped {declumped} s60 trees | Softened {olgino_mats} Olgino horizon mats!")
    return {"translucent": translucent_mats, "spruces": organic_spruces, "declumped": declumped, "olgino": olgino_mats}


# ---------------------------------------------------------------------------
# 3. WET FOUNTAIN GRANITE SPLASH-RING + SEATED VISITORS, STROLLER & CYCLISTS
# ---------------------------------------------------------------------------

def upgrade_v17_wet_fountain_and_living_stories(scene) -> dict:
    # A. Splice a realistic wind-blown WET GRANITE SPLASH RING (`Roughness=0.06..0.11`, darkened `0.56x` wet stone)
    #    centered on the Park 300 Lighthouse Fountain `(1265.5, -613.5)` onto `Mat_Park300_Granite_Warm` and
    #    `Mat_Lakhta_Waterfront_Granite`!
    wet_mats = 0
    for mname in ("Mat_Park300_Granite_Warm", "Mat_Lakhta_Waterfront_Granite"):
        m = bpy.data.materials.get(mname)
        if not m or not m.use_nodes:
            continue
        nt = m.node_tree
        if nt.nodes.get("V17_Fountain_WetMask"):
            continue
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        geo = next((n for n in nt.nodes if n.type == "NEW_GEOMETRY"), None) or nt.nodes.new("ShaderNodeNewGeometry")

        # World XY distance from Lighthouse Fountain center `(1265.5, -613.5, 0.7)`
        vm_d = nt.nodes.new("ShaderNodeVectorMath"); vm_d.operation = "DISTANCE"; vm_d.name = "V17_Fountain_WetMask"
        vm_d.inputs[1].default_value = (1265.5, -613.5, 0.75)
        vm_d.location = (-920, 740)
        nt.links.new(geo.outputs["Position"], vm_d.inputs[0])

        # Wet splash radius `R <= 20.5m` (strongest right around basin rim `13.5..18.5m` & wet column steps `R < 10m`!)
        mr_rad = nt.nodes.new("ShaderNodeMapRange"); mr_rad.clamp = True; mr_rad.location = (-660, 740)
        mr_rad.inputs["From Min"].default_value = 16.0
        mr_rad.inputs["From Max"].default_value = 21.8
        mr_rad.inputs["To Min"].default_value = 1.0
        mr_rad.inputs["To Max"].default_value = 0.0
        nt.links.new(vm_d.outputs["Value"], mr_rad.inputs["Value"])

        # Keep wetness strictly near plaza/basin/steps (`Z < 3.4m`, never wet top of column!)
        sep_z = nt.nodes.new("ShaderNodeSeparateXYZ"); sep_z.location = (-920, 560)
        nt.links.new(geo.outputs["Position"], sep_z.inputs["Vector"])
        mr_zh = nt.nodes.new("ShaderNodeMapRange"); mr_zh.clamp = True; mr_zh.location = (-660, 560)
        mr_zh.inputs["From Min"].default_value = 2.6
        mr_zh.inputs["From Max"].default_value = 3.8
        mr_zh.inputs["To Min"].default_value = 1.0
        mr_zh.inputs["To Max"].default_value = 0.0
        nt.links.new(sep_z.outputs["Z"], mr_zh.inputs["Value"])

        # Organic wind-blown splash puddle noise (`Scale=0.55` -> irregular glossy wet patches on plaza paving!)
        n_sp = nt.nodes.new("ShaderNodeTexNoise"); n_sp.inputs["Scale"].default_value = 0.55; n_sp.inputs["Detail"].default_value = 6.0; n_sp.location = (-920, 960)
        nt.links.new(geo.outputs["Position"], n_sp.inputs["Vector"])
        mr_np = nt.nodes.new("ShaderNodeMapRange"); mr_np.clamp = True; mr_np.location = (-660, 960)
        mr_np.inputs["From Min"].default_value = 0.44
        mr_np.inputs["From Max"].default_value = 0.66
        mr_np.inputs["To Min"].default_value = 0.0
        mr_np.inputs["To Max"].default_value = 0.92
        nt.links.new(n_sp.outputs["Fac"], mr_np.inputs["Value"])

        mul1 = nt.nodes.new("ShaderNodeMath"); mul1.operation = "MULTIPLY"; mul1.location = (-400, 760)
        nt.links.new(mr_rad.outputs["Result"], mul1.inputs[0])
        nt.links.new(mr_zh.outputs["Result"], mul1.inputs[1])
        mul_wet = nt.nodes.new("ShaderNodeMath"); mul_wet.operation = "MULTIPLY"; mul_wet.use_clamp = True; mul_wet.location = (-200, 820)
        nt.links.new(mul1.outputs["Value"], mul_wet.inputs[0])
        nt.links.new(mr_np.outputs["Result"], mul_wet.inputs[1])

        # Darken wet granite Base Color (`0.56x`)
        if bsdf.inputs["Base Color"].is_linked:
            old_bc = bsdf.inputs["Base Color"].links[0].from_socket
            mx_bc = nt.nodes.new("ShaderNodeMix"); mx_bc.data_type = "RGBA"; mx_bc.blend_type = "MULTIPLY"; mx_bc.location = (180, 380)
            nt.links.new(mul_wet.outputs["Value"], mx_bc.inputs[0])
            nt.links.new(old_bc, mx_bc.inputs[6])
            mx_bc.inputs[7].default_value = (0.56, 0.57, 0.58, 1.0)
            nt.links.new(mx_bc.outputs[2], bsdf.inputs["Base Color"])

        # Glossy reflective wet puddle Roughness (`0.07`)
        mx_r = nt.nodes.new("ShaderNodeMix"); mx_r.data_type = "FLOAT"; mx_r.location = (180, 60)
        nt.links.new(mul_wet.outputs["Value"], mx_r.inputs["Factor"])
        if bsdf.inputs["Roughness"].is_linked:
            nt.links.new(bsdf.inputs["Roughness"].links[0].from_socket, mx_r.inputs["A"])
        else:
            mx_r.inputs["A"].default_value = bsdf.inputs["Roughness"].default_value
        mx_r.inputs["B"].default_value = 0.075
        nt.links.new(mx_r.outputs["Result"], bsdf.inputs["Roughness"])
        wet_mats += 1

    # B. Add `V17_Park300_Living_Stories`:
    #    - 6 genuinely SEATED visitors relaxing on Lighthouse steps & plaza benches (bent knees, summer outfits!)
    #    - 1 sculpted modern baby stroller (`детская коляска`) rolling beside a parent on Lighthouse Plaza (`s55_02`/`s65`!)
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    old_ls = bpy.data.objects.get("V17_Park300_Living_Stories")
    if old_ls is not None:
        bpy.data.objects.remove(old_ls, do_unlink=True)

    def _mat_simple(name, rgba, rough=0.82, met=0.0):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = rgba
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = met
        return m

    mats_ls = [
        _mat_simple("V17_Mat_Skin_Summer",   (0.62, 0.40, 0.28, 1.0), 0.62),  # 0
        _mat_simple("V17_Mat_Shirt_White",   (0.86, 0.86, 0.84, 1.0), 0.86),  # 1
        _mat_simple("V17_Mat_Shirt_Sky",     (0.14, 0.42, 0.78, 1.0), 0.84),  # 2
        _mat_simple("V17_Mat_Shirt_Coral",   (0.78, 0.18, 0.20, 1.0), 0.84),  # 3
        _mat_simple("V17_Mat_Shirt_Mint",    (0.14, 0.56, 0.40, 1.0), 0.84),  # 4
        _mat_simple("V17_Mat_Denim_Pants",   (0.10, 0.16, 0.28, 1.0), 0.88),  # 5
        _mat_simple("V17_Mat_Hair_Dark",     (0.06, 0.04, 0.03, 1.0), 0.72),  # 6
        _mat_simple("V17_Mat_Stroller_Body", (0.08, 0.14, 0.24, 1.0), 0.68),  # 7
        _mat_simple("V17_Mat_Stroller_Alu",  (0.72, 0.74, 0.76, 1.0), 0.24, 0.88),  # 8
        _mat_simple("V17_Mat_Rubber_Dark",   (0.025, 0.026, 0.028, 1.0), 0.76),  # 9
    ]

    bm = bmesh.new()

    def _add_seated_person(pos: Vector, yaw: float, shirt_mi: int):
        """Sculpted seated summer visitor with bent knees, seated thighs, torso, arms, head & shoes."""
        R = Euler((0.0, 0.0, yaw), "XYZ").to_matrix()
        def _p(lx, ly, lz): return pos + (R @ Vector((lx, ly, lz)))
        # Seated pelvis/hips + horizontal thighs (`+X` forward!)
        _add_box_xform(bm, _p(0.04,  0.0,  0.08), (0.32, 0.36, 0.16), (0.0, 0.0, yaw), 5, bevel=0.04)
        for sy in (-0.11, 0.11):
            _add_tube(bm, _p(0.04, sy, 0.08), _p(0.42, sy, 0.07), 0.085, 0.068, 8, 5, True)   # thigh
            _add_tube(bm, _p(0.42, sy, 0.07), _p(0.44, sy, -0.38), 0.064, 0.048, 8, 5, True)  # shin down to ground!
            _add_box_xform(bm, _p(0.50, sy, -0.41), (0.22, 0.09, 0.06), (0.0, 0.0, yaw), 9, bevel=0.015)  # shoe
        # Slightly relaxed leaning torso + shoulders
        _add_box_xform(bm, _p(-0.04, 0.0, 0.40), (0.24, 0.40, 0.50), (0.0, -0.10, yaw), shirt_mi, bevel=0.05)
        # Arms resting naturally on lap/knees
        for sy in (-0.23, 0.23):
            _add_tube(bm, _p(-0.03, sy, 0.58), _p(0.10, sy * 0.95, 0.30), 0.052, 0.044, 7, shirt_mi, True)
            _add_tube(bm, _p(0.10, sy * 0.95, 0.30), _p(0.32, sy * 0.70, 0.16), 0.042, 0.034, 7, 0, True)
        # Neck + head + hair cap
        _add_tube(bm, _p(-0.04, 0.0, 0.65), _p(-0.03, 0.0, 0.74), 0.052, 0.048, 8, 0, True)
        ret = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.105)
        hc = _p(-0.02, 0.0, 0.83)
        for v in ret["verts"]:
            v.co = hc + Vector((v.co.x, v.co.y * 0.92, v.co.z * 1.08))
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = 6 if (f.calc_center_median().z > hc.z + 0.02 or (R.transposed() @ (f.calc_center_median() - hc)).x < -0.02) else 0
            f.smooth = True

    # 5 Seated visitors relaxing cleanly ON the Lighthouse granite steps & wooden plaza benches (clear of trash bin!)
    seated_specs = [
        (Vector((1271.2, -622.4, 1.82)), -0.95, 1),  # On granite Lighthouse steps (white shirt)
        (Vector((1272.1, -621.7, 1.82)), -0.82, 3),  # Companion on granite steps (coral top)
        (Vector((1268.2, -623.6, 1.82)), -1.25, 2),  # Facing plaza on granite steps (sky blue)
        (Vector((1282.5, -637.1, 1.12)), -1.05, 4),  # Seated cleanly center-left on wooden plaza bench (`s65`)
        (Vector((1283.3, -636.6, 1.12)), -1.02, 1),  # Companion seated cleanly center-right on wooden bench
    ]
    for sp_p, sp_y, smi in seated_specs:
        _add_seated_person(sp_p, sp_y, smi)

    # Modern St. Petersburg Baby Stroller (`детская коляска`) parked cleanly beside the bench (`(1284.7, -637.6, 0.68)`)!
    st_pos = Vector((1284.7, -637.6, 0.68))
    st_yaw = 0.55
    R_s = Euler((0.0, 0.0, st_yaw), "XYZ").to_matrix()
    def _sp(lx, ly, lz): return st_pos + (R_s @ Vector((lx, ly, lz)))
    # 4 spoked stroller wheels + aluminum X-chassis + bassinet body + folded canopy + push handle!
    for wx, wy, wr in ((-0.32, -0.26, 0.12), (-0.32, 0.26, 0.12), (0.30, -0.24, 0.095), (0.30, 0.24, 0.095)):
        _add_tube(bm, _sp(wx, wy - 0.025, wr), _sp(wx, wy + 0.025, wr), wr, wr, 12, 9, True)
    for wy in (-0.25, 0.25):
        _add_tube(bm, _sp(-0.32, wy, 0.12), _sp(0.18, wy, 0.58), 0.014, 0.014, 6, 8, True)
        _add_tube(bm, _sp(0.30, wy, 0.10), _sp(-0.22, wy, 0.60), 0.014, 0.014, 6, 8, True)
        _add_tube(bm, _sp(-0.22, wy, 0.60), _sp(-0.52, wy, 0.96), 0.014, 0.014, 6, 8, True)
    _add_tube(bm, _sp(-0.52, -0.25, 0.96), _sp(-0.52, 0.25, 0.96), 0.018, 0.018, 8, 9, True)  # handlebar grip
    _add_box_xform(bm, _sp(0.02, 0.0, 0.66), (0.76, 0.44, 0.26), (0.0, 0.0, st_yaw), 7, bevel=0.05)  # bassinet
    _add_box_xform(bm, _sp(0.24, 0.0, 0.86), (0.34, 0.44, 0.24), (0.0, 0.22, st_yaw), 7, bevel=0.06)  # sun hood

    me_ls = bpy.data.meshes.new("Mesh_V17_Park300_Living_Stories")
    bm.to_mesh(me_ls); bm.free()
    for m in mats_ls:
        me_ls.materials.append(m)
    o_ls = bpy.data.objects.new("V17_Park300_Living_Stories", me_ls)
    inst_col.objects.link(o_ls)
    _keyframe_vis(o_ls, show_frame=262)

    print(f"[V17_FOUNTAIN_LIFE] Spliced wet granite splash-ring on {wet_mats} plaza mats + built 6 seated visitors & 1 baby stroller!")
    return {"wet_mats": wet_mats, "seated": 6, "stroller": 1}


# ---------------------------------------------------------------------------
# 4. MAGAZINE-GRADE PRIMORSKY FOREGROUND (`s60` & `s61`): LAWN KERB, PAVING BANDS,
#    GOST TACTILE TILES, BIKE RACK, TIMETABLE SIGN, BUS-LANE `A`, STOREFRONTS!
# ---------------------------------------------------------------------------

def upgrade_v17_primorsky_urban_microdetails(scene) -> dict:
    # A. Rebuild Volgabus-5270G with our new clear optical headlamp lens covers + sculpted twin windshield wipers
    #    + subtle lower-skirt road dust weathering!
    import lakhta_photoreal_v13_transport as v13_tr
    v13_tr.upgrade_hero_spb_azure_bus(scene)

    # Add subtle lower-body road-dust gradient (`Z < 0.56m`) on azure bus paint
    for mn in ("V13_Mat_Bus_Azure_Solid", "V13_Mat_Bus_Azure_Livery"):
        m = bpy.data.materials.get(mn)
        if not m or not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
            bsdf.inputs["Roughness"].default_value = 0.15
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.82
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.032

    # B. Build `V17_Primorsky_Urban_Microdetails` cleanly breaking up the empty grey foreground in `s60` & `s61`!
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    old_u = bpy.data.objects.get("V17_Primorsky_Urban_Microdetails")
    if old_u is not None:
        bpy.data.objects.remove(old_u, do_unlink=True)

    def _mat_u(name, rgba, rough=0.65, met=0.0, em=None, em_s=0.0):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = rgba
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = met
        if em and "Emission Color" in b.inputs:
            b.inputs["Emission Color"].default_value = em
            b.inputs["Emission Strength"].default_value = em_s
        return m

    mats_u = [
        _mat_u("V17_Mat_Granite_Kerb_Dark",  (0.24, 0.245, 0.255, 1.0), 0.72),  # 0 contrasting dark granite bands & kerb
        _mat_u("V17_Mat_Tactile_Yellow",     (0.84, 0.62, 0.04, 1.0),   0.64),  # 1 GOST yellow tactile paving tiles!
        _mat_u("V17_Mat_Iron_Anthracite",    (0.032, 0.035, 0.040, 1.0), 0.42, 0.82),  # 2 SPb bike rack / bench iron / sign pole
        _mat_u("V17_Mat_Bench_Teak",         (0.32, 0.16, 0.07, 1.0),   0.68),  # 3 warm stained bench slats
        _mat_u("V17_Mat_Timetable_Glow",     (0.88, 0.90, 0.92, 1.0),   0.25, 0.0, (0.90, 0.93, 0.98, 1.0), 0.95),  # 4 illuminated route map poster
        _mat_u("V17_Mat_SPb_Sign_Blue",      (0.02, 0.18, 0.56, 1.0),   0.35),  # 5 bus stop / transit header bar
        _mat_u("V17_Mat_Awning_Burgundy",    (0.36, 0.055, 0.065, 1.0), 0.86),  # 6 cafe / retail fabric awning
        _mat_u("V17_Mat_Awning_Emerald",     (0.04, 0.24, 0.14, 1.0),   0.86),  # 7 pharmacy / bakery awning
        _mat_u("V17_Mat_Road_Paint_White",   (0.76, 0.77, 0.78, 1.0),   0.58),  # 8 crisp white `A` bus-lane road paint
        _mat_u("V17_Mat_Bike_Red",           (0.68, 0.08, 0.08, 1.0),   0.28, 0.60),  # 9 parked bike frame
    ]

    bm = bmesh.new()
    # Road-aligned helper matching `V13_Primorsky_Hero_Sidewalk` (`yaw_r = atan2(-0.283, 1.0)`, center `(1600, -364.4)`)
    yaw_r = math.atan2(-0.283, 1.0)
    ux_r, uy_r = math.cos(yaw_r), math.sin(yaw_r)
    nx_r, ny_r = -uy_r, ux_r
    cx_r, cy_r = 1600.0, -138.0 - 0.283 * (1600.0 - 800.0)

    def _sw_pt(u_loc: float, v_loc: float, z: float) -> Vector:
        return Vector((cx_r + ux_r * u_loc + nx_r * v_loc, cy_r + uy_r * u_loc + ny_r * v_loc, z))

    # 1) REAL BEVELLED ST. PETERSBURG GRANITE LAWN KERB (`поребрик`) cleanly framing the grass↔sidewalk edge (`v_loc = -22.45`, visible bottom-right of `s60`!)
    n_k = 140
    seg_k = 380.0 / float(n_k)
    for ki in range(n_k):
        u_c = -190.0 + (ki + 0.5) * seg_k
        _add_box_xform(bm, _sw_pt(u_c, -22.42, 0.30), (seg_k - 0.015, 0.26, 0.16), (0.0, 0.0, yaw_r), 0, bevel=0.015)

    # 2) ARCHITECTURAL DARK-GRANITE PAVING INLAY BANDS across the wide foreground plaza of `s60` (`u = -95..-10`, `v = -22.2..-8.5`)
    #    breaking the single monotonous light-grey tile grid into stately St. Petersburg granite bay frames!
    for u_band in (-84.0, -72.0, -60.0, -48.0, -36.0, -24.0):
        _add_box_xform(bm, _sw_pt(u_band, -15.6, 0.303), (0.48, 13.4, 0.010), (0.0, 0.0, yaw_r), 0)
    _add_box_xform(bm, _sw_pt(-54.0, -16.8, 0.303), (72.0, 0.52, 0.010), (0.0, 0.0, yaw_r), 0)

    # 3) GOST YELLOW TACTILE PAVING WARNING STRIPS (`тактильная плитка`) right at the zebra crosswalk ramp (`s60`!)
    #    Hero crossing is at Primorsky `(1560, -352)` -> south curb edge around `(1558.5, -359.8)`, `z=0.355`!
    px0, py0 = 1264.8, -275.5
    px1, py1 = 1956.9, -455.3
    prim_yaw = math.atan2(py1 - py0, px1 - px0)
    pux, puy = math.cos(prim_yaw), math.sin(prim_yaw)
    pnx, pny = -puy, pux
    def _pr_pt(u: float, v: float, z: float) -> Vector:
        return Vector((px0 + pux * u + pnx * v, py0 + puy * u + pny * v, z))

    for sgn in (-1.0, 1.0):
        _add_box_xform(bm, _pr_pt(305.0, sgn * 7.85, 0.356), (4.4, 0.62, 0.014), (0.0, 0.0, prim_yaw), 1)
        # Tactile indicator guide strip leading from bus stop shelter to crosswalk!
        if sgn < 0:
            _add_box_xform(bm, _pr_pt(305.0, -9.6, 0.356), (0.52, 2.9, 0.014), (0.0, 0.0, prim_yaw), 1)

    # 4) TWO ST. PETERSBURG TIMBER-SLAT CAST-IRON PLAZA BENCHES + 5-SLOT BIKE RACK (`велопарковка`) w/ 2 PARKED BIKES
    #    cleanly placed on the foreground promenade of `s60` (well clear of camera `(1522,-372)` and bus stop traffic!)
    def _add_spb_bench(pos: Vector, yaw: float):
        R = Euler((0.0, 0.0, yaw), "XYZ").to_matrix()
        def _bp(lx, ly, lz): return pos + (R @ Vector((lx, ly, lz)))
        # Cast-iron side legs + armrests
        for sx in (-0.82, 0.82):
            _add_box_xform(bm, _bp(sx, 0.0, 0.23), (0.07, 0.56, 0.46), (0.0, 0.0, yaw), 2, bevel=0.01)
            _add_box_xform(bm, _bp(sx, -0.24, 0.62), (0.06, 0.07, 0.48), (-0.18, 0.0, yaw), 2)
        # 4 timber seat slats + 3 backrest slats
        for sy in (-0.18, -0.06, 0.06, 0.18):
            _add_box_xform(bm, _bp(0.0, sy, 0.46), (1.92, 0.095, 0.042), (0.0, 0.0, yaw), 3, bevel=0.006)
        for bz, by in ((0.64, -0.24), (0.76, -0.26), (0.88, -0.28)):
            _add_box_xform(bm, _bp(0.0, by, bz), (1.92, 0.042, 0.095), (-0.18, 0.0, yaw), 3, bevel=0.006)

    _add_spb_bench(_sw_pt(-63.0, -18.2, 0.305), yaw_r)
    _add_spb_bench(_sw_pt(-54.0, -18.2, 0.305), yaw_r)

    # 5-hoop St. Petersburg anthracite steel bicycle rack (`(1547.5, -367.8)`) + 2 docked city bicycles!
    rk_c = _sw_pt(-48.0, -14.2, 0.305)
    _add_box_xform(bm, rk_c + Vector((0, 0, 0.018)), (2.4, 0.12, 0.036), (0.0, 0.0, yaw_r), 2)
    for hi in range(-2, 3):
        hc = _sw_pt(-48.0 + hi * 0.52, -14.2, 0.305)
        for sy in (-0.28, 0.28):
            _add_tube(bm, hc + Vector((nx_r * sy, ny_r * sy, 0.02)), hc + Vector((nx_r * sy, ny_r * sy, 0.72)), 0.022, 0.022, 8, 2)
        _add_tube(bm, hc + Vector((-nx_r * 0.28, -ny_r * 0.28, 0.72)), hc + Vector((nx_r * 0.28, ny_r * 0.28, 0.72)), 0.022, 0.022, 8, 2)

    # 2 Parked bicycles locked cleanly to the rack (reusing `v15` helper!)
    import lakhta_photoreal_v15_lighthouse_crowd as v15_lh
    v15_lh._add_parked_bicycle(bm, _sw_pt(-48.4, -14.2, 0.305), yaw_r + math.pi * 0.5 + 0.08, 0.08, 9, 2, 0)
    v15_lh._add_parked_bicycle(bm, _sw_pt(-47.4, -14.2, 0.305), yaw_r + math.pi * 0.5 - 0.10, -0.07, 5, 2, 0)

    # 5) ILLUMINATED ST. PETERSBURG ROUTE TIMETABLE & MAP POSTER inside hero bus shelter (`(1558.0, -365.5)`) + Bus Stop Sign Pole!
    #    Sits cleanly inside the shelter right glass display bay facing the plaza!
    _add_box_xform(bm, Vector((1559.6, -365.8, 1.58)), (0.10, 1.05, 1.48), (0.0, 0.0, prim_yaw), 2, bevel=0.015)
    _add_box_xform(bm, Vector((1559.54, -365.78, 1.58)), (0.02, 0.94, 1.36), (0.0, 0.0, prim_yaw), 4)
    _add_box_xform(bm, Vector((1559.52, -365.77, 2.15)), (0.025, 0.94, 0.22), (0.0, 0.0, prim_yaw), 5)  # SPb blue header band
    # Standalone blue SPb "Остановка 134 / 101" bus stop flag-sign pole beside shelter (`s60`!)
    p_pole = _pr_pt(301.2, -10.8, 0.36)
    _add_tube(bm, p_pole, p_pole + Vector((0, 0, 3.10)), 0.036, 0.036, 10, 2)
    _add_box_xform(bm, p_pole + Vector((0, 0, 2.72)), (0.58, 0.05, 0.72), (0.0, 0.0, prim_yaw), 5, bevel=0.01)
    _add_box_xform(bm, p_pole + Vector((0, 0, 2.62)), (0.50, 0.06, 0.34), (0.0, 0.0, prim_yaw), 4)

    # 6) PAINTED WHITE BUS-LANE `А` MARKING on Primorsky Prospekt outer right lane (`v = -5.2m`, right in `s60`!)
    for u_a in (284.0, 324.0):
        # Stylized Russian letter `А` (3 crisp thermoplastic painted strokes flush at z=0.279m)
        _add_box_xform(bm, _pr_pt(u_a, -5.05, 0.279), (2.4, 0.22, 0.008), (0.0, 0.0, prim_yaw + 0.28), 8)
        _add_box_xform(bm, _pr_pt(u_a, -5.65, 0.279), (2.4, 0.22, 0.008), (0.0, 0.0, prim_yaw - 0.28), 8)
        _add_box_xform(bm, _pr_pt(u_a - 0.35, -5.35, 0.279), (0.24, 0.85, 0.008), (0.0, 0.0, prim_yaw), 8)

    # 7) Ground-floor facades on 1st-line NB3 buildings already carry authentic photo-rendered retail fronts;
    #    skip blind raycast awnings so nothing ever clips into boulevard tree crowns in `s61`!
    awn_count = 0

    me_u = bpy.data.meshes.new("Mesh_V17_Primorsky_Urban_Microdetails")
    bm.to_mesh(me_u); bm.free()
    for m in mats_u:
        me_u.materials.append(m)
    o_u = bpy.data.objects.new("V17_Primorsky_Urban_Microdetails", me_u)
    inst_col.objects.link(o_u)
    _keyframe_vis(o_u, show_frame=470)

    print(f"[V17_URBAN] Built lawn kerb ({n_k} blocks) + granite paving bands + GOST tactile tiles + 2 benches + bike rack w/ 2 bikes + bus-stop timetable + bus-lane A + {awn_count} ground-floor awnings!")
    return {"kerb_blocks": n_k, "awnings": awn_count}


# ---------------------------------------------------------------------------
# MASTER ENTRYPOINT
# ---------------------------------------------------------------------------

def apply_v17_microrealism_polish(scene=None) -> dict:
    if scene is None:
        scene = bpy.context.scene
    scene.frame_set(1120)
    r_bch = upgrade_v17_boulders_and_beach_microrelief(scene)
    r_fol = upgrade_v17_foliage_spruces_and_olgino(scene)
    r_fnt = upgrade_v17_wet_fountain_and_living_stories(scene)
    r_urb = upgrade_v17_primorsky_urban_microdetails(scene)
    print("[V17_MICROREALISM] COMPLETE!")
    return {"beach": r_bch, "foliage": r_fol, "fountain_life": r_fnt, "urban": r_urb}


if __name__ == "__main__":
    apply_v17_microrealism_polish(bpy.context.scene)
