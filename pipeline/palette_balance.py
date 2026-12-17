"""Share of each album color in an image, nearest swatch in Lab.
  python3 pipeline/palette_balance.py IMG [IMG ...]
Counts only pixels within --tol delta E of a swatch. Paper, Ink and Dough are counted but kept out
of the nine color balance. Prints one line per image: each color's share of the nine, and the spread
(max over min share; 1.0 is perfectly even)."""
import argparse, json, numpy as np
from PIL import Image
from skimage.color import rgb2lab
SW = {"Blueberry":"6C8DCE","Butter":"ECCE7B","Cherry":"C77171","Bondi":"65B8E5","Bubblegum":"E99CC2",
      "Lime":"82A967","Grape":"8E74B7","Tangerine":"DE9F65","Mint":"73D2AB",
      "Paper":"F5EEDC","Ink":"2A2522","Dough":"E9D3A8"}
NINE = list(SW)[:9]
def lab(h): return rgb2lab(np.array([[[int(h[i:i+2],16)/255 for i in (0,2,4)]]]))[0,0]
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("imgs", nargs="+"); ap.add_argument("--tol", type=float, default=18)
    o = ap.parse_args(); names = list(SW); ref = np.stack([lab(SW[n]) for n in names])
    for p in o.imgs:
        im = Image.open(p).convert("RGB"); im.thumbnail((384,384))
        L = rgb2lab(np.asarray(im)/255).reshape(-1,3)
        d = np.linalg.norm(L[:,None,:]-ref[None], axis=2); k = d.argmin(1); ok = d.min(1) < o.tol
        cnt = {n: int(((k==i)&ok).sum()) for i,n in enumerate(names)}
        tot = sum(cnt[n] for n in NINE) or 1
        share = {n: round(100*cnt[n]/tot,1) for n in NINE}
        nz = [v for v in share.values()]
        print(json.dumps({"img":p, "share_pct":share, "missing":[n for n in NINE if share[n]<1.5],
                          "spread": round(max(nz)/max(min(nz),0.1),1)}))
if __name__ == "__main__": main()
