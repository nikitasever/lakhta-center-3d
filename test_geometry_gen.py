"""
Test script for Lakhta Center geometry math and mesh creation.
"""
import bpy
import math

def test_math():
    print("Testing geometry math...")
    # Check radii
    for z in [0, 50, 100, 200, 353.4, 400, 462]:
        s = z / 353.4 if z <= 353.4 else 1.0
        belly = 4.0 * math.sin(math.pi * min(1.0, z / 130.0)) if z < 130.0 else 0.0
        r_tip = (28.5 * (1.0 - 0.60 * (s**1.4)) + belly) if z <= 353.4 else 11.4 * (1.0 - (z - 353.4) / (462 - 353.4))
        twist_deg = (z / 462.0) * 90.0
        print(f"z={z:6.1f}m: R_tip={r_tip:5.2f}m, Twist={twist_deg:5.2f} deg")

if __name__ == "__main__":
    test_math()
