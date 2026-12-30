"""Quote künstlicher Würfe je Teil, Problemfall und Darteigenschaft, Vergleich zweier Läufe.

uv run python -m tools.synth.report <Aufnahmen> [--save lauf.json] [--compare lauf.json]
"""

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from finn_gewinnt import accuracy
from finn_gewinnt.cameras.replay import META_FILE
from finn_gewinnt.cameras.source import CameraError, RecordingError
from finn_gewinnt.domain.turn import Confidence

# So viele Bereiche für Zahlenfelder mit mehr verschiedenen Werten
NUMBER_GROUPS = 4
NO_SYNTH = "ohne synth"
MAKES_CASE = "makes_case"


def load_synth(turns: Path, throws: Sequence[accuracy.Throw]) -> dict[str, dict]:
    """Je Wurf mit `synth` in meta.json: part, case, die Felder aus spec und, falls gespeichert,
    ob der Dart den Fall ausmacht.
    """
    result = {}
    for throw in throws:
        folder, number = throw.name.rsplit(" Dart ", 1)
        meta = json.loads((turns / folder / META_FILE).read_text(encoding="utf-8"))
        synth = meta.get("synth")
        if synth:
            result[throw.name] = {
                "part": synth["part"],
                "case": synth["case"] or "keiner",
                **_flatten(synth["spec"], "spec."),
            }
            # Ältere Sätze haben die Markierung nicht
            if MAKES_CASE in synth:
                result[throw.name][MAKES_CASE] = synth[MAKES_CASE][int(number) - 1]
    return result


def _flatten(spec: Mapping, prefix: str) -> dict:
    fields = {}
    for key, value in spec.items():
        if isinstance(value, dict):
            fields |= _flatten(value, f"{prefix}{key}.")
        else:
            fields[prefix + key] = value
    return fields


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _group_labels(values: Mapping[str, object]) -> dict[str, tuple[tuple, str]]:
    """Je Wurf Sortierschlüssel und Gruppe, viele verschiedene Zahlen werden zu Bereichen."""
    numbers = sorted({v for v in values.values() if _is_number(v)})
    ranged = len(numbers) > NUMBER_GROUPS
    width = (numbers[-1] - numbers[0]) / NUMBER_GROUPS if ranged else 0

    def label(value: object) -> tuple[tuple, str]:
        if ranged and _is_number(value):
            # Gerundet, sonst rutscht ein Wert auf der Grenze in den unteren Bereich
            index = min(int(round((value - numbers[0]) / width, 9)), NUMBER_GROUPS - 1)
            low = numbers[0] + index * width
            until = "bis" if index == NUMBER_GROUPS - 1 else "bis unter"
            return (0, index), f"{low:g} {until} {low + width:g}"
        if _is_number(value):
            return (0, value), f"{value:g}"
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        return (1, text), text

    return {name: label(value) for name, value in values.items()}


def _share(throws: Sequence[accuracy.Throw]) -> str:
    right = sum(t.correct for t in throws)
    return f"{right}/{len(throws)} = {right / len(throws):.1%}"


def _section(
    title: str, throws: Sequence[accuracy.Throw], values: Mapping[str, object]
) -> list[str]:
    labels = _group_labels(values)
    lines = [f"\n{title} (richtig/gesamt)"]
    for group in sorted(set(labels.values())):
        members = [t for t in throws if labels[t.name] == group]
        lines.append(f"  {group[1]:<20} {_share(members)}")
    return lines


def format_report(evaluation: accuracy.Evaluation, synth: Mapping[str, dict]) -> str:
    throws = evaluation.throws
    lines = [f"Richtig: {_share(throws)}"]
    fields = dict.fromkeys(["part", "case"])
    keys = {key for entry in synth.values() for key in entry} - {MAKES_CASE}
    fields |= dict.fromkeys(sorted(keys))
    for field in fields:
        values = {
            t.name: synth[t.name].get(field, "fehlt") if t.name in synth else NO_SYNTH
            for t in throws
        }
        lines += _section(field, throws, values)
        making = [t for t in throws if synth.get(t.name, {}).get(MAKES_CASE)]
        if field == "case" and making:
            cases = {t.name: synth[t.name]["case"] for t in making}
            lines += _section("case, nur ausmachende Darts", making, cases)
    sure = [t for t in throws if not t.correct and t.confidence is Confidence.SURE]
    lines.append(f'\nFalsche Treffer mit Status "sicher": {len(sure)}')
    lines += [f"  {t.name}: Soll {t.expected or '?'}, erkannt {t.found}" for t in sure]
    return "\n".join(lines)


def _run(evaluation: accuracy.Evaluation) -> dict[str, dict]:
    return {t.name: {"correct": t.correct, "found": t.found} for t in evaluation.throws}


def _load_run(path: Path) -> dict[str, dict]:
    try:
        run = json.loads(path.read_text(encoding="utf-8"))
        return {name: {"correct": t["correct"], "found": t["found"]} for name, t in run.items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise RecordingError(f"Kein lesbarer Lauf in {path}.") from error


def format_comparison(evaluation: accuracy.Evaluation, earlier: Mapping[str, dict]) -> str:
    changed = [
        t
        for t in evaluation.throws
        if t.name in earlier and t.correct != earlier[t.name]["correct"]
    ]
    lines = []
    for title, correct in (("Neu richtig", True), ("Neu falsch", False)):
        members = [t for t in changed if t.correct == correct]
        lines.append(f"{title}: {len(members)}")
        lines += [
            f"  {t.name}: Soll {t.expected or '?'},"
            f" vorher {earlier[t.name]['found'] or '-'}, jetzt {t.found or '-'}"
            for t in members
        ]
    alone = set(earlier) ^ {t.name for t in evaluation.throws}
    if alone:
        lines.append(f"Nur in einem der Läufe: {len(alone)}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tools.synth.report", description=__doc__)
    parser.add_argument("turns", type=Path, help="Aufnahmen")
    parser.add_argument("--save", type=Path, help="Lauf für einen späteren Vergleich speichern")
    parser.add_argument("--compare", type=Path, help="mit gespeichertem Lauf vergleichen")
    args = parser.parse_args(argv)
    try:
        # Vor dem Rechnen und vor --save lesen, beide dürfen dieselbe Datei nennen
        earlier = _load_run(args.compare) if args.compare else None
        evaluation = accuracy.evaluate(args.turns)
        print(format_report(evaluation, load_synth(args.turns, evaluation.throws)))
        if earlier is not None:
            print("\n" + format_comparison(evaluation, earlier))
        if args.save:
            args.save.write_text(json.dumps(_run(evaluation), indent=2), encoding="utf-8")
    except (CameraError, OSError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
