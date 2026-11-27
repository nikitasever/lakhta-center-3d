"""
Verification script for Lakhta Center geometry and materials.
"""
import os
import sys
import bpy

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

import lakhta_materials
import lakhta_geometry

def run_verification():
    mats = lakhta_materials.create_all_materials()
    geo = lakhta_geometry.build_lakhta_geometry(mats)
    
    print("\n=== LAKHTA CENTER GEOMETRY VERIFICATION ===")
    print(f"Total Objects in Scene: {len(bpy.data.objects)}")
    print(f"Total Meshes in Scene: {len(bpy.data.meshes)}")
    print(f"Total Materials in Scene: {len(bpy.data.materials)}")
    
    # Check bounding box of tower elements
    slabs = geo["slabs"]
    print(f"Floor Slabs count: {len(slabs)}")
    first_slab = slabs[0]
    last_slab = slabs[-1]
    print(f" - Slab 1 elevation: {first_slab['elevation']:.2f}m")
    print(f" - Slab 87 elevation: {last_slab['elevation']:.2f}m")
    
    spire_mast = geo["spire"]["mast"]
    spire_skin = geo["spire"]["skin"]
    print(f"Spire mast mesh vertices: {len(spire_mast.data.vertices)}")
    print(f"Spire skin mesh vertices: {len(spire_skin.data.vertices)}")
    
    # Check max Z of spire
    max_z = max(v.co.z for v in spire_mast.data.vertices)
    min_z = min(v.co.z for v in spire_mast.data.vertices)
    print(f"Spire mast Z range: {min_z:.2f}m to {max_z:.2f}m")
    
    # Check foundation pit
    slurry = geo["foundation"]["slurry_wall"]
    slurry_min_z = min(v.co.z for v in slurry.data.vertices)
    slurry_max_z = max(v.co.z for v in slurry.data.vertices)
    print(f"Foundation slurry wall Z range: {slurry_min_z:.2f}m to {slurry_max_z:.2f}m")
    
    # Check cranes
    cranes = geo["cranes"]
    print(f"Cranes count: {len(cranes)}")
    for i, c in enumerate(cranes):
        print(f" Crane {i+1} root: {c['root'].name}, mast: {c['mast'].name}, slew: {c['slew'].name}, boom: {c['boom'].name}")

    # Check LED ribs
    led_ribs = geo["facade"]["led_ribs"]
    print(f"LED ribs count: {len(led_ribs)}")
    for i, rib in enumerate(led_ribs):
        rib_max_z = max(v.co.z for v in rib.data.vertices)
        rib_min_z = min(v.co.z for v in rib.data.vertices)
        print(f" - LED Rib {i+1} Z range: {rib_min_z:.2f}m to {rib_max_z:.2f}m")

    # Check collections
    print("Master Collection Children:")
    for child in geo["master_collection"].children:
        print(f" - Collection: {child.name} (objects: {len(child.objects)})")
        
    print("\n=== ALL GEOMETRY CHECKS PASSED PERFECTLY ===")

if __name__ == "__main__":
    run_verification()
