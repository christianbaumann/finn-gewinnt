# ruff: noqa
"""Prototyp, Wegwerfcode: OpenCV statt NumPy in change_mask und _parts. Nur lesend.

Vergleicht die Ergebnisse, mit "t" auch die Zeiten. Aufruf im Hauptordner:

    uv run python <dieses Skript> data/turns-check t
"""

import sys, time, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np

sys.path.insert(0, ".")
from finn_gewinnt import accuracy
from finn_gewinnt.vision import scene, dart_axis as da

K3 = np.ones((3, 3), np.uint8)
KC = np.ones((da.CLOSE_PX,) * 2, np.uint8)


def change_mask(before, after, threshold=da.DIFF_THRESHOLD):
    b, g, r = cv2.split(cv2.absdiff(before, after))
    changed = cv2.max(cv2.max(b, g), r) > threshold
    factor = (after[changed].astype(np.float32) + 1) / (before[changed].astype(np.float32) + 1)
    f0, f1, f2 = factor.T
    low = np.minimum(np.minimum(f0, f1), f2)
    high = np.maximum(np.maximum(f0, f1), f2)
    shadow = (
        (low >= da.SHADOW_MIN_FACTOR) & (high < 1) & (high - low <= da.SHADOW_MAX_FACTOR_SPREAD)
    )
    changed[changed] = ~shadow
    m = cv2.morphologyEx(changed.view(np.uint8), cv2.MORPH_OPEN, K3)
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, KC)


def parts(mask):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    out = []
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        if a >= da.MIN_PART_PX:
            rows, cols = np.nonzero(labels[y : y + h, x : x + w] == i)
            out.append(np.c_[cols + x, rows + y].astype(float))
    return out


old = (da.change_mask, da._parts)


def use(cm, p):
    da.change_mask = scene.change_mask = cm
    da._parts = p


orig = scene.recognize
calls = []


def rec(b, a, e, c, ch):
    calls.append((b, a, e, c, list(ch)))
    return orig(b, a, e, c, ch)


accuracy.recognize = rec
d = sys.argv[1]
accuracy.evaluate(Path(d))
base = [orig(*c) for c in calls]
use(change_mask, parts)
new = [orig(*c) for c in calls]
print(d, len(calls), "identisch", sum(repr(x) == repr(y) for x, y in zip(base, new)))
if len(sys.argv) > 2:

    def t(f):
        o = []
        for c in calls:
            s = time.perf_counter()
            f(*c)
            o.append(time.perf_counter() - s)
        return f"median {st.median(o) * 1e3:.0f} max {max(o) * 1e3:.0f} ms"

    pool = ThreadPoolExecutor(3)
    par = lambda b, a, e, c, ch: list(
        pool.map(lambda n: da.find_dart_axis(b[n], a[n], c[n], e[n] if e else None), ch)
    )
    from tests import sequence as sq

    def upd():
        im = sq.throw(1, "before")
        s = scene.Scene(sq.calibrations(), im)
        o = []
        for f in sq.Clock().frames(im, 4):
            x = time.perf_counter()
            s.update(f)
            o.append(time.perf_counter() - x)
        return f"median {st.median(o) * 1e3:.1f} max {max(o) * 1e3:.0f} ms"

    for name, v in (
        ("alt", old),
        ("neu", (change_mask, parts)),
        ("alt", old),
        ("neu", (change_mask, parts)),
    ):
        use(*v)
        print(name, "recognize", t(orig), "| axes parallel", t(par), "| update", upd())
