"""Ziehen nach Beginn mit steckenden Darts. Aus dem Haupt-Checkout starten."""

from pathlib import Path
from finn_gewinnt import storage
from finn_gewinnt.cameras.source import Frame, FrameSet
from finn_gewinnt.vision.scene import Scene


def run(d, empty, stuck, known, limit=None):
    f = Path("data/turns/20270101-" + d)
    cal = {n: c for n, (_, c) in storage.load_calibrations(f).items()}
    e, s = storage.load_images(f, empty), storage.load_images(f, stuck)
    sc = Scene(cal)
    t = 0.0
    out = []

    def feed(im, sec=1.5):
        nonlocal t
        for _ in range(int(sec * 10)):
            t += 0.1
            ev = sc.update(FrameSet(tuple(Frame(n, i, t) for n, i in im.items())))
            if ev:
                out.append((type(ev).__name__, getattr(ev, "hit", None) and round(ev.hit.point.x)))

    if known:
        feed(e)
        print(
            "  leer gleicht Stand mit Darts:",
            sc._looks_like(e, s),
            {n: int(m.sum()) for n, m in sc._changes(sc._relit(e, s), s).items()},
        )
        feed(s)
    else:
        feed(s)
    out.append("WEITER")
    sc.next_turn()
    feed(s, 0.5)
    feed(e)
    return out


print("182632 leer vorher bekannt")
print(" ", run("182632-032", "dart1-after", "dart1-before", True))
print("182632 Start mit Darts")
print(" ", run("182632-032", "dart1-after", "dart1-before", False))
print("normal 180441 leer bekannt")
print(" ", run("180441-032", "empty1", "dart2-after", True))
print("normal 180441 Start mit Darts")
print(" ", run("180441-032", "empty1", "dart2-after", False))
