from dataclasses import replace

import pytest
from sequence import calibrations, throw

from finn_gewinnt import accuracy, cli, storage
from finn_gewinnt.cameras.source import RecordingError
from finn_gewinnt.domain.turn import Confidence, Correction, Dart
from finn_gewinnt.vision.scene import Shot, recognize


def _shot(number: int) -> Shot:
    before, after = throw(number, "before"), throw(number, "after")
    return Shot(before, after, throw(1, "before"), tuple(sorted(before)))


def _detected(shot: Shot) -> Dart:
    hit = recognize(shot.before, shot.after, shot.empty, calibrations(), shot.changed).hit
    return Dart(hit.point, hit.cameras, hit.confidence)


def _save(folder, darts, verified=True):
    ids = {name: name for name in calibrations()}
    storage.save_turn(folder, darts, ids, calibrations(), verified)


@pytest.fixture(scope="module")
def turns(tmp_path_factory):
    """Ein richtiger Wurf, ein korrigierter, ein übersehener, ein Abpraller, ein gelöschter."""
    turns = tmp_path_factory.mktemp("turns")
    first, second = _shot(1), _shot(2)
    wrong = Dart(correction=Correction(_detected(first).point))
    _save(turns / "a", [(_detected(first), first, False), (wrong, second, False)])
    missed = Dart(correction=Correction(_detected(first).point), by_hand=True)
    bounce = Dart(correction=Correction(None), by_hand=True)
    _save(
        turns / "b",
        [(missed, None, False), (bounce, None, False), (_detected(second), second, True)],
    )
    _save(turns / "c", [(_detected(first), first, False)], verified=False)
    return turns


def test_compares_verified_throws_with_confirmed_field(turns):
    evaluation = accuracy.evaluate(turns)

    assert [(t.expected, t.found) for t in evaluation.throws] == [
        ("D20", "D20"),
        ("D20", "D6"),
        ("D20", None),
    ]
    assert (evaluation.right, evaluation.bounces, evaluation.removed) == (1, 1, 1)


def test_same_data_gives_same_result(turns):
    def results():
        return [(t.found, t.confidence, t.cameras) for t in accuracy.evaluate(turns).throws]

    assert results() == results()


def test_unclear_dart_counts_as_wrong(tmp_path):
    _save(tmp_path / "a", [(Dart(), _shot(1), False)])

    evaluation = accuracy.evaluate(tmp_path)

    assert (evaluation.right, len(evaluation.throws)) == (0, 1)


def test_command_reports_groups_and_errors(turns, capsys):
    assert cli.main(["evaluate", "--turns", str(turns)]) == 1

    output = capsys.readouterr().out
    assert "Trefferquote: 1/3 = 33.3% (Ziel 95%: verfehlt)" in output
    assert "Für die Abnahme fehlen 97 Würfe." in output
    assert "1 unbestätigte Aufnahmen" in output
    assert "Status (falsch/gesamt)" in output
    assert "b Dart 1: Soll D20, erkannt - (unklar, ohne Bilder" in output


def test_command_succeeds_when_target_is_met(tmp_path, capsys):
    shot = _shot(1)
    _save(tmp_path / "a", [(_detected(shot), shot, False)])

    assert cli.main(["evaluate", "--turns", str(tmp_path)]) == 0
    assert "vorläufig erreicht" in capsys.readouterr().out


def test_detected_dart_set_to_bounce_counts_as_wrong(tmp_path):
    shot = _shot(1)
    dart = replace(_detected(shot), correction=Correction(None))
    _save(tmp_path / "a", [(dart, shot, False)])

    evaluation = accuracy.evaluate(tmp_path)

    assert (evaluation.right, len(evaluation.throws), evaluation.bounces) == (0, 1, 0)


def test_hint_of_the_new_recognition_is_evaluated(tmp_path, monkeypatch):
    shot = _shot(1)
    _save(tmp_path / "a", [(_detected(shot), shot, False)])

    def with_hint(*args):
        result = recognize(*args)
        return replace(result, hit=replace(result.hit, check=True))

    monkeypatch.setattr(accuracy, "recognize", with_hint)

    assert [t.check for t in accuracy.evaluate(tmp_path).throws] == [True]


def test_report_counts_hints_and_errors_without_one():
    def dart(name, found, check):
        return accuracy.Throw(name, "D20", found, Confidence.CLOSE, 3, 4.0, 0.1, check)

    throws = (
        dart("richtig", "D20", False),
        dart("unnötig", "D20", True),
        dart("gemeldet", "D6", True),
        dart("still", "D6", False),
        dart("übersehen", None, False),
    )

    report = accuracy.format_report(accuracy.Evaluation(throws, 0, 0, 0))

    assert "Prüfhinweise: 2, Fehler ohne Hinweis: 2, unnötige Hinweise je 100 Darts: 20.0" in report
    assert (
        "gemeldet: Soll D20, erkannt D6 (knapp, 3 Kameras, Grenze 4.0 mm, bitte prüfen)" in report
    )
    assert "still: Soll D20, erkannt D6 (knapp, 3 Kameras, Grenze 4.0 mm)" in report


def test_without_verified_throws_a_message_is_given(tmp_path):
    with pytest.raises(RecordingError, match="Keine geprüften Würfe"):
        accuracy.evaluate(tmp_path)
