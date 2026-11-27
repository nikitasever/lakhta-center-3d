import json
import os
import pathlib
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML_FILE = os.path.join(ROOT, "lakhta_center_standalone.html")
OUT_DIR = os.path.join(ROOT, "standalone_builder", "screenshots")
EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

SHOTS = [
    ("01_day_overview.png", 1280, 720, ""),
    ("02_night_led.png", 1280, 720, "?time=night"),
    ("03_stage3_cranes.png", 1280, 720, "?preset=stage3_facade_outriggers"),
    ("04_xray_shafts_core.png", 1280, 720, "?preset=core_lift_lobby_shafts"),
    ("05_mfb_atrium.png", 1280, 720, "?preset=mfb_atrium_planetarium"),
    ("06_entrance13_arch.png", 1280, 720, "?preset=arch_entrance13"),
    ("07_obs_deck_l83.png", 1280, 720, "?preset=obs_deck_l83"),
    ("08_mobile_day.png", 390, 844, "?quality=mobile"),
    ("09_mobile_walk_mfb.png", 390, 844, "?preset=mfb_atrium_planetarium&mode=walk&quality=mobile"),
    ("10_mobile_stage3.png", 390, 844, "?preset=stage3_facade_outriggers&quality=mobile"),
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    file_uri = pathlib.Path(HTML_FILE).as_uri()
    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=EDGE_EXE,
            headless=True,
            args=[
                "--headless=new",
                "--enable-gpu",
                "--ignore-gpu-blocklist",
                "--use-angle=d3d11",
                "--allow-file-access-from-files",
            ],
        )
        for fname, w, h, query in SHOTS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(f"PAGEERROR: {e}"))
            page.on("console", lambda m: errs.append(f"CONSOLE_{m.type}: {m.text}") if m.type == "error" else None)

            url = file_uri + query
            page.goto(url, wait_until="load")
            page.wait_for_function("() => Boolean(window.__LAKHTA_STANDALONE__)", timeout=15000)
            page.evaluate("() => window.__LAKHTA_STANDALONE__.ensureInteriorsBuilt()")
            page.wait_for_timeout(900)

            ui_check = page.evaluate("""() => {
              const doc = document.documentElement;
              const brand = document.querySelector('.brand-pill')?.getBoundingClientRect();
              const acts = document.querySelector('.top-actions')?.getBoundingClientRect();
              const overlap = brand && acts ? !(brand.right <= acts.left + 1) : false;
              return {
                sw: doc.scrollWidth,
                cw: doc.clientWidth,
                overlap,
                hasCanvas: Boolean(document.querySelector('canvas')),
                glRenderer: (() => {
                  const gl = document.querySelector('canvas')?.getContext('webgl2');
                  const dbg = gl?.getExtension('WEBGL_debug_renderer_info');
                  return dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'unknown';
                })()
              };
            }""")

            out_path = os.path.join(OUT_DIR, fname)
            page.screenshot(path=out_path)
            ctx.close()

            arr = np.array(Image.open(out_path).convert("RGB"))
            lum = float(arr.mean())
            white_pct = float(((arr[:, :, 0] > 220) & (arr[:, :, 1] > 220) & (arr[:, :, 2] > 220)).mean() * 100.0)
            results.append({
                "file": fname,
                "size": f"{w}x{h}",
                "errs": errs,
                "lum": round(lum, 1),
                "white_gt_220_pct": round(white_pct, 2),
                "ui": ui_check,
            })
            print(f"{fname}: lum={lum:.1f} white={white_pct:.2f}% errs={len(errs)} overlap={ui_check['overlap']} gpu={ui_check['glRenderer']}")
            if errs:
                print("  ERRORS:", errs)

        browser.close()

    with open(os.path.join(OUT_DIR, "report.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
