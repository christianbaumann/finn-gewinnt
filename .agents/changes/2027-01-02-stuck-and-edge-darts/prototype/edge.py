"""Drei Randdarts nacheinander, aus einem Bild zusammengesetzt. Aus dem Haupt-Checkout starten."""

from pathlib import Path
import itertools, numpy as np
from finn_gewinnt import storage
from finn_gewinnt.cameras.source import Frame, FrameSet
from finn_gewinnt.vision.scene import Scene

f = Path("data/turns/20270101-182632-032")
cal = {n: c for n, (_, c) in storage.load_calibrations(f).items()}
e, s = storage.load_images(f, "dart1-after"), storage.load_images(f, "dart1-before")
B = {"cam2": [0, 850, 945, 1280], "cam3": [0, 300, 352, 1280]}
m = Scene(cal)._changes(e, s)
for n in B:
    print(
        n,
        "px je Streifen",
        [
            int(
                m[n][
                    :,
                    max(0, a - Scene(cal)._areas[n][1].start) : max(
                        0, b - Scene(cal)._areas[n][1].start
                    ),
                ].sum()
            )
            for a, b in zip(B[n], B[n][1:])
        ],
        "gesamt",
        int(m[n].sum()),
    )
for p2 in itertools.permutations(range(3)):
    sc = Scene(cal)
    t = 0.0
    out = []

    def feed(im, sec=1.5):
        global t
        for _ in range(int(sec * 10)):
            t += 0.1
            ev = sc.update(FrameSet(tuple(Frame(n, i, t) for n, i in im.items())))
            if ev:
                out.append(type(ev).__name__)

    feed(e)
    cur = {n: i.copy() for n, i in e.items()}
    for k in range(3):
        for n, i in (("cam2", k), ("cam3", p2[k])):
            a, b = B[n][i], B[n][i + 1]
            cur[n][:, a:b] = s[n][:, a:b]
        feed({n: i.copy() for n, i in cur.items()})
        out.append(f"| Dart{k + 1}")
    feed(e)
    print(p2, out)
