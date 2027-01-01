"""Tests für helfer.py, ohne Kameras und Netz."""

import argparse
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("helfer", Path(__file__).with_name("helfer.py"))
helfer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helfer)


def dart(recognized: str | None, confirmed: str | None, position=(1.0, 2.0)) -> dict:
    return {
        "recognized": None if recognized is None else {"field": recognized},
        "confirmed": None
        if confirmed is None
        else {"field": confirmed, "position": list(position) if position else None},
    }


def save_turn(turns: Path, name: str, darts: list[dict], verified: bool = True) -> None:
    folder = turns / name
    folder.mkdir(parents=True)
    meta = {"verified": verified, "darts": darts, "note": "Würfe"}
    (folder / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def test_count_throws_like_evaluate(tmp_path):
    save_turn(
        tmp_path,
        "001",
        [
            dart("20", "20"),
            dart("1", "18"),
            dart(None, "5"),  # ergänzt: zählt als falsch
        ],
    )
    save_turn(tmp_path, "002", [dart(None, "0", None), dart("3", None)])  # beide zählen nicht
    save_turn(tmp_path, "003", [dart("20", "20")], verified=False)
    save_turn(tmp_path, "004.tmp", [dart("20", "20")])

    counts = helfer.count_throws(tmp_path)

    assert counts == {"throws": 3, "wrong": 2, "unverified": 1, "unreadable": 0}


def test_pinned_commit_only_after_first_throw(tmp_path):
    turns = tmp_path / "turns"
    sessions = [{"commit": "aaa"}, {"commit": "bbb"}]
    (tmp_path / helfer.SESSIONS).write_text(json.dumps(sessions), encoding="utf-8")
    assert helfer.pinned_commit(tmp_path, turns) is None

    save_turn(turns, "001", [dart("20", "20")])

    assert helfer.pinned_commit(tmp_path, turns) == "aaa"


@pytest.mark.parametrize(
    "text",
    [
        r"Fehler in C:\Users\Jörg Müller\repo\data\turns",
        "Fehler in c:/users/jörg müller/repo/data/turns",
        r"OSError: 'C:\\Users\\Jörg Müller\\repo\\data\\turns'",
        r"Fehler in C:\Users\JRGMLL~1\AppData\Local\Temp\x",
    ],
)
def test_anonymize_removes_paths_and_user(text):
    root, home = Path("C:/Users/Jörg Müller/repo"), Path("C:/Users/Jörg Müller")

    clean = helfer.anonymize(text + "\nvon Jörg Müller", root, home, "Jörg Müller")

    assert "jörg" not in clean.lower()
    assert "jrgmll" not in clean.lower()
    assert clean.endswith("von <user>")


ALL = {"vergleich", "3d", "serien"}
DONE = {f"{n:02}": "done" for n in range(1, 6)}


@pytest.mark.parametrize(
    ("available", "states", "results", "quiet_s", "expected"),
    [
        (set(), {}, [], 0.3, []),
        (ALL, {}, [], 0.3, ["vergleich", "3d", "serien"]),
        (ALL, {}, ["ergebnis-vergleich-x.txt", "ergebnis-3d-x.txt"], 0.3, ["serien"]),
        (ALL, {}, ["ergebnis-ruhezeit-x.txt"], 0.2, ["vergleich", "3d"]),
        (set(), DONE, [], 0.2, ["abnahme", "spiel"]),
        (set(), DONE, [], 0.3, ["abnahme"]),
        (set(), DONE, [f"ergebnis-abnahme-{p}-x.txt" for p in ("neu", "alt", "zeit")], 0.3, []),
        (set(), DONE, ["ergebnis-abnahme-neu-x.txt"], 0.3, ["abnahme"]),
        (set(), DONE, ["ergebnis-teil-spiel-x.txt"], 0.2, ["abnahme", "spiel"]),
    ],
)
def test_due_items(available, states, results, quiet_s, expected):
    assert helfer.due_items(available, states, results, quiet_s) == expected


def test_compare_verdicts():
    output = (
        "Zeit in ms                         vorher    nachher  Differenz\n"
        "Scene.update in Ruhe  Median         37.0        5.5      -31.5\n"
        "                      max.           40.0        9.0      -31.0\n"
        "recognize je Dart     Median        174.0      120.0      -54.0\n"
        "Anzeige im Browser    Median        525.0      360.0     -165.0\n"
    )

    lines = helfer.compare_verdicts(output)

    assert [line.rsplit(" ", 1)[1] for line in lines] == ["erfüllt", "VERFEHLT", "erfüllt"]


@pytest.mark.parametrize(
    ("integrated", "expected"), [(False, "1.2 s, Grenze unter 1 s: VERFEHLT"), (True, "0.8 s")]
)
def test_dart_verdicts(integrated, expected):
    output = (
        "  Regeln                 Median 0.20 s, max. 0.50 s\n"
        "  Summe mit 0.3 s Ruhe   Median 0.70 s, max. 1.20 s\n"
    )

    assert expected in helfer.dart_verdicts(output, integrated)[0]


def test_acceptance_verdicts_split_hints():
    output = (
        "Trefferquote: 96/100 = 96.0% (Ziel 95%: erreicht)\n"
        "Prüfhinweise: 10, Fehler ohne Hinweis: 1, unnötige Hinweise je 100 Darts: 7.0\n"
    )

    lines = helfer.acceptance_verdicts(output, 100)

    assert lines[1] == "Nötige Hinweise: 3, unnötige Hinweise: 7"
    assert all(line.endswith("erfüllt") for line in (lines[0], lines[2]))


def test_only_conflicts_in_measured_code_block_the_merge():
    assert helfer.blocking(["CLAUDE.md", "tests/test_browser.py"]) == []
    assert helfer.blocking(["CLAUDE.md", "src/a.py", "uv.lock"]) == ["src/a.py", "uv.lock"]


def test_fixture_turns_takes_only_recordings(tmp_path):
    fixtures = tmp_path / "fixtures"
    save_turn(fixtures, "real-1", [dart("20", "20")])
    (fixtures / "dart-01").mkdir()
    (fixtures / "dart-01" / "meta.json").write_text('{"cameras": {}}', encoding="utf-8")

    copy = helfer.fixture_turns(fixtures, tmp_path / "copy")

    assert [path.name for path in copy.iterdir()] == ["real-1"]
    assert helfer.timing_folders(tmp_path, ("copy", "turns")) == [copy]


@pytest.mark.parametrize(
    ("code", "output", "saved"),
    [
        (
            0,
            "Anzeige im Browser    Median  5  4\nKeine Abweichung in Feld und Status.",
            "ergebnis-vergleich",
        ),
        (1, "1 Abweichungen (Feld, Status):", "ergebnis-teil-vergleich"),
        (1, "Traceback (most recent call last):", "fehler-teil-vergleich"),
    ],
)
def test_compare_counts_only_complete_runs(tmp_path, monkeypatch, code, output, saved):
    monkeypatch.setattr(helfer, "HERE", tmp_path)
    monkeypatch.setattr(helfer, "require_tree", lambda name: tmp_path)
    monkeypatch.setattr(helfer, "short", lambda *args, **kwargs: "abc")
    monkeypatch.setattr(helfer, "stream", lambda command, cwd: (output, code))

    helfer.compare(argparse.Namespace(ohne_browser=False))

    [result] = tmp_path.iterdir()
    assert result.name.rsplit("-", 2)[0] == saved
