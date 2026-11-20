"""Adaptive photo edit for X Design Build project photos.

Per photo: levels (black/white points), neutral white balance with a touch of warmth,
midtone brightness toward a bright-interior target, gentle S-curve contrast,
saturation pulled toward a natural target (tames over-processed HDR shots, lifts flat phone shots),
light sharpening. Exports WebP at 1024 and 1600 px on the long side.
"""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageFilter

def lum(a): return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]

def enhance(img, log=None):
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    info = {}
    # 1. levels on luminance (same gain on all channels, so colors don't shift)
    L = lum(a)
    lo, hi = np.percentile(L, 0.3), np.percentile(L, 99.7)
    lo = min(lo, 0.08); hi = max(hi, 0.80)
    a = np.clip((a - lo) / (hi - lo), 0, 1)
    info["levels"] = (round(float(lo), 3), round(float(hi), 3))

    # 2. color balance: move the overall red/blue ratio toward a natural, slightly warm 1.08
    #    (tames the orange cast in the older shots, adds a little warmth to cool phone shots)
    rb = float(a[..., 0].mean() / (a[..., 2].mean() + 1e-6))
    corr = (1.08 / rb) ** 0.65
    gr, gb = corr ** 0.5, corr ** -0.5
    a = np.clip(a * np.array([gr, 1.0, gb], dtype=np.float32), 0, 1)
    info["rb"] = (round(rb, 2), round(float(a[..., 0].mean() / (a[..., 2].mean() + 1e-6)), 2))

    # 3. brightness: lift the midtones toward a bright interior look; never darken
    L = lum(a)
    med = float(np.median(L))
    gamma = float(np.clip(np.log(0.62) / np.log(max(min(med, 0.95), 0.05)), 0.78, 1.0))
    a = np.power(a, gamma)
    info["gamma"] = round(gamma, 3)

    # 4. gentle S-curve contrast
    k = 0.16
    s = a * a * (3 - 2 * a)
    a = np.clip((1 - k) * a + k * s, 0, 1)

    # 5. saturation toward a natural level (cuts over-processed shots, lifts flat ones)
    mx, mn = a.max(-1), a.min(-1)
    msat = float(((mx - mn) / (mx + 1e-6)).mean())
    f = float(np.clip((0.17 / max(msat, 1e-3)) ** 0.6, 0.78, 1.22))
    L = lum(a)[..., None]
    a = np.clip(L + (a - L) * f, 0, 1)
    info["sat"] = (round(msat, 3), round(f, 3))

    out = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
    out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=45, threshold=3))
    if log is not None: log.append(info)
    return out

def export(img, dest_stem):
    w, h = img.size
    sizes = {}
    for tag, long_side in (("1600", 1600), ("1024", 1024)):
        scale = min(1.0, long_side / max(w, h))
        im = img if scale >= 1 else img.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
        path = f"{dest_stem}-{tag}.webp"
        im.save(path, "WEBP", quality=82, method=6)
        sizes[tag] = im.size
    return sizes

if __name__ == "__main__":
    plan = json.load(open(sys.argv[1]))   # {source_path: dest_stem}
    report = {}
    for src, stem in plan.items():
        log = []
        out = enhance(Image.open(src), log)
        report[stem] = {"src": src, "edit": log[0], "sizes": export(out, stem)}
        print(os.path.basename(stem), log[0], report[stem]["sizes"])
    json.dump(report, open(sys.argv[2], "w"), indent=1)
