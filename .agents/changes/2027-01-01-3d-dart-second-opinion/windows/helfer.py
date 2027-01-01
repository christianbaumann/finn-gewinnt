"""Helfer für die Messungen am Windows-Rechner, Ablauf in anleitung.md."""

import argparse
import getpass
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / "data"
FASTER = "2027-01-01-faster-detection"
QUIET = "2027-01-01-faster-detection-quiet"
DART = "2027-01-01-3d-dart-second-opinion"
# main vor beiden Änderungen
OLD_COMMIT = "7b668d2"
OLD_TURNS = ("turns", "turns-check", "turns-check2")
NEW_TURNS = "turns-check3"
TARGET_THROWS = 100
SESSIONS = "sitzungen.json"
SERIES_FREE_GB = 10
# Weniger Serien gelten nur als Zwischenstand (geplant sind 40)
SERIES_MIN = 35
CHROMIUM = ["uv", "run", "--locked", "playwright", "install", "chromium"]
SCENE = "src/finn_gewinnt/vision/scene.py"
TOOLS = {
    "vergleich": (FASTER, "tools/time_detection.py"),
    "3d": (DART, "tools/measure_time.py"),
    "serien": (QUIET, "tools/record_series.py"),
}
TREES = {
    "vergleich": ("alt", "schnell"),
    "3d": ("3d",),
    "serien": ("alt", "serien"),
    "abnahme": ("alt", "abnahme"),
    # alt: für Kameraprüfung und Kalibrierung
    "spiel": ("alt", "serien"),
}
TITLES = {
    "vergleich": "Termin 1a: Zeitvergleich alt gegen neu",
    "3d": "Termin 1b: Zeit des 3D-Darts",
    "serien": "Termin 1c: Bildserien aufnehmen und auswerten",
    "abnahme": "Termin 2: Abnahme mit neuen Würfen",
    "spiel": "Termin 2: kurzes Spiel mit neuer Ruhezeit",
}


def tree(name: str) -> Path:
    return ROOT / ".agents" / "worktrees" / f"windows-{name}"


def run(command: list[str], cwd: Path, capture: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        cwd=cwd,
        env=environment(),
        capture_output=capture,
        encoding="utf-8",
        errors="replace",
    )


def environment() -> dict[str, str]:
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
    env.pop("VIRTUAL_ENV", None)
    return env


def stream(command: list[str], cwd: Path) -> tuple[str, int]:
    """Zeigt die Ausgabe laufend und gibt sie auch zurück."""
    lines = []
    with subprocess.Popen(
        command,
        cwd=cwd,
        env=environment(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    ) as process:
        for line in process.stdout:
            print(line, end="")
            lines.append(line)
    return "".join(lines), process.returncode


def git(*args: str, cwd: Path | None = None) -> str:
    done = run(["git", *args], cwd or ROOT)
    if done.returncode:
        sys.exit(f"git {' '.join(args)} fehlgeschlagen:\n{done.stdout}{done.stderr}")
    return done.stdout.strip()


def git_ok(*args: str, cwd: Path | None = None) -> bool:
    return run(["git", *args], cwd or ROOT).returncode == 0


def ref(branch: str) -> str:
    """Nach dem Merge gelöschte Branches: main."""
    return (
        f"origin/{branch}" if git_ok("rev-parse", "--verify", f"origin/{branch}") else "origin/main"
    )


def short(commit: str, cwd: Path | None = None) -> str:
    return git("rev-parse", "--short", commit, cwd=cwd)


def has_file(branch: str, path: str) -> bool:
    return git_ok("cat-file", "-e", f"{ref(branch)}:{path}")


def anonymize(text: str, root: Path, home: Path, user: str) -> str:
    """Ersetzt Pfade und Benutzernamen, das Repo ist öffentlich."""
    known = ((root, "<repo>"), (Path(tempfile.gettempdir()), "<temp>"), (home, "~"))
    for path, name in known:
        plain = str(path).replace("\\", "/")
        # auch mit \ und doppeltem \ (repr in Fehlermeldungen)
        for variant in (plain, plain.replace("/", "\\"), plain.replace("/", "\\\\")):
            text = re.sub(re.escape(variant), lambda _, n=name: n, text, flags=re.IGNORECASE)
    # Rest, etwa Kurznamen wie CHRIST~1
    text = re.sub(r"(?i)(?:\b[a-z]:)?[\\/]+(?:users|home)[\\/]+[^\\/'\"\r\n]+", "~", text)
    if len(user) >= 3:
        text = re.sub(rf"(?<!\w){re.escape(user)}(?!\w)", "<user>", text, flags=re.IGNORECASE)
    return text


def cpu_name() -> str:
    if sys.platform == "win32":
        import winreg

        key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
            name = winreg.QueryValueEx(handle, "ProcessorNameString")[0]
    else:
        name = platform.processor()
    return f"{name.strip()}, {os.cpu_count()} Threads, {platform.system()} {platform.release()}"


def write_result(
    kind: str, state: str, command: str, output: str, code: int, verdicts: list[str], ok: bool
) -> None:
    """`fehler-*` zählt nicht als gemessen."""
    prefix = "ergebnis" if ok else "fehler"
    text = (
        f"Datum: {datetime.now():%Y-%m-%d %H:%M}\n"
        f"Rechner: {cpu_name()}\n"
        f"Stand: {state}\n"
        f"Befehl: {command}\n"
        f"Exit-Code: {code}\n" + "".join(f"{line}\n" for line in verdicts) + f"\n{output}"
    )
    path = HERE / f"{prefix}-{kind}-{datetime.now():%Y%m%d-%H%M%S}.txt"
    path.write_text(anonymize(text, ROOT, Path.home(), getpass.getuser()), encoding="utf-8")
    print("\n" + "".join(f"{line}\n" for line in verdicts) + f"Gespeichert: {path.name}")


def limit(title: str, value: float, unit: str, met: bool, bound: str) -> str:
    amount = f"{value:g} {unit}".rstrip()
    return f"{title}: {amount}, Grenze {bound}: {'erfüllt' if met else 'VERFEHLT'}"


def compare_verdicts(output: str) -> list[str]:
    """Grenzen aus design.md von faster-detection, Abnahme PR 1."""

    def medians(row: str) -> tuple[float, float] | None:
        found = re.search(rf"{row}\s+Median\s+([\d.]+)\s+([\d.]+)", output)
        return (float(found[1]), float(found[2])) if found else None

    lines = []
    for title, row, bound in (
        ("Scene.update in Ruhe, Median", r"Scene\.update in Ruhe", 15),
        ("recognize, Median", "recognize je Dart", 100),
    ):
        if found := medians(row):
            lines.append(limit(title, found[1], "ms", found[1] < bound, f"unter {bound} ms"))
    if found := medians("Anzeige im Browser"):
        gain = round(found[0] - found[1], 1)
        lines.append(limit("Anzeige kürzer um, Median", gain, "ms", gain >= 100, "ab 100 ms"))
    else:
        lines.append("Anzeige im Browser: nicht gemessen")
    return lines


def dart_verdicts(output: str, integrated: bool) -> list[str]:
    """Langsamster Dart samt Ruhe unter 1 s (design.md des 3D-Darts).

    Nutzt die Erkennung `fit_dart` schon, zählt measure_time es in "Summe" doppelt.
    """
    ruhe = re.search(r"Summe mit ([\d.]+) s Ruhe\s+Median [\d.]+ s, max\. ([\d.]+) s", output)
    rules = re.search(r"Regeln\s+Median [\d.]+ s, max\. ([\d.]+) s", output)
    if not ruhe or not rules:
        return []
    slowest = round(float(rules[1]) + float(ruhe[1]), 2) if integrated else float(ruhe[2])
    title = "Langsamster Dart samt Ruhe"
    if integrated:
        title += " (Regeln + Ruhe, 3D-Dart steckt in den Regeln)"
    return [limit(title, slowest, "s", slowest < 1, "unter 1 s")]


def acceptance_verdicts(output: str, throws: int) -> list[str]:
    rate = re.search(r"Trefferquote: (\d+)/(\d+)", output)
    if not rate:
        return []
    right, total = int(rate[1]), int(rate[2])
    share = round(100 * right / total, 1)
    lines = [limit("Richtig", share, "%", right / total >= 0.95, "ab 95 %")]
    hints = re.search(r"Prüfhinweise: (\d+), Fehler ohne Hinweis: (\d+)", output)
    if hints:
        missed = int(hints[2])
        needed = total - right - missed
        lines += [
            f"Nötige Hinweise: {needed}, unnötige Hinweise: {int(hints[1]) - needed}",
            limit("Fehler ohne Hinweis", missed, "", missed <= 1, "höchstens 1"),
        ]
    if throws < TARGET_THROWS:
        lines.append(f"Vorläufig: erst {throws} von {TARGET_THROWS} Würfen")
    return lines


def count_throws(turns: Path) -> dict:
    """Zählt wie `evaluate`: ohne gelöschte Treffer und ergänzte Abpraller."""
    counts = {"throws": 0, "wrong": 0, "unverified": 0, "unreadable": 0}
    for meta in sorted(turns.glob("*/meta.json")):
        if meta.parent.suffix == ".tmp":
            continue
        try:
            turn = json.loads(meta.read_text(encoding="utf-8"))
            if not turn["verified"]:
                counts["unverified"] += 1
                continue
            for dart in turn["darts"]:
                confirmed, recognized = dart["confirmed"], dart["recognized"]
                if confirmed is None:
                    continue
                by_hand = recognized is None
                if by_hand and confirmed["field"] == "0" and confirmed["position"] is None:
                    continue
                counts["throws"] += 1
                right = not by_hand and recognized["field"] == confirmed["field"] is not None
                counts["wrong"] += not right
        except (OSError, ValueError, KeyError, TypeError):
            counts["unreadable"] += 1
    return counts


def load_sessions(folder: Path) -> list[dict]:
    path = folder / SESSIONS
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def pinned_commit(folder: Path, turns: Path) -> str | None:
    """Ab dem ersten gezählten Wurf gilt der Code der ersten Sitzung."""
    sessions = load_sessions(folder)
    if sessions and count_throws(turns)["throws"]:
        return sessions[0]["commit"]
    return None


def require_tree(name: str) -> Path:
    path = tree(name)
    if not path.exists():
        sys.exit(f"Worktree {path.name} fehlt, zuerst: helfer.py vorbereiten")
    if git("status", "--porcelain", cwd=path):
        sys.exit(f"Änderungen in {path}: nichts anfassen, den Nutzer fragen.")
    return path


def require_pinned() -> Path:
    path = require_tree("abnahme")
    pin = pinned_commit(HERE, DATA / NEW_TURNS)
    head = git("rev-parse", "HEAD", cwd=path)
    if pin and pin != head:
        sys.exit(f"Code geändert: Würfe ab {pin[:7]}, jetzt {head[:7]}. helfer.py vorbereiten")
    return path


def require_calibration() -> Path:
    folder = DATA / "calibration"
    if not folder.is_dir():
        sys.exit("data/calibration fehlt, zuerst: helfer.py kalibrieren")
    return folder


def set_tree(name: str, commit: str) -> None:
    path = tree(name)
    if path.exists():
        require_tree(name)
        git("checkout", "--detach", commit, cwd=path)
    else:
        git("worktree", "add", "--detach", str(path), commit)


def sync(name: str) -> None:
    path = tree(name)
    if run(["uv", "sync", "--locked"], path, capture=False).returncode:
        sys.exit(f"uv sync in {path.name} fehlgeschlagen.")
    print(f"{path.name}: {short('HEAD', path)}")


def blocking(conflicts: list[str]) -> list[str]:
    """Konflikte, die den gemessenen Code treffen."""
    return [
        p
        for p in conflicts
        if p.startswith(("src/", "tools/")) or p in ("pyproject.toml", "uv.lock")
    ]


def merge_faster(path: Path) -> None:
    """3D-Stand um die Beschleunigung ergänzen, nur lokal, nie pushen."""
    other = git("rev-parse", ref(FASTER))
    # Eigene Identität: der Commit bleibt im Worktree
    config = ["-c", "user.name=Messung", "-c", "user.email=messung@localhost"]
    config += ["-c", "commit.gpgsign=false"]
    message = f"Messstand: {short('HEAD', path)} + {short(other)}"
    if git_ok(*config, "merge", "--no-ff", "-m", message, other, cwd=path):
        return
    conflicts = git("diff", "--name-only", "--diff-filter=U", cwd=path).splitlines()
    if not conflicts or blocking(conflicts):
        git_ok("merge", "--abort", cwd=path)
        print(f"Merge gescheitert ({', '.join(conflicts) or 'Ursache unbekannt'}): ohne {FASTER}.")
        return
    git("checkout", "--ours", "--", *conflicts, cwd=path)
    git("add", "--", *conflicts, cwd=path)
    message += f", Konflikte ({', '.join(conflicts)}) mit Stand 3D-Dart"
    git(*config, "commit", "-m", message, cwd=path)
    print(message)


def state_of_3d(path: Path) -> str:
    other = ref(FASTER)
    if git_ok("merge-base", "--is-ancestor", other, "HEAD", cwd=path):
        subject = git("log", "-1", "--format=%s", cwd=path)
        own = subject.startswith("Messstand:")
        detail = subject if own else f"{short('HEAD', path)}, enthält {short(other)}"
        return f"3D-Dart mit faster-detection ({detail})"
    return f"3D-Dart {short('HEAD', path)} OHNE faster-detection {short(other)} (Merge gescheitert)"


def quiet_seconds() -> float:
    found = re.search(r"^QUIET_S = ([\d.]+)", git("show", f"{ref(QUIET)}:{SCENE}"), re.MULTILINE)
    return float(found[1])


def task_states(change: str = DART) -> dict[str, str]:
    folder = f".agents/changes/{change}/tasks/"
    states = {}
    for path in git("ls-tree", "--name-only", "origin/main", folder).splitlines():
        found = re.search(r"^status:\s*(\S+)", git("show", f"origin/main:{path}"), re.MULTILINE)
        states[Path(path).name[:2]] = found.group(1) if found else "open"
    return states


def due_items(
    available: set[str], states: dict[str, str], results: list[str], quiet_s: float
) -> list[str]:
    def measured(kind: str) -> bool:
        return any(name.startswith(f"ergebnis-{kind}") for name in results)

    ready = all(states.get(task) == "done" for task in ("01", "02", "03", "04", "05"))
    wanted = {
        "vergleich": "vergleich" in available and not measured("vergleich"),
        "3d": "3d" in available and not ready and not measured("3d"),
        "serien": "serien" in available and not measured("ruhezeit"),
        "abnahme": ready
        and not all(measured(f"abnahme-{part}") for part in ("neu", "alt", "zeit")),
        "spiel": ready and quiet_s < 0.3 and not measured("spiel"),
    }
    return [item for item, is_due in wanted.items() if is_due]


def faster_done() -> bool:
    """Gemessen wird erst, wenn PR 1 vollständig ist."""
    states = task_states(FASTER)
    return all(states.get(task) == "done" for task in ("01", "02", "03", "04"))


def current_due() -> list[str]:
    git("fetch", "--prune", "origin")
    available = {item for item, (branch, path) in TOOLS.items() if has_file(branch, path)}
    if not faster_done():
        available -= {"vergleich", "3d"}
    results = sorted(path.name for path in HERE.glob("ergebnis-*"))
    return due_items(available, task_states(), results, quiet_seconds())


def due(_: argparse.Namespace) -> int:
    items = current_due()
    print(f"Tasks 3D-Dart (origin/main): {task_states()}")
    if not faster_done():
        print("faster-detection Task 01 bis 04 nicht alle done: Termin 1a und 1b warten.")
    print(f"Ruhezeit auf {ref(QUIET)}: {quiet_seconds():g} s")
    for branch, path in TOOLS.values():
        if not has_file(branch, path):
            print(f"Noch nicht vorhanden: {path} auf {ref(branch)}")
    for name in OLD_TURNS:
        print(f"data/{name}: {'vorhanden' if timing_folders(DATA, (name,)) else 'FEHLT'}")
    print(f"data/calibration: {'vorhanden' if (DATA / 'calibration').is_dir() else 'FEHLT'}")
    print("".join(f"Fällig: {TITLES[item]}\n" for item in items) or "Nichts fällig.")
    return 0


def prepare(_: argparse.Namespace) -> int:
    items = current_due()
    if not items:
        sys.exit("Nichts fällig.")
    wanted = {name for item in items for name in TREES[item]}
    if "alt" in wanted:
        set_tree("alt", OLD_COMMIT)
        sync("alt")
    if "schnell" in wanted:
        set_tree("schnell", ref(FASTER))
        sync("schnell")
    if "3d" in wanted:
        set_tree("3d", ref(DART))
        merge_faster(tree("3d"))
        sync("3d")
    if "serien" in wanted:
        set_tree("serien", ref(QUIET))
        sync("serien")
    if "abnahme" in wanted:
        latest = git("rev-parse", ref(DART))
        pin = pinned_commit(HERE, DATA / NEW_TURNS)
        if pin and pin != latest:
            print(f"Abnahme läuft: Code bleibt auf {pin[:7]}, origin steht auf {latest[:7]}.")
        set_tree("abnahme", pin or latest)
        sync("abnahme")
        if not git_ok("merge-base", "--is-ancestor", ref(FASTER), pin or latest):
            print(f"WARNUNG: der Abnahmestand enthält {FASTER} nicht, Nutzer fragen.")
    if "vergleich" in items:
        for name in ("alt", "schnell"):
            if run(CHROMIUM, tree(name), capture=False).returncode:
                sys.exit("Chromium ließ sich nicht installieren.")
    return 0


def fixture_turns(fixtures: Path, target: Path) -> Path:
    """Nur Fixtures im Format einer Aufnahme, `dart-*` haben keins."""
    for meta in fixtures.glob("*/meta.json"):
        if "darts" in json.loads(meta.read_text(encoding="utf-8")):
            shutil.copytree(meta.parent, target / meta.parent.name)
    return target


def timing_folders(data: Path, names: tuple[str, ...]) -> list[Path]:
    return [data / name for name in names if any((data / name).glob("*/meta.json"))]


def labels(folders: list[Path]) -> str:
    return ", ".join(f"data/{folder.name}" for folder in folders)


def compare(args: argparse.Namespace) -> int:
    old, new = require_tree("alt"), require_tree("schnell")
    folders = timing_folders(DATA, OLD_TURNS)
    command = ["uv", "run", "--locked", "python", "tools/time_detection.py", "--before", str(old)]
    if folders:
        command += ["--turns", *map(str, folders)]
    if args.ohne_browser:
        command.append("--no-browser")
    output, code = stream(command, new)
    shown = f"tools/time_detection.py, Würfe: tests/fixtures {labels(folders)}".strip()
    if args.ohne_browser:
        shown += " --no-browser"
    # 1: Abweichung in den Ergebnissen, auch das ist gemessen.
    # Ein Absturz endet ebenfalls mit 1, dann fehlt das Urteil des Werkzeugs
    ok = (code == 0 and "Keine Abweichung in Feld" in output) or (
        code == 1 and "Abweichungen (Feld, Status)" in output
    )
    verdicts = compare_verdicts(output) if ok else []
    if ok:
        same = "gleich" if code == 0 else "ABWEICHUNG"
        verdicts.append(f"Feld und Status alt/neu: {same}")
    state = f"alt {short('HEAD', old)}, neu {short('HEAD', new)}"
    # Ohne Anzeigezeit fehlt eine Zeile der Abnahme, der Vergleich bleibt fällig
    kind = "vergleich" if re.search(r"Anzeige im Browser\s+Median", output) else "teil-vergleich"
    write_result(kind, state, shown, output, code, verdicts, ok)
    return code


def measure(path: Path, folders: list[Path], kind: str, state: str, source: str) -> int:
    command = ["uv", "run", "--locked", "python", "tools/measure_time.py", *map(str, folders)]
    output, code = stream(command, path)
    integrated = all(
        "fit_dart(" in (path / file).read_text(encoding="utf-8")
        for file in (SCENE, "tools/measure_time.py")
    )
    shown = f"tools/measure_time.py, Würfe: {source}"
    verdicts = dart_verdicts(output, integrated) if code == 0 else []
    write_result(kind, state, shown, output, code, verdicts, code == 0)
    return code


def time_3d(_: argparse.Namespace) -> int:
    path = require_tree("3d")
    state = state_of_3d(path)
    folders = timing_folders(DATA, OLD_TURNS)
    if folders:
        return measure(path, folders, "3d", state, labels(folders))
    with tempfile.TemporaryDirectory() as temp:
        copy = fixture_turns(path / "tests" / "fixtures", Path(temp))
        source = f"tests/fixtures ({len(list(copy.iterdir()))} Aufnahmen, data/turns* fehlt)"
        return measure(path, [copy], "3d", state, source)


def calibrate(_: argparse.Namespace) -> int:
    command = ["uv", "run", "--locked", "finn-gewinnt", "web", "--data", str(DATA / "calibration")]
    return run(command, require_tree("alt"), capture=False).returncode


def record(_: argparse.Namespace) -> int:
    if not sys.stdin.isatty():
        sys.exit("Interaktiv: der Nutzer startet das selbst in PowerShell.")
    path = require_tree("serien")
    free = shutil.disk_usage(ROOT).free / 1e9
    print(f"Freier Plattenplatz: {free:.0f} GB, 40 Serien brauchen etwa 5 GB.")
    if free < SERIES_FREE_GB:
        sys.exit(f"Unter {SERIES_FREE_GB} GB: erst Platz schaffen.")
    command = ["uv", "run", "--locked", "python", "-m", "tools.record_series"]
    command += ["--data", str(require_calibration()), "--out", str(DATA / "series")]
    return run(command, path, capture=False).returncode


def quiet(_: argparse.Namespace) -> int:
    path = require_tree("serien")
    if not (path / "tools" / "compare_quiet.py").exists():
        sys.exit("tools/compare_quiet.py fehlt noch: später vorbereiten und erneut aufrufen.")
    series = len(list((DATA / "series").glob("*/meta.json")))
    command = ["uv", "run", "--locked", "python", "-m", "tools.compare_quiet"]
    output, code = stream([*command, "--series", str(DATA / "series")], path)
    # Fortschrittszeilen gehören nicht ins Ergebnis
    output = re.sub(r"(?m)^\[\d+/\d+\].*\n", "", output)
    shown = f"tools/compare_quiet.py --series data/series ({series} Serien)"
    kind = "ruhezeit" if series >= SERIES_MIN else "teil-ruhezeit"
    write_result(kind, short("HEAD", path), shown, output, code, [], code == 0)
    return code


def live(path: Path, turns: Path) -> int:
    command = ["uv", "run", "--locked", "finn-gewinnt", "live"]
    command += ["--data", str(require_calibration()), "--turns", str(turns)]
    return run(command, path, capture=False).returncode


def throw(_: argparse.Namespace) -> int:
    path = require_pinned()
    require_calibration()
    turns = DATA / NEW_TURNS
    sessions = load_sessions(HERE) if count_throws(turns)["throws"] else []
    entry = {
        "start": f"{datetime.now():%Y-%m-%d %H:%M}",
        "commit": git("rev-parse", "HEAD", cwd=path),
    }
    text = json.dumps([*sessions, entry], indent=2)
    (HERE / SESSIONS).write_text(text, encoding="utf-8")
    return live(path, turns)


def play(_: argparse.Namespace) -> int:
    path = require_tree("serien")
    require_calibration()
    found = re.search(r"^QUIET_S = ([\d.]+)", (path / SCENE).read_text("utf-8"), re.MULTILINE)
    if float(found[1]) >= 0.3:
        sys.exit("Ruhezeit ist 0,3 s: kein Spiel nötig (oder erst vorbereiten).")
    shown = "finn-gewinnt live, Beobachtungen darunter"
    # Erst mit den Beobachtungen benennt die Sitzung sie in ergebnis-spiel-* um
    write_result("teil-spiel", f"{short('HEAD', path)}, QUIET_S {found[1]}", shown, "", 0, [], True)
    return live(path, DATA / "turns-spiel")


def status(_: argparse.Namespace) -> int:
    counts = count_throws(DATA / NEW_TURNS)
    print(f"Bestätigte Würfe: {counts['throws']}, davon beim Werfen falsch: {counts['wrong']}")
    print(f"Fehlen bis {TARGET_THROWS}: {max(TARGET_THROWS - counts['throws'], 0)}")
    print(f"Unbestätigte Aufnahmen (zählen nicht): {counts['unverified']}")
    if counts["unreadable"]:
        print(f"Unlesbare Aufnahmen: {counts['unreadable']}")
    sessions = load_sessions(HERE)
    commits = sorted({entry["commit"][:7] for entry in sessions})
    print(f"Sitzungen: {len(sessions)}, Commits: {', '.join(commits) or '-'}")
    if len(commits) > 1:
        print("WARNUNG: Code zwischen Sitzungen geändert, Nutzer fragen.")
    if counts["throws"] and not sessions:
        print("WARNUNG: Würfe ohne Sitzung, Codestand unbekannt.")
    return 0


def evaluate(_: argparse.Namespace) -> int:
    turns = DATA / NEW_TURNS
    trees = {"neu": require_pinned(), "alt": require_tree("alt")}
    throws = count_throws(turns)["throws"]
    if throws < TARGET_THROWS:
        print(f"WARNUNG: erst {throws} Würfe, Abnahme braucht {TARGET_THROWS}.")
    failed = False
    for name, path in trees.items():
        command = ["uv", "run", "--locked", "finn-gewinnt", "evaluate", "--turns", str(turns)]
        output, code = stream(command, path)
        # Exit-Code 1 auch bei verfehlter Quote, ein Abbruch hat keinen Bericht
        ok = "Trefferquote:" in output
        failed |= not ok
        shown = f"finn-gewinnt evaluate --turns data/{NEW_TURNS}"
        verdicts = acceptance_verdicts(output, throws) if name == "neu" else []
        state = short("HEAD", path)
        kind = f"abnahme-{name}" if throws >= TARGET_THROWS else f"teil-abnahme-{name}"
        write_result(kind, state, shown, output, code, verdicts, ok)
    state = short("HEAD", trees["neu"])
    kind = "abnahme-zeit" if throws >= TARGET_THROWS else "teil-abnahme-zeit"
    failed |= measure(trees["neu"], [turns], kind, state, f"data/{NEW_TURNS}") != 0
    return int(failed)


COMMANDS = {
    "faellig": (due, "was ansteht und was fehlt"),
    "vorbereiten": (prepare, "fetch, Worktrees, uv sync"),
    "vergleich": (compare, "Termin 1a: Zeit alt gegen neu"),
    "zeit3d": (time_3d, "Termin 1b: Zeit des 3D-Darts"),
    "kalibrieren": (calibrate, "Kalibrierung im Browser"),
    "serien": (record, "Termin 1c: Bildserien aufnehmen (selbst in PowerShell)"),
    "ruhezeit": (quiet, "Termin 1c: Serien auswerten"),
    "werfen": (throw, "Termin 2: live mit data/turns-check3"),
    "stand": (status, "gezählte Würfe"),
    "auswerten": (evaluate, "Termin 2: neuer und alter Stand, Zeit"),
    "spiel": (play, "Termin 2: live mit neuer Ruhezeit"),
}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for name, (function, text) in COMMANDS.items():
        command = commands.add_parser(name, help=text)
        command.set_defaults(run=function)
        if name == "vergleich":
            command.add_argument("--ohne-browser", action="store_true", help="nur Rechenzeit")
    args = parser.parse_args()
    try:
        return args.run(args)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
