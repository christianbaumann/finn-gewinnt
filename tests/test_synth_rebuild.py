import json
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
from sequence import calibrations, throw

from finn_gewinnt import storage
from finn_gewinnt.accuracy import Evaluation, Throw
from finn_gewinnt.domain.board import BoardPoint, polar, score_at
from finn_gewinnt.domain.turn import Confidence, Correction, Dart
from finn_gewinnt.vision.camera import camera_from
from finn_gewinnt.vision.placement import Placement
from finn_gewinnt.vision.scene import Shot, recognize
from tools.synth import rebuild
from tools.synth.model import REFERENCE_DART

CALIBRATIONS = calibrations()
CAMERAS = {name: camera_from(c) for name, c in CALIBRATIONS.items()}
IDS = {name: name for name in CALIBRATIONS}


def views(*darts, hidden=()):
    """Änderung, wie sie genau diese Darts ergäben."""
    result = []
    for camera in CAMERAS.values():
        masks = [rebuild.silhouette(camera, REFERENCE_DART, d) for d in darts]
        covered = np.zeros_like(masks[0])
        for other in hidden:
            covered |= rebuild.silhouette(camera, REFERENCE_DART, other)
        result.append(rebuild.View(camera, np.bitwise_or.reduce(masks) & (1 - covered), covered))
    return result


def apart(first, second):
    """Winkel zwischen den Achsen in Grad."""
    cosine = first.rotation()[:, 2] @ second.rotation()[:, 2]
    return np.degrees(np.arccos(min(cosine, 1.0)))


@pytest.mark.parametrize(
    "truth",
    [
        Placement(polar(103, 10), 27, 40, 20),
        Placement(polar(60, 200), 8, 290, 70),
        # Fast liegend, kommt in den Aufnahmen vor
        Placement(polar(73, 135), 75, 232, 10),
    ],
)
def test_fit_recovers_tilt_and_direction_from_the_outline(truth):
    value, found = rebuild.fit(views(truth), REFERENCE_DART, truth.point)

    assert value > 0.9
    assert found.point == truth.point
    assert apart(found, truth) < 2


def test_fit_moves_a_clicked_point_to_the_dart_but_stays_in_the_field():
    truth = Placement(polar(130, 92), 20, 30, 0)
    # Gut 7 cm daneben: der Klick sagt nur das Feld
    click = polar(55, 97)
    field = score_at(truth.point).label
    assert score_at(click).label == field

    _, found = rebuild.fit(views(truth), REFERENCE_DART, click, field)

    assert np.hypot(found.point.x - truth.point.x, found.point.y - truth.point.y) < 2
    # Knapp neben dem Feld des Darts, dorthin darf der Einstich nicht wandern
    start = Placement(polar(130, 101), truth.tilt, truth.lean, truth.spin)
    _, outside = rebuild.refine(views(truth), REFERENCE_DART, start, "10")
    assert score_at(outside.point).label == "10"


def entry(recognized, confirmed):
    result = {"field": "20", "position": confirmed}
    return {"recognized": recognized and {"position": recognized}, "confirmed": result}


def test_only_an_unchanged_recognition_counts_as_exact_point():
    assert not rebuild._is_corrected(entry([1, 2], [1, 2]))
    assert rebuild._is_corrected(entry([1, 2], [1, 3]))
    assert rebuild._is_corrected(entry(None, [1, 2]))


def test_a_stuck_dart_moves_only_when_the_images_show_it():
    empty = {n: np.full((720, 1280, 3), 200, np.uint8) for n in CAMERAS}

    def photo(*darts):
        images = {}
        for name, camera in CAMERAS.items():
            images[name] = empty[name].copy()
            for dart in darts:
                images[name][rebuild.silhouette(camera, REFERENCE_DART, dart) > 0] = 30
        return images

    stuck = Placement(polar(60, 0), 15, 20, 0)
    pushed = Placement(stuck.point, 24, 60, 0)
    new = Placement(polar(64, 8), 20, 340, 0)
    before = photo(stuck)

    def move(after):
        return rebuild._bumped(CAMERAS, (empty, before, after), [stuck, new], 0, REFERENCE_DART)

    assert move(photo(stuck, new)) is None
    assert apart(move(photo(pushed, new)), pushed) < 3


def record(folder, numbers, corrected=()):
    """Aufnahme aus den Würfen der Fixtures, mit dem erkannten Einstich bestätigt."""
    darts, empty = [], throw(numbers[0], "before")
    for number in numbers:
        shot = Shot(throw(number, "before"), throw(number, "after"), empty, tuple(sorted(empty)))
        hit = recognize(shot.before, shot.after, empty, CALIBRATIONS, shot.changed).hit
        # Ein Klick liegt neben dem Erkannten, hier etwas näher zur Mitte
        click = BoardPoint(hit.point.x * 0.95, hit.point.y * 0.95)
        correction = Correction(click) if number in corrected else None
        darts.append((Dart(hit.point, hit.cameras, hit.confidence, correction), shot, False))
    storage.save_turn(folder, darts, IDS, CALIBRATIONS, verified=True)


def test_rebuilt_recording_shows_the_same_throws(tmp_path):
    pytest.importorskip("mitsuba", reason="Gruppe synth fehlt")
    record(tmp_path / "echt" / "a", (4, 5))

    fits = rebuild.rebuild_turn(tmp_path / "echt" / "a", tmp_path / "neu")

    assert [f["dart"] for f in fits] == [1, 2]
    assert all(f["overlap"] > 0.3 and not f["corrected"] for f in fits)
    assert not any(f["bumped"] for f in fits)
    real, rebuilt = (rebuild.evaluate(tmp_path / n) for n in ("echt", "neu"))
    assert [t.found for t in rebuilt.throws] == [t.expected for t in real.throws]
    # Vorher-Bild ist das Nachher-Bild davor, die leere Scheibe ohne Dart
    saved = tmp_path / "neu" / "a"
    _, darts = storage.load_turn(saved)
    for first, second in zip(darts, darts[1:], strict=False):
        after = storage.load_images(saved, first.after)
        before = storage.load_images(saved, second.before)
        assert all((after[n] == before[n]).all() for n in after)
    photo = storage.load_images(saved, darts[0].empty)
    assert all(cv2.absdiff(photo[n], throw(4, "before")[n]).max(axis=2).mean() < 6 for n in photo)
    meta = json.loads((saved / "meta.json").read_text(encoding="utf-8"))
    source = json.loads((tmp_path / "echt" / "a" / "meta.json").read_text(encoding="utf-8"))
    assert meta["darts"] == source["darts"]


def test_unverified_recordings_are_left_out(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "meta.json").write_text('{"verified": false}', encoding="utf-8")

    assert rebuild.rebuild_turn(tmp_path / "a", tmp_path / "neu") is None
    assert not (tmp_path / "neu").exists()


@pytest.fixture
def stubbed(monkeypatch):
    """rebuild_turn ohne Rendern und Suche: merkt sich, was beide bekommen."""
    seen = SimpleNamespace(renders=[], fits=[], views=[])
    views_of = rebuild._views

    def render(photos, calibrations, darts, *, seed=None):
        seen.renders.append((seed, [p for _, p in darts]))
        return {name: image.copy() for name, image in photos.items()}

    def views(cameras, before, after, others, spec):
        seen.views.append(list(others))
        return views_of(cameras, before, after, others, spec)

    def fit(views, spec, point, field=None):
        seen.fits.append((point, field))
        return 0.5, Placement(point, float(len(seen.fits)), 0.0, 0.0)

    monkeypatch.setattr(rebuild, "render_throw", render)
    monkeypatch.setattr(rebuild, "_views", views)
    monkeypatch.setattr(rebuild, "fit", fit)
    monkeypatch.setattr(rebuild, "_bumped", lambda *args: None)
    return seen


def tilts(placements):
    return [p.tilt for p in placements]


def test_each_dart_hides_the_stuck_ones_and_each_image_has_its_own_noise(tmp_path, stubbed):
    record(tmp_path / "a", (4, 5, 6))

    rebuild.rebuild_turn(tmp_path / "a", tmp_path / "neu")

    assert [tilts(v) for v in stubbed.views] == [[], [1.0], [1.0, 2.0]]
    assert [tilts(darts) for _, darts in stubbed.renders] == [
        [],
        [1.0],
        [1.0, 2.0],
        [1.0, 2.0, 3.0],
    ]
    assert len({seed for seed, _ in stubbed.renders}) == 4


def test_a_correction_passes_the_field_to_the_fit(tmp_path, stubbed):
    record(tmp_path / "a", (4, 5), corrected=(5,))

    fits = rebuild.rebuild_turn(tmp_path / "a", tmp_path / "neu")

    assert [field for _, field in stubbed.fits] == [None, "25"]
    assert [f["corrected"] for f in fits] == [False, True]


def test_a_bumped_dart_keeps_its_new_pose_and_the_new_one_is_fitted_again(
    tmp_path, stubbed, monkeypatch
):
    pushed = Placement(polar(100, 0), 40.0, 0.0, 0.0)
    monkeypatch.setattr(
        rebuild,
        "_bumped",
        lambda cameras, images, placements, number, spec: pushed if len(placements) == 2 else None,
    )
    record(tmp_path / "a", (4, 5, 6))

    fits = rebuild.rebuild_turn(tmp_path / "a", tmp_path / "neu")

    assert [f["bumped"] for f in fits] == [[], [1], []]
    # Alte und neue Lage sind beim zweiten Anpassen ausgeblendet
    assert [tilts(v) for v in stubbed.views] == [[], [1.0], [1.0, 40.0], [40.0, 3.0]]
    assert [tilts(darts) for _, darts in stubbed.renders][2:] == [[40.0, 3.0], [40.0, 3.0, 4.0]]


def test_removed_and_bounced_darts_get_no_images(tmp_path, stubbed):
    record(tmp_path / "a", (4, 5, 6))
    path = tmp_path / "a" / "meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    meta["darts"][1]["confirmed"] = None
    path.write_text(json.dumps(meta), encoding="utf-8")

    fits = rebuild.rebuild_turn(tmp_path / "a", tmp_path / "neu")

    assert [f["dart"] for f in fits] == [1, 3]
    assert not list((tmp_path / "neu" / "a").glob("*-dart2-*"))


def evaluation(*results):
    throws = tuple(
        Throw(name, "20", found, Confidence.CLOSE, cameras, 3.0, 0.1)
        for name, found, cameras in results
    )
    return Evaluation(throws, 0, 0, 0)


def test_comparison_gives_shares_and_names_the_failing_throws():
    real = evaluation(("a", "20", 3), ("b", "1", 3), ("c", "20", 2), ("d", "1", 0))
    synth = evaluation(("a", "20", 3), ("b", "20", 3), ("c", None, 3), ("d", "5", 2))

    lines = rebuild.compare(real, synth).splitlines()

    assert lines[0] == (
        "3 Kameras mit Dartachse: echt 2/4 = 50.0%, nachgebaut 3/4 = 75.0%, Abweichung +25.0 Punkte"
    )
    assert lines[1] == "Quote: echt 2/4 = 50.0%, nachgebaut 2/4 = 50.0%, Abweichung +0.0 Punkte"
    assert "  beide ja 1, nur echt 1, nur nachgebaut 1, keiner 1" in lines
    assert "  beide ja 2, nur echt 0, nur nachgebaut 1, keiner 1" in lines
    assert lines[-3:] == ["  b: 20: 1 / 20", "  c: 20: 20 / -", "  d: 20: 1 / 5"]
    with pytest.raises(ValueError):
        rebuild.compare(real, evaluation(("a", "20", 3)))


def test_fit_ignores_what_a_stuck_dart_covers():
    stuck = Placement(polar(100, 0), 20, 350, 0)
    truth = Placement(BoardPoint(4.0, 96.0), 25, 30, 40)

    # Verdecktes zählt auch beim Umriss nicht mit, sonst läge selbst die richtige Lage unter 1
    assert rebuild.overlap(views(truth, hidden=[stuck]), REFERENCE_DART, truth) == 1.0
    value, found = rebuild.fit(views(truth, hidden=[stuck]), REFERENCE_DART, truth.point)

    assert value > 0.9
    assert apart(found, truth) < 3


def test_stuck_darts_and_the_cut_off_part_say_nothing():
    stuck = Placement(polar(100, 0), 20, 350, 0)
    before = {n: np.zeros((720, 1280, 3), np.uint8) for n in CAMERAS}
    for image in before.values():
        image[100:600, 200:1000] = 100
    after = {n: np.full_like(i, 200) for n, i in before.items()}

    for view, camera in zip(
        rebuild._views(CAMERAS, before, after, [stuck], REFERENCE_DART),
        CAMERAS.values(),
        strict=True,
    ):
        covered = rebuild.silhouette(camera, REFERENCE_DART, stuck) > 0
        assert covered.any()
        assert not view.changed[covered].any()
        assert not view.changed[:100].any() and not view.changed[:, 1000:].any()
        assert view.changed[300, 600]


def test_a_worker_keeps_to_its_threads():
    dr = pytest.importorskip("drjit", reason="Gruppe synth fehlt")
    before = dr.thread_count(), cv2.getNumThreads()
    try:
        rebuild._limit_threads(2)

        assert (dr.thread_count(), cv2.getNumThreads()) == (2, 1)
    finally:
        dr.set_thread_count(before[0])
        cv2.setNumThreads(before[1])


def test_every_process_of_the_pool_is_limited(tmp_path, monkeypatch):
    seen = {}

    class Pool:
        def __init__(self, jobs, **options):
            seen.update(options, jobs=jobs)

        def __enter__(self):
            return SimpleNamespace(map=map)

        def __exit__(self, *_):
            return False

    monkeypatch.setattr(rebuild, "ProcessPoolExecutor", Pool)
    monkeypatch.setattr(rebuild, "combined", lambda folders: None)
    monkeypatch.setattr(rebuild, "compare", lambda real, rebuilt: "")

    rebuild.main([str(tmp_path), "--out", str(tmp_path / "out"), "--jobs", "6"])

    assert seen == {"jobs": 6, "initializer": rebuild._limit_threads, "initargs": (2,)}


@pytest.mark.parametrize(("jobs", "threads"), ((1, 12), (2, 6), (6, 2), (12, 2)))
def test_processes_share_the_threads(jobs, threads):
    assert rebuild.pool_options(jobs)["initargs"] == (threads,)
