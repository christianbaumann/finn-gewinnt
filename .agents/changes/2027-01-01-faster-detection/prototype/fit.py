# ruff: noqa
"""Prototyp, Wegwerfcode: wo die 3D-Anpassung ihre Zeit verbraucht, 8 Darts. Nur lesend.

Aufruf im Hauptordner: uv run python <dieses Skript>
"""

import sys, time, cProfile, pstats, statistics as st
from pathlib import Path
import cv2

sys.path[:0] = [".", ".agents/changes/2027-01-01-3d-dart-second-opinion/prototype"]
import exp
from finn_gewinnt import storage
from tools.synth import rebuild as rb

cv2.setNumThreads(0)
jobs = []
for f in sorted(Path("data/turns-check").glob("*/meta.json"))[:8]:
    f = f.parent
    _, ds = storage.load_turn(f)
    d = next((d for d in ds if not d.removed and d.before and d.after and d.field), None)
    if not d:
        continue
    cals = {n: c for n, (_, c) in storage.load_calibrations(f).items()}
    b, a, e = (storage.load_images(f, x) for x in (d.before, d.after, d.empty))
    jobs.append(exp.views(b, a, e, cals, d.changed))
n = [0]
o = rb.overlap


def counted(*a):
    n[0] += 1
    return o(*a)


ts = []
ns = []
cs = []
for v in jobs:
    s = time.perf_counter()
    exp.joint(v)
    ts.append(time.perf_counter() - s)
    s = time.perf_counter()
    exp.coarse([exp.small(x, 4) for x in v])
    cs.append(time.perf_counter() - s)
rb.overlap = counted
for v in jobs:
    n[0] = 0
    exp.joint(v)
    ns.append(n[0])
print("joint s", [round(t, 2) for t in ts], "median", round(st.median(ts), 2))
print("davon coarse", round(st.median(cs), 2))
print("overlap-Aufrufe median", st.median(ns))
rb.overlap = o
p = cProfile.Profile()
p.enable()
for v in jobs:
    exp.joint(v)
p.disable()
pstats.Stats(p).sort_stats("tottime").print_stats(14)
