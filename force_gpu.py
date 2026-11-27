"""
Forces Blender Cycles to strictly use AMD Radeon RX 6800 XT via HIP.
Disables CPU rendering completely.
"""
import bpy
import sys

print("\n" + "="*60)
print("[render_gpu] Initializing AMD HIP Hardware Acceleration...")

# 1. Force Cycles Addon Preferences
cpref = bpy.context.preferences.addons.get('cycles')
if cpref:
    cp = cpref.preferences
    cp.compute_device_type = 'HIP'
    cp.get_devices()
    
    gpu_found = False
    for dev in cp.devices:
        if dev.type == 'HIP':
            dev.use = True
            gpu_found = True
            print(f"[render_gpu] -> ENABLED GPU: {dev.name} ({dev.type})")
        else:
            dev.use = False
            print(f"[render_gpu] -> DISABLED DEVICE: {dev.name} ({dev.type})")
            
    if not gpu_found:
        print("[render_gpu] ERROR: No AMD HIP device detected!")
        sys.exit(1)
else:
    print("[render_gpu] ERROR: Cycles addon preferences not found!")
    sys.exit(1)

# 2. Force Scene Settings
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'

print(f"[render_gpu] Active Scene Engine: {scene.render.engine}")
print(f"[render_gpu] Cycles Device Mode: {scene.cycles.device}")
print("="*60 + "\n")
