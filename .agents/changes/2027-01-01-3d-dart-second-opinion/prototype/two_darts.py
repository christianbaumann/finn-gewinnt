"""Regeln, 3D-Dart und zweiter Dart je Ereignis an den echten Würfen.

Braucht `dart_fit.py` aus dem 3D-Branch, daher aus dessen Worktree starten:
uv run python <dieses Skript> <Haupt-Checkout>/data [neu]
"""

import sys, json
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
from finn_gewinnt import storage
from finn_gewinnt.domain.board import score_at
from finn_gewinnt.vision import dart_fit as D
from finn_gewinnt.vision.scene import recognize

R = Path(sys.argv[1])
# Soll je Ereignis, am Bild geprüft. Nicht genannte: bestätigtes Feld aus meta.json
T = {
    "180129-026 2": ["5", "5"],
    "181758-017 2": ["1", "14"],
    "182017-020 2": ["13", "1"],
    "182146-023 2": ["5", "5"],
    "182528-030 2": ["0", "1"],
    "182053-021 1": ["5", "1"],
    "134601-030 3": ["20"],
    "161739-012 2": ["20"],
    "161838-015 3": ["12"],
    "162450-031 2": ["D20"],
    "163245-058 3": ["19"],
    "175131-002 2": ["5"],
    "175625-015 3": ["18"],
    "175726-017 2": ["19", "3"],
    "180224-028 2": ["T4"],
    "180304-029 1": ["20"],
    "180304-029 2": ["1"],
    "180441-032 2": ["5", "12"],
    "180528-033 2": ["5"],
    "180626-035 2": ["D19", "8"],
    "180945-041 3": ["3"],
    "181136-001 2": ["20", "1"],
    "181832-018 2": ["1"],
    "181832-018 3": [],
    "181932-019 1": ["T5", "20"],
    "181932-019 2": ["3"],
    "182053-021 2": ["1"],
    "182332-027 2": ["T1"],
    "182424-028 2": ["20"],
    "182528-030 1": ["1"],
    "182632-032 1": [],
    "182632-032 2": ["12"],
    "182632-032 3": ["18"],
    "182721-033 2": ["14"],
    "182834-035 2": ["4", "14"],
    "182909-036 2": ["18", "12"],
    "183020-038 2": ["T8"],
    "183059-039 2": ["13", "20"],
    "183134-040 1": ["6"],
    "183134-040 2": ["4"],
    "183134-040 3": ["0"],
    "183221-041 3": [],
    "183256-042 2": ["1", "D1"],
}
SECOND_SCORE = 0.43


def search(full, axes, cal, shape=D.GENERIC_SHAPE):
    if len(full) < 2:
        return None
    co = [D._scaled(v, 4) for v in full]
    poses = D._axis_starts(axes, cal) + D._grid_starts(co, shape)
    st = []
    for v, p in D._ranked(co, shape, [p + (0, 0, 0, 0, s) for p in poses for s in D.SPINS]):
        if all(D._apart(D._placement(p), D._placement(q)) for _, q in st):
            st.append((v, p))
        if len(st) == D.STARTS:
            break
    ref = sorted((D._refine(co, shape, v, p, D.COARSE_STEPS) for v, p in st), key=lambda r: -r[0])
    fi = [D._scaled(v, 2) for v in full]
    v, p = max(
        (
            D._refine(fi, shape, v, p, D.FINE_STEPS)
            for v, p in D._ranked(fi, shape, [p for _, p in ref[:2]])
        ),
        key=lambda r: r[0],
    )
    return v, D._placement(p)


def without(view, pl, grow=25, shape=D.GENERIC_SHAPE):
    m, r = D._model(shape)
    dr = D._draw(view, pl.to_board(m), r)
    occ = np.zeros_like(view.changed)
    if dr:
        mask, (x0, y0), (x1, y1) = dr
        occ[y0:y1, x0:x1] = mask > 0
    occ = cv2.dilate(occ, np.ones((grow, grow), np.uint8))
    vis = view.visible & (1 - occ)
    ch = view.changed & vis
    n, l, s, _ = cv2.connectedComponentsWithStats(ch)
    k = (s[:, 4] >= D.MIN_BLOB_PX).astype(np.uint8)
    k[0] = 0
    return D._view(view.camera, k[l], vis)


def work(j):
    cv2.setNumThreads(1)
    d, i = j
    d = Path(d)
    x = storage.load_turn(d)[1][i - 1]
    cal = {n: c for n, (_, c) in storage.load_calibrations(d).items()}
    b, a, e = (storage.load_images(d, l) for l in (x.before, x.after, x.empty))
    ch = {n: cal[n] for n in x.changed}
    rec = recognize(b, a, e, cal, x.changed)
    full = D._views(b, a, e, ch)
    f = search(full, rec.axes, ch)
    g = None
    cnt = []
    conf = rec.hit and rec.hit.confidence.value
    if f:
        rest = [without(v, f[1]) for v in full]
        cnt = [v.changed_count for v in rest]
        rest = [v for v in rest if v.changed_count >= D.MIN_CHANGED_PX]
        g = search(rest, {}, ch)
    o = lambda h: (
        h
        and (
            score_at(h[1].point).label,
            round(float(h[0]), 2),
            round(h[1].point.x),
            round(h[1].point.y),
        )
    )
    return dict(
        conf=conf,
        k=d.name[9:] + f" {i}",
        set=d.parent.name,
        new=d.name.startswith("2027"),
        soll=x.field,
        r=score_at(rec.hit.point).label if rec.hit else None,
        f=o(f),
        g=o(g),
        rest=cnt,
    )


if __name__ == "__main__":
    jobs = []
    for s in ("turns", "turns-check", "turns-check2"):
        for d in sorted((R / s).glob("20270101-*" if sys.argv[2:] else "20*")):
            if not (d / "meta.json").exists():
                continue
            for i, x in enumerate(storage.load_turn(d)[1], 1):
                if x.before and x.empty and not x.removed and any(d.glob(f"*-{x.after}.png")):
                    jobs.append((str(d), i))
    with Pool(6) as p:
        o = p.map(work, jobs, chunksize=4)
    for x in o:
        x["truth"] = T.get(x["k"], [x["soll"]]) if x["new"] else [x["soll"]]
        x["m"] = x["f"][0] if x["f"] and x["f"][1] >= D.MIN_SCORE else None
        x["second"] = x["g"][0] if x["g"] and x["g"][1] >= SECOND_SCORE else None
        x["both"] = x["r"] if x["m"] is None or (x["r"] and x["conf"] == "sicher") else x["m"]
    from collections import Counter

    for name, new in (("neu", True), ("alt", False)):
        one = [x for x in o if x["new"] == new and len(x["truth"]) == 1 and x["truth"] != [None]]
        two = [x for x in o if x["new"] == new and len(x["truth"]) == 2]
        if not one:
            continue
        print(
            name,
            "einzeln",
            len(one),
            {k: sum(x[k] == x["truth"][0] for x in one) for k in ("r", "m", "both")},
            "erfundener zweiter",
            sum(x["second"] is not None for x in one),
        )
        clash = [x for x in one if x["r"] and x["m"] and x["r"] != x["m"]]
        print(
            "  Widerspruch",
            Counter(
                (
                    x["conf"],
                    "3D"
                    if x["m"] == x["truth"][0]
                    else "Regeln"
                    if x["r"] == x["truth"][0]
                    else "keiner",
                )
                for x in clash
            ),
        )
        hits = lambda a, t: sum((Counter(v for v in a if v) & Counter(t)).values())
        print(
            "  doppelt",
            len(two),
            "Regeln",
            sum(hits([x["r"]], x["truth"]) for x in two),
            "beide",
            sum(hits([x["both"], x["second"]], x["truth"]) for x in two),
            "zweiter gefunden",
            sum(x["second"] is not None for x in two),
            "ganz richtig",
            sum(hits([x["both"], x["second"]], x["truth"]) == 2 for x in two),
        )
