import sys
from PIL import Image
import numpy as np
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA"); a = np.asarray(im).astype(np.float32) / 255.0
rgb, al = a[..., :3], a[..., 3:]
lum = (0.3*rgb[...,0] + 0.59*rgb[...,1] + 0.11*rgb[...,2])[..., None]
# palette jaguar : sombre -> brun noir, moyen -> fauve, clair -> creme (ventre)
noir = np.array([0.08, 0.05, 0.03]); fauve = np.array([0.76, 0.50, 0.22]); creme = np.array([0.93, 0.85, 0.68])
t = np.clip((lum - 0.50) / 0.22, 0, 1) ** 1.4                 # 0 = tache, 1 = pelage
base = noir + (fauve - noir) * t
haut = np.clip((lum - 0.90) / 0.10, 0, 1)              # tres clair -> creme
out = base * (1 - haut) + creme * haut
Image.fromarray((np.concatenate([out, al], -1) * 255).astype(np.uint8), "RGBA").save(dst)
print("ok", im.size, float(lum.mean()))
