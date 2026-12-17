"""Shift a flat graphic cover's backdrop to an exact brand hex, keeping grain and drawing.

  python3 pipeline/ground_match.py IN.png "#HEX" OUT.png [--tol 14]

Finds the backdrop (top edge) and floor (bottom edge) as regions of near uniform color
connected to the frame edge, then moves them in Lab so the backdrop mean lands on HEX and
the floor keeps the same Lab offset from the backdrop it had before. Pixel to pixel grain
is kept because every pixel moves by the same delta. A soft weight on color distance keeps
anti aliased edges from banding. Prints a JSON report with delta E before and after.
"""
import argparse, json
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage import color


def lab_of_hex(h):
    h = h.lstrip('#')
    rgb = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255
    return color.rgb2lab(rgb.reshape(1, 1, 3))[0, 0]


def region(lab, seed_rows, tol):
    ref = np.median(lab[seed_rows].reshape(-1, 3), axis=0)
    d = np.linalg.norm(lab - ref, axis=2)
    mask = d < tol
    lbl, _ = ndimage.label(mask)
    edge = np.unique(lbl[seed_rows][mask[seed_rows]])
    keep = np.isin(lbl, edge[edge > 0])
    return keep, ref, d


def main():
    a = argparse.ArgumentParser()
    a.add_argument('src'); a.add_argument('hex'); a.add_argument('out'); a.add_argument('--tol', type=float, default=14); a.add_argument('--floor-shift', type=float, default=1.0, help='fraction of the backdrop shift applied to the floor')
    o = a.parse_args()
    im = np.asarray(Image.open(o.src).convert('RGB')).astype(float) / 255
    H, W, _ = im.shape
    lab = color.rgb2lab(im)
    top = (slice(0, max(4, H // 40)), slice(None))
    bot = (slice(H - max(4, H // 40), H), slice(None))
    bmask, bref, bd = region(lab, top, o.tol)
    fmask, fref, fd = region(lab, bot, o.tol)
    fmask &= ~bmask
    target = lab_of_hex(o.hex)
    shift_b = target - bref
    shift_f = shift_b * o.floor_shift  # 1.0 keeps the floor's offset from the backdrop
    out = lab.copy()
    for m, d, s in ((bmask, bd, shift_b), (fmask, fd, shift_f)):
        w = np.clip(1.5 - d / o.tol, 0, 1)[..., None] * m[..., None]
        out = out + w * s
    rgb = np.clip(color.lab2rgb(out), 0, 1)
    Image.fromarray((rgb * 255).round().astype(np.uint8)).save(o.out)
    after = color.rgb2lab(rgb)[top].reshape(-1, 3).mean(0)
    print(json.dumps({'src': o.src, 'hex': o.hex, 'backdrop_dE_before': round(float(np.linalg.norm(bref - target)), 1),
                      'backdrop_dE_after': round(float(np.linalg.norm(after - target)), 1),
                      'backdrop_px': int(bmask.sum()), 'floor_px': int(fmask.sum()), 'frac_changed': round(float((bmask | fmask).mean()), 3)}))


if __name__ == '__main__':
    main()
