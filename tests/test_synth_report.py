import json
import shutil
from pathlib import Path

import pytest

from finn_gewinnt import accuracy, storage
from finn_gewinnt.domain.board import BoardPoint, polar, score_at
from finn_gewinnt.domain.turn import Confidence, Correction, Dart
from finn_gewinnt.vision.scene import Shot, recognize
from tools.synth import report

FIXTURES = Path(__file__).parent / "fixtures"
DARTS = ("dart-01", "dart-02", "dart-03")


@pytest.fixture(scope="module")
def shots():
    """Je Fixture Bilder, Kalibrierung und erkannter Punkt."""
    result = []
    for name in DARTS:
        folder = FIXTURES / name
        saved = storage.load_calibrations(folder)
        calibrations = {camera: c for camera, (_, c) in saved.items()}
        before, after = (storage.load_images(folder, label) for label in ("before", "after"))
        shot = Shot(before, after, before, tuple(sorted(before)))
        hit = recognize(before, after, before, calibrations, shot.changed).hit
        result.append((shot, calibrations, hit.point))
    return result


def _other_field(point: BoardPoint) -> BoardPoint:
    field = polar(165, 0)
    return field if score_at(point).label != score_at(field).label else polar(165, 90)


def _record(folder, shot_data, right, synth=None):
    """Aufnahme mit einem Dart, dessen bestätigtes Feld zur Erkennung passt oder nicht."""
    shot, calibrations, found = shot_data
    point = found if right else _other_field(found)
    dart = Dart(correction=Correction(point))
    ids = {camera: camera for camera in calibrations}
    storage.save_turn(folder, [(dart, shot, False)], ids, calibrations, verified=True)
    if synth:
        meta_path = folder / "meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["synth"] = synth
        meta_path.write_text(json.dumps(meta), encoding="utf-8")


def _synth(part, case, barrel, color, length):
    spec = {"barrel": {"diameter": barrel}, "color": color, "length": length, "rgb": [1, 0, 0]}
    return {"part": part, "case": case, "spec": spec, "seed": 1}


@pytest.fixture(scope="module")
def recordings(shots, tmp_path_factory):
    """Fünf künstliche Aufnahmen und eine echte, falsch sind b, d und f."""
    turns = tmp_path_factory.mktemp("synth")
    plan = (
        ("a", True, _synth("schwierig", "eng", 6.0, "rot", 30)),
        ("b", False, _synth("schwierig", "eng", 6.5, "rot", 34)),
        ("c", True, _synth("schwierig", "rand", 7.0, "weiß", 38)),
        ("d", False, _synth("wie-echt", None, 7.5, "weiß", 42)),
        ("e", True, _synth("wie-echt", None, 8.0, "weiß", 46)),
        ("f", False, None),
    )
    for index, (name, right, synth) in enumerate(plan):
        _record(turns / name, shots[index % len(shots)], right, synth)
    return turns


@pytest.fixture
def turns(recordings, tmp_path):
    return Path(shutil.copytree(recordings, tmp_path / "turns"))


def _run(capsys, *args):
    assert report.main([str(a) for a in args]) == 0
    return capsys.readouterr().out


def _section(output, title):
    block = output.split(f"\n{title} (richtig/gesamt)\n")[1].split("\n\n")[0]
    return [" ".join(line.split()) for line in block.splitlines()]


def test_share_and_count_per_part_case_and_property(turns, capsys):
    output = _run(capsys, turns)

    assert "Richtig: 3/6 = 50.0%" in output
    assert _section(output, "part") == [
        "ohne synth 0/1 = 0.0%",
        "schwierig 2/3 = 66.7%",
        "wie-echt 1/2 = 50.0%",
    ]
    assert _section(output, "case") == [
        "eng 1/2 = 50.0%",
        "keiner 1/2 = 50.0%",
        "ohne synth 0/1 = 0.0%",
        "rand 1/1 = 100.0%",
    ]
    assert _section(output, "spec.color") == [
        "ohne synth 0/1 = 0.0%",
        "rot 1/2 = 50.0%",
        "weiß 2/3 = 66.7%",
    ]
    assert _section(output, "spec.rgb") == ["[1, 0, 0] 3/5 = 60.0%", "ohne synth 0/1 = 0.0%"]


def test_numbers_are_grouped_in_ascending_ranges(turns, capsys):
    output = _run(capsys, turns)

    assert _section(output, "spec.barrel.diameter") == [
        "6 bis unter 6.5 1/1 = 100.0%",
        "6.5 bis unter 7 0/1 = 0.0%",
        "7 bis unter 7.5 1/1 = 100.0%",
        "7.5 bis 8 1/2 = 50.0%",
        "ohne synth 0/1 = 0.0%",
    ]


def test_wrong_sure_hits_are_named_separately():
    def throw(name, found, confidence):
        return accuracy.Throw(name, "D20", found, confidence, 3, 2.0, 0.1)

    evaluation = accuracy.Evaluation(
        (
            throw("a Dart 1", "D6", Confidence.SURE),
            throw("a Dart 2", "D6", Confidence.CLOSE),
            throw("a Dart 3", "D20", Confidence.SURE),
        ),
        0,
        0,
        0,
    )

    lines = report.format_report(evaluation, {}).split('Falsche Treffer mit Status "sicher"')[1]

    assert lines == ": 1\n  a Dart 1: Soll D20, erkannt D6"


def test_comparison_names_exactly_the_changed_throws(turns, shots, tmp_path, capsys):
    run = tmp_path / "lauf.json"
    _run(capsys, turns, "--save", run)
    unchanged = _run(capsys, turns, "--compare", run)
    _record(turns / "a", shots[0], False)
    _record(turns / "b", shots[1], True)

    output = _run(capsys, turns, "--compare", run)

    assert "Neu richtig: 0\nNeu falsch: 0" in unchanged
    comparison = output.split("Neu richtig: ")[1].splitlines()
    assert [line.split(":")[0].strip() for line in comparison] == [
        "1",
        "b Dart 1",
        "Neu falsch",
        "a Dart 1",
    ]


def test_comparison_counts_throws_missing_in_one_run(turns, tmp_path, capsys):
    run = tmp_path / "lauf.json"
    _run(capsys, turns, "--save", run)
    shutil.rmtree(turns / "f")

    output = _run(capsys, turns, "--compare", run)

    assert "Nur in einem der Läufe: 1" in output


def test_synth_does_not_change_evaluate(turns):
    def results():
        return [
            (t.name, t.expected, t.found, t.confidence) for t in accuracy.evaluate(turns).throws
        ]

    with_synth = results()
    for meta_path in turns.glob("*/meta.json"):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta.pop("synth", None)
        meta_path.write_text(json.dumps(meta), encoding="utf-8")

    assert results() == with_synth


def test_unreadable_earlier_run_gives_a_message(turns, tmp_path, capsys):
    assert report.main([str(turns), "--compare", str(tmp_path / "fehlt.json")]) == 1
    assert "Fehler: Kein lesbarer Lauf" in capsys.readouterr().err


def test_value_on_range_boundary_belongs_to_the_upper_range():
    values = (0.1, 0.3, 0.5, 0.7, 0.9)
    throws = tuple(
        accuracy.Throw(f"{v} Dart 1", "D20", "D20", Confidence.SURE, 3, 2.0, 0.1) for v in values
    )
    synth = {t.name: {"spec.x": v} for t, v in zip(throws, values, strict=True)}

    output = report.format_report(accuracy.Evaluation(throws, 0, 0, 0), synth)

    assert "0.7 bis 0.9 2/2" in " ".join(output.split())


def test_share_per_case_counts_only_the_darts_that_make_it_up(shots, tmp_path, capsys):
    # Richtig ist nur der zweite Dart, jede verschobene Auswahl trifft einen falschen
    darts = []
    ids = {}
    for index, right in enumerate((False, True, False)):
        shot, calibrations, found = shots[index]
        point = found if right else _other_field(found)
        darts.append((Dart(correction=Correction(point)), shot, False))
        ids = {camera: camera for camera in calibrations}
    turns = tmp_path / "turns"
    for name, case, marks in (("a", "angestoßen", [False, True, False]), ("b", "rand", None)):
        storage.save_turn(turns / name, darts, ids, shots[0][1], verified=True)
        meta_path = turns / name / "meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["synth"] = _synth("schwierig", case, 6.0, "rot", 30)
        # Ohne Markierung wie in älteren Sätzen
        if marks:
            meta["synth"]["makes_case"] = marks
        meta_path.write_text(json.dumps(meta), encoding="utf-8")

    output = _run(capsys, turns)

    assert _section(output, "case") == ["angestoßen 1/3 = 33.3%", "rand 1/3 = 33.3%"]
    assert _section(output, "case, nur ausmachende Darts") == ["angestoßen 1/1 = 100.0%"]
    assert "makes_case" not in output


def test_sets_without_the_mark_are_reported_without_that_section(turns, capsys):
    assert "ausmachende" not in _run(capsys, turns)
