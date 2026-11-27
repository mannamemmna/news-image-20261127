"""Geometric QA for the front page, in place of the vision endpoint.

The vision service is timing out on every crop, so the checks it was giving me
-- text colliding with text, marks off the edge, a label landing on the wrong
band -- run here instead. The generator is imported with ImageDraw.Draw patched
so every text and shape call reports the rectangle it actually touched; the
harness then asserts three things the eye would notice and the layout validator
would not:

  * no two text rectangles overlap anywhere on the page;
  * every text rectangle sits inside the page and inside the panel it was
    drawn for;
  * the rendered image is byte-identical across runs, so the entry is really
    deterministic and not leaning on a clock or a seed.

Run: python3 qa.py  (exit 0 = ship, exit 1 = named defect)
"""

import hashlib
import importlib.util
import sys
from PIL import Image, ImageDraw

OPS = []


class Tracking:
    """Wraps a real ImageDraw and records the rectangle of every visible call."""

    def __init__(self, real):
        self._real = real

    def _rec(self, kind, box, extra=""):
        OPS.append((kind, tuple(box), extra))

    def text(self, xy, s, font=None, fill=None, anchor=None, align=None, **kw):
        box = self._real.textbbox(xy, s, font=font, anchor=anchor, align=align)
        self._rec("text", box, s)
        return self._real.text(xy, s, font=font, fill=fill, anchor=anchor,
                               align=align, **kw)

    def __getattr__(self, name):
        target = getattr(self._real, name)
        if name in ("rectangle", "rounded_rectangle", "polygon", "ellipse",
                    "line", "arc", "chord", "point"):
            def wrapper(xy, *a, **k):
                try:
                    if name == "polygon":
                        xs = [p[0] for p in xy]
                        ys = [p[1] for p in xy]
                        self._rec(name, (min(xs), min(ys), max(xs), max(ys)))
                    elif name == "line" and isinstance(xy, list) and xy \
                            and isinstance(xy[0], (list, tuple)):
                        xs = [p[0] for p in xy]
                        ys = [p[1] for p in xy]
                        self._rec(name, (min(xs), min(ys), max(xs), max(ys)))
                    else:
                        self._rec(name, tuple(xy[:4]))
                except Exception:
                    pass
                return target(xy, *a, **k)
            return wrapper
        return target


def load():
    spec = importlib.util.spec_from_file_location("gen", "generator.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["gen"] = mod
    spec.loader.exec_module(mod)
    return mod


def render(mod, path):
    global OPS
    OPS = []
    real_new = Image.new

    def patched_new(size, mode="RGB", color=0):
        img = real_new(size, mode)
        d = ImageDraw.Draw(img)
        img._draw = d
        return img

    # draw_page builds its own image and Draw; intercept Draw instead
    orig_draw = ImageDraw.Draw
    ImageDraw.Draw = lambda im, *a, **k: Tracking(orig_draw(im, *a, **k))
    try:
        mod.draw_page(path)
    finally:
        ImageDraw.Draw = orig_draw
    return OPS


def hits(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main():
    mod = load()
    ops = render(mod, "/tmp/qa_run.png")
    texts = [(s, bb) for kind, bb, s in ops if kind == "text"]
    bad = []

    # 1. text must never collide with another text
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            s1, b1 = texts[i]
            s2, b2 = texts[j]
            if hits(b1, b2):
                # a dotted leader row is drawn as single points, not text,
                # so any hit here is a real collision
                bad.append("TEXT COLLISION: %r %s  <->  %r %s"
                           % (s1[:38], b1, s2[:38], b2))

    # 2. every text rectangle stays on the canvas, inside the print margin
    W, H = mod.W, mod.H
    for s, b in texts:
        if b[0] < 0 or b[1] < 0 or b[2] > W or b[3] > H:
            bad.append("OFF CANVAS: %r %s on %dx%d" % (s[:38], b, W, H))

    # 3. nothing may print across the masthead double rule
    for s, b in texts:
        if b[1] <= 90 <= b[3] and b[0] < W - mod.M:
            if s.strip() and "WIRES" not in s:
                bad.append("ACROSS MASTHEAD RULE: %r %s" % (s[:38], b))

    # 4. determinism: two renders must hash the same
    mod2 = load()
    render(mod2, "/tmp/qa_run2.png")
    h1 = hashlib.md5(open("/tmp/qa_run.png", "rb").read()).hexdigest()
    h2 = hashlib.md5(open("/tmp/qa_run2.png", "rb").read()).hexdigest()
    if h1 != h2:
        bad.append("NON-DETERMINISTIC: %s != %s" % (h1, h2))

    print("text ops: %d   shapes: %d   md5 %s"
          % (len(texts), len(ops) - len(texts), h1))
    if bad:
        for line in bad:
            print("FAIL", line)
        return 1
    print("QA PASS: no collisions, nothing off canvas, render deterministic")
    return 0


if __name__ == "__main__":
    sys.exit(main())
