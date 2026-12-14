import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

def split_tree_sheet(src_path: str, out_dir: str, fill_holes_px: int = 3, irregular_top: bool = False):
    src = Path(src_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    W, H = im.size
    mx, my = W // 2, H // 2
    quads = {
        "front": im.crop((0, 0, mx, my)),
        "right": im.crop((mx, 0, W, my)),
        "back":  im.crop((0, my, mx, H)),
        "left":  im.crop((mx, my, W, H)),
    }

    def clean_rgba(qimg: Image.Image):
        arr = np.array(qimg, dtype=np.uint8)
        # Pure white outer background flood-fill (protects white birch bark inside silhouette!)
        is_bg_cand = (arr[:,:,0] > 240) & (arr[:,:,1] > 240) & (arr[:,:,2] > 240)
        seed = np.zeros_like(is_bg_cand)
        seed[0, :] = is_bg_cand[0, :]
        seed[-1, :] = is_bg_cand[-1, :]
        seed[:, 0] = is_bg_cand[:, 0]
        seed[:, -1] = is_bg_cand[:, -1]
        bg = ndimage.binary_propagation(seed, mask=is_bg_cand)
        fg = ~bg
        # Close tiny outer leaf pinholes so volumetric Surface Nets builds a lush solid crown!
        fg = ndimage.binary_closing(fg, iterations=fill_holes_px)
        fg = ndimage.binary_fill_holes(fg)
        ys, xs = np.where(fg)
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        rgb = arr[y0:y1, x0:x1].copy()
        m = fg[y0:y1, x0:x1]
        # Dilate edge colors outward by 3px so zero white fringe ever bleeds into PBR texture!
        _, idx = ndimage.distance_transform_edt(~m, return_indices=True)
        rgb_clean = rgb[idx[0], idx[1]]
        rgba = np.dstack([rgb_clean, m.astype(np.uint8) * 255])
        return Image.fromarray(rgba, "RGBA"), (x1 - x0, y1 - y0), rgb_clean, m

    cropped, dims, rgbs, masks = {}, {}, {}, {}
    for k, q in quads.items():
        cropped[k], dims[k], rgbs[k], masks[k] = clean_rgba(q)
        print(f"  VIEW {k:5s}: wh={dims[k]}")

    canvas = 1024
    target_h = int(canvas * 0.86)
    avg_w_ratio = float(np.mean([dims[k][0] / dims[k][1] for k in ("front", "right", "back", "left")]))
    w_norm = min(int(round(target_h * avg_w_ratio)), int(canvas * 0.88))

    for k in ("front", "back", "right", "left"):
        rz = cropped[k].resize((w_norm, target_h), Image.LANCZOS)
        out_im = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
        out_im.paste(rz, ((canvas - w_norm)//2, (canvas - target_h)//2), rz)
        out_im.save(out / f"{k}.png")

    # Synthesize photographic TOP-DOWN crown canopy view directly from the real upper crown foliage of front/back!
    # Guarantees aerial/drone cameras looking DOWN see 100% real NB3 photographic foliage texture!
    src_f = rgbs["front"]
    sh, sw = src_f.shape[:2]
    # Take the lush solid middle-upper crown patch (20%..65% height, 22%..78% width)
    patch = src_f[int(sh*0.18):int(sh*0.64), int(sw*0.20):int(sw*0.80)]
    # Create organic radial-mosaic top crown inside w_norm x w_norm circle
    p_im = Image.fromarray(patch, "RGB").resize((w_norm, w_norm), Image.LANCZOS)
    p_rot = p_im.rotate(90)
    p_arr = np.array(p_im, dtype=np.float32) * 0.55 + np.array(p_rot, dtype=np.float32) * 0.45
    yy, xx = np.mgrid[0:w_norm, 0:w_norm]
    cx, cy = w_norm * 0.5, w_norm * 0.5
    ang = np.arctan2(yy - cy, xx - cx)
    rad = np.hypot(xx - cx, yy - cy) / (w_norm * 0.49)
    # Organic scalloped multi-lobe crown boundary matching a real aerial tree silhouette!
    if irregular_top:
        # Deeply asymmetric 5-to-7 lobed organic aerial crown (NOT a smooth round circle!)
        lobe_r = (
            0.80
            + 0.14 * np.sin(ang * 3.0 + 0.7)
            + 0.11 * np.cos(ang * 5.0 - 1.2)
            + 0.08 * np.sin(ang * 8.0 + 2.1)
            + 0.05 * np.cos(ang * 13.0 - 0.3)
        )
    else:
        lobe_r = 0.90 + 0.08 * np.sin(ang * 7.0 + 0.4) + 0.05 * np.cos(ang * 11.0 - 0.8)
    top_mask = rad <= lobe_r
    # Gentle sunlit dome brightening + organic sub-lobe shadowing
    if irregular_top:
        lobe_shade = 0.96 + 0.10 * np.sin(ang * 3.0 + 0.7) + 0.08 * np.cos(ang * 5.0 - 1.2)
        dome_lit = np.clip((1.10 - 0.28 * rad) * lobe_shade, 0.70, 1.15)[:, :, None]
    else:
        dome_lit = np.clip(1.12 - 0.24 * rad, 0.78, 1.12)[:, :, None]
    top_rgb = np.clip(p_arr * dome_lit, 0, 255).astype(np.uint8)
    top_rgba = np.dstack([top_rgb, top_mask.astype(np.uint8) * 255])
    top_out = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    top_out.paste(Image.fromarray(top_rgba, "RGBA"), ((canvas - w_norm)//2, (canvas - w_norm)//2))
    top_out.save(out / "top.png")
    print(f"SAVED_TREE_5VIEWS -> {out} (w_norm={w_norm}, target_h={target_h}, irregular_top={irregular_top})")

if __name__ == "__main__":
    irr = ("--irregular" in sys.argv[3:])
    split_tree_sheet(sys.argv[1], sys.argv[2], irregular_top=irr)
