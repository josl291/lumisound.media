"""python build.py <car> [views] [res scale] [samples] : builds one car, saves the .blend, renders the asked views"""
import sys, os, time, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, bpy, cv2
from carkit import bl, mats; from carkit.kit import Kit; from carkit.views import cameras
def finish(path):
    """lens bloom round the lamps and a touch of sharpening, like the photo references"""
    a = cv2.imread(path).astype(np.float32) / 255; w = a.shape[1]; hot = np.clip((a.max(2, keepdims=True) - .93) / .07, 0, 1) * a; b = sum(cv2.GaussianBlur(hot, (0, 0), w * s) * g for s, g in ((.0022, .22), (.008, .13), (.022, .06)))
    a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(b, 0, 1)); a += .35 * (a - cv2.GaussianBlur(a, (0, 0), w * .0009)); cv2.imwrite(path, (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
def make(n):
    t = time.time(); m = importlib.import_module("spec_" + n); bl.reset(); k = Kit(m, mats.library(m.COLORS)); m.build(k); print(f"{n}: built in {time.time() - t:.0f}s, {k.count:,} vertices, {len(bpy.data.objects)} objects", flush=True); return m, k
if __name__ == "__main__":
    n = sys.argv[1]; views = [v for v in sys.argv[2].split(",") if v] if len(sys.argv) > 2 else []; sc = float(sys.argv[3]) if len(sys.argv) > 3 else 1; sm = int(sys.argv[4]) if len(sys.argv) > 4 else 48; out = os.environ.get("OUT", HERE + "/renders")
    m, k = make(n); os.makedirs(out, exist_ok=True); c = (k.b.x0 + k.b.x1) / 2; u = "under" in views; st = bl.studio(c, under=u); C = cameras(m, k)
    for v in views:
        bl.mood(v == 'top', v == 'under')
        cam = C[v]; w = int(1114 * sc); bl.render(cam, f"{out}/{n}_{v}.png", (w, int(w * 346 / 557)), sm); finish(f"{out}/{n}_{v}.png")
    print("total", round(time.process_time()), flush=True)
    if os.environ.get("SAVE"): os.makedirs(HERE + "/blend", exist_ok=True); bpy.context.scene.camera = C["f34"]; bpy.ops.wm.save_as_mainfile(filepath=f"{HERE}/blend/{n}.blend", compress=True)
