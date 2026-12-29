from bisect import bisect_left
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

# Ein Abstand über 1,5 Bildperioden bedeutet ein fehlendes Bild
DROPOUT_FACTOR = 1.5


@dataclass(frozen=True)
class CameraStats:
    camera: str
    fps: float
    dropouts: int
    longest_gap_ms: float
    failures: int
    skew_ms: float | None  # mittlerer Zeitversatz zur ersten Kamera, None ohne gemeinsame Zeit


def _nearest_distance(sorted_times: Sequence[float], t: float) -> float:
    i = bisect_left(sorted_times, t)
    return min(abs(t - other) for other in sorted_times[max(i - 1, 0) : i + 1])


def summarize(
    records: Mapping[str, tuple[Sequence[float], int]],
    start: float,
    seconds: float,
    nominal_fps: float,
) -> list[CameraStats]:
    reference = next(iter(records.values()))[0]
    stats = []
    for camera, (times, failures) in records.items():
        # Anfang und Ende zählen mit, sonst fällt ein Abbruch nicht auf
        edges = [start, *times, start + seconds]
        gaps = [b - a for a, b in zip(edges, edges[1:], strict=False)]
        skews = (
            [_nearest_distance(times, t) for t in reference if times[0] <= t <= times[-1]]
            if times
            else []
        )
        stats.append(
            CameraStats(
                camera=camera,
                fps=len(times) / seconds,
                dropouts=sum(gap > DROPOUT_FACTOR / nominal_fps for gap in gaps),
                longest_gap_ms=max(gaps) * 1000,
                failures=failures,
                skew_ms=sum(skews) / len(skews) * 1000 if skews else None,
            )
        )
    return stats
