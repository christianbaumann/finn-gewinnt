# ruff: noqa
"""Prototyp, Wegwerfcode: heutige Regeln, Ensemble daraus und freie 3D-Anpassung. Nur lesend.

Ergebnisse in ../design.md. Aufruf im Hauptordner, Bedingungen: clean, after1, all1, noise1;
die letzte Zahl (jeder wievielte Wurf) ist freiwillig:

    uv run python <dieses Skript> <Ausgabe.jsonl> clean,after1,all1 30
"""

import sys, json, time, zlib
from pathlib import Path
from itertools import product
from dataclasses import replace
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
import cv2, numpy as np
from finn_gewinnt import storage
from finn_gewinnt.domain import board
from finn_gewinnt.domain.board import BoardPoint, score_at
from finn_gewinnt.vision import scene
from finn_gewinnt.vision.dart_axis import change_mask, relit, disc_mask
from tools.synth.camera import camera_from
from tools.synth.model import REFERENCE_DART as SPEC, Placement
from tools.synth import rebuild as rb


def shift(img, d):
    return cv2.warpAffine(
        img,
        np.float32([[1, 0, d[0]], [0, 1, d[1]]]),
        (img.shape[1], img.shape[0]),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE,
    )


def lab(h):
    return score_at(h.point).label if h else None


def views(before, after, empty, cals, changed):
    out = []
    for n in changed:
        c = cals[n]
        disc = disc_mask(c, board.BOARD_RADIUS)
        ch = change_mask(before[n], after[n])
        if ch[disc].mean() > 0.25:
            continue
        stuck = change_mask(relit(empty[n], before[n], disc), before[n])
        stuck = cv2.dilate(stuck, np.ones((5, 5), np.uint8))
        # nur Flecken, die die (leicht geweitete) Scheibe beruehren
        ch = ch & (1 - stuck)
        num, l, st, _ = cv2.connectedComponentsWithStats(ch)
        wide = cv2.dilate(disc.astype(np.uint8), np.ones((61, 61), np.uint8))
        keep = np.unique(l[(wide > 0) & (ch > 0)])
        keep = [k for k in keep if k and st[k, 4] >= 40]
        ch = np.isin(l, keep).astype(np.uint8)
        out.append(rb.View(camera_from(c), ch, stuck))
    return out


def small(v, k):
    cam = v.camera
    w, h = cam.size[0] // k, cam.size[1] // k
    c = replace(cam, focal=cam.focal / k, center=(cam.center + 0.5) / k - 0.5, size=(w, h))
    r = lambda m: (cv2.resize(m * 255, (w, h), interpolation=cv2.INTER_AREA) > 110).astype(np.uint8)
    return rb.View(c, r(v.changed), r(v.hidden))


ALONG = np.linspace(8, SPEC.length - 5, 12)


def coarse(vs):
    """Alle Lagen auf einmal: wie viel der Achse liegt auf veraenderten Pixeln."""
    g = np.arange(-216, 217, 9.0)
    X, Y = np.meshgrid(g, g)
    P = np.c_[X.ravel(), Y.ravel()]
    P = P[np.hypot(*P.T) <= 218]
    T = [(0.0, 0.0)] + [(t, l) for t in (14.0, 28.0, 42.0) for l in range(0, 360, 45)]
    D = np.array([Placement(BoardPoint(0, 0), t, l, 0).rotation()[:, 2] for t, l in T])
    pts = P[:, None, None, :]
    A = D[None, :, None, :] * ALONG[None, None, :, None]
    A = np.repeat(A, len(P), 0)
    A[..., :2] += pts
    flat = A.reshape(-1, 3)
    num = 0
    den = 1e-6
    for v in vs:
        q = np.round(v.camera.project(flat)).astype(int)
        w, h = v.camera.size
        ok = (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
        q[~ok] = 0
        ch = v.changed[q[:, 1], q[:, 0]] * ok
        hi = v.hidden[q[:, 1], q[:, 0]] * ok
        free = ok & (hi == 0)
        num = num + (ch.astype(float)).reshape(A.shape[:3]).sum(2)
        den = den + free.reshape(A.shape[:3]).sum(2)
    sc = num / np.maximum(den, len(vs) * 4)
    i = np.argsort(-sc.ravel())[:60]
    return [Placement(BoardPoint(*map(float, P[k // len(T)])), *T[k % len(T)], 0.0) for k in i]


def joint(full):
    """Freie Suche ueber Einstich und Lage, unabhaengig von den Achsregeln."""
    vs = [small(v, 4) for v in full]
    fine = [small(v, 2) for v in full]
    f = lambda p: rb.overlap(vs, SPEC, p)
    c = coarse(vs)
    c = sorted(c, key=lambda p: -f(p))
    starts = []
    for p in c:
        if all(
            np.hypot(p.point.x - q.point.x, p.point.y - q.point.y) > 12 or rb._angle(p, q) > 20
            for q in starts
        ):
            starts.append(p)
        if len(starts) == 5:
            break

    def ref(p, v, steps, sh, rounds):
        for _ in range(rounds):
            imp = True
            while imp:
                imp = False
                mv = [
                    replace(p, tilt=p.tilt + a * steps[0], lean=p.lean + b * steps[1])
                    for a, b in product((-1, 0, 1), repeat=2)
                    if a or b
                ]
                mv += [replace(p, spin=p.spin + a * steps[2]) for a in (-1, 1)]
                for dx, dy in product((-sh, 0, sh), repeat=2):
                    if dx or dy:
                        q = BoardPoint(p.point.x + dx, p.point.y + dy)
                        mv += [replace(p, point=q), rb._pivoted(p, q)]
                for m in map(rb._clamped, mv):
                    w = f(m)
                    if w > v:
                        v, p, imp = w, m, True
            steps = steps / 2
            sh /= 2
        return v, p

    r = [ref(p, f(p), np.array([8.0, 20.0, 22.0]), 6.0, 2) for p in starts]
    r = sorted(r, key=lambda t: -t[0])[:2]
    vs = fine
    r = [ref(p, f(p), np.array([2.0, 5.0, 6.0]), 1.5, 3) for v, p in r]
    return max(r, key=lambda t: t[0])


def one(a):
    folder, i, cond = a
    folder = Path(folder)
    cv2.setNumThreads(0)
    _, darts = storage.load_turn(folder)
    d = darts[i]
    cals = {n: c for n, (_, c) in storage.load_calibrations(folder).items()}
    b, af, e = (storage.load_images(folder, x) for x in (d.before, d.after, d.empty))
    rng = np.random.default_rng(zlib.crc32(f"{folder.name}{i}{cond}".encode()))
    if cond.startswith("after"):
        af = {n: shift(x, rng.uniform(-0.7, 0.7, 2)) for n, x in af.items()}
    if cond.startswith("all"):
        ds = {n: rng.uniform(-0.7, 0.7, 2) for n in b}
        b, af, e = ({n: shift(x, ds[n]) for n, x in s.items()} for s in (b, af, e))
    if cond.startswith("noise"):
        b, af = (
            {
                n: np.clip(x + rng.normal(0, 3, x.shape), 0, 255).astype(np.uint8)
                for n, x in s.items()
            }
            for s in (b, af)
        )
    t = time.time()
    h = scene.recognize(b, af, e, cals, d.changed).hit
    tr = time.time() - t
    out = dict(
        name=f"{folder.parent.name}/{folder.name}#{i + 1}",
        dart=i + 1,
        cond=cond,
        soll=d.field,
        rule=lab(h),
        conf=h.confidence.value if h else "-",
        rp=[h.point.x, h.point.y] if h else None,
        tr=tr,
    )
    # Ensemble: Schwelle und kleine Verschiebungen
    hits = [h]
    keep = scene.DIFF_THRESHOLD
    for k, (th, dx, dy) in enumerate(
        [(24, 0, 0), (32, 0, 0), (28, 0.5, 0), (28, -0.5, 0), (28, 0, 0.5), (28, 0, -0.5)]
    ):
        scene.DIFF_THRESHOLD = th
        bb, aa, ee = (
            {n: shift(x, (dx, dy)) for n, x in s.items()} if dx or dy else s for s in (b, af, e)
        )
        hits.append(scene.recognize(bb, aa, ee, cals, d.changed).hit)
    scene.DIFF_THRESHOLD = keep
    c = Counter(map(lab, hits))
    out["ens"] = c.most_common(1)[0][0]
    out["ens_n"] = c.most_common(1)[0][1]
    vs = views(b, af, e, cals, d.changed)
    t = time.time()
    if vs:
        v, p = joint(vs)
        out.update(
            joint=score_at(p.point).label,
            jp=[p.point.x, p.point.y],
            jv=v,
            tilt=p.tilt,
            lean=p.lean,
            tj=time.time() - t,
        )
        if h:
            q = Placement(h.point, 0, 0, 0)
    return out


if __name__ == "__main__":
    conds = sys.argv[2].split(",")
    jobs = []
    dirs = [ROOT / "data" / x for x in ("turns", "turns-check", "turns-check2")]
    metas = [
        m.parent for d in dirs for m in sorted(d.glob("*/meta.json")) if m.parent.suffix != ".tmp"
    ]
    metas += [
        f
        for f in sorted((ROOT / "tests/fixtures").glob("*"))
        if f.name.startswith(("real", "synth"))
    ]
    for f in metas:
        ver, ds = storage.load_turn(f)
        if not ver and "fixtures" not in str(f):
            continue
        for i, d in enumerate(ds):
            if d.removed or not d.before or not d.after or not d.field:
                continue
            jobs += [(str(f), i, c) for c in conds]
    if len(sys.argv) > 3:
        jobs = jobs[:: int(sys.argv[3])]
    with ProcessPoolExecutor(11) as ex, open(sys.argv[1], "w") as o:
        for r in ex.map(one, jobs, chunksize=2):
            o.write(json.dumps(r) + "\n")
            o.flush()
