"""python sheet.py <car> [folder with the renders] : one sheet, laid out like the reference"""
import sys, os, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); n = sys.argv[1]; d = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("OUT", HERE + "/renders")
rows = [("f34", "r34"), ("side", "top"), ("under", "head"), ("wheel", "tail")]; g = 12; P = {}
for v in sum(rows, ()):
    P[v] = cv2.imread(f"{d}/{n}_{v}.png")
    if P[v] is None: sys.exit(f"missing {d}/{n}_{v}.png: render that view first")
w = min(i.shape[1] for i in P.values()); h = min(int(i.shape[0] * w / i.shape[1]) for i in P.values()); S = np.full((4 * h + 3 * g, 2 * w + g, 3), 255, np.uint8)
for r, row in enumerate(rows):
    for c, v in enumerate(row): S[r * (h + g):r * (h + g) + h, c * (w + g):c * (w + g) + w] = cv2.resize(P[v], (w, h), interpolation=cv2.INTER_AREA)
os.makedirs(HERE + "/sheets", exist_ok=True); cv2.imwrite(f"{HERE}/sheets/{n}.jpg", S, [cv2.IMWRITE_JPEG_QUALITY, 93]); print("sheets/" + n + ".jpg", S.shape)
