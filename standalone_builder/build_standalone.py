"""
Bundles `standalone_builder/src/main.js` + `three` via esbuild into a single
self-contained HTML file: `E:\проекты с ИИ\lakhta_construction\lakhta_center_standalone.html`
Zero external CDN or asset dependencies — opens directly from file:// or any HTTP server.
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDER_DIR = os.path.dirname(os.path.abspath(__file__))
ESBUILD_BIN = os.path.join(ROOT, "web_viewer", "node_modules", ".bin", "esbuild.cmd")
THREE_NODE_MODULES = os.path.join(ROOT, "web_viewer", "node_modules")
DIST_JS = os.path.join(BUILDER_DIR, "bundle.min.js")
CSS_PATH = os.path.join(BUILDER_DIR, "src", "styles.css")
OUT_HTML = os.path.join(ROOT, "lakhta_center_standalone.html")


def main():
    if not os.path.exists(ESBUILD_BIN):
        raise FileNotFoundError(f"esbuild not found at {ESBUILD_BIN}")

    cmd = [
        ESBUILD_BIN,
        os.path.join(BUILDER_DIR, "src", "main.js"),
        "--bundle",
        "--minify",
        "--format=iife",
        "--target=es2020",
        f"--outfile={DIST_JS}",
    ]
    env = dict(os.environ)
    env["NODE_PATH"] = THREE_NODE_MODULES
    res = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if res.returncode != 0:
        print(res.stdout)
        print(res.stderr)
        sys.exit(res.returncode)

    css_text = open(CSS_PATH, encoding="utf-8").read()
    js_text = open(DIST_JS, encoding="utf-8").read()
    # Prevent closing </script> inside bundled JS string literals
    js_text = js_text.replace("</script>", "<\\/script>")

    html = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
<title>Лахта Центр — Автономная 3D-модель (Three.js)</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><polygon points='16,2 22,30 10,30' fill='%233fa9f5'/></svg>">
<style>
{css_text}
</style>
</head>
<body>
<div id="canvas-container"></div>
<div id="ui-root"></div>
<script>
{js_text}
</script>
</body>
</html>
"""
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)

    sz_kb = os.path.getsize(OUT_HTML) / 1024.0
    print(f"Built standalone HTML: {OUT_HTML} ({sz_kb:.1f} KB / {sz_kb/1024.0:.2f} MB)")


if __name__ == "__main__":
    main()
